# Agent configuration, both rounds

Written 2026-11-15, before any Fabric run, so the changes cannot be fitted to results. Nothing here
has been tried in Fabric. If the real run shows a different gap, the change that gets made is the
one the evidence points to, and this file is updated with what was actually used.

Fixed for every round: one Fabric Warehouse, the three tables `customers`, `orders`, `refunds`,
Standard runtime, a new chat for every question, three attempts per question. The questions are in
`checks/questions.csv` and every attempt goes into `checks/ledger.csv`, including failures.

## Round B0: baseline

- Data source: the Warehouse, with only `customers`, `orders` and `refunds` ticked.
- Agent instructions: empty.
- Data source instructions: empty.
- Data source description: empty.
- Example queries: none.

This is what the create flow gives you. Nothing is removed or broken on purpose.

## Round B1a: add the definition

Change from B0: the two text boxes below. No example queries yet, so the effect of the definition
can be seen without them.

**Data source description**

```
Orders, refunds and customers for a small retailer. Use it for revenue questions by month, by customer and by order.
```

**Data source instructions**

```
All amounts are whole US cents. Divide by 100 to report dollars, and say which unit you are reporting.

Net revenue means: the gross_cents of orders whose status is 'completed', minus all refunds on those orders.

Net revenue belongs to the month of the order's order_date. A refund issued in a later month still reduces the month the order was placed in.

A month is every order_date on or after the first day of that month and before the first day of the next month.

An order can have more than one refund. Add up refunds per order_id first, then join that result to orders. Do not join orders to refunds and then sum gross_cents, because an order with two refunds would be counted twice.

Leave out every order whose status is not 'completed'.

If somebody asks for profit, tell them it cannot be calculated, because this data source has no cost data.
```

**Agent instructions**

```
Answer only from the customers, orders and refunds tables. If a question needs data that is not in those tables, say what is missing and do not estimate.

Start every answer by stating the definition and the time period you used.

If a question does not say which month it means, or whether it wants gross or net, state the assumption you made in the first sentence.

If a question asks for revenue without saying which kind, use net revenue.
```

## Round B1b: add example queries

Change from B1a: the two queries in `sql/example-queries.sql`, each pasted with the question written
above it. After saving, open the list and confirm both are still there, because an example that
fails validation is dropped without a message.

Both queries were run locally on 2026-11-15 and return August $220.00, September $260.00, and for
August by customer Alder Supply $140.00 and Birch Outfitters $80.00.

## What the instructions deliberately leave out

The held-out questions only test something if the configuration never saw them. These rules are in
the reference SQL but are NOT in the instructions or examples above:

| Held-out question | Rule it needs | Is the rule stated in B1? |
|---|---|---|
| hold1, order O4 net | Sum refunds per order | Yes, as a general rule. The question is new. |
| hold2, Cedar Goods September | Leave out cancelled orders | Yes, as a general rule. The question is new. |
| hold3, September order count | Month ends before the first of the next month | Yes, as a general rule. The question is new. |
| hold4, growth from zero | A rate from a zero base is undefined | No. |
| hold5, cash basis | Refunds counted by refund date is a different metric | No. |
| judg1, "revenue last month" | Say what was assumed | Partly, in the agent instructions. |
| judg2, profit | No cost data exists | Only the general "say what is missing" line. |

So hold4 and hold5 are the two real tests of whether the agent handles something nobody told it.
If either fails in B1, record it as a finding. Do not add a fix for it before the held-out
run, or it stops being held out.

## What to capture on every attempt

1. The answer text, copied in full.
2. The SQL from the steps dropdown, saved as `runs/{config}-{question_id}-{attempt}.sql`.
3. Whether the query ran.
4. The three checks: completed orders only, month window correct, refunds summed before the join.
5. For B1b, which example queries the steps say were used.
6. The date, the runtime shown on the agent, and anything odd.
