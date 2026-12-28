"""Development entry point for Windows, macOS and Linux (standard library only).

Use the wrappers scripts/dev, scripts/check and scripts/user (.ps1 or .sh) instead of calling
this file directly: they look for a suitable Python first.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "services" / "api"
WEB = ROOT / "apps" / "web"
CONTRACTS = ROOT / "packages" / "contracts"
ENV_FILE = ROOT / ".env"
HOSTED_FILE = ROOT / ".env.publicada"  # ignored by Git
POSTGRES_MAJOR = "17"
WINDOWS = os.name == "nt"
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if WINDOWS else "bin/python")
NEXT = ROOT / "node_modules" / "next" / "dist" / "bin" / "next"

Env = dict[str, str]


class Problem(Exception):
    """An expected failure, explained to a non-programmer."""


def say(text: str = "") -> None:
    print(text, flush=True)


# --- Preparation -------------------------------------------------------------------------


def tool(name: str, hint: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise Problem(f"Falta «{name}». {hint}")
    return path


def run(args: Sequence[str | Path], cwd: Path = ROOT, env: Env | None = None) -> None:
    result = subprocess.run([str(a) for a in args], cwd=cwd, env=env, check=False)
    if result.returncode != 0:
        name = " ".join(Path(str(a)).name for a in args[:4])
        raise Problem(f"Ha fallado «{name}». El motivo aparece justo encima.")


def ensure_env_file() -> None:
    if ENV_FILE.exists():
        return
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    content = template.replace("__GENERADA__", secrets.token_hex(24))
    # Private from the first byte: never world-readable, not even briefly.
    descriptor = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as file:
        file.write(content)
    say("Creado .env con una contraseña de base de datos aleatoria (no se sube a Git).")


def base_env() -> Env:
    """Values from .env, overridden by real environment variables."""
    values: Env = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            key, separator, value = line.strip().partition("=")
            if separator and not key.startswith("#"):
                values[key.strip()] = value.strip().strip("\"'")
    if public_url := codespaces_url(3000):
        # The browser uses an HTTPS address; GitHub's tunnel may present either one as Origin.
        values["SCL_WEB_ORIGINS"] = f"{public_url},http://localhost:3000"
        values["SCL_COOKIE_SECURE"] = "true"
    return {**values, **os.environ, "NEXT_TELEMETRY_DISABLED": "1", "PYTHONUTF8": "1"}


def codespaces_url(port: int) -> str | None:
    """Private address that GitHub Codespaces gives to a port; None anywhere else."""
    name = os.environ.get("CODESPACE_NAME")
    if os.environ.get("CODESPACES") != "true" or not name:
        return None
    domain = os.environ.get(
        "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev"
    )
    return f"https://{name}-{port}.{domain}"


def ensure_dependencies() -> None:
    npm = tool(
        "npm", "Instala Node.js LTS desde https://nodejs.org/ y abre otra terminal."
    )
    lock = API / "requirements-dev.txt"
    _install_once(
        VENV / ".scl-installed",
        lock,
        "Instalando dependencias de Python…",
        lambda: _install_python(lock),
    )
    _install_once(
        ROOT / "node_modules" / ".scl-installed",
        ROOT / "package-lock.json",
        "Instalando dependencias de la web…",
        lambda: run([npm, "ci", "--no-fund", "--no-audit"]),
    )


def _install_python(lock: Path) -> None:
    if not PY.exists():
        run([sys.executable, "-m", "venv", VENV])
    # Ready-made packages only: compiling one can take an hour and needs tools nobody has.
    run([PY, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
         "--only-binary", ":all:", "--require-hashes", "-r", lock])  # fmt: skip


def _install_once(stamp: Path, lock: Path, message: str, install: object) -> None:
    digest = hashlib.sha256(lock.read_bytes()).hexdigest()
    if stamp.exists() and stamp.read_text() == digest:
        return
    say(message)
    install()  # type: ignore[operator]
    stamp.write_text(digest)


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    with (
        contextlib.suppress(OSError),
        socket.create_connection((host, port), timeout=1),
    ):
        return True
    return False


def ensure_database(env: Env) -> None:
    url = env.get("SCL_DATABASE_URL")
    if not url:
        raise Problem(
            "Falta SCL_DATABASE_URL en .env. Compara tu archivo con .env.example."
        )
    parts = urlsplit(url)
    host, port = parts.hostname or "127.0.0.1", parts.port or 5432
    if port_open(port, host):
        return
    if host not in ("127.0.0.1", "localhost"):
        raise Problem(
            f"No hay conexión con la base de datos configurada en {host}:{port}."
        )
    docker = tool(
        "docker",
        "Instala Docker Desktop (https://www.docker.com/products/docker-desktop/) y ábrelo, "
        f"o arranca tu propio PostgreSQL en el puerto {port}.",
    )
    if (
        subprocess.run([docker, "info"], capture_output=True, check=False).returncode
        != 0
    ):
        raise Problem(
            "Docker está instalado pero no está en marcha. Abre Docker Desktop y repite."
        )
    say("Arrancando PostgreSQL…")
    run(compose(docker, "up", "--detach", "--wait"), env=env)
    if not port_open(port, host):
        raise Problem(
            f"PostgreSQL ha arrancado, pero no en el puerto {port}. "
            "POSTGRES_PORT y SCL_DATABASE_URL deben usar el mismo puerto en .env."
        )


def compose(docker: str, *args: str) -> list[str]:
    return [docker, "compose", "--env-file", str(ENV_FILE),
            "-f", str(ROOT / "infra" / "compose.yaml"), *args]  # fmt: skip


def prepare_data(env: Env) -> None:
    run([PY, "-m", "alembic", "upgrade", "head"], cwd=API, env=env)
    run([PY, "-m", "app.cli", "seed-content"], cwd=API, env=env)
    run([PY, "-m", "app.cli", "seed-market"], cwd=API, env=env)


# --- Processes ---------------------------------------------------------------------------


@contextlib.contextmanager
def process(args: Sequence[str | Path], cwd: Path, env: Env, log: Path | None = None) -> Iterator[
    subprocess.Popen[bytes]
]:  # fmt: skip
    """Runs a server and guarantees that it, and every child it spawned, is stopped."""
    output = log.open("wb") if log else None
    child = subprocess.Popen(
        [str(a) for a in args],
        cwd=cwd,
        env=env,
        stdout=output,
        stderr=subprocess.STDOUT if output else None,
        start_new_session=not WINDOWS,
    )
    try:
        yield child
    finally:
        if WINDOWS:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(child.pid)],
                capture_output=True,
                check=False,
            )
        else:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGTERM)
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
        if output:
            output.close()


def api_server(env: Env, port: int, log: Path | None = None):  # type: ignore[no-untyped-def]
    args = [PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port),
            "--no-access-log"]  # fmt: skip
    return process(args, API, env, log)


def web_server(env: Env, mode: str, port: int, api_port: int, log: Path | None = None):  # type: ignore[no-untyped-def]
    node = tool("node", "Instala Node.js LTS desde https://nodejs.org/.")
    env = {**env, "SCL_API_INTERNAL_URL": f"http://127.0.0.1:{api_port}"}
    args = [node, NEXT, mode, "--hostname", "127.0.0.1", "--port", str(port)]
    if public_url := codespaces_url(port):
        env["SCL_DEV_ORIGIN"] = urlsplit(public_url).hostname or ""
    return process(args, WEB, env, log)


def require_free(*ports: int) -> None:
    for port in ports:
        if port_open(port):
            raise Problem(
                f"El puerto {port} ya está ocupado. Cierra la otra ventana donde esté corriendo "
                "SmallCap Lab (Ctrl+C) o el programa que lo use."
            )


def wait_for(url: str, server: subprocess.Popen[bytes], timeout: float = 90) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise Problem(f"El servidor de {url} se ha cerrado al arrancar.")
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            time.sleep(0.3)
    raise Problem(f"{url} no ha respondido correctamente en {timeout:.0f} segundos.")


# --- Commands ----------------------------------------------------------------------------


def cmd_dev(args: argparse.Namespace) -> int:
    if codespaces_url(3000) and port_open(3000) and port_open(8000):
        # Reopening the browser tab runs this again while the first terminal is still alive.
        say(f"SmallCap Lab ya estaba en marcha: {codespaces_url(3000)}")
        return 0
    require_free(3000, 8000)
    ensure_env_file()
    ensure_dependencies()
    env = base_env()
    ensure_database(env)
    prepare_data(env)
    with api_server(env, 8000) as api, web_server(env, "dev", 3000, 8000) as web:
        wait_for("http://127.0.0.1:8000/health/ready", api)
        wait_for("http://127.0.0.1:3000/login", web)
        wait_for("http://127.0.0.1:3000/api/v1/meta", web)
        say()
        say("SmallCap Lab está en marcha (comprobado: base de datos, API y web).")
        user_script = (
            r"powershell -ExecutionPolicy Bypass -File scripts\user.ps1"
            if WINDOWS
            else "./scripts/user.sh"
        )
        say(f"  Web:                 {codespaces_url(3000) or 'http://localhost:3000'}")
        say(
            f"  Documentación API:   {codespaces_url(8000) or 'http://localhost:8000'}/docs"
        )
        say("  Crear tu cuenta:     en otra terminal, con tu correo:")
        say(f"    {user_script} create-user --email tu@correo.com --role admin")
        if args.smoke:
            return 0
        say("Para parar la web y la API pulsa Ctrl+C. Los datos se conservan.")
        while api.poll() is None and web.poll() is None:
            time.sleep(0.5)
        raise Problem(
            "Uno de los servidores se ha cerrado; revisa los mensajes anteriores."
        )


def cmd_stop(_: argparse.Namespace) -> int:
    run(
        compose(tool("docker", "Sin Docker no hay nada que parar."), "stop"),
        env=base_env(),
    )
    say("PostgreSQL parado. Los datos se conservan.")
    return 0


def hosted_env() -> Env:
    """The same program, but over the database of the published web."""
    if not HOSTED_FILE.exists():
        raise Problem(
            f"Falta el archivo {HOSTED_FILE.name}. Los pasos están en docs/PUBLICAR.md."
        )
    for line in HOSTED_FILE.read_text(encoding="utf-8-sig").splitlines():
        key, _, value = line.strip().partition("=")
        if key == "SCL_DATABASE_URL" and "://" in value:
            url = value.strip().strip("\"'")
            if "sslmode=" not in url:
                url += ("&" if "?" in url else "?") + "sslmode=require"
            return {**base_env(), "SCL_DATABASE_URL": url}
    raise Problem(
        f"{HOSTED_FILE.name} necesita una línea SCL_DATABASE_URL=postgresql://…"
    )


def postgres(env: Env, command: str, *args: str, **options: Any) -> None:
    """pg_dump and the like, version 17, from this computer or from Docker."""
    url = urlsplit(env["SCL_DATABASE_URL"])
    # In variables: the arguments of a program can be seen by others in the same computer.
    access = {
        "PGHOST": url.hostname or "", "PGPORT": str(url.port or 5432),
        "PGUSER": unquote(url.username or ""), "PGPASSWORD": unquote(url.password or ""),
        "PGDATABASE": url.path.lstrip("/"), "PGSSLMODE": "require",
    }  # fmt: skip
    own = shutil.which(command)
    version = (
        subprocess.run([own, "--version"], capture_output=True, text=True, check=False)
        if own
        else None
    )
    if own and version and f" {POSTGRES_MAJOR}." in version.stdout:
        full = [own, *args]
    else:
        docker = tool("docker", "Abre Docker Desktop o hazlo desde Codespaces.")
        names = [part for name in access for part in ("-e", name)]
        image = f"postgres:{POSTGRES_MAJOR}-alpine"
        full = [docker, "run", "--rm", "-i", *names, image, command, *args]
    if subprocess.run(full, env={**env, **access}, check=False, **options).returncode:
        raise Problem("No se ha podido terminar. El motivo está justo encima.")


def backup(env: Env) -> int:
    folder = ROOT / "private"  # ignored by Git
    folder.mkdir(exist_ok=True)
    target = folder / f"copia-{time.strftime('%Y%m%d-%H%M%S')}.dump"
    partial = target.with_suffix(".incompleta")
    with partial.open("wb") as output:
        postgres(env, "pg_dump", "-Fc", "-n", "public", "--no-owner", "--no-privileges",
                 stdout=output)  # fmt: skip
    partial.replace(target)
    say(
        f"Copia guardada en private/{target.name} ({target.stat().st_size // 1024} KB)."
    )
    say("Tiene datos personales: descárgala y guárdala en un sitio privado.")
    return 0


def restore(env: Env, source: Path) -> int:
    """Only into an empty database, so that it can never destroy anything."""
    if not source.is_file():
        raise Problem(f"No existe el archivo {source}.")
    program = (
        "from sqlalchemy import inspect; from app.db.session import get_engine; "
        "print(len(inspect(get_engine()).get_table_names()))"
    )
    count = subprocess.run(
        [str(PY), "-c", program],
        cwd=API, env=env, capture_output=True, text=True, check=False,
    )  # fmt: skip
    if count.returncode:
        raise Problem("No hay conexión con la base de datos.")
    if count.stdout.strip() != "0":
        raise Problem(
            "Esa base de datos ya tiene datos. Restaura en un proyecto nuevo y vacío."
        )
    with source.open("rb") as saved:
        postgres(env, "pg_restore", "--no-owner", "--no-privileges", "--single-transaction",
                 "--exit-on-error", "-n", "public", "-d", urlsplit(env["SCL_DATABASE_URL"]).path[1:],
                 stdin=saved)  # fmt: skip
    prepare_data(env)
    say("Copia restaurada.")
    return 0


def cmd_user(args: argparse.Namespace) -> int:
    ensure_env_file()
    ensure_dependencies()
    if args.rest[:1] == ["publicada"]:
        args.rest = args.rest[1:]
        env = hosted_env()
        say("Trabajando sobre la web PUBLICADA.")
        if args.rest[:1] == ["copia"]:
            return backup(env)
        if args.rest[:1] == ["restaurar"]:
            if len(args.rest) != 2:
                raise Problem(
                    "Indica el archivo de la copia: publicada restaurar ARCHIVO"
                )
            return restore(env, Path(args.rest[1]))
    else:
        env = base_env()
    ensure_database(env)
    prepare_data(env)
    command = [str(PY), "-m", "app.cli", *args.rest]
    return subprocess.run(command, cwd=API, env=env, check=False).returncode


def cmd_contracts(_: argparse.Namespace) -> int:
    ensure_env_file()
    ensure_dependencies()
    export_contract(
        base_env(), CONTRACTS / "openapi.json", CONTRACTS / "src" / "schema.d.ts"
    )
    return 0


def export_contract(env: Env, spec: Path, types: Path) -> None:
    run([PY, "-m", "app.cli", "export-openapi", "--output", spec], cwd=API, env=env)
    cli = ROOT / "node_modules" / "openapi-typescript" / "bin" / "cli.js"
    run([tool("node", ""), cli, spec, "-o", types], env=env)


# --- check -------------------------------------------------------------------------------

PASS, FAIL, NOT_RUN = "PASS", "FAIL", "NOT RUN"


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []
        self._lock = threading.Lock()

    def add(self, name: str, status: str, note: str = "", output: str = "") -> None:
        with self._lock:
            self.rows.append((name, status, note))
            say(f"[{status}] {name} {note}".rstrip())
            if status == FAIL and output:
                say(output.rstrip())
                say("-" * 80)

    def step(self, name: str, args: Sequence[str | Path], cwd: Path, env: Env) -> bool:
        started = time.monotonic()
        result = subprocess.run(
            [str(a) for a in args],
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        ok = result.returncode == 0
        note = f"({time.monotonic() - started:.1f} s)"
        self.add(name, PASS if ok else FAIL, note, result.stdout)
        return ok


def check_contract(report: Report, env: Env) -> None:
    name = "Contrato OpenAPI y tipos al día"
    committed = [CONTRACTS / "openapi.json", CONTRACTS / "src" / "schema.d.ts"]
    with tempfile.TemporaryDirectory() as folder:
        fresh = [Path(folder) / "openapi.json", Path(folder) / "schema.d.ts"]
        try:
            export_contract(env, *fresh)
        except Problem as problem:
            report.add(name, FAIL, str(problem))
            return
        same = all(
            a.read_text(encoding="utf-8") == b.read_text(encoding="utf-8")
            for a, b in zip(committed, fresh, strict=True)
        )
    report.add(
        name, PASS if same else FAIL, "" if same else "Ejecuta: tasks.py contracts"
    )


def run_e2e(report: Report, env: Env) -> None:
    name = "E2E en navegador (Playwright)"
    node = tool("node", "")
    probe = "const {chromium}=require('@playwright/test');" \
        "process.exit(require('fs').existsSync(chromium.executablePath())?0:1)"  # fmt: skip
    if subprocess.run(
        [node, "-e", probe], cwd=ROOT / "tests" / "e2e", check=False
    ).returncode:
        report.add(
            name,
            NOT_RUN,
            "Falta el navegador. Ejecuta: npx playwright install chromium",
        )
        return

    require_free(3100, 3101, 8100)
    logs = Path(tempfile.mkdtemp(prefix="scl-e2e-"))
    base = env["SCL_DATABASE_URL"]
    env = {
        **env,
        "SCL_ENV": "test",
        "SCL_DATABASE_URL": base if base.endswith("_e2e") else f"{base}_e2e",
        "SCL_WEB_ORIGINS": "http://127.0.0.1:3100",
        "SCL_REGISTRATION_ENABLED": "true",
        "SCL_COOKIE_SECURE": "false",
        "SCL_PROXY_SECRET": secrets.token_urlsafe(32),  # as when it is hosted
        "SCL_AUTH_MAX_ATTEMPTS_PER_IP": "1000",
        "SCL_MENTOR_API_KEY": "",  # the browser tests never reach a paid service
        "E2E_BASE_URL": "http://127.0.0.1:3100",
        "E2E_DOWN_URL": "http://127.0.0.1:3101",
        "E2E_ADMIN_EMAIL": "admin@example.com",
        "E2E_ADMIN_PASSWORD": secrets.token_urlsafe(18),
    }
    try:
        run([PY, "-m", "app.cli", "recreate-e2e-db"], cwd=API, env=env)
        prepare_data(env)
        # A second dataset, which does not claim to be complete.
        run(
            [PY, "-m", "app.cli", "ingest", "--source", "synthetic-feed"],
            cwd=API,
            env=env,
        )
        run([PY, "-m", "tests.e2e_filings"], cwd=API, env=env)
        subprocess.run(
            [str(PY), "-m", "app.cli", "create-user", "--role", "admin", "--password-stdin",
             "--email", env["E2E_ADMIN_EMAIL"]],
            cwd=API, env=env, check=True, input=env["E2E_ADMIN_PASSWORD"], text=True,
        )  # fmt: skip
        with (
            api_server(env, 8100, logs / "api.log") as api,
            web_server(env, "start", 3100, 8100, logs / "web.log") as web,
            # A second web server whose API does not exist, to test the outage screen.
            web_server(env, "start", 3101, 1, logs / "web-down.log"),
        ):
            wait_for("http://127.0.0.1:8100/health", api, 30)
            wait_for("http://127.0.0.1:3100/api/v1/meta", web, 30)
            cli = ROOT / "node_modules" / "@playwright" / "test" / "cli.js"
            report.step(
                name, [node, cli, "test", "--trace", "off"], ROOT / "tests" / "e2e", env
            )
    except (Problem, subprocess.CalledProcessError) as problem:
        report.add(name, FAIL, f"{problem} Registros en {logs}")


def cmd_check(args: argparse.Namespace) -> int:
    ensure_env_file()
    ensure_dependencies()
    env = base_env()
    npm = tool("npm", "")
    report = Report()
    database_problem = ""
    try:
        ensure_database(env)
    except Problem as problem:
        database_problem = str(problem)

    def python(name: str, *command: str) -> None:
        report.step(name, [PY, "-m", *command], API, env)

    def node(name: str, *command: str) -> bool:
        return report.step(name, [npm, "run", "--silent", *command], ROOT, env)

    def api_tests() -> None:
        name = "API: tests, migraciones y aislamiento"
        if database_problem:
            report.add(name, NOT_RUN, database_problem)
        else:
            python(name, "pytest")

    def web_types_then_build() -> (
        None
    ):  # both write to .next, so never at the same time
        node("Web: tipos (tsc)", "typecheck", "-w", "@scl/web")
        node("Web: build de producción", "build", "-w", "@scl/web")

    jobs = [
        api_tests,
        web_types_then_build,
        lambda: python("API: tipos (mypy)", "mypy"),
        lambda: python("API: lint (ruff)", "ruff", "check", "."),
        lambda: python("API: formato (ruff)", "ruff", "format", "--check", "."),
        lambda: check_contract(report, env),
        lambda: node("Web: lint (eslint)", "lint", "-w", "@scl/web"),
        lambda: node("Web: tests (vitest)", "test", "-w", "@scl/web"),
        lambda: node("E2E: tipos (tsc)", "typecheck", "-w", "@scl/e2e"),
        lambda: node("Formato (prettier)", "format:check"),
    ]
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        for future in [pool.submit(job) for job in jobs]:
            future.result()

    e2e_name = "E2E en navegador (Playwright)"
    build_ok = any(
        "build" in name and status == PASS for name, status, _ in report.rows
    )
    if args.skip_e2e:
        report.add(e2e_name, NOT_RUN, "Omitido con --skip-e2e")
    elif database_problem or not build_ok:
        report.add(e2e_name, NOT_RUN, database_problem or "El build ha fallado")
    else:
        run_e2e(report, env)

    say("\nRESUMEN")
    for name, status, note in report.rows:
        say(f"  {status:8} {name} {note}".rstrip())
    statuses = [status for _, status, _ in report.rows]
    blocking = FAIL in statuses or statuses.count(NOT_RUN) > int(args.skip_e2e)
    if blocking:
        say("\nRESULTADO: NO SUPERADO (hay comprobaciones en FAIL o sin ejecutar).")
        return 1
    say("\nRESULTADO: SUPERADO" + (" (parcial, sin E2E)." if args.skip_e2e else "."))
    return 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="tasks.py")
    commands = parser.add_subparsers(dest="command", required=True)
    dev = commands.add_parser("dev", help="Arrancar base de datos, API y web")
    dev.add_argument("--smoke", action="store_true", help="Arrancar, comprobar y salir")
    dev.set_defaults(run=cmd_dev)
    commands.add_parser("stop", help="Parar PostgreSQL").set_defaults(run=cmd_stop)
    commands.add_parser("contracts", help="Regenerar OpenAPI y tipos").set_defaults(
        run=cmd_contracts
    )
    check = commands.add_parser("check", help="Ejecutar todas las comprobaciones")
    check.add_argument("--skip-e2e", action="store_true")
    check.set_defaults(run=cmd_check)
    user = commands.add_parser(
        "user", help="create-user / reset-password / market-report"
    )
    user.add_argument("rest", nargs=argparse.REMAINDER)
    user.set_defaults(run=cmd_user)
    args = parser.parse_args()

    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, signal.default_int_handler)
    try:
        return int(args.run(args))
    except Problem as problem:
        say(f"\nERROR: {problem}")
        return 1
    except KeyboardInterrupt:
        say("\nParado.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
