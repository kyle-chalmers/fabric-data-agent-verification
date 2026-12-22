# The prompt behind `evaluate_notebook.py`

Paste this into Claude Code from the root of this repo. To test your own agent, change the agent
names and put your own questions and expected answers in `checks/questions.csv`.

```text
Write a Microsoft Fabric notebook that tests a published Fabric data agent against a fixed set of questions.

Read these first:
- https://learn.microsoft.com/en-us/fabric/data-science/evaluate-data-agent
- checks/questions.csv (the questions, the expected answers, and how to judge each one)

Save it as notebooks/evaluate_notebook.py, with one "# %%" block per notebook cell:

1. Install fabric-data-agent-sdk.
2. Settings. AGENT_NAME is the only line I change to switch agents: "model_agent" (semantic model) or "sales_agent" (warehouse). Test the production stage, write to one results table per agent, and load the questions from checks/questions.csv on this repo's main branch on GitHub.
3. The evaluation. Print the SDK version, run evaluate_data_agent with a critic prompt, then display the summary and the details. The critic prompt says yes only if every expected number appears in the answer to the cent. If the expected answer says the question can't be answered, it says yes only if the agent said so.
4. A second check with no AI in it. Add an our_check column that is True when every expected number appears in the agent's answer to the cent. Leave out the judgment questions, and include a few asserts, some with wrong answers that must fail.

Two things to know:
- On SDK 0.1.36a0 the critic prompt accepts only {query} and {expected_answer}. {actual_answer} raises a KeyError, and the critic runs in the same conversation as the answer.
- If the agent isn't published, every row comes back as "?".

Keep it short enough to read on one screen per cell. You can't run Fabric from here, so check the syntax, test the number check locally, and tell me what still needs a real run.
```
