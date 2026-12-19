# RESUME — supermarket-together

## What this is
Desktop-turned-web helper for tracking inventory + finances in the Steam game
**Supermarket Together**. Manual entry only — no game sync, no memory reading.
User is always **one day behind**: they enter data at the game's EOD.

## Workspace
`/home/mekasu0124/Documents/development/games/supermarket-together`
- `pyproject.toml` — v0.0.14, deps: flask, pydantic, python-dotenv, sqlalchemy
- `uv.lock`, `.venv/` (python 3.15 via uv)
- `inventory.json` — seed/export of the 6 products (see below)
- `fixtures.json` — 13 fixture prices the user supplied
- `README.md`, `CHANGELOG.md`, `LICENSE` (MIT), `.gitignore`
- `EOD_PROCESS.md` — the user's authoritative EOD spec (5 screens)
- `src/` — see below
- `RESUME.md` — this file

## Repository (2026-12-18)
- Public GitHub repo: https://github.com/mekasu0124/supermarket-together (gh CLI, account `mekasu0124`)
- Branches: **`main`** (stable) and **`dev`** (default branch, target for changes). Only those two.
- Local git identity set per-repo: mekasu0124 <mek0124@proton.me>.
- Versioning: starts at `0.0.1`, steps by `0.0.1`. Current **v0.0.14** in `pyproject.toml` + `CHANGELOG.md`.
- Bump `pyproject.toml` version and add a `CHANGELOG.md` entry with every change set.

## Data files (outside workspace)
`~/.meks-apps/supermarket-together/` → `.env`, `config.json`, `main.db`
`config.json` holds `theme, currency, window_width, window_height, days_per_year=365`
(the Qt-only fields are vestigial now that it's Flask).

## Code map
- `src/paths.py` — APP_DIR/ENV/CONFIG/DB/SEED paths, `AppConfig`, `ensure_home()`, `db_url()`
- `src/models.py` — Pydantic `Product` (ceiling/overpriced/total/shelf_space/unit_profit props) and `Day` (day_number, date, revenue, expenses, customers, year, notes, profit prop)
- `src/store.py` — SQLAlchemy: tables `products`, `days`, `day_counts`, `orders`, `not_found`, `too_expensive`, `price_changes`; `seed_from_json()`, `export_json()`, `list_products()`, `add_products()`, `save_products()`, `list_days()`, `add_day()`, `save_counts()`, `list_counts()`, `save_openings()`, `list_openings()`, `save_order()`, `list_orders()`, `save_complaints()`, `list_not_found()`, `list_too_expensive()`, `day_sales()`, `save_price_changes()`, `list_price_changes()`; `_migrate()` runs `ALTER TABLE` for `days.*` report/weekday columns and `day_counts.open_*`/price snapshot; `list_products()` sorts by `PRODUCT_ORDER` = the 12 items in the user's display order (pasta_penne … vanilla_yoghurt, milk_brick); unknown skus alphabetically after
- `src/logic.py` — `markup_for`, `price_for`, `on_mark`, `grid_ceiling`, `order_cases`, `stock_value`, `expected_revenue`, `settle`, `cases_needed`, `truck_order`, `price_change`, `price_changes`, `base_price_changes`, `price_status`, `year_for`
- `src/main.py` — `app = create_app()`; `main()` runs debug + reloader on 127.0.0.1:5000
- `src/web/__init__.py` — factory, SECRET_KEY hardcoded (needed or flash() raises)
- `src/web/routes.py` — blueprint: `/` dashboard, `/inventory` (GET + POST save + `/inventory/add` + `/inventory/auto`), `/days` (read-only history since 2026-12-18 — the old closing form was removed, EOD wizard is the only way to close a day), `/yearly`, `/eod`, `/eod/order`, `/eod/board`, `/eod/prices`, `/eod/report`, `/eod/confirm`. `/stock`, `/prices`, `/prices/auto` now just redirect to `/inventory`.
- `src/web/templates/` — base, dashboard, inventory, days, yearly, eod_count, eod_order, eod_board, eod_report (`stock.html`/`prices.html` deleted 2026-12-18, merged into `inventory.html`)
- `src/web/static/style.css` — dark theme, no JS

## Game facts learned (do not re-derive)
- Currency $. Store hours 08:00–22:30. 1 sec = 1 min in game.
- **Every Thursday at 08:00** base prices inflate → user must reprice. `logic.is_inflation_day(n) = n % 7 == 4` (day 1 = Mon, so 4, 11, 18… are Thursdays). Amount: `U(0.05,0.15)+U(0.04,0.08) = day/40` per tier, rounded 2dp; only ever goes up; a growing prefix of the 55 tiers inflates ~3-4 tiers/week, all 55 from day 109 (week 16). Selling prices do NOT auto-update.
- Customer complaint rule: **price ≥ 2× base** = chance of not buying. Ceiling = 2× base − $0.01.
- Shelf counters: red = on shelf, green = in storage, yellow = overflow (boxes on floor).
- Recycling boxes: **$1.50/box**; buyback $8/box.
- Day 8+: thieves + trash spawn; broom (L) fixes both.
- Checkout queue = 8 customers. Weeds/trash/lights (X/Z in builder), right-click with pricing tool clears a shelf row.
- Invoices (wages/rent/electric) arrive in manager blackboard.
- Closing: press red button 22:30 in manager room; saves on new day.
- Fixture prices: Checkout $1,000; Self-checkout $2,500; Storage Shelf $300; Product Shelf $250 (half $125); Pegboard $325; Corner shelf (price unknown, unused); Produce $300 (half $175); Basic Fridge $350; Double Fridge $600; Freezer $350; Standing Freezer $1,400.
- Half product shelves are **not used yet** — only `max_full_shelf` matters. `max_half_shelf` is stored but nothing reads it. (Note: product shelves come in full $250 / half $125 — different from storage shelves. Storage Shelf capacity in units is irrelevant: capacity is per item, not per shelf.)

## Current world state (user's actual game)
Started $5,000. Bought: 1 checkout ($1,000), 2 product shelves ($500), **2 storage shelves ($600 — this was the reconciliation gap)**, 18 cases of stock ($732.90). Then recycled 11 boxes (+$16.50).
After selling 1 box 30ct rice moved shelf→floor: balance **$2,560.50** (at last report; user then continued step 1 EOD and has not re-reported balance).

Current products (source of truth = `main.db`; `inventory.json` mirrors it) — day 2 opening, 12 items:
| sku | name | cat | storage | base | case | qpc | sell | max_full | max_half | floor | storage | overflow |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pasta_penne | Pasta Penne | basic | d | 1.35 | 40.5 | 30 | 2.50 | 30 | 15 | 30 | 30 | 2 |
| water_bottle | Water Bottle | basic | d | 0.89 | 26.7 | 30 | 1.50 | 72 | 36 | 72 | 30 | 19 |
| honey_cereals | Honey Cereals | basic | d | 2.50 | 50.0 | 20 | 3.50 | 48 | 24 | 48 | 20 | 9 |
| rice | Rice | basic | d | 1.45 | 43.5 | 30 | 2.50 | 48 | 24 | 48 | 30 | 10 |
| salt | Salt | basic | d | 0.45 | 22.5 | 50 | 0.50 | 203 | 101 | 203 | 50 | 19 |
| sugar | Sugar | basic | d | 1.49 | 59.6 | 40 | 2.50 | 65 | 32 | 65 | 40 | 20 |
| emmental_cheese | Emmental Cheese | dairy | r | 1.83 | 146.4 | 80 | 3.00 | 162 | 81 | 162 | 80 | 78 |
| gruyere_cheese | Gruyere Cheese | dairy | r | 2.25 | 180.0 | 80 | 3.00 | 162 | 81 | 162 | 80 | 78 |
| skimmed_cheese | Skimmed Cheese | dairy | r | 2.35 | 188.0 | 80 | 3.50 | 162 | 81 | 162 | 80 | 78 |
| fruit_yoghurt | Fruit Yogurt | dairy | r | 2.60 | 65.0 | 25 | 3.50 | 28 | 14 | 28 | 25 | 22 |
| vanilla_yoghurt | Vanilla Yogurt | dairy | r | 3.95 | 98.75 | 25 | 5.50 | 28 | 14 | 28 | 25 | 22 |
| milk_brick | Milk Brick | basic | d | 0.91 | 27.3 | 30 | 1.50 | 72 | 36 | 72 | 30 | 18 |

`max_full_shelf` = floor (a 100%-full shelf); `max_half_shelf = floor // 2`. Vanilla Yogurt was filled in by the user by hand on 2026-12-19 (28/25/22, cap 28, half 14 — same as Fruit Yogurt); openings(2) + inventory.json were re-synced afterwards. NOTE: a manual DB edit leaves `day_counts.open_*` and `inventory.json` stale — re-run `store.save_openings(day, store.list_products())` + `store.export_json()` after any hand edit. Categories: `basic` and `dairy` (dairy = 3 cheeses + 2 yogurts, storage `r`); milk brick is `basic`/dry. `PRODUCT_ORDER` updated to the user's display order (pasta, water, honey, rice, salt, sugar, emmental, gruyere, skimmed, fruit yogurt, vanilla yogurt, milk brick). `openings(2)` snapshot re-saved for all 12. Total 1975 units.

## Pricing rule implemented (user's spec)
- Cheap (≤$1.00 base) → 100% markup; expensive (≥$2.50) → 45%; linear between.
- Capped at 2× base − 0.01; snapped **down** to the $0.50 grid (min $0.50).
- Status column: `OK` / `OFF MARK` (amber, not on grid) / `TOO HIGH` (red, ≥2×).
- User considered and did NOT accept raising Honey Cereals to $4.50 (still $3.50).
- Day-1 prices are already saved in DB + JSON; user still had to set them in-game with the pricing gun.

## EOD workflow (agreed with user, implemented)
**User's spec lives in `./EOD_PROCESS.md` (authoritative, rewritten 2026-12-18 to match the 4-screen flow; franchise rows dropped). Four screens (rebuilt 2026-12-18):**

1. `GET /eod` → `eod_count.html` — replenishment counts: floor / storage / overflow per SKU + **weekday select** (Mon..Sun, prefilled = last day's weekday + 1; from the game HUD). → `POST /eod/order`
2. `POST /eod/order` → `eod_order.html` — truck order: auto-suggested cases + editable `after_*` counts. → `POST /eod/board`
3. `POST /eod/board` → `eod_board.html` — **board complaints**: two side-by-side lists (`.split`), **Not found** and **Too expensive**, each listing every product in PRODUCT_ORDER with a qty input → `POST /eod/prices`
4. `POST /eod/prices` → `eod_prices.html` (NEW 2026-12-18) — **price check**: per item `base_{sku}` input (prefilled from DB; base + ceiling are immutable otherwise), read-only ceiling, sell now, suggested (`price_for(base)`), status. → `POST /eod/report`
5. `POST /eod/report` → `eod_report.html` — the remaining report fields from the red button (customers, times_robbed, filthiness + 6 money fields; not_found/too_expensive are now summed from screen 3). Carries bases through as hidden fields. → `POST /eod/confirm`
6. `POST /eod/confirm` — saves `day_counts` (step-1 counts + base/sell price snapshot), `not_found` + `too_expensive` tables, `orders`, day row (with `weekday`, totals summed from the complaint tables), `products` ← after counts **with the checked base prices**, `openings` for day N+1, and `price_changes` = `base_price_changes(old, bases)` + `price_changes(after, complaints)`.

**Base price is immutable outside the game:** the `/inventory` page shows base price and ceiling read-only (no `base_*` inputs); base only changes via the EOD price-check screen. The Add-item form still takes a base for a new product. `logic.base_price_changes(products, bases)` emits a price change when a base moved AND `price_for(new_base) != sell_price`, reason `base X → Y`. `logic.price_status(p)` shared by `/inventory` and the price-check screen.

**Thursday inflation alert (v0.0.14):** dashboard + inventory banner when the next day to open is a Thursday; Start Day Report popup repeats it; EOD step 4 price-check warns when the day being closed was a Thursday (`weekday == 3`). The actual price-change rows come from entering the new base prices in EOD step 4 (`base_price_changes`).

**Start Day Report (dashboard card + `:target` popup, no JS):** dashboard shows a clickable card "Start day report — N price changes" (pending count). Popup lists Item / From / To / Why / Done, ordered pending-first then newest day first (`store.list_price_changes(pending_first=True)`), with a Mark done button (`POST /price-changes/done`). Adding new items also creates price changes (reason "new item", old — → suggested sell) and shows a notice banner on `/inventory` with Go to list (dashboard popup) and Mark done buttons.

**Dashboard re-imagined 2026-12-18** (user: summary only, no per-item table — details live on `/stock` and `/prices`):
- header: last closed day + weekday, next day ready to open
- 6 cards: stock value, potential revenue, potential profit, stock orders, days closed, Start day report (clickable)
- `.split` 2-col: **Inventory** (units in store, on shelves x/capacity + %, in storage, overflow, sold out items, overpriced items; header links to /stock) and **Finances** (last day income/costs/balance, customers, all-time income/costs/balance; header links to /days)
- `.split` 2-col: **Last closed day sales** (units sold total + top 3 sellers) and **Needs attention** (sold out / under 1 case in storage / overpriced per item, plus ONE aggregated overflow row; header links to /prices)
- `f1_cost()` helper deleted (unused).
Price rule in `logic.price_change(p, not_found, too_expensive)`:
- `too_expensive > 0` → step **down** one $0.50 grid step (min $0.50)
- `not_found > 0` → step **up** one grid step, capped at `logic.grid_ceiling(base)` = floor((2·base−0.01)/$0.50)·$0.50
- both > 0 → conflict → no change
- reason string stored e.g. "5 not found" / "3 too expensive"
Suggestion only — does NOT write `products.sell_price` (user sets prices in game with the pricing gun, then on `/prices`).
User also said: consistently sold out → *increase the truck order somehow* (not implemented; ask before doing).
Future: the "Last Year/Quarter/Month/Week, same weekday price vs sales" windows are NOT built yet (user agreed on same-weekday lookbacks: 7/28/28-ish… confirmed "we can do that").

**Truck-order formula (`logic.py`), verified against all 6 of the user's doc rows:**
- `cases_needed(p) = ceil(max(0, (cap + qpc) − total) / qpc)`, `total = on_shelf + in_storage + overflow`
- `settle(p, cases)`: `floor = min(cap, total+cases·qpc)`, `storage = whole cases of remainder`, `overflow = loose remainder`
- Goal: full shelves, ≥1 case in storage, zero overflow (overflow = unavoidable residue).
- `logic.order_cases(p)` now delegates to `cases_needed` (used by `/stock`).

**Report fields (Day model + `days` table, migrated by `_migrate`):** customers, weekday, not_found, too_expensive, times_robbed, filthiness (ints); robber_loss, bought_cost, rent, electricity, wages, other_costs (money, stored as positive magnitudes; input may be signed). `day_counts` also has `base_price`, `sell_price` (snapshot at close; written but not read yet — kept for the future day-of-week price/sales comparisons). New tables: `not_found(day_number, sku, qty)`, `too_expensive(day_number, sku, qty)` (per-item lists from screen 3; `store.save_complaints/list_not_found/list_too_expensive`), `price_changes(day_number, sku, old_price, new_price, reason)`. `days.not_found` / `days.too_expensive` kept as derived day totals (sums of the two tables). `franchise_level` / `franchise_experience` were dropped 2026-12-18 (model, table + DB columns via `ALTER TABLE … DROP COLUMN`). `Day.revenue` = income; `Day.expenses` = `Day.total_costs` = sum of all six cost fields; `Day.balance` = revenue − total_costs. Checked: doc's 377 − 3152.40 = **−2775.40** ✓.

**DB was fully reset 2026-12-18** (backup `~/.meks-apps/supermarket-together/main.db.day1-backup`): days/day_counts/orders cleared; products = day-1 start (pasta 30/30/0, water 72/18/0, honey 40/20/0, rice 48/42/0, salt 203/47/0, sugar 65/55/0); `openings(1)` saved = that same snapshot; `honey_cereals.max_full_shelf` set 40 → **48** (half 24) because doc step 3 shows honey floor 48.

**User closed day 1 through the wizard before the board-complaints screen existed** — user confirmed nothing is missing: day 1 had **0 too-expensive and 0 not-found** by reality, so no price changes is correct. Live DB: `days` day 1 (rev 377, expenses 3152.40, customers 50, bought 1052.40, other 2100, weekday 0 = Mon, not_found/too_expensive 0), day_counts day 1 + day 2 openings, 6 orders ($319.50 total), products = doc's after-counts (honey 48/20/9, pasta 30/30/2, rice 48/30/10, salt 203/50/19, sugar 65/40/20, water 72/30/19). Day-1 `day_counts.base_price/sell_price` were 0.0 (columns added after that close) and were backfilled from `products` on 2026-12-18. No reset needed.
- **Stock purchases are tracked as their own order line, NOT in Expenses** (user chose this).
- "Adaptation" from foot traffic = sold derived from count snapshots vs customers per day. No receipts exist in game.

## Inventory page (merged Stock + Prices, 2026-12-18)
`/inventory` — one editable table, one Save: on_shelf, in_storage, overflow, **max_full_shelf (`cap_*`)**, **max_half_shelf (`half_*`)**, base_price, sell_price; read-only columns free space, order cases, ceiling, profit, margin, status. Buttons: Save, Auto-price all (`/inventory/auto`).
Below it an **Add items** form (`/inventory/add`) — **multiple rows at once** (default 3). Fields per row (v0.0.10): `name_i`, `base_price_i` (Price/Unit), `case_price_i` (blank → unit × qty), `qty_per_case_i`, `storage_i` (Dry/Refrigerated/Frozen select). Capacity and counts are NOT asked (unknown until the next EOD): `max_full_shelf`/`max_half_shelf` stay `None`, counts 0.
"+ 3 more rows" is a submit button (`POST /inventory/more-rows`) that preserves typed values — drafts are rebuilt from the form via `_draft_from_form`/`_draft_indices` and re-rendered (max 15 rows). The truck-order popup was removed in v0.0.10. There are no SKUs in the game: `sku` is derived from the name (`routes.slug_for`: lowercase, spaces→underscores) and only used internally. `sell_price = price_for(base)`, ceiling = 2×base−0.01, category `basic`, storage `d`.
POST renders `/inventory` with the **"Right now — truck order" popup open** (`new_items=new_products`): per new item inputs `cases_`, `floor_`, `storage_`, `overflow_`; submit posts to `POST /inventory/truck`, which sets counts and `max_full_shelf = floor` (a filled floor is the shelf capacity), `max_half_shelf = cap // 2`. Blank-name rows are skipped; duplicate names flash and are skipped. `store.add_products()` inserts all and re-exports `inventory.json` once.
**Capacity is captured at EOD step 1**: `eod_count.html` has a `Max shelf` input per item (`cap_{sku}`, blank = unknown). `_counts_from_form` reads it and sets `max_full_shelf` + `max_half_shelf = cap // 2`. The cap is carried through every later wizard step as hidden `cap_`/`after_cap_` inputs (`truck_order` lines include `cap`).
New products sort after the six known SKUs (see `PRODUCT_ORDER`).
CSS: `table.wide` is `table-layout: fixed` with a 180px first (Item) column so names no longer slide under On shelf; every cell `white-space: nowrap`.

## Verify commands
```bash
cd .../supermarket-together
.venv/bin/python -m src.main                 # → http://127.0.0.1:5000 (debug+reloader)
.venv/bin/python -c "from src.web import create_app; c=create_app().test_client(); print([(p,c.get(p).status_code) for p in ['/','/stock','/prices','/days','/yearly','/eod']])"
```
A server was left running detached: log `/tmp/supermarket_together.log`. May or may not still be alive in a new session — check `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5000/` before restarting.

## Known gaps / next steps
- **Future: shelf type per item** (user, 2026-12-18) — as new items unlock that go on **half product shelves**, we'll need to track whether an item sits on a full or half product shelf. Likely a `shelf_type: full|half` field on Product (or derive from `max_half_shelf` once used). Not built; only `max_full_shelf` is used today.
- Day 1 opening snapshot now exists (saved in the 2026-12-18 reset), so Dashboard "Sold" works for day 1.
- Water Bottle 1-vs-2 cases: **closed** — user said their own math was wrong; day 2 starts from accurate counts. No action.
- **`keep_cases` streak rule (deferred 2026-12-18)**: user proposed raising the per-item cases-to-keep when an item is on the not-found list several days in a row (bump `keep_cases` +1, reset streak on a clean day, drop back via the no-overflow rule). User then said: stop the math back-and-forth, **go with what we have for now** and adjust along the way. Not built — do not build unless asked.
- `year` is computed from `day_number // days_per_year` — game year length not confirmed (currently 365 in config).
- No `counts`/`ledger` per-item ledger table; Day revenue/expenses are single totals.
- `orders` aren't shown on a page yet — only the Dashboard aggregate card (`order_total`).
- Dead code removed 2026-12-18: `logic.restock_from_storage`, `logic.sold_between`, `store.add_product`, `store.save_product`, `store.delete_day`, `store.list_day_prices`, `store.list_complaints`, `routes._fmt`, `routes.f1_cost`, the unused `prev_counts` in `yearly`. Left: `paths.AppConfig` Qt fields (`theme`, `window_width`, `window_height`).

## Session history (condensed)
1. Read 3 OCR'd inventory screenshots; only added `name` fields.
2. Re-categorized to dry/refrigerated/frozen → reverted to flat + per-item `storage` flag (d/r/f).
3. Added `max_full_shelf` / `max_half_shelf` (user filled manually), `sell_price`, `on_shelf`, `in_storage`, `overflow`.
4. Built PySide6+Fluent app (stripped later once user asked for Flask).
5. Wrote `fixtures.json`; computed fresh-start plan and reconciled the $600 storage-shelf gap.
6. Converted to Flask; added customers, yearly page; added EOD 3-step flow + `orders` table.
7. Every smoke test was reverted afterwards — DB/JSON are at user's real state.

## User preferences
- No comments in code. No god files. Separate UI / logic / data.
- Don't over-engineer; user is cost-sensitive about API usage.
- Confirm before proceeding on design decisions; they walk through the game step by step.
