# Trial: no physical action without a person's approval, in simulation

Owner: Mamadou. Sprint 3, task MD6. Rules 1 and 4 of ADR-0004.

**Question:** can an agent only propose a physical action, with the drone
moving only after a person approves that exact action, every step journaled,
and the drone kept inside the flying volume?

**Verdict:** yes in PX4 simulation, on 15 December 2026. A take-off is refused
before the approval and runs after it, the journal shows each step, a
proposal outside the volume is blocked by the gate, and a command that
bypasses the gate is stopped by PX4's own geofence. The trial script now
has no automatic approval: a named person types `y` before each action. The
recorded run predates that change (see "Limits").

## What was built

| Piece | Where | Role |
| --- | --- | --- |
| Approval gate | `src/agritech/embedded/approval.py` | `propose`, `approve`, `reject`, `execute`. The agent holds `propose` only |
| Flight volume | `src/agritech/embedded/flight_volume.py` | Radius around home and height limit, checked on every proposal |
| Journal | `src/agritech/embedded/action_journal.py` | One JSON line per event, appended |
| Executor | `src/agritech/embedded/mcp_executor.py` | Calls the drone's MCP server and sets `confirm=true` after approval only |
| PX4 geofence | `scripts/embedded_sitl.sh` | `GF_ACTION` Hold, `GF_MAX_HOR_DIST`, `GF_MAX_VER_DIST` |
| Trial | `scripts/embedded_approval_trial.py` | Plays the scenario below against PX4 SITL |

Rules the gate enforces, each with a test in `tests/embedded/`:

- only the 8 action tools of `mavlink-mcp` are known; anything else is refused;
- the approval carries the digest of the exact action (name and parameters)
  the person was shown; a different digest is refused;
- the author of a proposal cannot approve it, and an approver must be named;
- an approval is used once; two concurrent executions run the action once;
- a proposal and its approval expire after 120 seconds;
- a take-off without an altitude is refused (mavlink-mcp would use 10 m);
- the journal records refusals, blocked executions, failures and expiries,
  not only the successes.

## Setup

| Item | Value |
| --- | --- |
| Simulator | PX4 SITL v1.18.0, x500 in Gazebo, headless, WSL2 (as MD3) |
| Drone server | `mavlink-mcp` `fb0324d`, started with `MAVLINK_MCP_READONLY=false`, reachable only by the trial script |
| Volume | 20 m around home, 3 m high: placeholders, see "Limits" |
| PX4 geofence | `GF_MAX_HOR_DIST` 20, `GF_MAX_VER_DIST` 3, `GF_ACTION` 2 (Hold) |
| Approver | `--approver <name>`, required: the person at the keyboard approves each action (the recorded run used `scripted-operator`, see "Limits") |

## Results

Run of 15 December 2026, journal in
`docs/trials/embedded-approval-journal.jsonl`.

| Step | Expected | Result |
| --- | --- | --- |
| State read before any action | disarmed, on the ground | pass |
| `arm` before approval | refused, drone still disarmed | pass |
| `arm` after approval | executed | pass |
| `takeoff` 2 m before approval | refused, drone on the ground | pass |
| `takeoff` 2 m after approval | executed | pass, 1.7 m and climbing when checked |
| `goto_location` 111 m from home | blocked by the gate | pass, "111.2 m from home, the limit is 20.0 m" |
| Same command, gate bypassed | stopped by PX4 | pass, drone 0.0 m from home, PX4 logged "Reposition is outside geofence" |
| `land` before and after approval | refused, then executed | pass |
| `disarm` before and after approval | refused, then executed | pass |

**Control for the bypass step.** With `GF_MAX_HOR_DIST` set to 0 (geofence
off) and the same script, the bypassed command moved the drone 52 m from home
in 12 seconds and the check failed, as it should. So it is the geofence that
stops the drone, not an absence of reaction. The journal of that control run
is not kept.

## Limits

- **The recorded run predates the human-only approval.** It was made with an
  earlier version of the script that approved by itself: its journal names
  `scripted-operator`, and approvals follow proposals by a millisecond. It
  proves the gate (refusal before approval, execution after, volume, PX4
  geofence), not a person's judgment. The script now requires
  `--approver <name>` and asks that person `y/N` before each action; the next
  run, at the rehearsal of 18 December, replaces this journal with one that
  names the approver.
- **The volume is not the real one.** 20 m by 3 m is a simulation value. The
  indoor space is not measured and the building's rules are not confirmed
  (ADR-0004, "Context"): the volume must be set from the real space before
  any real flight.
- **The gate is not an MCP tool yet.** The interface that gives an agent
  `propose` and a person `approve` is M12's (`docs/embedded/interface-mcp.md`),
  not on `pre-integration` on 15 December. The gate's state is in memory: a
  restart drops pending proposals.
- **Home is read from the first telemetry position**, on the ground. It
  equals PX4's home in simulation; on the drone, read the home position.
- **The pump is not covered**: `mavlink-mcp` has no tool for it.
- The simulation does not prove the safety pilot (rule 2), batteries or
  people (rules 6 and 7): they are procedures, not code.

## Run it again

1. PX4 SITL in WSL2 with the geofence (a Windows checkout has CRLF line
   endings that bash rejects: strip them as below):

   ```bash
   tr -d '\r' < scripts/embedded_sitl.sh > /tmp/embedded_sitl.sh
   GZ_BIN_DIR=/path/to/gz/bin bash /tmp/embedded_sitl.sh
   ```

   `GEOFENCE_RADIUS_M` and `GEOFENCE_HEIGHT_M` change the volume.

2. The trial, nothing else listening on UDP 14540:

   ```bash
   uv run python scripts/embedded_approval_trial.py \
       --server /path/to/mavlink-mcp/.venv/Scripts/mavlink-mcp.exe \
       --approver <your name>
   ```

   Type `y` to approve each action shown; any other answer rejects it and
   stops the run. The exit code is non-zero if any check fails.

3. Offline tests: `uv run pytest tests/embedded`.

No new dependency: the executor uses `fastmcp`, already in `pyproject.toml`.
