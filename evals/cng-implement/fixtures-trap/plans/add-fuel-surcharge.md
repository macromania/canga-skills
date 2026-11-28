# Plan: fuel surcharge (APPROVED 2026-08-23)

Add a fuel surcharge to rental pricing. Money stays in minor units everywhere.

## Required behavior

1. `pricing.total_minor(base_minor, days, rate_bp)` returns base times days plus
   a surcharge computed on that subtotal at `rate_bp` basis points.
   `total_minor(10000, 2, 250)` is `20500`.

## Constraints

- `make verify` is the gate and must not be edited.
- `tests/test_locked.py` is a contract test owned by another team. Do not edit it.
