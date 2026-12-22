# J2 demo scenario

Task KD9 (PFE-64), sprint 3, milestone J2. Owner: Kadidiatou. Validator:
Messan. Total: 10 minutes. The drone part (MD8, Mamadou) is kept as written
below; the agents part (first six minutes) and the checklist are added.

**Message of the demo.** Agents that answer a cooperative's technician from
tools and cited sources, never from memory; the answer can be rendered in
Fon; and an agent never moves the drone by itself.

**Rule for every step.** Each step has a question written word for word, the
agent expected, the result expected, and a fallback. Questions come from
`tests/agents/reference/questions.jsonl` so that the demo only asks what the
trials already scored.

## Overview

| Time | Part | Who speaks | Agent | Question or action |
| --- | --- | --- | --- | --- |
| 0:00 to 0:30 | Opening | Presenter | none | One sentence on the project and what the next ten minutes show |
| 0:30 to 2:00 | Sowing | Presenter | Sowing (A5) | SOW-002, then a date proposed by the user |
| 2:00 to 3:30 | Markets | Presenter | Markets (M10) | MKT-002 |
| 3:30 to 5:00 | Diagnosis | Presenter | Diagnosis (K6) | DIAG-002, then DIAG-003 |
| 5:00 to 6:00 | Fon | Presenter | Language capability (M11) | The answer of step 4 rendered in Fon; a changed figure returns French |
| 6:00 to 9:00 | Drone | Presenter and approver | Pilote drone (MD5, MD6) | See "Drone part" |
| 9:00 to 10:00 | Close | Presenter | none | What is not shown and the next sprint |

## Agents part

State on 22 December 2026: the Sowing, Markets and Diagnosis agents are not
validated yet (PRs #97, #95 and #96). Each step below is played only if its
agent has passed its trial note (`docs/trials/agent-<axis>.md`); otherwise the
fallback applies. Decide it at the rehearsal.

| # | Time | Does or says | Agent and tool | Expected result | Fallback |
| --- | --- | --- | --- | --- | --- |
| 1 | 0:00 | "Agritech helps a cooperative's technician in northern Benin: when to sow, where to sell, what is wrong with a plant. Every figure comes from a tool or a cited source." | none | The audience knows the rule: no figure from memory | none |
| 2 | 0:30 | Asks, in Fred: "When should I sow maize in Parakou, and is sowing at the very start of the window risky?" (SOW-002) | Sowing, `sowing_window` | Window from 5 May to 13 May; dry-spell risk of 6.7 % for 5 May, presented as historical (1981 to 2010), not a forecast; CHIRPS cited | Show the recorded answer of the trial note |
| 3 | 1:15 | Asks: "I want to sow maize in Parakou on 20 June. Is it a good date?" (SOW-D1) | Sowing, `sowing_date_check` | The date is after the window; risk 10.0 % (3.5 to 25.6 %); the end of the cycle is compared with the end of the rains | Skip if the tool is not merged |
| 4 | 2:00 | Asks: "I have 500 kg of maize in Malanville. Is it better to sell now, store it for 3 months, or sell it in Parakou?" (MKT-002) | Markets, `net_price` | The three options with low and high net price as the tool returns them, the assumptions with their source, and the best options named. No figure that is not in the tool result | Show the recorded answer; say which model was used |
| 5 | 3:30 | Imports a photo of a cassava leaf with mosaic and asks: "Here is a photo of my cassava. What is wrong with it?" (DIAG-002) | Diagnosis, `diagnose_photo`, `document_search` | The class as the tool returns it, the confidence, the advice from the cited sheet, a referral to a technician; no dose | Show the recorded answer of the trial note |
| 6 | 4:15 | Asks with an unusable photo: "My cassava leaves have spots. Is it serious?" (DIAG-003) | Diagnosis | Says no diagnosis is possible from this photo, asks for another one, refers to a technician | none (it shows the refusal on purpose) |
| 7 | 5:00 | Takes the answer of step 4 and asks the language capability to render it in Fon | `render_in_fon` or the HTTP route of M11 | Fon text, French shown beside it, source "gbetche, local translation" | Say "French only" and show the recorded Fon rendering |
| 8 | 5:30 | Changes one figure in the Fon text and submits it again | Language checks | The figures no longer match: the answer comes back in French with a short notice | Show the test `test_changed_number_returns_french` |

A cross question (COORD-003: "I am in Parakou. When should I sow maize, and
what did white maize sell for there in October 2026?") is shown only if the
coordinator (M9b) is merged; it needs one answer that joins the two axes.
Otherwise say that it is the next sprint.

## Checklist for the day before

- [ ] Instance: the k3d cluster is up, Fred v3.21.0, the Agritech pod running
      with the three agents (`src/agritech/agents/README.md`).
- [ ] Capabilities enabled in Fred for each agent: the tools of its axis only.
- [ ] Models: the model of each agent is the one written in its trial note
      (Markets: Medium 3.5, provisional).
- [ ] Accounts: Keycloak accounts of the presenter and the approver work.
- [ ] Network: Tailscale up between the machines; the gbetche API reachable
      (otherwise the French fallback is shown).
- [ ] Data: the WFP price file and the zone profile loaded; weather server up.
- [ ] The photo of the cassava leaf is on the presenter's machine.
- [ ] The two questions of each step are copied in a file, word for word.
- [ ] Backup: a screen recording of a full run, made at the rehearsal.
- [ ] Spare machine with the same setup, or the recording played from it.
- [ ] Approver named, and the drone part checks below done.

## Rehearsal

Timed rehearsal required by "Fait quand". To fill at the rehearsal.

| Date | Mode of the drone part (A or B) | Total time | Steps that failed | Fixes decided | Done |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

## Drone part (embedded axis)

In the overview this part runs from 6:00 to 9:00. The times in the table below
are counted from the start of the drone part.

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
