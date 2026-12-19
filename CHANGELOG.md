# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning starts at `0.0.1` and steps by `0.0.1`.

## [0.0.31] - 2026-12-19

### Changed
- **`shelf_type` now drives the shelf capacity math.** `Product.shelf_cap` =
  `max_half_shelf` when `shelf_type == 'half'` (falls back to `max_full_shelf // 2`),
  otherwise `max_full_shelf`. `par_units`, `settle`, `keep_cases_for` and the
  dashboard capacity all use it, so flipping an item to half on the Inventory
  page changes its par and its truck order.
- Saving a product with a blank half-shelf capacity derives it as
  `max_full_shelf // 2`.

## [0.0.30] - 2026-12-19

### Fixed
- **Inflation banner no longer nags after the report is filed.**
  `routes._inflation_pending(day)` = `is_inflation_day(day)` and no
  `inflation_reports` row for that day yet. Day 4 (Thursday) already has
  report id 1, so the dashboard/inventory banners are gone; the next Thursday
  (day 11) still shows it.

## [0.0.29] - 2026-12-19

### Fixed
- **Inflation is cumulative, not a surge.** v0.0.28 assumed Thursday base prices
  came back down and added a Revert — wrong. Bases stay at the inflated values
  and each Thursday stacks on the last. Revert route/button and the `Base now`
  column removed; banner copy back to "never come back down".

### Changed
- **The Thursday report asks for every item.** `/reports/new` now defaults to
  the whole catalogue (26 rows; category tabs basic 6 / dairy 6 / soda 14)
  instead of the six basic items. Inflation banners on the dashboard, inventory
  page and EOD step 5 link straight to it.

### Data
- The 6 basic bases restored to the inflated values; 26 pending price changes.

## [0.0.28] - 2026-12-19

### Fixed
- **Thursday surge pricing is temporary.** The game returns base prices to
  their pre-surge values after the day; the app claimed they "never come back
  down". Copy in `dashboard.html`, `eod_report.html`, `inventory.html` and
  `reports.html` corrected.
- `POST /reports/<id>/revert` (button on `/reports`) sets a report's items back
  to `inflation_items.old_base`. `/reports` now shows a **Base now** column.

### Added
- **`products.priced`** — a brand-new item stays on the price-change list
  (reason `new item`) until "Mark done" applies its price, even when its
  sell price already equals the suggestion.

### Data
- Reverted the 6 basic bases to `old_base`; the 7 new drinks flagged `priced=0`
  → 26 pending price changes at day 4.

## [0.0.27] - 2026-12-19

### Fixed
- **"Mark done" now actually resets the prices.** It applies every pending
  price change to `products.sell_price` (and re-exports `inventory.json`)
  before marking the rows done — previously it only flipped `done` and left
  the sell prices untouched.
- **The pending list can no longer be emptied while prices are still wrong.**
  `routes._pending_changes(products)` builds the list from the products
  themselves (`sell_price` ≠ `price_for(base_price)`), using the stored
  row for the `Why` text when it still matches, so a "Mark done" press (or a
  missed seed) can't hide an item.
- Restored the 19 pending day-4 rows (the 6 basics, 6 dairy, 7 old sodas).

## [0.0.26] - 2026-12-19

### Changed
- **"Right now — truck order" popup is a suggestion again, not an input
  screen.** Adding items re-renders the page with the popup open showing
  Item / Cases / Units / Cost and the order total, straight from
  `logic.truck_order(new_products)`. `POST /inventory/truck` (cases / floor /
  storage / overflow inputs) removed.
- New items have no `max_full_shelf` yet, so par = `keep_cases × qty_per_case`
  = one case — each new item gets **base 1 case** and catches up on its own
  once the shelf capacity is known.

### Data
- 13 pending price changes seeded at day 4: the 6 basic items at their
  suggestions and the 7 new soda drinks as `new item`.

## [0.0.25] - 2026-12-19

### Added
- **`keep_cases` per product** — the backstock the truck order aims for on top
  of a full shelf. Column on the Inventory table (`keep_{sku}`), saved with the
  rest of the row. New products start at 1.
- **Auto keep cases** button (`POST /inventory/keep-auto`) — sets
  `keep_cases` from average daily sales: `ceil(avg_units × COVER_DAYS / qpc)`,
  clamped to 1 … `ceil(max_full_shelf / qpc)`.

### Changed
- **Truck order aims at par, not a hardcoded case.**
  `logic.par_units(p) = max_full_shelf + keep_cases × qty_per_case`;
  `cases_needed(p) = ceil(max(0, par − total) / qpc)` (was `cap + 1 case`).
  The order only needs the product's *total* on hand, so the floor/storage/
  overflow split no longer has to be exact.
- EOD step 3 shows Total / Keep / Par per item alongside Counted (f/s/o).
- `logic.COVER_DAYS = 2` (1 day lead + 1 day safety).
- Migration adds `products.keep_cases` (ALTER, default 1).

## [0.0.24] - 2026-12-19

### Changed
- **Closing a day re-evaluates every item**, not just the ones whose base moved.
  `logic.price_changes(products, complaints, old_bases)` now compares each
  `sell_price` against `logic.target_for(p, not_found, too_expensive)` — the
  regular (non-surge) suggestion — so anything priced off the current formula
  lands on the price-change list when the EOD is confirmed.
- Complaint adjustments are applied **to the suggestion**, not to the stale
  sell price (`too expensive` → suggestion − $0.50, `not found` → suggestion
  + $0.50 capped at the ceiling, both → plain suggestion).
- Price-change rows for the closing day are rewritten from scratch, so a
  previously `done` row comes back as **not completed** whenever the price is
  still wrong.
- `logic.base_price_changes()` removed — subsumed by the above (base moves show
  up with reason `base X → Y`).

## [0.0.23] - 2026-12-19

### Changed
- **$0.50 grid rule removed.** `price_for(base)` is now the exact target
  (base × (1 + markup), capped at 2×base − $0.01), rounded to cents — no
  snapping down to the grid.
- The `OFF MARK` status is gone (`price_status` is now `OK` / `TOO HIGH`);
  `logic.on_mark()`, `logic.grid_ceiling()`, `logic.STEP` removed
  (`ceiling_for()` added).
- Complaint-based adjustment still steps by $0.50 (`logic.ADJUST`), now with no
  grid cap — capped only by the 2× ceiling.

## [0.0.22] - 2026-12-19

### Added
- **Reports** nav tab (`/reports`): read-only list of Thursday price-inflation
  reports (item, old base, new base, computed new sell), newest first.
- **New report** screen (`/reports/new`): category tabs (basic / dairy / soda),
  per-item current base (read-only) + inflated price input, 6 default entries
  (the six basic items), "+ new entry" adds a row without resetting the form
  and autofocuses it (no scroll jump).
- Tables `inflation_reports` + `inflation_items`; `store.save_inflation_report`,
  `store.list_inflation_reports`.

### Changed
- Saving an inflation report updates the items' `base_price`, records the
  report, and creates **price-change notifications** (old sell → `price_for(new
  base)`, reason "thu inflation base X → Y") so the dashboard widget and the
  inventory banner pick them up.

## [0.0.21] - 2026-12-19

### Added
- **Soda Products** sub-tab (category `soda`); inventory sub-tabs now filter by
  category (dry = basic, dairy, soda, frozen = storage `f`, furniture).
- New items added on a tab inherit that tab's category; the add-item type
  default follows the tab (dry/dairy/soda → d/r/d, frozen → f).

### Changed
- Soda display order (all screens): Cola Pack, Soda Pack, Decaf Soda Pack,
  Soda Bottle, Cola Bottle, Sugar Free Soda Bottle, Premium Soda
  (`PRODUCT_ORDER` extended).
- DB categories: Milk Brick → `dairy`; the 7 drinks → `soda`
  (packs dry, bottles fridge as stored).

## [0.0.20] - 2026-12-19

### Added
- **Inventory sub-tabs**: Dry Products / Dairy Products / Frozen Products /
  Furniture (`/inventory?tab=dry|dairy|frozen|furniture`). Product tabs filter
  the table by `storage`; new-item rows default to the active tab's type.
- **Furniture tab** + `furniture` table (sku, name, price, kwh, count) seeded
  from the Essential Furniture screenshots; editable price + owned count and a
  furniture total (`POST /inventory/furniture`, `store.seed_furniture()` on
  app start, `list_furniture()`, `save_furniture()`).

### Changed
- Start Day Report popup lists **only pending** price changes (done ones are
  no longer carried in the list); the Done column is gone — the card count and
  the inventory banner count the pending changes.
- "+ add row" autofocuses the new row's name field so the browser scrolls to
  it instead of jumping back to the top.

## [0.0.19] - 2026-12-19

### Added
- Inventory table: **Category** is now a free-text input (`cat_{sku}`) and
  **Type** is a dry / fridge / frozen select (`storage_{sku}`) — both editable
  and saved with the rest of the row.
- The in-storage count input was renamed to `in_storage_{sku}` to free up
  `storage_{sku}` for the type select.

## [0.0.18] - 2026-12-19

### Added
- **Shelf** column on the inventory table: a full / half select per item
  (product field `shelf_type`, default `full`, persisted in the DB + exported to
  `inventory.json`). Also available on the add-item rows.

## [0.0.17] - 2026-12-19

### Changed
- Inventory table: removed the **Free** and **Order** columns, added a **Type**
  column showing dry / fridge / frozen (from the product's storage flag).
- Removed the now-unused `logic.order_cases()`.

## [0.0.16] - 2026-12-19

### Changed
- EOD wizard reordered to the real in-game sequence (five screens):
  1. replenishment counts (`/eod`) → 2. board complaints (`/eod/board`) →
  3. truck order (`/eod/order`) → 4. **inventory after truck order**
  (`/eod/after`, new screen with the post-restock counts) → 5. rest of report
  (`/eod/report`).
- Price check is now a section at the top of the report screen (its own
  `/eod/prices` screen is gone).
- The truck-order screen no longer carries the after-restock counts; it only
  lists the suggested cases/cost.

## [0.0.15] - 2026-12-19

### Changed
- EOD step 1 keeps only **On shelf / In storage / Overflow** — the Max shelf
  (capacity) column and the hidden `cap_` / `after_cap_` fields through the
  wizard were removed; capacity is edited on the inventory page only.

## [0.0.14] - 2026-12-19

### Added
- Thursday inflation alert: `logic.is_inflation_day(day_number)` (`day % 7 == 4`,
  the game inflates base prices every Thursday at 08:00 and never down).
  The dashboard and the inventory page warn when the day about to open is a
  Thursday, the Start Day Report popup repeats it, and EOD step 4 (price
  check) shows the warning when the day being closed was a Thursday.

### Changed
- Day-1 price changes marked done for the 6 basic items; the 6 new items
  (3 cheeses, 2 yogurts, milk brick) left pending so the widget lists them.

### Notes (game mechanics, from user screenshots)
- 55 inflation tiers, all start at 1.00; each Thursday a growing prefix gets a
  random increment `U(0.05, 0.15) + U(0.04, 0.08) = day/40`, rounded to 2dp.
- Prefix expands ~3-4 tiers/week; all 55 hit from day 109 (week 16).
- Selling prices do not auto-update — reprice manually before opening.

## [0.0.13] - 2026-12-18

### Added
- Adding new items creates a **price change notification** (`reason = "new item"`,
  old → suggested sell price).
- Inventory page notice banner while price changes are pending with two
  buttons: **Go to list** (opens the dashboard price-changes popup) and
  **Mark done**.
- `price_changes.done` flag (migrated), `store.add_price_changes()`,
  `store.mark_price_changes_done()`, `POST /price-changes/done`.
- Price-change popup and the dashboard card show pending vs done, pending
  items first and newest first.

## [0.0.12] - 2026-12-18

### Added
- New **dairy** category: Emmental Cheese, Gruyere Cheese, Skimmed Cheese,
  Fruit Yogurt, Vanilla Yogurt (refrigerated, `r`). Milk Brick stays basic/dry.

### Changed
- Product display order now covers all 12 items: the 6 basic items, then the
  five dairy items, then Milk Brick.
- Inventory table's `Cat` column shows the product category (`basic` /
  `dairy`) instead of the storage flag.
- Product names "Fruit Yogurt" / "Vanilla Yogurt" (was "Yoghurt").
- Counts and shelf capacities filled in for the 11 new-market items; floor
  equals `max_full_shelf` (half = floor // 2); Vanilla Yogurt left at unknown.

## [0.0.11] - 2026-12-18

### Added
- "Right now — truck order" popup is back as an input screen after adding
  items: per new item, enter cases bought, floor, storage and overflow
  (`POST /inventory/truck`). A filled floor sets the item's shelf capacity
  (`max_full_shelf = floor`, `max_half_shelf = floor // 2`).

### Changed
- "+ 3 more rows" is now "+ add row" and adds a single row while preserving
  everything already typed.

## [0.0.10] - 2026-12-18

### Added
- **Category** select on each add-item row (Dry / Refrigerated / Frozen) —
  stored as the product's `storage` flag.
- `Cat` column on the inventory table showing each item's category.

### Changed
- "+ 3 more rows" is now a form submit (`POST /inventory/more-rows`) that
  keeps everything already typed in the add-item rows instead of resetting
  them.
- Emmental Cheese, Gruyere Cheese, Skimmed Cheese, Fruit Yoghurt and Vanilla
  Yoghurt registered as refrigerated (`r`) in the database.
- New items no longer redirect through the truck-order popup.

### Removed
- "Right now — truck order" popup after adding items.

## [0.0.9] - 2026-12-18

### Added
- **Max shelf** column on EOD step 1 so shelf capacity (and half = half of
  full) is recorded for items added since the last close.

### Changed
- Add-items form now takes only **item name, price/unit, price/case and
  qty/case** — capacity and counts aren't known until the next EOD, so they
  default to unknown/zero and get filled in at the next close.
- Truck-order popup shows "—" for the after counts of items whose capacity is
  still unknown, with a note that they get one case each until the next EOD.
- Shelf capacity is now carried through the EOD wizard with the counts.

## [0.0.8] - 2026-12-18

### Added
- Multi-row "Add items" form on `/inventory` (up to 12 rows, "+ 3 more" link)
  with item name, price/unit, price/case, qty/case, max full shelf, max half
  shelf (defaults to half of full), and floor / storage / overflow counts.
- "Right now — truck order" popup after adding items: case counts, units, cost
  and resulting floor / storage / overflow per new item.

### Changed
- Days tab is read-only history (removed the leftover end-of-day form, which
  duplicated the EOD wizard without the report fields); days are closed only
  through `/eod`.
- Inventory table: fixed layout with a 180px item column so long names no
  longer overlap the next column; all cells nowrap.
- Base price and price ceiling are read-only on the inventory page — base only
  changes through the EOD price check (the game changes it).
- EOD wizard step 4 is a price check screen (`/eod/prices`): per-item base
  price input, read-only ceiling, sell now, suggested price and status.
- Truck order target: `cases = ceil(max(0, (cap + qty_per_case) − total) / qty)`.

### Removed
- Dead code: `restock_from_storage`, `sold_between`, `store.add_product`,
  `store.save_product`, `store.delete_day`, `store.list_day_prices`,
  `store.list_complaints`, `routes._fmt`, `routes.f1_cost`, unused
  `prev_counts` in the yearly view.

### Infrastructure
- Public GitHub repository with `main` and `dev` branches.
- Added README.md, CHANGELOG.md, LICENSE (MIT), .gitignore.

## [0.0.7] - 2026-12-18

### Added
- Inventory page merges Stock and Prices into a single editable table.
- Add-item form with name, base price, case quantity and shelf capacities;
  case price, sell price and ceiling are computed automatically (no SKUs in
  the game — the internal key is derived from the item name).

### Changed
- Dashboard reimagined as a summary only (no per-item inventory table):
  cards, inventory and finance panels, last day sales, needs-attention list,
  Start Day Report card with popup.

## [0.0.6] - 2026-12-18

### Added
- Start Day Report: dashboard card and popup listing price changes for the
  next day (item, from → to, why) generated when a day closes.
- `price_changes` table; per-item `not_found` and `too_expensive` complaint
  tables populated on EOD step 3.
- Weekday select on EOD step 1 (Mon–Sun, prefilled from the last closed day).
- Report fields now include the per-item board complaint lists; franchise
  level and experience fields removed.

### Changed
- EOD wizard grew to four screens: replenishment → truck order → board
  complaints → report.
- Cleared the old day-1 draft and started the day-1 close from accurate
  starting counts.

## [0.0.5] - 2026-12-18

### Added
- Truck order per the documented process: full shelf, at least one case in
  storage, overflow only as unavoidable remainder.
- `settle()` — floor = min(cap, total), storage = whole cases of the
  remainder, overflow = loose remainder.
- EOD restock counts screen collects floor / storage / overflow after the
  truck order.

### Changed
- Products display in a fixed order (pasta, water, cereal, rice, salt, sugar).

## [0.0.4] - 2026-12-18

### Added
- EOD wizard three-step flow: replenishment counts → truck order → report.
- `orders` table; stock rolled forward after day close.

## [0.0.3] - 2026-12-18

### Added
- Flask conversion: dashboard, stock, prices, days, yearly pages.
- Customers and yearly summaries; EOD flow with truck order.

## [0.0.2] - 2026-12-18

### Added
- Product data for the six starting items; `inventory.json` seed/export;
  pricing rule (markup by base price, 2× base ceiling, $0.50 grid);
  `fixtures.json` with fixture prices; PySide6 desktop app.

## [0.0.1] - 2026-12-18

### Added
- Initial project setup: product model, pricing logic, starting inventory
  data read from in-game screenshots.
