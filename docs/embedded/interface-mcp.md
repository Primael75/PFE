# MCP interface of the drone actions

Owner: Mamadou (embedded axis), who built the approval gate (MD6).
Reviewer: Primaël. Sprint 3, task M12. Rules 1, 3, 4 and 8 of ADR-0004.

**Question:** which tools can reach the drone, with which parameters, which
of them can move it, who must approve it, and what is written down?

**Answer in one line:** an agent reads the drone and proposes an action; only
a named person approves that exact action; the gate runs it once on a
second server that Fred never sees; every step of every action is journaled.
Reads are not journaled.

## Who holds what

| Holder | Reaches | Can | Cannot |
| --- | --- | --- | --- |
| Agent ("Pilote drone", in Fred) | The drone server declared in Fred, read-only | Read the drone; propose an action; read where a proposal stands | Approve; run an action; change the flying volume |
| Person (named team member) | The approval surface of the gate | List pending proposals; approve or reject one, by its digest | Approve their own proposal; widen the volume |
| Gate (`src/agritech/embedded/approval.py`) | A second `mavlink-mcp`, started with `MAVLINK_MCP_READONLY=false`, never declared in Fred | Run an approved action once, setting `confirm=true` where the server asks for it | Run an action that is not approved, expired or already run |
| Autopilot (PX4) | The drone | Geofence and height limit, action Hold (`scripts/embedded_sitl.sh`) | Be switched off by any tool |
| Safety pilot (rule 2, real flights) | The radio transmitter | Take over or cut the motors at any time | Be disabled by any tool |

## Gate operations

Each row is a method of `ApprovalGate` that exists and is tested
(`propose`, `status`, `pending`, `approve`, `reject`, `execute`); the names
below are the ones its MCP tools take. `propose_action` and `proposal_status`
are the tools an agent gets; the other four belong to a person or to the gate
itself and are never given to an agent.

| Tool | Parameters | Read or action | Approval required | What is journaled |
| --- | --- | --- | --- | --- |
| `propose_action` | `action`: one of the 8 drone actions below; `parameters`: that action's parameters. The author is the agent's identity, set by the server, not by the agent | Proposal: nothing moves | No: it is what a person approves | `proposed` with the action, its parameters, the author and a summary; or `refused` with the reason (unknown action, no author, outside the volume) |
| `proposal_status` | `proposal_id` | Read | No | Nothing, except `expired` the first time an expired proposal is read |
| `pending_proposals` (person) | None | Read | No | Nothing |
| `approve` (person) | `proposal_id`, `approver` (a person's name), `digest` of the exact action shown | Approval | It is the approval | `approved` with the approver; or `approval_refused` with the reason (not pending, no name, author approving their own proposal, wrong digest) |
| `reject` (person) | `proposal_id`, `approver`, `reason` (optional) | Approval | It is the refusal | `rejected` with the approver and the reason |
| `execute` (gate only) | `proposal_id` | Action | Yes: the proposal must be approved and not expired | `executed` with the drone server's result; `failed` with the error; or `execution_blocked` with the reason if it was not approved |

A proposal and its approval expire 120 seconds after the proposal
(`DEFAULT_TTL`). An approval is used once: a second `execute`, even
concurrent, is blocked.

## Drone tools

The tools of `mavlink-mcp` (commit `fb0324d`). The 4 reads are the only drone
tools the agent calls directly, on the read-only server. The 8 actions reach
the drone only through `propose_action`, then `approve`, then `execute`.

| Tool | Parameters | Read or action | Approval required | What is journaled |
| --- | --- | --- | --- | --- |
| `get_telemetry` | None | Read | No | Nothing (the server's own log) |
| `get_flight_mode` | None | Read | No | Nothing |
| `get_connection_status` | None | Read | No | Nothing |
| `get_capabilities` | None | Read | No | Nothing |
| `arm` | None from the agent; `confirm=true` added by the gate after approval | Action | Yes | `proposed`, `approved` (who), `executed` or `failed`, and every refusal |
| `disarm` | None | Action | Yes | Same |
| `takeoff` | `altitude_m`, required by the gate, a number from 0 to the height limit; `confirm=true` added by the gate | Action | Yes, and refused before any person is asked when outside the volume | Same, plus `refused` with the reason: the server would take off to 10 m if the altitude were missing |
| `land` | None | Action | Yes | Same |
| `hold` | None | Action | Yes | Same |
| `return_to_launch` | None | Action | Yes | Same |
| `goto_location` | `latitude_deg`, `longitude_deg`, `relative_altitude_m`, `yaw_deg` (default 0) | Action | Yes, and refused before any person is asked when the point is outside the radius or the height limit | Same, plus `refused`, for example "111.2 m from home, the limit is 20.0 m" |
| `fly_mission` | `waypoints`: a non-empty list of `latitude_deg`, `longitude_deg`, `relative_altitude_m` | Action | Yes, and refused when any waypoint is outside the volume | Same, plus `refused` naming the first waypoint outside |
| Pump | Not in `mavlink-mcp` | Action | Yes, when it exists (rule 1) | Not built |

`land`, `hold` and `return_to_launch` need no confirmation on `mavlink-mcp`
itself, but they still go through the gate when an agent proposes them. A
person who must stop the drone at once does not wait for the gate: the
safety pilot's transmitter (rule 2) and PX4's own Hold come first.

## Journal

One JSON object per line, appended and flushed at every event
(`src/agritech/embedded/action_journal.py`). A line is never rewritten.

| Field | Content |
| --- | --- |
| `at` | UTC time of the event, ISO 8601 |
| `event` | `proposed`, `refused`, `approved`, `approval_refused`, `rejected`, `execution_blocked`, `executed`, `failed` or `expired` |
| `proposal_id` | 12 characters, shared by every event of one action |
| `action`, `parameters` | The exact action, as proposed |
| `proposed_by` | The author of the proposal |
| `approver` | The person who approved or rejected; empty before that |
| `detail` | The summary or the reason of a refusal |
| `result` | What the drone server returned, on `executed` only |

The journal of the simulation trial is
`docs/trials/embedded-approval-journal.jsonl`.

## Where it stands

| Piece | State on 18 December 2026 |
| --- | --- |
| Gate, volume, journal, executor | Built and tested offline and in PX4 simulation (MD6, `docs/trials/embedded-approval.md`) |
| Gate operations as MCP tools | Not built: the trial script calls the gate in Python. The gate's state is in memory, so a restart drops pending proposals |
| Server declared in Fred | `mcp-agritech-drone-sim` (`deploy/k3d/fred-values.yaml`): the `drone-sim` prototype kept outside the repository, with `drone_status`, `propose_survey_mission` and `mission_status`. None of them moves the drone; a person approves and launches each mission on that PC's dashboard |
| Approval in `drone-sim` | Not to this interface yet: the dashboard writes "approved by a person" to the application log, without the person's name or the digest of the mission. It does not meet rule 1's "the approval is logged" until it goes through the gate |
| Flying volume | 20 m around home, 3 m high in the gate and PX4: simulation values. `drone-sim` uses 90 m and 500 m (`config/safety.yaml`). The real indoor volume is not measured (ADR-0004, "Context") |

## Open points

- **Where the person approves.** The `drone-sim` dashboard, or Fred's
  interface. Either way, it calls `approve` with the person's name and the
  digest shown, never a button that only says "yes".
- **Who the approver is.** A typed name today. With Fred's Keycloak, the
  name would come from the person's session and could not be typed by an
  agent.
- **Keeping the gate's state** across a restart, before any real flight.
- **Direct actions of a person** (the dashboard's take-off, return, land)
  bypass the gate and are not in its journal. Either they are journaled too,
  or they are kept for the safety pilot only.
