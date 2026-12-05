# Template trial: time to build a first tool with `src/agritech/example/`

Owner: Aissata (team 1, Sowing). Sprint 2, task A1 (`onset_date`).

**Question:** how long does a team member take to build a first real MCP
tool from the template, and where does the template help or fall short?

## How it was done

The tool was built on 2026-11-28 by Aissata **with Claude Code** (an AI
coding assistant), which read the template, wrote the code and ran the
checks; Aissata made the decisions (engine, data, plan). The times below
are therefore those of an assisted first use, not of a member alone. Times
come from the commits, the pull request and the file timestamps.

| Step | Start | End | Duration |
| --- | --- | --- | --- |
| Read `AGENTS.md`, the template guide, `docs/process/validation.md`; check that xclim reproduces the ten H-T1 series | before 18:58 | 18:58 | not timed |
| Write the plan, open draft PR #38 | 18:58 | 19:22 | 24 min |
| Wait for the plan agreement (Messan) | 19:22 | not recorded | |
| Domain with xclim, zone profile reader, MCP server, tests | after the agreement | 19:49 | under 30 min |
| Real data: 1,215 calls timed, comparison with the sprint 1 rule, sample for the README | 19:49 | 20:00 | about 11 min |
| README, data and trial notes, dependencies | 19:59 | 20:02 | a few minutes |

To add by Aissata: her own reading time of the template, without the
assistant.

## What the template gave at once

- The two-layer shape (domain function, then a thin MCP adapter) and the
  `SourcedValue` output with `missing_data` for errors: copied as they are.
- The test pattern with `fastmcp.Client` in memory: the tool is tested
  without Fred or HTTP.
- The diagnosis server, built on the template, showed how to configure data
  locations by environment variables and load slow parts at start-up.

## What the template did not cover

- **Real data in the README example.** Checklist C1 asks the validator to
  run the example without help, but the data (CHIRPS, 45 files) is outside
  Git. Solved with a small real sample in `tests/sowing/data` (226 KB).
- **Place parameters (EF-01).** The template has no zone profile; a reader
  (`zone_profile.py`) and two file names in the profile were added.
- **Slow first call.** xclim compiles numba code on its first call (about
  4 s, over the 3 s of ENF-01). A warm-up at start-up was added, as the
  diagnosis server does for its model.
- **A heavy library behind the rule.** Translating the profile into xclim's
  parameters needed a check on the ten H-T1 series and on real data: two
  parameters differ in meaning (tolerated dry spell, reported day).

## Verdict

| Question | Answer |
| --- | --- |
| First tool built from the template | yes, `onset_date`, PR #38 |
| Time, plan to documented tool, assisted | about 1 h (18:58 to 20:02), plus the untimed reading |
| Template to improve | a section on tools that read data outside Git, and on warm-up |
