# uml

UML design of Agritech-2028 for deliverable 2 (Livrable 2, TRL 2): use case
diagrams, class diagrams and their traceability to the requirements of the
specification (cahier des charges v4.1).

The diagrams and `tracabilite.md` are written in French, like the
specification they update. The repository and the PFE Jira project are the
primary sources; the status of each class and tool (implemented, under
review, planned) is the one of `pre-integration` and the open pull requests
on 1 December 2026.

## Files

| File | Content |
| --- | --- |
| `cas-utilisation-*.puml` | Use cases CU-01 to CU-23, in three diagrams |
| `classes-*.puml` | Classes: domain model, agents, MCP tools and adapters |
| `style.iuml` | Shared style: font sizes, status colours |
| `tracabilite.md` | Actors, use case catalogue, matrices BU / EF / CU / CA, classes and code, gaps found |
| `export/` | PNG and vector PDF of each diagram |

`tests/docs/test_uml_traceability.py` keeps the identifiers consistent:
every use case of the diagrams is in the catalogue, every functional
requirement EF-01 to EF-24 has a use case and a class, every class of the
diagrams is traced, and every class or tool marked "implémenté" exists in
the code.

## Regenerate the exports

Needs Java and a Chromium browser (Edge or Chrome). PlantUML is used in its
MIT build, `net.sourceforge.plantuml:plantuml-mit` on Maven Central; it is a
tool, not a dependency of the project.

```bash
uv run python scripts/render_uml.py --plantuml path/to/plantuml-mit-1.2026.10.jar
```

When a brick changes a class or a tool, update its diagram and the tables
of `tracabilite.md`, then regenerate the exports.
