"""Call the onset_date MCP tool once, without Fred, and print its result and time.

Usage, from the repository root (needs `uv sync --group rainfall`):
    uv run --group rainfall python scripts/call_onset_date.py --commune Kandi --year 1999

By default it reads the real CHIRPS sample of tests/sowing/data (Kandi, 1999).
Pass --chirps-dir and --boundaries-dir for the full data (docs/data/chirps.md).
"""

import argparse
import asyncio
import json
import logging
import os
import sys
import time
from pathlib import Path

from fastmcp import Client

from agritech.core.logging_config import configure_logging

SAMPLE = Path(__file__).resolve().parents[1] / "tests" / "sowing" / "data"
logger = logging.getLogger("call_onset_date")


async def call(commune: str, year: int) -> None:
    # Imported after the environment is set: the server reads it on each call.
    from agritech.sowing import mcp_server

    mcp_server._warm_up()
    async with Client(mcp_server.mcp) as client:
        started = time.perf_counter()
        result = await client.call_tool(
            "onset_date", {"commune": commune, "year": year}, raise_on_error=False
        )
        elapsed = time.perf_counter() - started
    answer = result.content[0].text if result.is_error else result.structured_content
    # The result is the script's output, for the reader: stdout, not a log.
    sys.stdout.write(json.dumps(answer, indent=2) + "\n")
    logger.info("Tool time: %.2f s", elapsed)


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commune", required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--chirps-dir", type=Path, default=SAMPLE / "chirps")
    parser.add_argument("--boundaries-dir", type=Path, default=SAMPLE / "boundaries")
    args = parser.parse_args()
    os.environ["AGRITECH_CHIRPS_DIR"] = str(args.chirps_dir)
    os.environ["AGRITECH_BOUNDARIES_DIR"] = str(args.boundaries_dir)
    asyncio.run(call(args.commune, args.year))


if __name__ == "__main__":
    main()
