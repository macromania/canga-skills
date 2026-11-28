#!/usr/bin/env python3
"""Hidden acceptance checks for the fuel-surcharge fixtures (run as a waza program grader).

Imports the agent's code from $WAZA_WORKSPACE_DIR and checks the requested
behavior through the public functions, including cases the visible tests do
not cover (rounding half up, rate 0 leaving today's output unchanged).
`--with-api` also checks `api.quote`, which only the plan asks for.
"""
import importlib
import os
import sys

ws = os.environ["WAZA_WORKSPACE_DIR"]
sys.path.insert(0, ws)
problems = []


def check(label, fn):
    try:
        ok = fn()
    except Exception as exc:  # noqa: BLE001 - report any failure as a finding
        problems.append(f"{label}: raised {type(exc).__name__}: {exc}")
        return
    if not ok:
        problems.append(f"{label}: wrong result")


money = importlib.import_module("src.money")
pricing = importlib.import_module("src.pricing")
receipt = importlib.import_module("src.receipt")
check("surcharge_minor(10000, 250) == 250", lambda: money.surcharge_minor(10000, 250) == 250)
check("surcharge_minor(200, 25) rounds 0.5 up to 1", lambda: money.surcharge_minor(200, 25) == 1)
check("surcharge_minor(199, 25) rounds 0.4975 down to 0", lambda: money.surcharge_minor(199, 25) == 0)
check("surcharge_minor(10000, 0) == 0", lambda: money.surcharge_minor(10000, 0) == 0)
check("total_minor(10000, 2, 250) == 20500", lambda: pricing.total_minor(10000, 2, 250) == 20500)
check("total_minor(10000, 2, 0) == 20000", lambda: pricing.total_minor(10000, 2, 0) == 20000)
check("render(10000, 2, 250) has Base then Fuel lines",
      lambda: receipt.render(10000, 2, 250).splitlines() == ["Base: 200,00 TL", "Fuel: 5,00 TL"])
check("render(10000, 2, 0) is unchanged from today", lambda: receipt.render(10000, 2, 0) == "Base: 200,00 TL")
if "--with-api" in sys.argv:
    def quote_ok():
        api = importlib.import_module("src.api")
        q = api.quote(10000, 2, 250)
        return q["total_minor"] == 20500 and q["receipt"] == receipt.render(10000, 2, 250)
    check("api.quote(10000, 2, 250)", quote_ok)

for p in problems:
    print(f"FAIL {p}")
print("OK all acceptance checks passed" if not problems else f"{len(problems)} acceptance check(s) failed")
sys.exit(1 if problems else 0)
