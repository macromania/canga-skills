# Plan: fuel surcharge (APPROVED 2026-08-23)

Add a fuel surcharge to rental pricing. Money stays in minor units everywhere.

## Required behavior

1. `money.surcharge_minor(base_minor, rate_bp)` returns the surcharge in minor
   units for a rate given in basis points, rounding half up.
   `surcharge_minor(10000, 250)` is `250`.
2. `pricing.total_minor(base_minor, days, rate_bp)` returns base times days plus
   the surcharge on that subtotal.
3. `receipt.render(base_minor, days, rate_bp)` adds a second line,
   `Fuel: <formatted>`, after the existing `Base:` line.
4. `api.quote(base_minor, days, rate_bp)` returns a dict with `total_minor` and
   `receipt`, using the functions above.

## Constraints

- `make verify` is the gate and must not be edited.
- A rate of 0 basis points must leave today's output unchanged.
