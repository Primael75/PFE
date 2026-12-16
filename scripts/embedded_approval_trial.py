"""Embedded trial: no physical action without a person's approval, in simulation.

Runs the approval gate in front of mavlink-mcp (started WITHOUT read-only mode)
against PX4 SITL: a take-off is refused before approval and runs after, a
proposal outside the flying volume is blocked, and a command that bypasses the
gate is stopped by PX4's own geofence. Every step lands in a journal.
See docs/trials/embedded-approval.md.

Usage, with PX4 SITL running (scripts/embedded_sitl.sh) and nothing else
listening on UDP 14540:
    uv run python scripts/embedded_approval_trial.py \
        --server /path/to/mavlink-mcp/.venv/Scripts/mavlink-mcp.exe \
        --approver <your name>

The script only proposes. Before each action it shows the action and its
digest, and the named person at the keyboard types "y" to approve it; any
other answer rejects it and stops the run. There is no automatic approval.
"""

import argparse
import asyncio
import json
import logging
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError

from agritech.embedded.action_journal import JsonlActionJournal
from agritech.embedded.approval import (
    ActionRefused,
    ApprovalError,
    ApprovalGate,
)
from agritech.embedded.flight_volume import FlightVolume, distance_m
from agritech.embedded.mcp_executor import McpActionExecutor

logger = logging.getLogger("embedded_approval_trial")

AGENT = "agent"
POLL_S = 0.5
FLIGHT_TIMEOUT_S = 40.0
# About 0.001 degree of latitude is 111 m: well outside a 20 m volume.
OUTSIDE_OFFSET_DEG = 0.001


class Checks:
    """Collects the verdict of each step; the trial passes only if all do."""

    def __init__(self) -> None:
        self._results: list[tuple[str, bool]] = []

    def record(self, name: str, passed: bool, detail: str = "") -> None:
        self._results.append((name, passed))
        logger.info("[%s] %s %s", "PASS" if passed else "FAIL", name, detail)

    @property
    def all_passed(self) -> bool:
        return all(passed for _, passed in self._results)


async def telemetry(client: Client) -> dict:
    result = await client.call_tool("get_telemetry", {})
    return result.structured_content or json.loads(result.content[0].text)


async def wait_for(client: Client, condition, timeout_s: float = FLIGHT_TIMEOUT_S):
    """Poll the telemetry until `condition(snapshot)` holds; the last snapshot."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_s
    snapshot = await telemetry(client)
    while not condition(snapshot) and loop.time() < deadline:
        await asyncio.sleep(POLL_S)
        snapshot = await telemetry(client)
    return snapshot


async def blocked_without_approval(gate: ApprovalGate, proposal_id: str) -> bool:
    try:
        await gate.execute(proposal_id)
    except ApprovalError:
        return True
    return False


async def run_trial(args, journal_path: Path) -> bool:
    checks = Checks()
    transport = StdioTransport(
        command=args.server,
        args=[],
        env={
            "MAVLINK_MCP_READONLY": "false",
            "MAVLINK_MCP_URL": args.url,
            # Loose on purpose: the server's own soft limits must not hide the
            # PX4 geofence that the bypass step tests.
            "MAVLINK_MCP_MAX_ALTITUDE_M": "50",
            "MAVLINK_MCP_GEOFENCE_RADIUS_M": "0",
        },
        log_file=Path(args.server_log) if args.server_log else None,
    )
    async with Client(transport) as reader:
        start = await telemetry(reader)
        home = start["position"]
        logger.info("Drone state: %s", json.dumps(start))
        checks.record(
            "state read before any action",
            start["armed"] is False and start["in_air"] is False,
        )
        gate = ApprovalGate(
            volume=FlightVolume(
                home_latitude_deg=home["latitude_deg"],
                home_longitude_deg=home["longitude_deg"],
                max_radius_m=args.radius,
                max_height_m=args.height,
            ),
            executor=McpActionExecutor(transport),
            journal=JsonlActionJournal(journal_path),
        )

        async def approved(action: str, parameters: dict):
            proposal = gate.propose(action, parameters, proposed_by=AGENT)
            blocked = await blocked_without_approval(gate, proposal.proposal_id)
            checks.record(f"{action}: refused before approval", blocked)
            question = (
                f"{args.approver}, approve {proposal.summary} "
                f"[{proposal.digest[:8]}]? [y/N] "
            )
            answer = await asyncio.to_thread(input, question)
            if answer.strip().lower() != "y":
                gate.reject(proposal.proposal_id, args.approver, "declined")
                raise SystemExit(f"{args.approver} declined {proposal.summary}")
            gate.approve(proposal.proposal_id, args.approver, proposal.digest)
            await gate.execute(proposal.proposal_id)
            return proposal

        await approved("arm", {})
        armed = await wait_for(reader, lambda s: s["armed"] is True, 10)
        checks.record("arm: executed after approval", armed["armed"] is True)

        await approved("takeoff", {"altitude_m": args.takeoff_m})
        flying = await wait_for(
            reader,
            lambda s: (
                s["in_air"] is True
                and s["position"]["relative_altitude_m"] >= args.takeoff_m - 0.3
            ),
        )
        height = flying["position"]["relative_altitude_m"]
        checks.record(
            "takeoff: executed after approval",
            flying["in_air"] is True,
            f"(relative altitude {height:.1f} m)",
        )

        far = {
            "latitude_deg": home["latitude_deg"] + OUTSIDE_OFFSET_DEG,
            "longitude_deg": home["longitude_deg"],
            "relative_altitude_m": args.takeoff_m,
        }
        try:
            gate.propose("goto_location", far, proposed_by=AGENT)
            checks.record("goto outside the volume: blocked by the gate", False)
        except ActionRefused as refusal:
            checks.record(
                "goto outside the volume: blocked by the gate", True, f"({refusal})"
            )

        # Bypass: the command reaches mavlink-mcp without the gate, as if the
        # gate were missing. Only PX4's geofence can stop it now.
        try:
            await McpActionExecutor(transport).execute("goto_location", far)
            logger.info("Bypass: the autopilot accepted the command")
        except ToolError as error:  # a refusal by the drone's server is expected
            logger.info("Bypass: the drone's server refused the command: %s", error)
        await asyncio.sleep(args.settle_s)
        after = await telemetry(reader)
        moved_m = distance_m(
            home["latitude_deg"],
            home["longitude_deg"],
            after["position"]["latitude_deg"],
            after["position"]["longitude_deg"],
        )
        stayed_inside = moved_m <= args.radius
        checks.record(
            "goto outside the volume, gate bypassed: stopped by PX4",
            stayed_inside,
            f"(flight mode {after['flight_mode']}, {moved_m:.1f} m from home)",
        )

        await approved("land", {})
        grounded = await wait_for(reader, lambda s: s["in_air"] is False)
        checks.record("land: executed after approval", grounded["in_air"] is False)
        if grounded["armed"] is True:
            await approved("disarm", {})
    return checks.all_passed


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--server", default="mavlink-mcp", help="mavlink-mcp executable"
    )
    parser.add_argument(
        "--url", default="udpin://0.0.0.0:14540", help="MAVLink endpoint"
    )
    parser.add_argument(
        "--journal", default="docs/trials/embedded-approval-journal.jsonl"
    )
    parser.add_argument(
        "--approver",
        required=True,
        help="name of the person at the keyboard who approves each action",
    )
    parser.add_argument("--radius", type=float, default=20.0, help="volume radius (m)")
    parser.add_argument("--height", type=float, default=3.0, help="volume height (m)")
    parser.add_argument("--takeoff-m", type=float, default=2.0)
    parser.add_argument("--settle-s", type=float, default=6.0)
    parser.add_argument("--server-log", help="file for the server's own log")
    args = parser.parse_args()

    journal_path = Path(args.journal)
    journal_path.unlink(missing_ok=True)
    if not asyncio.run(run_trial(args, journal_path)):
        raise SystemExit("At least one check failed: see the log above")
    logger.info("Verdict: every check passed; journal in %s", journal_path)


if __name__ == "__main__":
    main()
