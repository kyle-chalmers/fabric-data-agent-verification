# Fabric data agent verification

This project configures a Microsoft Fabric data agent on a small Warehouse and checks its revenue
answers against reference numbers worked out before the agent is asked anything.

IMPORTANT: Everything in this repo is public-facing, so do not place any sensitive info here and make sure to distinguish between what should be internal-facing info (e.g. secrets, PII, recording guides/scripts), and public-facing info (instructions, how-to guides, actual code utilized). If there is information the assistant needs across sessions but should not be published, put it in the `.internal/` folder which is ignored by git per the `.gitignore`. Owner-specific values (subscription, capacity, sign-in) live in `.internal/OWNER_CONFIG.md`.

## Layout

- `data/`: three CSVs (customers, orders, refunds) for a small fictional retailer
- `sql/load.sql`: creates and fills the three tables in a Fabric Warehouse (T-SQL)
- `sql/reference.sql`: the reference calculation for every check; `sql/example-queries.sql`: the two example queries added in round B1b
- `checks/questions.csv`: twelve frozen questions (five tuning, five held out, two judgment); `checks/expected-results.csv`: the right answers; `checks/ledger.csv`: one row per agent attempt
- `agent/agent-config.md`: the agent configuration for each round (B0 baseline, B1a definition, B1b example queries)
- `scripts/check.py`: confirms the expected results three ways (by hand-written Python and by `reference.sql` in DuckDB); `scripts/fabric-capacity.sh`: create, pause, resume and check the F2 capacity
- `semantic-model/`: the Net Revenue measure (TMDL), a DAX check, the Prep for AI instructions and the agent instructions for a semantic model source
- `notebooks/evaluate_notebook.py`: evaluation SDK cells (preview) plus a to-the-cent number check; `notebooks/evaluate_notebook_prompt.md`: the prompt it was written from

## Working principles

- The expected results never come from the agent. Do not edit `checks/expected-results.csv` or `checks/questions.csv` to match an agent answer.
- Amounts are whole US cents. Report dollars and say which unit you used.
- Change one agent setting at a time and log every attempt in `checks/ledger.csv`, including failures.
- Pause the capacity when work stops; it bills by the hour while running.
- Explain non-obvious SQL choices briefly, such as summing refunds per order before the join.
