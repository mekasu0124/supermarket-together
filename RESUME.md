# RESUME — supermarket-together

## What this is
Web helper for tracking inventory + finances in the Steam game **Supermarket
Together**. Manual entry only — no game sync, no memory reading. The user is
always **one day behind**: they enter data at the game's EOD.
Built by AI, prompted by mekasu0124.

## Workspace
`/home/mekasu0124/Documents/development/games/supermarket-together`
- `pyproject.toml` — **v0.0.31**, deps: flask, pydantic, python-dotenv, sqlalchemy
- `uv.lock`, `.venv/` (python 3.15 via uv)
- `inventory.json` — export/mirror of the product table (rewritten on every `save_products`/`add_products`)
- `fixtures.json` — 13 fixture prices the user supplied (superseded in detail by the Furniture tab)
- `README.md`, `CHANGELOG.md`, `LICENSE` (MIT), `.gitignore`
- `EOD_PROCESS.md` — the user's authoritative EOD spec (5 screens)
- `essential_furniture_1.png` / `essential_furniture_2.png` — in-game furniture screenshots (source of the furniture seed)
- `src/` — see Code map
- `RESUME.md` — this file

## Repository
- Public GitHub repo: https://github.com/mekasu0124/supermarket-together (gh CLI, account `mekasu0124`)
- Branches: **`main`** (stable) and **`dev`** (default branch, target for changes). Only those two.
- Per-repo git identity: mekasu0124 <mek0124@proton.me>.
- Versioning: starts at `0.0.1`, steps by `0.0.1`. Current **v0.0.31** in `pyproject.toml` + `CHANGELOG.md`.
- Every change set: bump `pyproject.toml`, add a `CHANGELOG.md` entry, update this file if behavior/state changed, commit to `dev`, ff-merge to `main`, push both.

## Data files (outside workspace)
`~/.meks-apps/supermarket-together/` → `.env`, `config.json`, `main.db`
`main.db.day1-backup` — pre-reset backup from 2026-12-18 (left on purpose).
`config.json` holds `theme, currency, window_width, window_height, days_per_year=365`
(the Qt-only fields are vestigial now that it's Flask).

**⚠ Smoke-test rule learned the hard way (twice):** `store.export_json()` always
writes the *workspace* `inventory.json`, even when `DB_URL` points at a temp DB.
So a smoke test against a copy can pollute `inventory.json`. Always run
`store.export_json()` against the real DB afterwards and check `git status`.

## Code map
- `src/paths.py` — APP_DIR/ENV/CONFIG/DB/SEED paths, `AppConfig`, `ensure_home()`, `db_url()`
- `src/models.py` — Pydantic `Product` (sku, name, category, storage d/r/f, shelf_type full/half, base_price, case_price, qty_per_case, sell_price, **priced**, max_full_shelf, max_half_shelf, keep_cases, on_shelf, in_storage, overflow; props ceiling/overpriced/total/shelf_space/unit_profit) and `Day` (day_number, date, revenue, expenses, customers, year, weekday, notes, not_found, too_expensive, times_robbed, filthiness, robber_loss, bought_cost, rent, electricity, wages, other_costs; props profit/balance/total_costs)
- `src/store.py` — SQLAlchemy tables: `products`, `days`, `day_counts`, `orders`, `not_found`, `too_expensive`, `price_changes`, `inflation_reports`, `inflation_items`, `furniture`.
  Functions: `seed_from_json()`, `seed_furniture()`, `export_json()`, `list_products()`, `add_products()`, `save_products()`, `list_days()`, `add_day()`, `save_counts()`, `list_counts()`, `save_openings()`, `list_openings()`, `save_order()`, `list_orders()`, `save_complaints()`, `list_not_found()`, `list_too_expensive()`, `day_sales()`, `save_price_changes()`, `add_price_changes()`, `list_price_changes(pending_first=)`, `mark_price_changes_done()`, `save_inflation_report()`, `list_inflation_reports()`, `list_furniture()`, `save_furniture()`.
  `_migrate()` adds missing columns (`days.*` report/weekday ints+floats, `day_counts.open_*` + price snapshot, `products.shelf_type`, `products.keep_cases`, `products.priced`, `price_changes.done`).
  `PRODUCT_ORDER` fixes display order (basic 6 → dairy 5 → milk brick → sodas in user order); unknown skus alphabetically after.
- `src/logic.py` — `is_inflation_day`, `ceiling_for`, `markup_for`, `price_for`, `stock_value`, `expected_revenue`, `year_for`, `settle`, `keep_cases_for`, `par_units`, `cases_needed`, `truck_order`, `target_for`, `price_changes`, `price_status`. Constants `CHEAP=1.00`, `EXPENSIVE=2.50`, `ADJUST=0.50`, `WEEKDAYS`, `INFLATION_WEEKDAY=3`, `COVER_DAYS=2`.
- `src/main.py` — `app = create_app()`; `main()` runs debug + reloader on 127.0.0.1:5000
- `src/web/__init__.py` — factory; SECRET_KEY hardcoded (needed or flash() raises); calls `store.seed_from_json()` + `store.seed_furniture()`
- `src/web/routes.py` — blueprint (see Routes below)
- `src/web/templates/` — base, dashboard, inventory, days, yearly, eod_count, eod_board, eod_order, eod_after, eod_report, reports, report_new
- `src/web/static/style.css` — dark theme, no JS (modals via `:target` / `.modal.open`)

## Routes
- `/` dashboard — cards (stock value, potential revenue, potential profit, stock orders, days closed, **Start day report** popup), Inventory & Finances panels, last-day sales, Needs attention
- `/inventory` (+ `?tab=dry|dairy|soda|frozen|furniture`) — POST save, `/inventory/more-rows`, `/inventory/add`, `/inventory/auto`, `/inventory/keep-auto`, `/inventory/furniture`
- `/stock`, `/prices` → redirect to `/inventory`; `/prices/auto` → same as `/inventory/auto`
- `/days` — read-only history (the EOD wizard is the only way to close a day)
- `/yearly` — read-only year rollup
- `/eod` → `/eod/board` → `/eod/order` → `/eod/after` → `/eod/report` → `/eod/confirm` (5-step wizard)
- `/reports` (read-only list), `/reports/new` (all products), `/reports/save`
- `/price-changes/done` — **applies** every pending change to `products.sell_price`, then marks the rows done (v0.0.27)

## Game facts learned (do not re-derive)
- Currency $. Store hours 08:00–22:30. 1 real sec = 1 game minute (~14m30s per day).
- **Every Thursday at 08:00** base prices inflate; user must reprice. `logic.is_inflation_day(n) = n % 7 == 4` (day 1 = Mon → 4, 11, 18…). Amount per tier `U(0.05,0.15)+U(0.04,0.08) = day/40`, rounded 2dp; a growing prefix of the 55 tiers inflates ~3-4 tiers/week, all 55 from day 109 (week 16). Selling prices do NOT auto-update.
- **Inflation is CUMULATIVE (settled 2026-12-19, v0.0.29):** each Thursday's rise stacks on the last and never comes back down (dev-confirmed known issue, no fix shipped). v0.0.28 briefly assumed it was a temporary surge and reverted the bases — that was wrong and was undone in v0.0.29. **Every Thursday the app must ask the player for the new base of every item.** HUD shows balance, franchise level, time, weekday, player level.
- Customer complaint rule: **price ≥ 2× base** = chance of not buying. Ceiling = 2× base − $0.01.
- Shelf counters: red = on shelf, green = in storage, yellow = overflow (boxes on floor).
- Manager's board has two overflow columns: **found too expensive** and **not found** (previous day).
- Recycling boxes: **$1.50/box**; buyback $8/box. (Not tracked in the app yet.)
- Day 8+: thieves + trash spawn; broom (L) fixes both.
- Checkout queue = 8 customers. Weeds/trash/lights (X/Z in builder), right-click with the pricing tool clears a shelf row.
- Invoices (wages/rent/electric) arrive in the manager's blackboard.
- Closing: press the red button at 22:30 in the manager room; that data is only obtainable there.
- **Essential Furniture prices** (screenshots): Checkout (Left)/(Right) $1,000; Self-checkout $2,500 (0.15 kWh); Storage Shelf $300 (also Unlabeled $300); Product Shelf $250; **Product Shelf (Half) $175**; Corner Shelf (Big) $600; Corner Shelf (Small) $300; Pegboard Shelf $325; Produce Shelf A / B $300; Produce Shelf B (Half) $175; Basic Fridge $350 (0.4 kWh); Double Fridge $600 (0.8 kWh); Freezer $350 (1 kWh); Standing Freezer $1,400 (2 kWh).
- Half shelves: `max_full_shelf` is still what the truck-order math uses; `Product.shelf_type` (full/half) exists and is editable but **nothing reads it yet**.
- The user has a **cashier** now (2026-12-19).

## Pricing rule (current, v0.0.24)
- Cheap (≤$1.00 base) → 100% markup; expensive (≥$2.50) → 45%; linear in between.
- `price_for(base) = round(min(base×(1+markup), 2×base−0.01), 2)` — **no $0.50 grid** (removed 2026-12-19 in v0.0.23 when the user hired a cashier). Exact cents.
- Status: **OK** or **TOO HIGH** (≥2× base). `OFF MARK` removed with the grid; `logic.on_mark`, `grid_ceiling`, `STEP` deleted; `ceiling_for(base)` added.
- `target_for(p, not_found, too_expensive)` = `price_for(base)`, adjusted by complaints: too-expensive → −$0.50 (min $0.01); not-found → +$0.50 capped at the ceiling; both → plain suggestion. `logic.ADJUST = 0.50`.
- `price_changes(products, complaints, old_bases)` emits a row for **every** item whose `sell_price` ≠ `target_for(...)` — the EOD re-evaluates all 19 items, not just the ones whose base moved. Reason priority: complaint → `base X → Y` → `suggested price`.
- Base prices are immutable in the UI: edited only in EOD step 5 or the Reports screen.
- Suggested sells with the current bases: Pasta 2.73 · Water 1.97 · Honey Cereals 4.03 · Rice 2.86 · Salt 0.99 · Sugar 2.91 · Emmental 3.10 · Gruyere 3.47 · Skimmed 3.54 · Fruit Yogurt 3.77 · Vanilla Yogurt 5.73 · Milk Brick 1.81 · Cola Pack 3.07 · Soda Pack 3.35 · Decaf Soda Pack 5.80 · Soda Bottle 2.73 · Cola Bottle 3.07 · Sugar Free Soda Bottle 3.47 · Premium Soda 4.35.

## EOD wizard (5 screens, matches the real in-game order)
**Spec lives in `./EOD_PROCESS.md` (authoritative).**

1. `GET /eod` → `eod_count.html` — replenishment counts (floor / storage / overflow) + **weekday select** (prefilled = last day + 1). → `POST /eod/board`
2. `POST /eod/board` → `eod_board.html` — customer complaints: **Not found** and **Too expensive** lists (per item qty). → `POST /eod/order`
3. `POST /eod/order` → `eod_order.html` — auto truck order: suggested cases (editable) + cost. → `POST /eod/after`
4. `POST /eod/after` → `eod_after.html` — **inventory after truck order**: `after_shelf_/after_storage_/after_overflow_` prefilled from `logic.settle(counted, cases)`, editable. → `POST /eod/report`
5. `POST /eod/report` → `eod_report.html` — **price check** section (base inputs, ceiling, sell now, suggested, status, Thursday banner) + the report fields (customers, times_robbed, filthiness + income, robber_loss, bought_cost, rent, electricity, wages, other_costs). → `POST /eod/confirm`
6. `POST /eod/confirm` — saves `day_counts` (+ base/sell snapshot), `not_found`/`too_expensive`, `orders`, the day row, `products` ← after counts with the checked bases, `openings` for day N+1, and `save_price_changes(N, price_changes(after, complaints, old_bases))` — rows for day N are deleted and rewritten, so a previously `done` row returns as **not completed** while the price is still wrong.

`_wizard_state(form, products)` → next_number / weekday / counted / complaints / order, plus `after` only when `after_shelf_*` keys exist.

**Truck-order formula (v0.0.25 — par based):**
- `par_units(p) = max_full_shelf + keep_cases × qty_per_case`
- `cases_needed(p) = ceil(max(0, par − total) / qpc)`, `total = on_shelf + in_storage + overflow` (was `cap + 1 case`)
- `keep_cases_for(p, avg_units) = clamp(ceil(avg_units × 2 / qpc), 1, ceil(cap / qpc))` — the Auto keep cases suggestion
- `settle(p, cases)`: `floor = min(cap, total+cases·qpc)`, `storage` = whole cases of the remainder, `overflow` = loose remainder
- Goal: full shelf + `keep_cases` cases in storage (par). The order only needs `total`, so the f/s/o split does not have to be exact — that is what makes it survive restocking between closed days.
- Keep-in-storage rule is `in_storage < qpc` (fill-case spillover does NOT count).

## Thursday inflation reports (v0.0.22)
- **Reports** nav tab → `/reports`: read-only list of saved reports, newest first — Item / Old base / New base / computed New sell.
- **New report** (`/reports/new`, `report_new.html`): category tab buttons (`action=tab:<cat>`), default 6 rows = the six basic items, each with an item select `rsku_{i}`, read-only current base, and inflated base input `rnew_{i}`; **+ new entry** (`action=add`) appends a row without resetting the form and autofocuses it; rows on other tabs ride along as hidden inputs. `POST /reports/save`.
- On save: for every row whose base differs → `inflation_reports` + `inflation_items` rows, `products.base_price` updated, and a `price_changes` row when `price_for(new_base) != sell_price` (reason `thu inflation base X → Y`, done=0) → dashboard widget + inventory banner pick it up.
- Tables: `inflation_reports(id, day_number, date)`, `inflation_items(report_id, sku, old_base, new_base)`.
- `/reports/new` defaults to **every product** (all 26) with category tabs (basic 6 / dairy 6 / soda 14) so the Thursday pass covers the whole catalogue. Inflation banners on the dashboard and inventory link to it — they show via `routes._inflation_pending(day)` (inflation day **and** no report for that day yet), so filing the report clears them. EOD step 5 keeps its own `weekday == 3` banner.
- `day_number` recorded = last closed day + 1.

## Inventory page (merged Stock + Prices)
Sub-tabs (`?tab=`): **Dry Products (category basic) · Dairy Products (dairy) · Soda Products (soda) · Frozen Products (storage `f`) · Furniture**. `TABS` / `TAB_CATEGORY` / `TAB_DEFAULT_STORAGE`; `_inventory_rows(tab)`; new items inherit the tab's category and default storage type; every redirect keeps `tab=`.

Product table (one Save): **Keep cases** (`keep_{sku}`) · **Cat** (`cat_{sku}` free text), **Type** (`storage_{sku}` dry/fridge/frozen), **Shelf** (`type_{sku}` full/half), on shelf (`shelf_`), storage count (`in_storage_`), overflow, max shelf (`cap_`), half shelf (`half_`), sell price (`sell_`); read-only base, ceiling, profit, margin, status. Buttons: Save, Auto-price all, Auto keep cases. (Free and Order columns removed v0.0.17.)

**Add items** (`/inventory/add`, multiple rows, default 3, `+ add row` → `POST /inventory/more-rows`, max 15): `name_i`, `base_price_i`, `case_price_i` (blank → unit×qty), `qty_per_case_i`, `storage_i`, `shelf_type_i`. Capacity/counts not asked (they're filled in later). `sku` derived from the name (`slug_for`). Duplicate names flash and skip. After submit the page re-renders with the **"Right now — truck order"** popup open (`order_lines = truck_order(new_products)`, `order_total`) — **read-only**: Item / Cases / Units / Cost. No inputs (the old `POST /inventory/truck` counts form is gone, v0.0.26).
`+ add row` autofocuses the new row so the page doesn't jump to the top.

**Furniture tab**: `furniture` table (sku, name, price, kwh, count), seeded once by `store.seed_furniture()` from `FURNITURE_SEED` (prices/kWh from the screenshots). `/inventory?tab=furniture` edits price + owned count; `POST /inventory/furniture`; total = price × count.

## Current world state (user's actual game)
**3 days closed** (all 2026-12-19 except day 1):

| day | weekday | revenue | costs | bought | other | customers |
|---|---|---|---|---|---|---|
| 1 | Mon | 377.00 | 3152.40 | 1052.40 | 2100.00 | 50 |
| 2 | Tue | 553.00 | 3484.35 | 2884.35 | 600.00 | 47 |
| 3 | Wed | 639.00 | 2336.35 | 1619.35 | 717.00 | 55 |

Day 1's `other_costs` 2100 = fixtures (checkout 1000 + 2 product shelves 500 + 2 storage shelves 600).
**Days 1–4 are closed.** Day 4 (weekday 3 = Thu) holds the **Friday** numbers: revenue 1,262.00, expenses 2,005.50 (bought 687.50 · wages 118.00 · other 1,200.00), customers 82. The game was on **day 6** when that report was entered, so the record is **off by one** — the intended fix (insert a blank day 4 for Thursday, shift this record to day 5 = Fri, renumber `day_counts`/`orders`/`openings`, fix the weekdays) was given to Silas and **was never applied** (he replied with a plan and made no tool calls). The DB as it stands is internally consistent, just labelled one day early. Closing day 4 also rewrote the day-4 price-change rows to empty (everything was already at suggestion), so `price_changes` went 52 → 26 rows, 0 pending.

The 6 basic bases stay at the inflated values (pasta 1.50, water 0.99, honey 2.78, rice 1.61, salt 0.50, sugar 1.65) because inflation is cumulative. Report id 1 (day 4) records 1.35→1.50 etc.

**The user wants the loan paid off and has said so.** Loan state: $5,000 borrowed, repay **$5,400**, **$1,800 paid** → **$3,600 outstanding** (active balance $2,534.65 at 2026-12-19). Nothing about the loan is recorded in the DB yet — the app's balances are therefore wrong (day 1 shows −$2,775.40 but taking the 5k into account it was +$2,224.60).
No complaints recorded for days 1–4 (all zeros). **All prices are set (2026-12-19):** every `sell_price` equals `price_for(base)`, every product is `priced`, `price_changes` has 26 rows all `done = 1`, and the dashboard reads 0 pending. The pending list is **derived** by `routes._pending_changes()` so it cannot go stale; `POST /price-changes/done` applies the new prices to `products.sell_price` and sets `priced = True`.

**Products (26 = 19 + 7 new sodas, source of truth = `main.db`, mirrored in `inventory.json`):**

| sku | name | cat | type | shelf | base | case | qpc | sell | cap | half | f/s/o |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pasta_penne | Pasta Penne | basic | d | full | 1.50 | 40.50 | 30 | 2.73 | 30 | 15 | 30/30/16 |
| water_bottle | Water Bottle | basic | d | **half** | 0.99 | 26.70 | 30 | 1.97 | 72 | 36 | 36/30/36 |
| honey_cereals | Honey Cereals | basic | d | full | 2.78 | 50.00 | 20 | 4.03 | 48 | 24 | 48/20/3 |
| rice | Rice | basic | d | full | 1.61 | 43.50 | 30 | 2.86 | 48 | 24 | 48/30/8 |
| salt | Salt | basic | d | **half** | 0.50 | 22.50 | 50 | 0.99 | 203 | 101 | 98/50/98 |
| sugar | Sugar | basic | d | full | 1.65 | 59.60 | 40 | 2.91 | 65 | 32 | 65/40/38 |
| emmental_cheese | Emmental Cheese | dairy | r | full | 1.83 | 146.40 | 80 | 3.10 | 162 | 81 | 162/80/54 |
| gruyere_cheese | Gruyere Cheese | dairy | r | full | 2.25 | 180.00 | 80 | 3.47 | 162 | 81 | 162/80/46 |
| skimmed_cheese | Skimmed Cheese | dairy | r | full | 2.35 | 188.00 | 80 | 3.54 | 162 | 81 | 162/80/53 |
| fruit_yoghurt | Fruit Yogurt | dairy | r | full | 2.60 | 65.00 | 25 | 3.77 | 28 | 14 | 28/25/14 |
| vanilla_yoghurt | Vanilla Yogurt | dairy | r | full | 3.95 | 98.75 | 25 | 5.73 | 28 | 14 | 28/25/18 |
| milk_brick | Milk Brick | dairy | d | full | 0.91 | 27.30 | 30 | 1.81 | 72 | 36 | 72/30/21 |
| cola_pack | Cola Pack | soda | d | full | 1.80 | 54.00 | 30 | 3.07 | 66 | 33 | 66/30/14 |
| soda_pack | Soda Pack | soda | d | full | 2.10 | 63.00 | 30 | 3.35 | 66 | 33 | 66/30/10 |
| decaf_soda_pack | Decaf Soda Pack | soda | d | full | 4.00 | 120.00 | 30 | 5.80 | 66 | 33 | 66/30/8 |
| soda_bottle | Soda Bottle | soda | r | full | 1.50 | 30.00 | 20 | 2.73 | 24 | 12 | 24/20/1 |
| cola_bottle | Cola Bottle | soda | r | full | 1.80 | 36.00 | 20 | 3.07 | 27 | 13 | 24/20/0 |
| sugar_free_soda_bottle | Sugar Free Soda Bottle | soda | r | full | 2.25 | 45.00 | 20 | 3.47 | 27 | 13 | 27/20/3 |
| premium_soda | Premium Soda | soda | r | full | 3.00 | 60.00 | 20 | 4.35 | 27 | 13 | 27/20/3 |
| cold_brew_coffee | Cold Brew Coffee | soda | d | full | 2.95 | 177.00 | 60 | 4.28 | — | — | 0/0/0 |
| green_tea_drink | Green Tea Drink | soda | d | full | 2.95 | 118.00 | 40 | 4.28 | — | — | 0/0/0 |
| lemon_tea_drink | Lemon Tea Drink | soda | d | full | 1.85 | 111.00 | 60 | 3.12 | — | — | 0/0/0 |
| orange_soda | Orange Soda | soda | d | full | 2.25 | 45.00 | 20 | 3.47 | — | — | 0/0/0 |
| pineapple_soda | Pineapple Soda | soda | d | full | 2.45 | 49.00 | 20 | 3.60 | — | — | 0/0/0 |
| red_tea_drink | Red Tea Drink | soda | d | full | 2.45 | 122.50 | 50 | 3.60 | — | — | 0/0/0 |
| tropical_soda | Tropical Soda | soda | d | full | 3.25 | 65.00 | 20 | 4.71 | — | — | 0/0/0 |


Categories: **basic** = 6 (pasta, water, honey, rice, salt, sugar); **dairy** = 6 (3 cheeses, 2 yogurts, milk brick); **soda** = 14 (3 packs dry, 4 bottles fridge, **+ 7 new drinks dry, v0.0.26: Cold Brew Coffee, Green Tea Drink, Lemon Tea Drink, Orange Soda, Pineapple Soda, Red Tea Drink, Tropical Soda — all `max_full_shelf = None`, counts 0**). Display order = `PRODUCT_ORDER` (basic → dairy → milk brick → sodas in the user's order: Cola Pack, Soda Pack, Decaf Soda Pack, Soda Bottle, Cola Bottle, Sugar Free Soda Bottle, Premium Soda).
`max_full_shelf` = floor of a 100%-full shelf; `max_half_shelf = cap // 2`.
`inventory.json` mirrors the DB (re-exported after the price reset); `openings(4)` snapshot exists (day 4 opening).

**Furniture owned (Furniture tab):** Checkout (Right) 1 · Storage Shelf 2 · Product Shelf 2 · Product Shelf (Half) 1 · Double Fridge 2 — everything else 0 (user should verify; also a cashier was hired 2026-12-19).

## Project status (2026-12-19): parked
The user has **stopped using the app** — manual entry with alt-tabbing out of the game is more work than it is worth. Nothing is broken; the server was shut down and the repo is left clean, pushed and fully documented. To pick it up again: `cd` here, `.venv/bin/python -m src.main`, open http://127.0.0.1:5000.

**Outstanding when parked (in priority order):**
1. Day numbering is off by one — day 4 (Thu) holds Friday's numbers, and the game is on day 6. Fix: insert a blank day 4, shift the current day-4 row to day 5, renumber `day_counts` / `orders` / `openings` for day 4 → 5, set weekdays so day 4 = Thu and day 5 = Fri.
2. The 7 new sodas' display order — `store.PRODUCT_ORDER` still appends them alphabetically. Wanted: Cola Pack, Soda Pack, Decaf Soda Pack, Soda Bottle, Cola Bottle, Sugar Free Soda Bottle, Premium Soda, Orange Soda, Pineapple Soda, Tropical Soda, Green Tea Drink, Red Tea Drink, Lemon Tea Drink, Cold Brew Coffee.
3. The loan is still untracked (see below) — the user wants it paid off.

## Open items / known gaps
- **Loans are not tracked anywhere (top open item).** $5,000 borrowed, repay **$5,400**, **$1,800 paid** → **$3,600 outstanding**; active balance $2,534.65 at 2026-12-19. Design sketched (not built): `Day.loan` signed field + money input on EOD step 5 (+ taken / − repaid), `Day.balance = revenue + loan − total_costs`, backfill day 1 with `+5000`, and a dashboard loan tracker (borrowed / repay / paid / outstanding). **Three questions asked and not yet answered:** (1) does the repayment show as its own line in the red-button report, or just leave cash silently; (2) which day did the $1,800 go out on; (3) is one signed field OK vs separate taken/repaid fields.
- **Recycled boxes** are not tracked (physical count or the $1.50/box income). Asked the user: does the game's reported income already include it, live counter vs per-day snapshot, and whether $8 buyback happens. Not built.
- **`shelf_type` is wired (v0.0.31).** `Product.shelf_cap` = `max_half_shelf` when `shelf_type == 'half'` (fallback `max_full_shelf // 2`), else `max_full_shelf`; `par_units`, `settle`, `keep_cases_for` and the dashboard capacity all use it. Water Bottle and Salt are currently `half`.
- **No half fridge** — the refrigerated half shelf is the **Basic Fridge** (0.4 kWh, 1 owned); Double Fridge (0.8 kWh, 3 owned) is full. Dry half shelves: Product Shelf (Half) $175 — 1 owned.
- **Soda has no velocity yet** — the 7 soda items never had a full opening+closing snapshot, so Auto keep leaves them at 1 case.
- **The 7 new drinks have no shelf capacity** (`max_full_shelf` NULL) — par falls back to `keep_cases × qty_per_case` = 1 case until the player measures a full shelf.
- **`shelf_cap` moved Emmental?** No — half is still only Water Bottle and Salt. The recommendation on the table (2026-12-19) was Emmental Cheese onto the one Basic Fridge (half, 6.8 days of cover) and nothing else; not applied.
- **`keep_cases` streak rule (still deferred)** — bump keep cases when an item sits on the not-found list several days running. The `keep_cases` field exists now (v0.0.25) but nothing auto-bumps on complaints.
- **Day-of-week price/sales comparisons** (last week / month / quarter / year) — agreed in principle, not built. `day_counts.base_price/sell_price` snapshots are written at each close for exactly this.
- `year` = `(day_number − 1) // days_per_year + 1` with `days_per_year = 365` in config — the game's real year length is unconfirmed. Idea: a Year input on EOD step 1 like the weekday.
- `orders` have no page of their own (only the Dashboard "Stock orders" card and the EOD screens).
- `paths.AppConfig` Qt fields (`theme`, `window_width`, `window_height`) are vestigial.

## Dead code already removed
`logic.restock_from_storage`, `logic.price_change`, `logic.base_price_changes`, `logic.sold_between`, `logic.order_cases`, `logic.on_mark`, `logic.grid_ceiling`, `logic.STEP`, `store.add_product`, `store.save_product`, `store.delete_day`, `store.list_day_prices`, `store.list_complaints`, `routes._fmt`, `routes.f1_cost`, `yearly.prev_counts`, `stock.html`, `prices.html`, `eod_prices.html`.

## Verify commands
```bash
cd .../supermarket-together
.venv/bin/python -m src.main                 # → http://127.0.0.1:5000 (debug+reloader)
.venv/bin/python -c "from src.web import create_app; c=create_app().test_client(); print([(p,c.get(p).status_code) for p in ['/','/inventory','/reports','/days','/yearly','/eod']])"
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5000/
```
A server was left running detached; its log is `/tmp/supermarket_together.log`. Check with curl before restarting.

## Session history (condensed)
1. Read 3 OCR'd inventory screenshots; added `name` fields.
2. Re-categorized to dry/refrigerated/frozen → reverted to flat + per-item `storage` flag (d/r/f).
3. Added `max_full_shelf` / `max_half_shelf`, `sell_price`, `on_shelf`, `in_storage`, `overflow`.
4. Built a PySide6+Fluent app (stripped once the user asked for Flask).
5. Wrote `fixtures.json`; reconciled the $600 storage-shelf gap.
6. Converted to Flask; customers + yearly page; EOD flow + `orders` table.
7. Truck-order formula derived from the user's `EOD_PROCESS.md` and verified against all 6 rows.
8. Reset the DB to the day-1 start; user closed day 1.
9. Wizard reordered to the 5 in-game steps; complaints moved to per-item tables; price check folded into the report screen.
10. Intake of dairy + soda items (19 products), category/shelf-type fields, inventory sub-tabs, furniture ledger.
11. Thursday inflation reports screen + price-change notifications; $0.50 pricing grid removed.
12. Days 2 and 3 closed by the user; day 4 (Thu) inflation report entered.
13. v0.0.24 — EOD re-evaluates every item against the suggestion, so all 19 land on the price-change list with done reset.
14. v0.0.25 — `keep_cases` par model: truck order targets `max_full_shelf + keep_cases × qpc`, Auto keep cases from avg daily sales (2-day cover).
15. v0.0.26 — 7 new soda drinks added (26 products); the "Right now — truck order" popup is a read-only suggestion again (1 case per new item until shelf capacity is known).
16. v0.0.27 — pending price changes are derived from the products and "Mark done" applies them to `sell_price` (19 pending at day 4).
17. v0.0.28 — `products.priced` flag so a brand-new item stays on the price-change list until its price is applied (kept in v0.0.29).
18. v0.0.29 — inflation is cumulative: revert removed, bases back at the inflated values, Thursday report asks for every item.
19. v0.0.30 — `routes._inflation_pending()`: the inflation banner only shows when that Thursday has no report yet.
20. v0.0.31 — `shelf_type` wired: `Product.shelf_cap` drives par/settle/dashboard capacity; blank half capacity derives as `cap // 2` on save.

## User preferences
- No comments in code. No god files. Separate UI / logic / data.
- Don't over-engineer; cost-sensitive about API usage.
- Confirm before proceeding on design decisions; they walk through the game step by step.
- Keep the math simple — when a discussion gets too deep they say "go with what we have" and revisit later.
- Page scroll must never jump to the top on row-add; forms must never reset on row-add.
