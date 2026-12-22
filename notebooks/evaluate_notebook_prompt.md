# The prompt behind `evaluate_notebook.py`

Paste this into Claude Code from the root of this repo. To test your own agent, change the agent
names and put your own questions and expected answers in `checks/questions.csv`. The first run loads
them into a lakehouse table; after that, add questions to the table.

```text
Write a Microsoft Fabric notebook that tests a published Fabric data agent against a fixed set of questions.

Read these first:
- https://learn.microsoft.com/en-us/fabric/data-science/evaluate-data-agent
- checks/questions.csv (the questions, the expected answers, and how to judge each one)

Save it as notebooks/evaluate_notebook.py, with one "# %%" block per notebook cell:

1. Install fabric-data-agent-sdk.
2. Settings. AGENT_NAME is the only line I change to switch agents: "model_agent" (semantic model) or "sales_agent" (warehouse). Test the production stage and write to one results table per agent. Keep the questions in a lakehouse table, eval_result.questions: if it doesn't exist yet, fill it from checks/questions.csv on this repo's main branch on GitHub, then always read the questions from the table.
3. The evaluation. Print the SDK version, run evaluate_data_agent with a critic prompt, then display the summary and the details. The critic prompt replies with one word, Yes or No, and says yes only if every expected number appears in the answer to the cent. A figure in parentheses, like $260.00 (26000 cents), is the same amount written twice. If the expected answer says the question can't be answered, it says yes only if the agent said so.
4. A second check with no AI in it. Add an our_check column that is True when every expected number appears in the agent's answer to the cent. Leave it blank for the judgment questions and any question with no expected number, score a missing answer as a miss, and include a few asserts, some with wrong answers that must fail.
5. Save the scores. Append one row per question to a Delta table, eval_result.scores, with the run, the agent, the answer, the critic's verdict and our_check. Running the cell twice must not add duplicates. Then display one SQL query that compares every run of every agent.

Two things to know:
- On SDK 0.1.36a0 the critic prompt accepts only {query} and {expected_answer}. {actual_answer} raises a KeyError, and the critic runs in the same conversation as the answer.
- If the agent isn't published, every row comes back as "?".
- The SDK marks any critic reply containing the letters "no" as a fail, even "not" or "now".

Keep it short enough to read on one screen per cell. You can't run Fabric from here, so check the syntax, test the number check locally, and tell me what still needs a real run.
```
