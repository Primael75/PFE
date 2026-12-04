# embedded

## Purpose
Embedded axis: a drone and field sensors driven by agents through MCP
tools. First goal: an agent reads the state of a simulated drone
(position, battery, flight mode) over MAVLink, without any action command.

## Owner
Embedded axis.

## Provides
No tool of its own yet. The sprint 2 trial uses the existing server
`hieutachi/mavlink-mcp` in read-only mode (see `docs/embedded/benchmark.md`
and `docs/trials/embedded-sitl.md`).

Planned, in this order (ADR-0004):
- read-only tools first: drone state (position, altitude, flight mode,
  battery) and the state of a proposed mission;
- action tools (start a mission, switch the pump, return to launch) stay
  disabled until the team's authorisation rule is written in ADR-0004 and
  built: an agent may only propose, a person authorises before any physical
  action.

The teams these tools serve are set with ADR-0004's decision section.

## Status
- ADR-0004 (`docs/adr/0004-axe-embarque.md`) is a draft. Its hardware
  section is merged: option A, the used F450 + Pixhawk 4 lot adapted for
  indoor flight (optical flow, no GPS, prop guards or a net), option B a new
  3.5" ducted build as fallback, and a Logitech C920 camera fixed above the
  model. The lot is not bought yet.
- Context, decision and safety rules of ADR-0004 are still to be written
  with the platform owner.
- Sprint 2 (MD3): a PX4 v1.18.0 drone in simulation, read by an agent through
  `mavlink-mcp`; state read in 2,027 ms at p95, every action tool rejected.
- Not in this brick yet: the code that drives the drone. A simulator
  prototype is kept outside the repository until ADR-0004 is accepted.

## Rules decided by the team
To be recorded in ADR-0004 (`docs/adr/0004-axe-embarque.md`):
- water spraying only;
- indoor flight;
- explicit human authorisation before any physical action.
