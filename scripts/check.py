#!/usr/bin/env python3
"""Three-way check of the sample data: expected-results.csv must agree with
(1) a plain-Python calculation that shares no code with the SQL, and
(2) reference.sql run in DuckDB over the same CSVs.

Run: python3 scripts/check.py   (needs the duckdb CLI on PATH; exit 1 on any mismatch)
This proves the sample data arithmetic only. It says nothing about a Fabric agent.
"""
import csv
import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = {"expected-results.csv": "checks", "reference.sql": "sql"}


def path(name):
    return ROOT / HOME.get(name, "data") / name
CUTOFF = "2026-10-15"
MONTHS = {"aug": ("2026-08-01", "2026-09-01"), "sep": ("2026-09-01", "2026-10-01")}


def rows(name):
    return list(csv.DictReader(path(name).open()))


def month_of(date):  # ISO dates compare correctly as strings
    return next((m for m, (lo, hi) in MONTHS.items() if lo <= date < hi), None)


def python_values():
    orders = [o for o in rows("orders.csv") if o["status"] == "completed"]
    refunds = rows("refunds.csv")
    net = {}  # order_id -> net cents, refunds through the cutoff
    for o in orders:
        refunded = sum(int(r["refund_cents"]) for r in refunds
                       if r["order_id"] == o["order_id"] and r["refund_date"] <= CUTOFF)
        net[o["order_id"]] = int(o["gross_cents"]) - refunded

    def total(month, customer=None):
        return sum(net[o["order_id"]] for o in orders
                   if month_of(o["order_date"]) == month
                   and customer in (None, o["customer_id"]))

    aug, sep = total("aug"), total("sep")
    out = {
        "dev1_aug_net_cents": aug,
        "dev1_sep_net_cents": sep,
        "dev2_growth_cents": sep - aug,
        "dev2_growth_pct": (sep - aug) * 100 / aug,
        "hold1_o4_net_cents": net["O4"],
        "hold2_sep_net_cents_C": total("sep", "C"),
        "hold3_sep_completed_orders": sum(month_of(o["order_date"]) == "sep" for o in orders),
        "hold4_growth_pct_C": None if total("aug", "C") == 0 else 1 / 0,  # Cedar Goods has no August revenue
    }
    for c in "ABC":
        out[f"dev3_delta_cents_{c}"] = total("sep", c) - total("aug", c)
    completed = {o["order_id"] for o in orders}
    out["hold5_sep_cash_basis_cents"] = (
        sum(int(o["gross_cents"]) for o in orders if month_of(o["order_date"]) == "sep")
        - sum(int(r["refund_cents"]) for r in refunds
              if r["order_id"] in completed and month_of(r["refund_date"]) == "sep"))
    return out


def sql_values():
    load = "".join(
        f"CREATE TABLE {t} AS SELECT * FROM read_csv('{path(t + '.csv')}', header=true);"
        for t in ("customers", "orders", "refunds"))
    out = subprocess.run(
        ["duckdb", "-csv", "-c", load + path("reference.sql").read_text()],
        capture_output=True, text=True, check=True).stdout
    return {r["check_id"]: (None if r["value"] in ("", "NULL") else float(r["value"]))
            for r in csv.DictReader(io.StringIO(out))}


def same(a, b):
    return a is None and b is None or (a is not None and b is not None and abs(a - b) < 0.001)


expected = {r["check_id"]: (float(r["value"]) if r["value"] else None)
            for r in rows("expected-results.csv")}
py, sql = python_values(), sql_values()
bad = 0
for check_id in sorted(set(expected) | set(py) | set(sql)):
    e, p, s = (d.get(check_id, "missing") for d in (expected, py, sql))
    ok = "missing" not in (e, p, s) and same(e, p) and same(e, s)
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {check_id}: expected={e} python={p} sql={s}")
print(f"{len(expected) - bad}/{len(expected)} checks agree" if not bad else f"{bad} MISMATCHES")
sys.exit(1 if bad else 0)
