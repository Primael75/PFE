"""Call the sowing_window MCP tool once, without Fred, and print its result and time.

Usage, from the repository root (needs `uv sync --group rainfall`):
    uv run --group rainfall python scripts/call_sowing_window.py --commune Parakou

By default it reads the real Parakou sample of tests/sowing/data (1981-2010).
Pass --rainfall-csv for the CSV of all communes written by
scripts/chirps_by_commune.py (docs/data/chirps.md).
"""

import argparse
import asyncio
import logging
import os
import sys
import time
from pathlib import Path

from fastmcp import Client

from agritech.core.logging_config import configure_logging

SAMPLE = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "sowing"
    / "data"
    / "rainfall_parakou_1981_2010.csv"
)
logger = logging.getLogger("call_sowing_window")


async def call(commune: str) -> None:
    # Imported after the environment is set: the server reads it on first use.
    from agritech.sowing import mcp_server

    mcp_server._warm_up()
    async with Client(mcp_server.mcp) as client:
        # The first call of a commune computes its onsets (about 4 s); the
        # server does it at start-up, so the second call is the user's time.
        for attempt in ("first call (onsets computed)", "second call"):
            started = time.perf_counter()
            result = await client.call_tool(
                "sowing_window", {"commune": commune}, raise_on_error=False
            )
            logger.info("%s: %.2f s", attempt, time.perf_counter() - started)
    # The result is the script's output, for the reader: stdout, not a log.
    sys.stdout.write(result.content[0].text + "\n")


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commune", required=True)
    parser.add_argument("--rainfall-csv", type=Path, default=SAMPLE)
    args = parser.parse_args()
    os.environ["AGRITECH_RAINFALL_CSV"] = str(args.rainfall_csv)
    asyncio.run(call(args.commune))


if __name__ == "__main__":
    main()
