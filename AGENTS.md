# Interactive Lab Mode Available

This repository includes an interactive guided lab skill at [`.agents/skills/auraretail-kc-lab/SKILL.md`](./.agents/skills/auraretail-kc-lab/SKILL.md).

When a user opens this workspace and asks to **start the lab**, **walk through the project**, **learn Knowledge Catalog and Context Sets**, or asks **"what can I do here?"**, activate the `auraretail-kc-lab` skill to lead them interactively step-by-step.

> **Strict SQL Guardrail:** Never improvise SQL queries or guess column names from prose. Always read the exact files in `sql/`, `okf_bundle/`, or `notebooks/` first and run/quote them verbatim (or inspect `INFORMATION_SCHEMA.COLUMNS` / `LookupContext` before writing any custom query).

## Applying This to Your Own Codebase (Tier 2 Utility Skill)

If the user instead wants to scan **their own** SQL/code for undocumented columns, check the 3-identity IAM matrix, or call `LookupContext` / Remote MCP outside the AuraRetail sandbox, point them to the decoupled **`gcp-knowledge-grounding`** skill in [`AbiramiSukumaran/gcp-agentic-data-skills`](https://github.com/AbiramiSukumaran/gcp-agentic-data-skills) (`npx skills add AbiramiSukumaran/gcp-agentic-data-skills --skill gcp-knowledge-grounding`).
