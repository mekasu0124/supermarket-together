# Supermarket Together — Inventory & Financials Manager

**THIS PROJECT IS BEING BUILT BY AI, PROMPTED BY MEKASU0124.**

A desktop-turned-web helper for tracking inventory and finances in the Steam game
**Supermarket Together**. Manual entry only — no game sync, no memory reading.

> **Status (2026-12-19): parked.** The app works and is fully documented, but manual
> entry plus alt-tabbing out of the game was more work than it saved. See `RESUME.md`
> for the exact state and what was left outstanding.

## Features

- **Inventory** — one editable table: shelf / storage / overflow counts, shelf
  capacities, prices, and auto-derived order quantities. Add new items in bulk,
  with an immediate "Right now — truck order" popup.
- **Pricing** — markup rule derived from the game's resale ceiling
  (2× base − $0.01), snapped to the $0.50 grid, with `OK` / `OFF MARK` /
  `TOO HIGH` status per item. Base prices are immutable except through the EOD
  price check, because in-game only the game changes them.
- **End of day wizard** — five screens: replenishment counts → truck order +
  restock counts → board complaints (not found / too expensive per item) →
  price check → the manager's report. Closing the day records everything and
  generates the next day's Start Day Report.
- **Start Day Report** — dashboard card and popup listing the price changes for
  the coming day, with the reason for each.
- **Dashboard** — a summary of inventory, finances, last day's sales, and the
  things that need attention.
- **Days** — read-only history of every closed day.
- **Yearly** — read-only summary per game year.

## Screens

| Route | Screen |
| --- | --- |
| `/` | Dashboard |
| `/inventory` | Inventory & prices (merged stock + prices) |
| `/eod` | End of day wizard, step 1 |
| `/days` | Day history |
| `/yearly` | Year summary |

## Requirements

- Python 3.12+ (developed on 3.15)
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Install & run

```bash
uv sync
uv run python -m src.main
```

The app starts on <http://127.0.0.1:5000> (Flask debug server with reloader).

Data lives outside the repository, in `~/.meks-apps/supermarket-together/`:

- `main.db` — SQLite database (products, days, counts, orders, complaints, price changes)
- `config.json` — app configuration (`days_per_year`, currency, theme)
- `.env` — generated defaults (`APP_HOME`, `DB_URL`, `LOG_LEVEL`)

`inventory.json` in the repository root is a mirror of the product table,
re-exported on every product save.

## How the numbers work

**Pricing rule**

- Base ≤ $1.00 → 100% markup; base ≥ $2.50 → 45%; linear in between.
- Capped at 2× base − $0.01 (the game's customer-complaint ceiling).
- Snapped down to the $0.50 grid, minimum $0.50.

**Truck order**

- Target end state per item: shelf at 100% capacity, at least one full case in
  storage, zero overflow if the case size allows it.
- `cases = ceil(max(0, (cap + qty_per_case) − total) / qty_per_case)`, where
  `total = floor + storage + overflow`.
- After restocking: `floor = min(cap, total)`, `storage` = whole cases of the
  remainder, `overflow` = loose remainder.

**Price changes**

- Item on the *too expensive* list → one $0.50 grid step down.
- Item on the *not found* list → one grid step up, capped at the ceiling.
- Both → no change (conflicting signal).

## Game facts baked in

- Currency $. Store hours 08:00–22:30; 1 real second = 1 game minute
  (a full day is about 14 minutes 30 seconds of play).
- Every Thursday base prices inflate and prices must be reset in game.
- Shelf counters: red = on shelf, green = in storage, yellow = overflow.
- Recycling boxes pays $1.50; buyback is $8.
- Day 8+: thieves and trash spawn; the broom (L) fixes both.

## Versioning

Versions start at `0.0.1` and step by `0.0.1`. See [CHANGELOG.md](CHANGELOG.md).

## Branches

- `main` — stable
- `dev` — development (default branch, target for changes)

## License

MIT — see [LICENSE](LICENSE).
