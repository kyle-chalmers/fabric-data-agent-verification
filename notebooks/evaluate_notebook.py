# Fabric notebook cells that rerun the question set through the evaluation SDK.
# NOT RUN YET. Written 2026-11-15 from Microsoft's evaluation page as read that day:
# https://learn.microsoft.com/en-us/fabric/data-science/evaluate-data-agent
# The evaluation SDK is in preview, so recheck the function names before relying on this.
# Paste each "# %%" block into its own notebook cell. The agent must already be published.

# %% Cell 1: install
# %pip install -U fabric-data-agent-sdk

# %% Cell 2: the question set, straight from checks/questions.csv
import pandas as pd

AGENT_NAME = "REPLACE_WITH_AGENT_NAME"
STAGE = "production"  # the docs allow "production" (default) or "sandbox"
TABLE = "agent_evaluation"

# Upload questions.csv to the notebook's lakehouse Files area first.
questions = pd.read_csv("/lakehouse/default/Files/questions.csv")
df = questions.rename(columns={"expected": "expected_answer"})[["question", "expected_answer"]]

# %% Cell 3: Microsoft's evaluation. A model reads each answer and judges it.
from fabric.dataagent.evaluation import (
    evaluate_data_agent,
    get_evaluation_details,
    get_evaluation_summary,
)

evaluation_id = evaluate_data_agent(df, AGENT_NAME, table_name=TABLE, data_agent_stage=STAGE)
summary = get_evaluation_summary(TABLE)
details = get_evaluation_details(evaluation_id, TABLE, get_all_rows=True, verbose=True)
display(summary)
display(details)

# %% Cell 4: our own check. Does the expected number appear in the answer, to the cent?
import re


def money_values(text):
    """Every number in the text, as a float, with $ and thousands commas removed."""
    return [float(n.replace(",", "")) for n in re.findall(r"-?\d[\d,]*\.?\d*", str(text))]


def number_matches(expected_text, answer_text):
    """True when every dollar or count figure we expect shows up in the answer.

    shortcut: accepts the figure in dollars or in cents and ignores which is which,
    so a human still reads any row this passes on a judgment or undefined question.
    """
    expected = money_values(re.sub(r"\(.*?\)", "", expected_text))  # drop "(26000 cents)"
    found = money_values(answer_text)
    return bool(expected) and all(
        any(abs(abs(f) - abs(e)) < 0.005 or abs(abs(f) - abs(e) * 100) < 0.5 for f in found)
        for e in expected
    )


assert number_matches("$260.00 (26000 cents)", "Net revenue was $260.00 for September.")
assert number_matches("$260.00 (26000 cents)", "The total is 26000 cents.")
assert not number_matches("$260.00 (26000 cents)", "Net revenue was $255.00.")
assert number_matches("3", "There were 3 completed orders.")
assert number_matches("$40.00 and 18.18%", "It grew by $40.00, which is 18.18%.")
assert not number_matches("$40.00 and 18.18%", "It grew by $40.00.")
assert not number_matches("Undefined because August was zero", "Growth was 100%.")

# The column that holds the agent's answer is named by the SDK; confirm it on first run.
ANSWER_COL = "actual_answer"
numeric = questions[questions["set"] != "judgment"].merge(details, on="question", how="left")
numeric["our_check"] = [
    number_matches(e, a) for e, a in zip(numeric["expected"], numeric[ANSWER_COL])
]
display(numeric[["question_id", "question", "expected", ANSWER_COL, "our_check"]])
# hold4 (undefined rate) and the two judgment questions are read by a person, never scored here.
