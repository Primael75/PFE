# Sprint 2 delivery: Mamadou

| | |
| --- | --- |
| Axis | Embedded: drone and field sensors driven by agents through MCP |
| Role | Opens the embedded axis: benchmark, brick, simulation trial, hardware; UML design for Livrable 2 |
| Date | 4 December 2026 |
| Scope | Tasks MD1 to MD4 (PFE-38 to PFE-41) and Livrable 2 (PFE-42) |
| Pull requests | Towards `pre-integration`: #34 benchmark (MD1), #35 embedded brick (MD2), #36 simulation trial (MD3), #44 UML design (Livrable 2), all merged; #45 ADR-0004 hardware section (MD4), in validation (https://github.com/Primael75/PFE/pulls?q=is%3Apr+author%3Amamasackboy) |

## Summary

Status as read on GitHub and Jira on 4 December 2026.

| Task | Status | Main result | Evidence |
| --- | --- | --- | --- |
| MD1: benchmark of drones, MAVLink MCP servers and embeddable vision models | Validated, merged 30 November | PX4 quadcopter, `hieutachi/mavlink-mcp` read-only first, no model on the drone; every line sourced | `docs/embedded/benchmark.md`, #34 |
| MD2: `src/agritech/embedded/` brick and its README | Validated, merged 2 December | Brick with README (purpose, owner, tools provided, team rules) and a test that keeps drone libraries out of the domain | `src/agritech/embedded/`, `tests/embedded/`, #35 |
| MD3: PX4 in simulation, read by an agent through an existing MAVLink MCP server | Validated, merged 30 November | Drone state read in 2,027 ms at p95 (ENF-01: 3 s); the 8 action tools rejected; drone still disarmed afterwards | `docs/trials/embedded-sitl.md`, `scripts/embedded_sitl.sh`, `scripts/measure_embedded_sitl.py`, #36 |
| MD4: hardware, licences and camera in ADR-0004 | In validation: reviewers' three points fixed, re-review requested on 4 December | Indoor PX4 drone; option A, the used F450 lot, about 432 EUR with the camera, retained only with a net or prop guards; option B, a new 3.5" build, about 623 EUR; camera fixed above the model; licences checked against ENF-11 | `docs/adr/0004-axe-embarque.md`, section "Hardware", #45 |
| Livrable 2: UML design and traceability | Validated, merged 2 December | 3 use case and 3 class diagrams with exports, traceability matrix, 8 gaps for the team, test on the identifiers | `docs/uml/`, `tests/docs/test_uml_traceability.py`, #44 |

## 1. Benchmark (MD1)

- Three drone families compared on 11 must-haves (MAVLink, simulation,
  permissive library, payload for a pump, pump control, camera, radio
  link): small SDK drones, open research drones, PX4 kits.
- MCP servers speaking MAVLink: `hieutachi/mavlink-mcp` retained (MIT,
  read-only by default, enforced in the server); `PeterJBurke/droneserver`
  as fallback; 13 unlicensed repositories excluded.
- Vision: nothing on the drone for now; diagnosis stays on the phone with
  team 2's MobileNetV3. Ultralytics YOLO (AGPL-3.0) and non-commercial
  weights excluded (ENF-11).
- Raised for the group: the plan named the Crazyflie, which cannot run PX4
  and does not speak MAVLink. Settled in MD4.

## 2. Embedded brick (MD2)

- Same layout as the other bricks: `README.md` with Purpose, Owner,
  Provides, Status, plus the rules decided by the team (water spraying only,
  indoor flight, explicit authorisation before any physical action).
- No tool of its own until ADR-0004; the axis is outside the three axes of
  ADR-0001, declared in the PR.
- `tests/embedded/test_embedded_brick.py`: importing the brick loads no
  drone library (`mavsdk`, `pymavlink`, `serial`); checked against a
  deliberate import.

## 3. Simulation trial (MD3)

| Check | Result |
| --- | --- |
| Setup | PX4 SITL v1.18.0, x500 in Gazebo 8.10 without a window (WSL2), mavlink-mcp `fb0324d` in read-only mode (Windows) |
| State read | position, battery 16.2 V / 100 %, GPS 3D fix 10 satellites, mode HOLD, disarmed |
| `get_telemetry`, 50 calls | median 2,025 ms, p95 2,027 ms |
| `get_flight_mode`, 50 calls | median 1,013 ms, p95 1,014 ms |
| 8 action tools | all rejected by read-only mode, `confirm=true` included |

The 1 and 2 seconds come from PX4's message rates (heartbeat every 1 s,
battery state about every 2 s), measured directly with MAVSDK.

## 4. Hardware (MD4)

Details: `docs/adr/0004-axe-embarque.md`, section "Hardware" (#45). The
rest of the ADR (context, decision, safety rules) is M8, with Primaël.

- **Indoor flight and PX4**, as validated by Kadidiatou on 1 December:
  optical flow and a distance sensor instead of GPS, MAVLink kept, so the
  MD3 chain applies unchanged.
- **Option A, proposed:** the used F450 + Pixhawk 4 lot found on
  25 November (250 EUR), adapted for indoor flight with an MTF-01 flow
  sensor, a DroneBridge Wi-Fi MAVLink link and a pump switched by an
  autopilot output: about 332 EUR, about 432 EUR with the camera. Five
  checks before paying, with the cost of each failure (worst case about
  619 EUR). **Only retained if a netted flying space or printed prop guards
  are available before the first flight; otherwise option B.**
- **Option B, fallback:** a new 3.5" ducted build (MicoAir743-Lite under
  PX4), about 623 EUR with the camera.
- **Camera fixed above the model** (Logitech C920, 99.95 EUR) rather than
  on the drone: no added weight, exact model coordinates for every photo.
- **Licences (ENF-11)** checked in each project's repository; copyleft
  only on separate devices. The flow sensor's firmware is closed (separate
  device, never imported); an open alternative is listed.
- **Crazyflie not retained:** GPL Python library that our code could not
  import, no MAVLink, AI-deck examples without a licence.
- **Funding:** the ADR lists what the project needs (3D printing, a
  netted flying space, tools on loan, a hardware budget); prices re-checked
  on 2 December.
- **Review:** Kadidiatou asked on 2 December to trim the funding section;
  Primaël asked the same and to make indoor safety a condition of option A.
  Both fixed (2 and 4 December).

## 5. Livrable 2: UML design (PFE-42)

- `docs/uml/`: three use case diagrams (CU-01 to CU-23) and three class
  diagrams (domain; agents; MCP tools and adapters), as PlantUML text, with
  PNG and PDF exports regenerated by `scripts/render_uml.py`.
- Built from the repository and Jira first, then the specification v4.1:
  class names are those of the code, and each class and tool shows its
  status (implemented, under review, planned, exploratory).
- `docs/uml/tracabilite.md`: matrices BU / EF / CU / CA and EF / CU /
  classes, MCP tools mapped to Jira cards, and 8 gaps between the
  specification v4.1 and the repository for the team to settle (section 8).
- `tests/docs/test_uml_traceability.py` keeps the identifiers consistent
  between diagrams, matrix and code.
- The specification v4.2, with the new chapter 6 "Conception UML", is
  shared with the group outside the repository, like v4.1.

## 6. Beyond the plan: a drone agent in Fred

- Joined the team's Fred instance on 2 December through Tailscale, with
  inbound traffic blocked on my side except Fred's calls to the drone's
  MCP port.
- Created the "Pilote drone" agent in the Agritech team: read-only, with
  the team's safety rules and team-document search. A test chat confirmed
  it refuses to take off and does not invent a battery level.
- Indexed 5 drone documents in the team's resources.
- A gateway exposes only the drone's MCP endpoint to Fred (simulated drone,
  PX4 in Unreal). The catalog entry is ready; Fred has not yet declared it
  and redeployed, so the agent cannot read live telemetry yet.
- The simulator (`drone-sim`: Unreal world of about 1 km2 near Parakou from
  real data, PX4 SITL) stays outside the repository and is not reviewed.

## 7. Decisions

- **One worktree per task**, each branch cut from `origin/pre-integration`,
  so each pull request carries only its own task.
- **mavlink-mcp runs as a separate service** in its own environment: it
  needs fastmcp 2, the project pins fastmcp 4. No new dependency in
  `pyproject.toml`.
- **Read-only first**: action tools stay disabled until the team's
  authorisation rule is implemented.
- **Indoor flight, PX4, no Crazyflie** (MD4), with the safety condition on
  option A.
- **The ADR's funding section lists needs only.**

## 8. Limits

- The MD3 agent is Claude driving an MCP client script; the Fred agent is
  created but has not read the drone yet.
- mavlink-mcp only speaks stdio; Fred calls MCP servers over HTTP, hence
  the separate gateway of section 6.
- mavlink-mcp has one author and had only mock tests before MD3.
- No hardware bought: the seller's answers to the five checks are pending,
  and the hardware budget is not secured yet.
- Payload and flight time with the pump are unverified for both options.

## 9. Carried over

| Item | Why | Next step |
| --- | --- | --- |
| MD4 merge (PFE-41) | Re-review requested on 4 December | Kadidiatou's and Primaël's approval, then merge |
| Final choice between option A and B | Belongs to the decision section of ADR-0004 (M8, PFE-25) | Primaël writes it after #45 is merged |
| Fred agent reading the simulated drone | The drone's MCP server is not declared in Fred yet | Primaël declares the entry and redeploys; then test with the simulator running |

## 10. Next (sprint 3)

1. A Fred agent reads the simulated drone through MCP, read-only.
2. Buy the hardware decided in ADR-0004 and fly the read-only chain on it.
3. Enable action tools in simulation, behind an explicit human approval.

## Cross-validation

| Reviewer | Verdict | Date |
| --- | --- | --- |
| Kadidiatou | MD1 (#34) approved | 30 November 2026 |
| Kadidiatou | MD3 (#36) approved | 30 November 2026 |
| Kadidiatou, Primaël | MD2 (#35) approved | 30 November and 2 December 2026 |
| Kadidiatou | Livrable 2 (#44) approved | 2 December 2026 |
| Kadidiatou | MD4 (#45) to correct, one point; fixed, re-review requested | 2 December 2026 |
