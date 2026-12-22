# Configure a Fabric Data Agent and Verify Its Answers

A small, checkable setup for testing a [Microsoft Fabric data agent](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent):
one Warehouse, one metric (net revenue), twelve frozen questions, and reference answers worked out
before the agent is asked anything.

## The idea

From the same eight orders and four refunds, September net revenue is **$260** if a refund counts
against the month of its order, and **$270** on a cash basis. Both are defensible. An agent will give
you one of them confidently, so the right answer has to exist before you ask.

![Two defensible answers to one question](./images/fabric-data-agent-verification-diagrams-01.png)

Three rows are there to catch mistakes: order O4 has two refunds (a join before the sum counts it
twice), O7 is cancelled, and O8 is dated 1 October. Each mistake produces its own wrong September
number ($400, $280 or $350), so a wrong answer tells you which rule the agent missed.

![The net revenue definition](./images/fabric-data-agent-verification-diagrams-02.png)

![September worked out by hand, with the three trap-row numbers](./images/fabric-data-agent-verification-diagrams-03.png)

## What you need

- A paid Fabric capacity, F2 or larger. The [Fabric trial](https://learn.microsoft.com/en-us/fabric/fundamentals/fabric-trial) does not include data agents.
- The tenant setting "Users can use Copilot and other features powered by Azure OpenAI" turned on ([tenant settings](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-tenant-settings)).
- A work or school account. A personal Microsoft account cannot sign in to Fabric.
- Read access to the Warehouse.
- To run `scripts/check.py` locally: Python 3 and the [DuckDB CLI](https://duckdb.org/docs/installation/).

## Steps

1. **Check the expected answers locally:** `python3 scripts/check.py` (prints `12/12 checks agree`).
2. **Create the Warehouse** in a Fabric workspace on your capacity and run `sql/load.sql`.
3. **Run `sql/reference.sql`** in the Warehouse and confirm it matches `checks/expected-results.csv`.
4. **Create the data agent** with only the `customers`, `orders` and `refunds` tables (round B0 in `agent/agent-config.md`).
5. **Ask the twelve questions** in `checks/questions.csv`, each in a new chat, three attempts each. Open the steps under every answer, read the SQL, and log it in `checks/ledger.csv`.
6. **Change one setting at a time** (round B1a adds the definition, B1b adds the example queries) and ask the same questions again.
7. **Optional:** rerun the question set with `notebooks/evaluate_notebook.py` (the evaluation SDK is in preview). It keeps the questions and every score in lakehouse tables, so you can compare runs over time. The lakehouse needs [schemas enabled](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas): keep **Lakehouse schemas** checked when you create it, because an older lakehouse without schemas can't be converted yet. Claude Code wrote the notebook from the prompt in `notebooks/evaluate_notebook_prompt.md`; change that prompt to test your own agent.

## Three checks for every generated query

- Only completed orders are counted.
- The month is a half-open window: on or after the 1st, before the 1st of the next month.
- Refunds are summed per order before the join.

## What passing does and does not prove

Matching these answers is evidence for these questions on this data. It is not a guarantee of
accuracy on your own data, so test your own metrics the same way before a wider rollout.

## If your source is a semantic model

The `semantic-model/` folder runs the same twelve questions against a Direct Lake semantic model
built on the same warehouse. Editing a model in the service on an F2 needs a Power BI Pro, Premium
Per User or trial license.

1. From the warehouse, create a **New semantic model** (Direct Lake) with the three tables.
2. In **TMDL view**, paste `semantic-model/net-revenue.tmdl`, Apply, then **Refresh now**.
3. In **DAX query view**, run `semantic-model/check-net-revenue.dax` (August 220.00, September 260.00).
4. Create a data agent on the model and ask the questions. Then add `semantic-model/ai-instructions.md`
   under **Prep data for AI > AI instructions**, and `semantic-model/agent-instructions.md` under the
   agent's **Agent instructions**, one change at a time.
5. Publish the agent and run `notebooks/evaluate_notebook.py` in a notebook attached to a lakehouse with schemas enabled.

In one run on 2026-12-03, the measure fixed the numbers, and the agent instructions fixed the unit, the
profit refusal and naming the month. Prep for AI fixed neither. Five evaluation runs of the same
questions scored 66.7% to 91.7%, so compare a few runs rather than one score.

## Troubleshooting

**Creating the capacity fails with "Unauthorized: Unable to authorize with Azure Active Directory".**
Seen when creating an F2 on a personal Azure subscription where Fabric had never been used. Two
attempts failed, and the third went through right after the work account named as capacity admin
had signed in to Fabric once (app.fabric.microsoft.com) and finished the first-run form. If you hit
this, sign in to Fabric with that work account first, then create the capacity. The cause is
inferred from that one run, not confirmed by Microsoft documentation.

## References

- [Best practices for data agent configuration](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-configuration-best-practices)
- [Data agent example queries](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-example-queries)
- [Semantic model best practices for data agents](https://learn.microsoft.com/en-us/fabric/data-science/semantic-model-best-practices)
- [Evaluate your data agent](https://learn.microsoft.com/en-us/fabric/data-science/evaluate-data-agent)
- [Prep data for AI](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai)

Made by [Kyle Chalmers | Data + AI](https://www.youtube.com/@kylechalmersdataai).
