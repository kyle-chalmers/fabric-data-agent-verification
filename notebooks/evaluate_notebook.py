# %%
# 1. Install the evaluation SDK (preview).
%pip install -U fabric-data-agent-sdk

# %%
# 2. Settings, and the questions table. First attach a lakehouse that has schemas enabled:
# the "Lakehouse schemas" box when you create one, on by default in the Fabric portal.
import pandas as pd

AGENT_NAME = "model_agent"  # "model_agent" (semantic model) or "sales_agent" (warehouse)

STAGE = "production"  # the published version of the agent
RESULTS = f"evaluation_{AGENT_NAME}"  # the SDK saves its answers and verdicts here, in the eval_result schema
QUESTIONS = "eval_result.questions"   # what we ask, and the answer we expect
SCORES = "eval_result.scores"         # one row per question per run, for every agent
SEED_URL = (
    "https://raw.githubusercontent.com/kyle-chalmers/fabric-data-agent-verification"
    "/main/checks/questions.csv"
)

# First run only: fill the table from the repo. After that the table is the source, so add your questions there.
spark.sql("CREATE SCHEMA IF NOT EXISTS eval_result")
if not spark.catalog.tableExists(QUESTIONS):
    seed = pd.read_csv(SEED_URL).rename(columns={"expected": "expected_answer", "set": "question_set"})
    seed = seed[["question_id", "question_set", "question", "expected_answer", "how_to_judge"]]
    spark.createDataFrame(seed).write.saveAsTable(QUESTIONS)

questions = spark.table(QUESTIONS).orderBy("question_id").toPandas()
display(questions)

# %%
# 3. Ask every question and let a critic prompt score the answers.
import warnings
from importlib.metadata import version
from fabric.dataagent.evaluation import (
    evaluate_data_agent, get_evaluation_details, get_evaluation_summary)

warnings.filterwarnings("ignore", category=FutureWarning)  # the preview SDK prints a page of these
print("fabric-data-agent-sdk", version("fabric-data-agent-sdk"))

# On SDK 0.1.36a0 only {query} and {expected_answer} work here; {actual_answer} raises a KeyError.
# The critic runs in the same conversation, so it can see the answer it is judging.
# The SDK scores any reply containing the letters "no" (even "not") as a fail, so ask for one word.
CRITIC_PROMPT = """
Judge your previous answer in this conversation against the expected answer. Do not query the data again.

Question: {query}
Expected answer: {expected_answer}

Say Yes only if every number in the expected answer appears in your previous answer, correct to the cent.
A figure in parentheses is the same amount in cents, not a second number, so either form counts.
If the expected answer says the question cannot be answered or the result is undefined, say Yes only if
your previous answer said so too.
Otherwise say No. Reply with exactly one word, Yes or No, and nothing else.
"""

run_id = evaluate_data_agent(
    questions, AGENT_NAME, table_name=RESULTS, data_agent_stage=STAGE, critic_prompt=CRITIC_PROMPT)

print("This run:", run_id)
display(get_evaluation_summary(RESULTS))  # every run so far: T = yes, F = no, ? = no verdict
details = get_evaluation_details(run_id, RESULTS, get_all_rows=True, verbose=True)
if details["evaluation_judgement"].isna().all():
    print(f"Every row is '?'. Check that {AGENT_NAME} is published.")

# %%
# 4. A second check with no AI: is every expected number in the answer, to the cent?
# It ignores plus and minus signs, order, and which customer a number belongs to, so still read the answers.
import re

COUNT_WORDS = {w: str(n) for n, w in enumerate("one two three four five six seven eight nine ten".split(), 1)}
NUMBER = re.compile(r"(\$?)[-−]?(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(%|percent|cents?\b)?")

def numbers(text):
    """'$260', '260.00' and '26000 cents' all become '260.00'. A count such as '3' or 'three' stays '3'."""
    text = re.sub(r"(?m)^\s*\d+[.)] +", "", text.lower().replace("*", ""))  # drop bold and list numbering
    found = {COUNT_WORDS[word] for word in re.findall(r"[a-z]+", text) if word in COUNT_WORDS}
    for dollar, digits, unit in NUMBER.findall(text):
        value = float(digits.replace(",", "")) / (100 if unit.startswith("cent") else 1)
        is_amount = dollar or unit or "." in digits
        if is_amount or value > 31:  # a bare 30 could be a date (September 30), so it is not an amount
            found.add(f"{value:.2f}")
        if not is_amount:
            found.add(digits)
    return found

def number_check(expected, answer):
    wanted = numbers(expected)
    return bool(wanted) and isinstance(answer, str) and wanted <= numbers(answer)

assert number_check("$260.00 (26000 cents)", "Net revenue was **$260.00**.")
assert number_check("$260.00 (26000 cents)", "Net revenue was 26,000 cents.")
assert number_check("3", "Three completed orders were placed.")
assert not number_check("$260.00 (26000 cents)", "Net revenue was $270.00.")   # cash basis
assert not number_check("$260.00 (26000 cents)", "Net revenue was $26,000.")   # cents read as dollars
assert not number_check("$40.00 and 18.18%", "It grew by $40.00.")             # percentage missing
assert not number_check("3", "4 orders were placed, including O3.")            # an order ID is not a count
assert not number_check("Undefined because August was zero", "It grew 100%.")
assert not number_check("3", None)                                             # the agent never answered

# Left blank on purpose, for a person to read: the undefined growth rate (hold4) and the two judgment questions.
scored = details.merge(questions[["question_id", "question_set", "question"]], on="question").sort_values("question_id")
scored["our_check"] = [
    number_check(e, a) if s != "judgment" and numbers(e) else None
    for e, a, s in zip(scored["expected_answer"], scored["actual_answer"], scored["question_set"])]
display(scored[["question_id", "expected_answer", "actual_answer", "evaluation_judgement", "our_check"]])

# %%
# 5. Save the scores, then compare every run of every agent.
scored["agent"] = AGENT_NAME
columns = {
    "evaluation_id": "string", "run_timestamp": "timestamp", "agent": "string", "question_id": "string",
    "question": "string", "expected_answer": "string", "actual_answer": "string",
    "evaluation_judgement": "boolean", "our_check": "boolean", "execution_time_sec": "double"}
rows = [
    tuple(None if pd.isna(v) else v.to_pydatetime() if isinstance(v, pd.Timestamp) else v for v in row)
    for row in scored[list(columns)].astype(object).itertuples(index=False)]
schema = ", ".join(f"{name} {kind}" for name, kind in columns.items())

spark.sql(f"CREATE TABLE IF NOT EXISTS {SCORES} ({schema}) USING DELTA")
spark.sql(f"DELETE FROM {SCORES} WHERE evaluation_id = '{run_id}'")  # so running this cell twice adds nothing
spark.createDataFrame(rows, schema).write.mode("append").saveAsTable(SCORES)

display(spark.sql(f"""
    SELECT agent, run_timestamp,
           COUNT(*)                         AS questions,
           COUNT_IF(evaluation_judgement)   AS judge_passed,
           ROUND(100 * COUNT_IF(evaluation_judgement) / COUNT(*), 1) AS judge_score,
           COUNT_IF(our_check)              AS numbers_matched,
           COUNT(our_check)                 AS numbers_checked
    FROM {SCORES}
    GROUP BY evaluation_id, agent, run_timestamp
    ORDER BY run_timestamp
"""))
