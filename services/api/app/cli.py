"""Protected local administration. Passwords are never accepted as command arguments.

python -m app.cli create-user --email ana@example.com --role admin
python -m app.cli reset-password --email ana@example.com
python -m app.cli seed-content
python -m app.cli seed-market
python -m app.cli market-report
python -m app.cli ingest --source synthetic-feed
python -m app.cli ingest --source sec-edgar --cik 320193
python -m app.cli ingestions
python -m app.cli license-data --source IDENTIFICADOR --email ana@example.com
python -m app.cli replay --run IDENTIFICADOR
python -m app.cli backtest --strategy IDENTIFICADOR --costs base
python -m app.cli export-openapi --output ../../packages/contracts/openapi.json
"""

import argparse
import getpass
import json
import sys
import uuid
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.logging import configure_logging
from app.db.session import get_engine
from app.db.throwaway import recreate
from app.modules.backtest import console as backtest
from app.modules.backtest.service import SCENARIOS
from app.modules.content.seed import seed
from app.modules.identity import service
from app.modules.identity.models import Role
from app.modules.identity.schemas import PASSWORD_MIN, RegisterRequest
from app.modules.ingest import console as ingest
from app.modules.market import seed as market
from app.modules.market import service as market_service
from app.modules.market.bars import BarStore, DatasetCorrupted


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    password = getpass.getpass(f"Contraseña (mínimo {PASSWORD_MIN} caracteres, no se mostrará): ")
    if password != getpass.getpass("Repite la contraseña: "):
        raise SystemExit("ERROR: las contraseñas no coinciden.")
    return password


def _validated(email: str, password: str) -> tuple[str, str]:
    try:
        data = RegisterRequest.model_validate({"email": email, "password": password})
    except ValidationError as exc:
        fields = ", ".join(str(e["loc"][0]) for e in exc.errors())
        raise SystemExit(
            f"ERROR: datos no válidos ({fields}). La contraseña necesita al menos "
            f"{PASSWORD_MIN} caracteres."
        ) from None
    return data.email, data.password.get_secret_value()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create-user", help="Crear una cuenta (también el primer admin)")
    create.add_argument("--role", choices=[r.value for r in Role], default=Role.LEARNER.value)
    reset = commands.add_parser("reset-password", help="Cambiar contraseña y cerrar sesiones")
    for sub in (create, reset):
        sub.add_argument("--email", required=True)
        sub.add_argument("--password-stdin", action="store_true", help="Leer de la entrada")
    export = commands.add_parser("export-openapi", help="Escribir el contrato OpenAPI")
    export.add_argument("--output", type=Path, required=True)

    commands.add_parser("seed-content", help="Cargar o actualizar las lecciones y fichas incluidas")
    commands.add_parser("seed-market", help="Cargar y verificar los datos históricos sintéticos")
    commands.add_parser("market-report", help="Resumen y calidad de los datos históricos")
    bring = commands.add_parser("ingest", help="Traer datos de una fuente configurada")
    bring.add_argument("--source", choices=ingest.SOURCES, required=True)
    bring.add_argument("--cik", help="Empresa en la SEC (solo sec-edgar)")
    grant = commands.add_parser("license-data", help="Decir quién puede ver una fuente personal")
    grant.add_argument("--source", required=True)
    who = grant.add_mutually_exclusive_group(required=True)
    who.add_argument("--email", help="Cuenta del titular de la licencia")
    who.add_argument("--end", action="store_true", help="Retirar al titular: no la verá nadie")
    commands.add_parser("ingestions", help="Fuentes disponibles y últimas ingestas")
    again = commands.add_parser("replay", help="Repetir una ingesta sin conexión y compararla")
    again.add_argument("--run", type=uuid.UUID, required=True)
    simulate = commands.add_parser("backtest", help="Simular la parte de ajuste de una estrategia")
    simulate.add_argument("--strategy", type=uuid.UUID, required=True)
    simulate.add_argument("--version", type=int, help="Por defecto, la última")
    simulate.add_argument("--costs", choices=SCENARIOS, default="base")
    simulate.add_argument("--output", type=Path, help="Guardar el detalle completo en JSON")
    commands.add_parser("recreate-e2e-db", help="Vaciar la base de datos *_e2e de las pruebas")

    args = parser.parse_args(argv)
    configure_logging()

    if args.command == "export-openapi":
        from app.main import app

        content = json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"
        args.output.write_text(content, encoding="utf-8", newline="\n")
        return

    if args.command == "recreate-e2e-db":
        recreate(get_settings().database_url)
        return

    if args.command == "seed-content":
        with Session(get_engine()) as db:
            report = seed(db)
        print(
            f"Academy: {report.created} contenidos nuevos, {report.updated} actualizados, "
            f"{report.unchanged} sin cambios."
        )
        if report.kept:
            print(f"  Se respeta tu versión editada de: {', '.join(report.kept)}.")
        return

    if args.command in ("seed-market", "market-report"):
        store = BarStore(get_settings().data_dir)
        try:
            with Session(get_engine()) as db:
                if args.command == "market-report":
                    print("\n".join(market.report(db, store)))
                else:
                    created = market.seed(db, store)
                    print(f"Datos históricos SINTÉTICO/DEMO: {created} nuevos, verificados.")
        except DatasetCorrupted as exc:
            raise SystemExit(
                f"ERROR: los datos históricos no coinciden con su huella ({exc})."
            ) from None
        return

    if args.command in ("ingest", "ingestions", "replay"):
        with Session(get_engine()) as db:
            if args.command == "ingest":
                lines = ingest.ingest(db, get_settings(), args.source, args.cik)
            elif args.command == "replay":
                lines = ingest.replay(db, get_settings(), args.run)
            else:
                lines = ingest.overview(db, get_settings())
        print("\n".join(lines))
        return

    if args.command == "license-data":
        with Session(get_engine()) as db:
            try:
                if args.end:
                    market_service.end_licence(db, args.source)
                    print("Titular retirado. Nadie puede ver esa fuente en la web.")
                    return
                holder = service.get_user_by_email(db, args.email.strip().lower())
                if holder is None:
                    raise SystemExit("ERROR: no existe ninguna cuenta con ese correo.")
                market_service.license_to(db, args.source, holder.id)
                print("Titular guardado. Solo esa cuenta puede ver esa fuente.")
            except ApiError as exc:
                raise SystemExit(f"ERROR: {exc.message}") from None
        return

    if args.command == "backtest":
        with Session(get_engine()) as db:
            store = BarStore(get_settings().data_dir)
            try:
                lines, detail = backtest.simulate(
                    db, store, args.strategy, args.version, args.costs
                )
            except ApiError as exc:
                raise SystemExit(f"ERROR: {exc.message}") from None
        if args.output:
            text = json.dumps(detail, indent=2, ensure_ascii=False) + "\n"
            args.output.write_text(text, encoding="utf-8", newline="\n")
        print("\n".join(lines))
        return

    email, password = _validated(args.email, _read_password(args.password_stdin))
    with Session(get_engine()) as db:
        try:
            if args.command == "create-user":
                service.create_user(db, email=email, password=password, role=Role(args.role))
                print(f"Cuenta creada con rol {args.role}.")
            else:
                user = service.get_user_by_email(db, email)
                if user is None:
                    raise SystemExit("ERROR: no existe ninguna cuenta con ese correo.")
                service.reset_password(db, user, password)
                print("Contraseña actualizada y sesiones cerradas.")
        except ApiError as exc:
            raise SystemExit(f"ERROR: {exc.message}") from None


if __name__ == "__main__":
    main()
