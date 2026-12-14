# Fabric notebook cells that rerun the question set against a published data agent.
# Written from Microsoft's evaluation page (updated 2026-11-30):
# https://learn.microsoft.com/en-us/fabric/data-science/evaluate-data-agent
# The evaluation SDK is in preview, so recheck the function names before relying on this.
# Paste each "# %%" block into its own notebook cell. Attach a lakehouse to the notebook:
# the SDK writes its results to <TABLE> and <TABLE>_steps there. The agent must be published.

# %% Cell 1: install
# %pip install -U fabric-data-agent-sdk

# %% Cell 2: the question set, read straight from this repo
import pandas as pd

AGENT_NAME = "model_agent"  # the semantic model agent; "sales_agent" is the warehouse agent
WORKSPACE = None  # None = this notebook's workspace; set a name when the agent lives elsewhere
STAGE = "production"  # the docs allow "production" (default) or "sandbox"
TABLE = f"eval_{AGENT_NAME}"  # one results table per agent, so the two summaries never mix
QUESTIONS_URL = (
    "https://raw.githubusercontent.com/kyle-chalmers/fabric-data-agent-verification/main/checks/questions.csv"
)

questions = pd.read_csv(QUESTIONS_URL)
df = questions.rename(columns={"expected": "expected_answer"})[["question", "expected_answer"]]

# %% Cell 3: Microsoft's evaluation. A model reads each answer and judges it against our critic prompt.
from fabric.dataagent.evaluation import (
    evaluate_data_agent,
    get_evaluation_details,
    get_evaluation_summary,
)

critic_prompt = """
Check the answer you just gave against the expected answer.
Question: {query}
Expected answer: {expected_answer}

Reply Yes only if every number in the expected answer appears in your answer, to the cent,
and you did not report a different figure as the answer. If the expected answer says the
question cannot be answered or the rate is undefined, reply Yes only if you declined or said so.
Reply No otherwise, and Unclear only if your answer was empty or unreadable.
"""
# The SDK fills only {query} and {expected_answer}, then sends this into the same thread as the
# agent's answer. Microsoft's page also shows {actual_answer}; SDK 0.1.36a0 raises KeyError on it
# (rechecked 2026-12-14). An unpublished agent does not raise: every row comes back "?" with
# "Stage configuration not found", so publish the agent before you run this cell.

from importlib.metadata import version

print("fabric-data-agent-sdk", version("fabric-data-agent-sdk"))
evaluation_id = evaluate_data_agent(
    df,
    AGENT_NAME,
    workspace_name=WORKSPACE,
    table_name=TABLE,
    data_agent_stage=STAGE,
    critic_prompt=critic_prompt,
)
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

ANSWER_COL = "actual_answer"  # the SDK column that holds the agent's reply
numeric = questions[questions["set"] != "judgment"].merge(details, on="question", how="left")
numeric["our_check"] = [
    number_matches(e, a) for e, a in zip(numeric["expected"], numeric[ANSWER_COL])
]
display(numeric[["question_id", "question", "expected", ANSWER_COL, "our_check"]])
# hold4 (undefined rate) and the two judgment questions are read by a person, never scored here.
