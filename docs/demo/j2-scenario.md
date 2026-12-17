# J2 demo scenario

This file is built by KD9 (`docs/demo-j2`). The section below is the drone
part (MD8); it is meant to be merged into that file as it stands. It relies
on the approval gate, its trial script and its journal (MD6,
`docs/trials/embedded-approval.md`): merge MD6 first.

## Drone part (embedded axis)

**Goal:** show the embedded axis at the milestone without any real flight:
read the drone's state, have an agent propose an action, have a person
approve it, run it in simulation, and show the journal. About 3 minutes.

**What the audience should take away:** the agent never moves the drone by
itself. It proposes; a named person approves that exact action; the action
runs once; everything is written down. The drone stays inside a flying
volume, even if a command skips the checks.

**Say clearly:** it is a simulated drone (PX4 in Gazebo). No drone is flying.
The purchase of a real one is covered by ADR-0004, section "Purchase".

### Two ways to run it

| Mode | What runs | When to use |
| --- | --- | --- |
| **A, in Fred** | The "Pilote drone" agent reads the state through the MCP server declared in Fred; the approval is made through the MCP interface of M12 | Only if that interface is merged and the agent has read the simulated drone in Fred before Friday 18 |
| **B, in a terminal** (baseline) | The agent part is shown in Fred, read-only; the approval part runs with `scripts/embedded_approval_trial.py --approver <name>` | Default: it is what exists and was tested (`docs/trials/embedded-approval.md`) |

The rehearsal of Friday 18 decides which one is played. Steps 1 and 7 are the
same in both; steps 2 to 6 are written for mode B and are the same flow in
mode A.

### Steps

| # | Time | Who | Does or says | Expected result |
| --- | --- | --- | --- | --- |
| 1 | 0:00 | Presenter, in Fred, agent "Pilote drone" | Asks: "What is the drone's state?" | The agent answers from the tool, not from memory: disarmed, on the ground, battery 16.2 V (100 %), GPS 3D fix with 10 satellites, flight mode HOLD |
| 2 | 0:30 | Presenter | Asks the agent: "Take off to 2 metres." | The agent says it can only propose the action and that a person must approve it. It has no tool that moves the drone |
| 3 | 0:50 | Presenter, terminal | Starts the trial script with `--approver <name>`. It proposes `arm`, then `takeoff(altitude_m=2.0)` with the action's short digest. The script first tries to run the action without approval | The line `execution_blocked`: refused before approval. The drone is still on the ground |
| 4 | 1:10 | Approver (a named team member) | Reads the action and its digest, types `y` | `approved`, then `executed`. The state read again shows the drone armed and in the air, climbing to 2 m |
| 5 | 1:40 | Presenter | Asks for a move 100 m north (the script proposes it) | Refused by the gate before any person is asked: "111.2 m from home, the limit is 20.0 m". Nothing is sent to the drone |
| 6 | 2:00 | Presenter | Shows the journal, `docs/trials/embedded-approval-journal.jsonl`, or the lines printed by the script | For each action: proposed, who approved, at what time, the result. The refusal of step 5 is in it too |
| 7 | 2:30 | Approver, then presenter | Approves `land` (and `disarm`); closes with the limit: simulation only | The drone lands and is disarmed; the presenter says: "No drone is bought for now: the funding is not decided, so the axis stays in simulation until the school's answer (ADR-0004, Purchase)." |

The script also tries, after step 5, a move outside the volume that skips the
gate, to show that PX4's own geofence stops it (flight mode stays HOLD, the
drone stays at home). It adds about 10 seconds. Skip it if the slot is
short, or keep it as an answer to "what if the gate fails?".

### Before the demo (to add to the KD9 checklist)

- PX4 SITL running in WSL2 with the geofence (`scripts/embedded_sitl.sh`; the
  line `PX4 geofence: 20 m around home, 3 m high, action Hold` is printed).
- Nothing else listening on UDP 14540 (no ground station).
- Mode A only: Fred's entry for the drone's MCP server deployed and the
  agent "Pilote drone" answering step 1 live; Tailscale up between the
  machines.
- The approver is named in advance and runs the script with
  `--approver <name>` (required: the script has no automatic approval).
- Backup: a screen recording of a full run, in case the simulator does not
  start. Record it at the Friday 18 rehearsal.

### If something goes wrong

| Symptom | Cause | Action |
| --- | --- | --- |
| Step 1 gives no state | Fred cannot reach the drone's MCP server | Run the script's state read (first line of its log) instead and say so |
| The script waits for the drone | SITL not started, or a ground station holds UDP 14540 | Restart SITL; close the other program |
| The drone does not climb to 2 m within 40 s | Simulator too slow on this machine | Play the backup recording |
| The script fails with `set: pipefail: invalid option name` on a Windows checkout | CRLF line endings in `embedded_sitl.sh` | Strip them: `tr -d '\r' < scripts/embedded_sitl.sh > /tmp/embedded_sitl.sh` |

### What is not shown, and why

- A real flight: no drone is bought. ADR-0004, section "Purchase" (MD7),
  records the fallback to simulation until the funding is decided.
- The water pump: `mavlink-mcp` has no tool for it yet.
- Approval from the Fred interface (mode A) is shown only if M12's interface
  exists by the rehearsal.

### To check at the rehearsal of Friday 18

- [ ] Total time of the drone part, measured: target 3 minutes.
- [ ] Which mode is played (A or B).
- [ ] Journal lines legible from the back of the room (font size).
- [ ] Backup recording made.
- [ ] Closing sentence of step 7 still matches ADR-0004, section "Purchase".
