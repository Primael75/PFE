"""Call the market_prices MCP tool without Fred, on the real WFP file.

Usage, from the repository root:
    uv run python scripts/call_market_prices.py
    uv run python scripts/call_market_prices.py --market Parakou --product maize \
        --start 2026-08-01

Without --market: every market of the zone's departments found in the price
file, every product and variety of the profile, one line each (market,
product, variety, number of months, last month, or the error). With --market
and --product: the JSON result of one call. Default price folder: downloads/.
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from fastmcp import Client

from agritech.core.logging_config import configure_logging

ROOT = Path(__file__).resolve().parents[1]


async def one(arguments: dict) -> None:
    from agritech.markets import mcp_server

    async with Client(mcp_server.mcp) as client:
        result = await client.call_tool(
            "market_prices", arguments, raise_on_error=False
        )
    answer = result.content[0].text if result.is_error else result.structured_content
    # The result is the script's output, for the reader: stdout, not a log.
    sys.stdout.write(json.dumps(answer, indent=2, ensure_ascii=False) + "\n")


async def every(zone: str) -> None:
    # Imported after the environment is set: the server reads it on each call.
    from agritech.markets import mcp_server
    from agritech.markets.wfp import read_prices

    settings = mcp_server.load_price_settings(zone)
    path = Path(os.environ["AGRITECH_PRICES_DIR"]) / settings.file
    markets = sorted(
        {r.market for r in read_prices(path) if r.department in settings.departments}
    )
    lines = [f"{'Market':<20} {'Product':<12} {'Variety':<8} {'Months':>6}  Last"]
    async with Client(mcp_server.mcp) as client:
        for market in markets:
            for product, varieties in settings.products.items():
                for variety in varieties:
                    result = await client.call_tool(
                        "market_prices",
                        {
                            "zone": zone,
                            "market": market,
                            "product": product,
                            "variety": variety,
                        },
                        raise_on_error=False,
                    )
                    if result.is_error:
                        tail = f"{'-':>6}  error: {result.content[0].text}"
                    else:
                        series = result.structured_content["series"]
                        tail = f"{len(series):>6}  {series[-1]['as_of'][:7]}"
                    lines.append(f"{market:<20} {product:<12} {variety:<8} {tail}")
    sys.stdout.write("\n".join(lines) + "\n")


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zone", default="zone-a")
    parser.add_argument("--prices-dir", type=Path, default=ROOT / "downloads")
    parser.add_argument("--market")
    parser.add_argument("--product")
    parser.add_argument("--variety")
    parser.add_argument("--start")
    parser.add_argument("--end")
    args = parser.parse_args()
    os.environ["AGRITECH_PRICES_DIR"] = str(args.prices_dir)
    if args.market is None:
        asyncio.run(every(args.zone))
        return
    if args.product is None:
        parser.error("--market needs --product")
    arguments = {
        key: value
        for key in ("zone", "market", "product", "variety", "start", "end")
        if (value := getattr(args, key)) is not None
    }
    asyncio.run(one(arguments))


if __name__ == "__main__":
    main()
