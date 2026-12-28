"""Give the scenario to LEAN: `python lean/run_lean.py <LEAN source, already built>`.

It writes results/lean_<mode>.json: plain, adapted and probe. See README.md to build LEAN.
"""

import json
import subprocess
import sys
import tempfile
import time
import zipfile
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPIKE = HERE.parent
FAR = "20501231"
ENGINE = "QuantConnect.Lean.Engine"
HANDLERS = {  # the "backtesting" environment of LEAN's own config.json
    "live-mode": False,
    "setup-handler": f"{ENGINE}.Setup.BacktestingSetupHandler",
    "result-handler": f"{ENGINE}.Results.BacktestingResultHandler",
    "data-feed-handler": f"{ENGINE}.DataFeeds.FileSystemDataFeed",
    "real-time-handler": f"{ENGINE}.RealTime.BacktestingRealTimeHandler",
    "history-provider": [f"{ENGINE}.HistoricalData.SubscriptionDataReaderHistoryProvider"],
    "transaction-handler": f"{ENGINE}.TransactionHandlers.BacktestingTransactionHandler",
    "log-handler": "QuantConnect.Logging.CompositeLogHandler",
    "messaging-handler": "QuantConnect.Messaging.Messaging",
    "job-queue-handler": "QuantConnect.Queues.JobQueue",
    "api-handler": "QuantConnect.Api.Api",
    "map-file-provider": "QuantConnect.Data.Auxiliary.LocalDiskMapFileProvider",
    "factor-file-provider": "QuantConnect.Data.Auxiliary.LocalDiskFactorFileProvider",
    "data-provider": f"{ENGINE}.DataFeeds.DefaultDataProvider",
    "data-channel-provider": "DataChannelProvider",
    "object-store": f"{ENGINE}.Storage.LocalObjectStore",
    "data-aggregator": f"{ENGINE}.DataFeeds.AggregationManager",
}


def write_data(source: Path, data: Path, scenario: dict) -> None:
    """The scenario in LEAN's own files: prices, ticker history and split and dividend factors."""
    for name in ("market-hours", "symbol-properties"):
        (data / name).symlink_to(source / "Data" / name)
    folders = {
        name: data / "equity" / "usa" / name for name in ("daily", "map_files", "factor_files")
    }
    for folder in folders.values():
        folder.mkdir(parents=True)
    days = [day.replace("-", "") for day in scenario["sessions"]]
    for symbol, bars in scenario["bars"].items():
        name = symbol.lower()
        rows = []
        for day, bar in zip(days, bars, strict=True):
            if bar:
                first, last = Decimal(bar[0]), Decimal(bar[1])
                prices = (first, max(first, last), min(first, last), last)
                rows.append(
                    ",".join([f"{day} 00:00", *(str(int(p * 10_000)) for p in prices), str(bar[2])])
                )
        with zipfile.ZipFile(folders["daily"] / f"{name}.zip", "w") as file:
            file.writestr(f"{name}.csv", "\n".join(rows) + "\n")

        end, factors, price, split = FAR, [f"{FAR},1,1,0"], Fraction(1), Fraction(1)
        actions = [a for a in scenario["actions"] if a["symbol"] == symbol]
        for action in sorted(actions, key=lambda a: a["effective_on"], reverse=True):
            before = scenario["sessions"].index(action["effective_on"]) - 1
            if action["type"] == "delisting":
                end = days[before]
                continue
            close = Fraction(bars[before][1])
            if action["type"] == "split":
                split *= Fraction(action["shares_before"], action["shares_after"])
            else:
                price *= (close - Fraction(action["amount"])) / close
            factors.append(f"{days[before]},{float(price)},{float(split)},{float(close)}")
        factors.append(f"20210104,{float(price)},{float(split)},0")
        (folders["map_files"] / f"{name}.csv").write_text(f"20210104,{name},Q\n{end},{name},Q\n")
        (folders["factor_files"] / f"{name}.csv").write_text("\n".join(reversed(factors)) + "\n")


def main() -> None:
    source = Path(sys.argv[1]).resolve()
    binaries = source / "Launcher" / "bin" / "Release"
    scenario = json.loads((SPIKE / "scenario.json").read_text())
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        built = subprocess.run(
            [
                "dotnet",
                "build",
                HERE / "SpikeAlgorithm.csproj",
                "-c",
                "Release",
                "-v",
                "q",
                "--nologo",
                f"-p:LeanBin={binaries}",
                f"-p:BaseIntermediateOutputPath={work}/obj/",
                "-o",
                work / "dll",
            ],
            capture_output=True,
            text=True,
        )
        if built.returncode:
            sys.exit(
                "\n".join(sorted({row for row in built.stdout.splitlines() if "error" in row}))
            )
        data = work / "data"
        data.mkdir()
        write_data(source, data, scenario)
        for mode in ("plain", "adapted", "probe"):
            output = SPIKE / "results" / f"lean_{mode}.json"
            output.unlink(missing_ok=True)
            settings = {
                "algorithm-type-name": "SpikeAlgorithm",
                "algorithm-language": "CSharp",
                "algorithm-location": str(work / "dll" / "SmallCapSpike.dll"),
                "data-folder": f"{data}/",
                "results-destination-folder": str(work / mode),
                "parameters": {
                    "mode": mode,
                    "scenario": str(SPIKE / "scenario.json"),
                    "output": str(output),
                },
                "close-automatically": True,
            }
            (work / mode).mkdir()
            config = work / f"{mode}.json"
            config.write_text(json.dumps(HANDLERS | settings))
            started = time.monotonic()
            log = subprocess.run(
                ["dotnet", "QuantConnect.Lean.Launcher.dll", "--config", config],
                cwd=binaries,
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=120,
            )
            (work / f"{mode}.log").write_text(log.stdout + log.stderr)
            if not output.exists():
                sys.exit(log.stdout[-4000:] + log.stderr[-2000:])
            print(f"{mode}: {time.monotonic() - started:.1f} s")


if __name__ == "__main__":
    main()
