from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import store
from ..logic import (
    INFLATION_WEEKDAY,
    WEEKDAYS,
    expected_revenue,
    is_inflation_day,
    keep_cases_for,
    price_changes,
    price_for,
    price_status,
    settle,
    stock_value,
    truck_order,
    year_for,
)
from ..models import Day, Product
from ..paths import load_config

bp = Blueprint("main", __name__)


def _pending_changes(products):
    latest = {}
    for c in store.list_price_changes():
        if c["done"]:
            continue
        cur = latest.get(c["sku"])
        if cur is None or c["day_number"] > cur["day_number"]:
            latest[c["sku"]] = c
    out = []
    for p in products:
        target = price_for(p.base_price)
        off = abs(target - p.sell_price) > 1e-9
        if not off and p.priced:
            continue
        row = latest.get(p.sku)
        if row and (not off or abs(row["new_price"] - target) < 1e-9):
            out.append({**row, "old_price": p.sell_price})
        elif off:
            out.append({
                "day_number": 0,
                "sku": p.sku,
                "old_price": p.sell_price,
                "new_price": target,
                "reason": "suggested price",
                "done": False,
            })
        else:
            out.append({
                "day_number": 0,
                "sku": p.sku,
                "old_price": 0.0,
                "new_price": target,
                "reason": "new item",
                "done": False,
            })
    return out


@bp.get("/")
def dashboard():
    products = store.list_products()
    days = store.list_days()
    latest = days[0] if days else None
    next_number = latest.day_number + 1 if latest else 1
    next_weekday = (latest.weekday + 1) % 7 if latest else 0

    sold = store.day_sales(latest.day_number) if latest else {}
    names = {p.sku: p.name for p in products}
    top_sold = sorted(
        ((names.get(sku, sku), qty) for sku, qty in sold.items() if qty),
        key=lambda kv: kv[1],
        reverse=True,
    )[:3]

    stock = stock_value(products)
    revenue = expected_revenue(products)
    orders = store.list_orders()
    changes = _pending_changes(products)

    capacity = sum(p.max_full_shelf or 0 for p in products)
    on_shelf = sum(p.on_shelf for p in products)
    attention = []
    for p in products:
        if p.total == 0:
            attention.append((p.name, "sold out", "bad"))
        elif p.in_storage < p.qty_per_case:
            attention.append((p.name, "under one case in storage", "warn"))
        if p.overpriced:
            attention.append((p.name, "price at or above 2× base", "bad"))
    overflow_items = [p for p in products if p.overflow]
    if overflow_items:
        attention.append(
            (
                "Overflow",
                f"{sum(p.overflow for p in overflow_items)} units on the floor "
                f"across {len(overflow_items)} item{'s' if len(overflow_items) != 1 else ''}",
                "warn",
            )
        )

    return render_template(
        "dashboard.html",
        latest=latest,
        next_number=next_number,
        next_weekday=next_weekday,
        weekdays=WEEKDAYS,
        inflation_day=is_inflation_day(next_number),
        inflation_label=WEEKDAYS[INFLATION_WEEKDAY],
        top_sold=top_sold,
        total_sold=sum(sold.values()),
        stock=stock,
        revenue=revenue,
        profit=round(revenue - stock, 2),
        order_total=round(sum(o["cost"] for o in orders), 2),
        changes=changes,
        pending_changes=len(changes),
        names=names,
        days_closed=len(days),
        capacity=capacity,
        on_shelf=on_shelf,
        fill_pct=round(on_shelf / capacity * 100) if capacity else 0,
        in_storage=sum(p.in_storage for p in products),
        overflow=sum(p.overflow for p in products),
        total_units=sum(p.total for p in products),
        sold_out=sum(1 for p in products if p.total == 0),
        overpriced=sum(1 for p in products if p.overpriced),
        all_revenue=round(sum(d.revenue for d in days), 2),
        all_costs=round(sum(d.expenses for d in days), 2),
        attention=attention,
    )


TABS = (
    ("dry", "Dry Products", "basic"),
    ("dairy", "Dairy Products", "dairy"),
    ("soda", "Soda Products", "soda"),
    ("frozen", "Frozen Products", "frozen"),
    ("furniture", "Furniture", None),
)
TAB_CATEGORY = {key: cat for key, _, cat in TABS}
TAB_DEFAULT_STORAGE = {"dry": "d", "dairy": "r", "soda": "d", "frozen": "f"}


def _inventory_rows(tab=None):
    category = TAB_CATEGORY.get(tab)
    rows = []
    for p in store.list_products():
        if tab == "frozen":
            if p.storage != "f":
                continue
        elif category and p.category != category:
            continue
        rows.append(
            {
                "p": p,
                "margin": round((p.sell_price - p.base_price) / p.base_price * 100)
                if p.base_price
                else 0,
                "status": price_status(p),
            }
        )
    return rows


ADD_ROW_DEFAULT = 3
ADD_ROW_MAX = 15


def _draft_from_form(form, i):
    return {
        "name": form.get(f"name_{i}") or "",
        "base_price": form.get(f"base_price_{i}") or "",
        "case_price": form.get(f"case_price_{i}") or "",
        "qty_per_case": form.get(f"qty_per_case_{i}") or "",
        "storage": form.get(f"storage_{i}") or "d",
        "shelf_type": form.get(f"shelf_type_{i}") or "full",
    }


def _draft_indices(form):
    return sorted(
        int(k.split("_")[-1])
        for k in form
        if k.startswith("name_") and k.split("_")[-1].isdigit()
    )


def _render_inventory(
    drafts, order_lines=None, tab="dry", focus_index=None, scroll=None
):
    pending = _pending_changes(store.list_products())
    days = store.list_days()
    next_number = max((d.day_number for d in days), default=0) + 1
    furniture = store.list_furniture() if tab == "furniture" else []
    return render_template(
        "inventory.html",
        tabs=TABS,
        tab=tab,
        rows=_inventory_rows(tab),
        furniture=furniture,
        furniture_total=round(
            sum(f["price"] * f["count"] for f in furniture), 2
        ),
        drafts=drafts,
        order_lines=order_lines or [],
        order_total=round(sum(l["cost"] for l in order_lines or []), 2),
        focus_index=focus_index,
        scroll=scroll,
        pending_changes=len(pending),
        inflation_day=is_inflation_day(next_number),
        inflation_label=WEEKDAYS[INFLATION_WEEKDAY],
    )


def _blank_drafts(count: int = ADD_ROW_DEFAULT):
    return [_draft_from_form({}, 0) for _ in range(count)]


def _tab_arg(default="dry"):
    tab = request.args.get("tab") or request.form.get("tab") or default
    return tab if tab in TAB_CATEGORY else default


@bp.get("/inventory")
def inventory():
    try:
        count = int(request.args.get("rows") or ADD_ROW_DEFAULT)
    except ValueError:
        count = ADD_ROW_DEFAULT
    tab = _tab_arg()
    drafts = _blank_drafts(max(1, min(count, ADD_ROW_MAX)))
    for d in drafts:
        d["storage"] = TAB_DEFAULT_STORAGE.get(tab, "d")
    return _render_inventory(drafts, tab=tab)


@bp.post("/inventory/more-rows")
def inventory_more_rows():
    form = request.form
    tab = _tab_arg()
    drafts = [_draft_from_form(form, i) for i in _draft_indices(form)]
    focus = None
    if len(drafts) < ADD_ROW_MAX:
        new = _draft_from_form({}, 0)
        new["storage"] = TAB_DEFAULT_STORAGE.get(tab, "d")
        drafts.append(new)
        focus = len(drafts) - 1
    return _render_inventory(drafts, tab=tab, focus_index=focus)


@bp.post("/inventory")
def inventory_save():
    products = store.list_products()
    try:
        updated = [
            p.model_copy(
                update={
                    "category": (request.form.get(f"cat_{p.sku}") or p.category).strip()
                    or p.category,
                    "storage": request.form.get(f"storage_{p.sku}") or p.storage,
                    "on_shelf": int(request.form[f"shelf_{p.sku}"]),
                    "in_storage": int(request.form[f"in_storage_{p.sku}"]),
                    "sell_price": float(request.form[f"sell_{p.sku}"]),
                    "max_full_shelf": int(request.form[f"cap_{p.sku}"] or 0) or None,
                    "max_half_shelf": int(request.form[f"half_{p.sku}"] or 0) or None,
                    "keep_cases": max(1, int(request.form.get(f"keep_{p.sku}") or 1)),
                    "shelf_type": request.form.get(f"type_{p.sku}") or p.shelf_type,
                }
            )
            for p in products
        ]
    except (KeyError, ValueError):
        flash("Counts must be whole numbers and prices must be numbers", "error")
        return redirect(url_for("main.inventory", tab=_tab_arg()))
    store.save_products(updated)
    flash("Inventory updated", "ok")
    return redirect(url_for("main.inventory", tab=_tab_arg()))


def slug_for(name: str) -> str:
    return "_".join(name.strip().lower().split())


@bp.post("/inventory/add")
def inventory_add():
    form = request.form
    existing = {p.sku for p in store.list_products()}
    new_products = []
    for i in _draft_indices(form):
        name = (form.get(f"name_{i}") or "").strip()
        if not name:
            continue
        sku = slug_for(name)
        if sku in existing:
            flash(f"{name} is already on the list", "error")
            continue
        try:
            base_price = float(form.get(f"base_price_{i}") or 0)
            qty_per_case = int(form.get(f"qty_per_case_{i}") or 1)
            case_price = float(form.get(f"case_price_{i}") or 0) or round(
                base_price * qty_per_case, 2
            )
        except ValueError:
            flash(f"Numbers for {name} must be numbers", "error")
            continue
        existing.add(sku)
        new_products.append(
            Product(
                sku=sku,
                name=name,
                category=TAB_CATEGORY.get(_tab_arg()) or "basic",
                storage=form.get(f"storage_{i}") or "d",
                shelf_type=form.get(f"shelf_type_{i}") or "full",
                base_price=base_price,
                case_price=case_price,
                qty_per_case=qty_per_case,
                sell_price=price_for(base_price),
                priced=False,
            )
        )

    if not new_products:
        flash("Nothing to add", "error")
        return redirect(url_for("main.inventory", tab=_tab_arg()))

    store.add_products(new_products)
    days = store.list_days()
    current_day = max((d.day_number for d in days), default=0)
    store.add_price_changes(
        current_day,
        [
            {
                "sku": p.sku,
                "old_price": 0.0,
                "new_price": p.sell_price,
                "reason": "new item",
            }
            for p in new_products
        ],
    )
    flash(f"{len(new_products)} item(s) added", "ok")
    tab = _tab_arg()
    drafts = _blank_drafts()
    for d in drafts:
        d["storage"] = TAB_DEFAULT_STORAGE.get(tab, "d")
    return _render_inventory(drafts, order_lines=truck_order(new_products), tab=tab)


@bp.post("/price-changes/done")
def price_changes_done():
    products = {p.sku: p for p in store.list_products()}
    changes = _pending_changes(list(products.values()))
    updated = [
        products[c["sku"]].model_copy(
            update={"sell_price": c["new_price"], "priced": True}
        )
        for c in changes
        if c["sku"] in products
    ]
    if updated:
        store.save_products(updated)
    n = store.mark_price_changes_done()
    flash(f"{len(updated)} price(s) applied, {n} marked done", "ok")
    return redirect(url_for("main.dashboard"))


@bp.post("/inventory/auto")
def inventory_auto_price():
    products = store.list_products()
    store.save_products(
        [
            p.model_copy(update={"sell_price": price_for(p.base_price)})
            for p in products
        ]
    )
    flash("Prices applied", "ok")
    return redirect(url_for("main.inventory", tab=_tab_arg()))


def _avg_sales(products):
    totals: dict[str, int] = {}
    seen: dict[str, int] = {}
    for d in store.list_days():
        opening = store.list_openings(d.day_number)
        closing = store.list_counts(d.day_number)
        for sku, op in opening.items():
            if not sum(op):
                continue
            sold = max(sum(op) - sum(closing.get(sku, (0, 0, 0))), 0)
            totals[sku] = totals.get(sku, 0) + sold
            seen[sku] = seen.get(sku, 0) + 1
    return {
        p.sku: totals.get(p.sku, 0) / seen[p.sku] if seen.get(p.sku) else 0.0
        for p in products
    }


@bp.post("/inventory/keep-auto")
def inventory_keep_auto():
    products = store.list_products()
    avg = _avg_sales(products)
    store.save_products(
        [
            p.model_copy(update={"keep_cases": keep_cases_for(p, avg[p.sku])})
            for p in products
        ]
    )
    flash("Keep cases set from average daily sales", "ok")
    return redirect(url_for("main.inventory", tab=_tab_arg()))


@bp.get("/stock")
def stock():
    return redirect(url_for("main.inventory"))


@bp.get("/prices")
def prices():
    return redirect(url_for("main.inventory"))


@bp.post("/inventory/furniture")
def inventory_furniture():
    furniture = store.list_furniture()
    try:
        items = [
            {
                "sku": f["sku"],
                "count": int(request.form.get(f"count_{f['sku']}") or 0),
                "price": float(request.form.get(f"fprice_{f['sku']}") or f["price"]),
            }
            for f in furniture
        ]
    except ValueError:
        flash("Furniture counts must be whole numbers", "error")
        return redirect(url_for("main.inventory", tab="furniture"))
    store.save_furniture(items)
    flash("Furniture updated", "ok")
    return redirect(url_for("main.inventory", tab="furniture"))


@bp.post("/prices/auto")
def prices_auto():
    return inventory_auto_price()


@bp.get("/days")
def days():
    day_list = store.list_days()
    units_sold = {
        d.day_number: sum(store.day_sales(d.day_number).values()) for d in day_list
    }
    return render_template(
        "days.html",
        days=day_list,
        weekdays=WEEKDAYS,
        units_sold=units_sold,
        total_revenue=sum(d.revenue for d in day_list),
        total_expenses=sum(d.expenses for d in day_list),
    )


@bp.get("/yearly")
def yearly():
    days = sorted(store.list_days(), key=lambda d: d.day_number)
    prices = {p.sku: p.base_price for p in store.list_products()}

    years: dict[int, dict] = {}
    prev_counts: dict | None = None
    for d in days:
        y = years.setdefault(
            d.year,
            {
                "year": d.year,
                "days": 0,
                "revenue": 0.0,
                "expenses": 0.0,
                "customers": 0,
                "units_sold": 0,
                "closing_units": 0,
                "closing_value": 0.0,
            },
        )
        y["days"] += 1
        y["revenue"] += d.revenue
        y["expenses"] += d.expenses
        y["customers"] += d.customers

        counts = store.list_counts(d.day_number)
        opening = store.list_openings(d.day_number)
        if opening:
            y["units_sold"] += sum(
                max(sum(op) - sum(counts.get(sku, (0, 0, 0))), 0)
                for sku, op in opening.items()
            )
        if counts:
            y["closing_units"] = sum(sum(v) for v in counts.values())
            y["closing_value"] = round(
                sum(sum(v) * prices.get(sku, 0.0) for sku, v in counts.items()), 2
            )
        prev_counts = counts

    rows = []
    for y in sorted(years.values(), key=lambda x: x["year"], reverse=True):
        y["profit"] = round(y["revenue"] - y["expenses"], 2)
        y["per_customer"] = (
            round(y["revenue"] / y["customers"], 2) if y["customers"] else 0.0
        )
        rows.append(y)

    return render_template(
        "yearly.html", rows=rows, days_per_year=load_config().days_per_year
    )


REPORT_INTS = [
    ("customers", "Total customers"),
    ("times_robbed", "Times robbed"),
    ("filthiness", "Complaints about filthiness"),
]
REPORT_MONEY = [
    ("income", "Income"),
    ("robber_loss", "Money lost because of robbers"),
    ("bought_cost", "Bought products cost"),
    ("rent", "Rent cost"),
    ("electricity", "Electricity cost"),
    ("wages", "Employee wages"),
    ("other_costs", "Other costs"),
]


def _counts_from_form(form, products, prefix=""):
    return [
        p.model_copy(
            update={
                "on_shelf": int(form[f"{prefix}shelf_{p.sku}"]),
                "in_storage": int(form[f"{prefix}storage_{p.sku}"]),
                "overflow": int(form.get(f"{prefix}overflow_{p.sku}") or 0),
            }
        )
        for p in products
    ]


def _order_from_form(form, products):
    order = []
    for p in products:
        cases = int(form.get(f"cases_{p.sku}") or 0)
        order.append(
            {
                "sku": p.sku,
                "cases": cases,
                "units": cases * p.qty_per_case,
                "cost": round(cases * p.case_price, 2),
            }
        )
    return order


def _complaints_from_form(form, products):
    return {
        p.sku: (
            int(form.get(f"not_found_{p.sku}") or 0),
            int(form.get(f"too_expensive_{p.sku}") or 0),
        )
        for p in products
    }


def _wizard_state(form, products):
    state = {
        "next_number": int(form["day_number"]),
        "weekday": int(form.get("weekday") or 0),
        "counted": _counts_from_form(form, products),
        "complaints": _complaints_from_form(form, products),
        "order": _order_from_form(form, products),
    }
    if products and f"after_shelf_{products[0].sku}" in form:
        state["after"] = _counts_from_form(form, products, prefix="after_")
    return state


@bp.get("/eod")
def eod():
    days = store.list_days()
    next_number = max((d.day_number for d in days), default=0) + 1
    prev = days[0] if days else None
    return render_template(
        "eod_count.html",
        products=store.list_products(),
        next_number=next_number,
        weekday=(prev.weekday + 1) % 7 if prev else 0,
        weekdays=WEEKDAYS,
    )


@bp.post("/eod/board")
def eod_board():
    products = store.list_products()
    try:
        counted = _counts_from_form(request.form, products)
        next_number = int(request.form["day_number"])
        weekday = int(request.form.get("weekday") or 0)
    except (KeyError, ValueError):
        flash("Counts must be whole numbers", "error")
        return redirect(url_for("main.eod"))

    return render_template(
        "eod_board.html",
        products=products,
        counted=counted,
        next_number=next_number,
        weekday=weekday,
        weekdays=WEEKDAYS,
    )


@bp.post("/eod/order")
def eod_order():
    products = store.list_products()
    try:
        state = _wizard_state(request.form, products)
    except (KeyError, ValueError):
        flash("Counts must be whole numbers", "error")
        return redirect(url_for("main.eod"))

    lines = truck_order(state["counted"])
    return render_template(
        "eod_order.html",
        lines=lines,
        weekdays=WEEKDAYS,
        total_cost=round(sum(l["cost"] for l in lines), 2),
        **state,
    )


@bp.post("/eod/after")
def eod_after():
    products = store.list_products()
    try:
        state = _wizard_state(request.form, products)
    except (KeyError, ValueError):
        flash("Counts must be whole numbers", "error")
        return redirect(url_for("main.eod"))

    cases = {l["sku"]: l["cases"] for l in state["order"]}
    lines = []
    for p in state["counted"]:
        c = cases.get(p.sku, 0)
        after = settle(p, c)
        lines.append(
            {
                "sku": p.sku,
                "name": p.name,
                "cases": c,
                "floor_after": after.on_shelf,
                "storage_after": after.in_storage,
                "overflow_after": after.overflow,
            }
        )
    return render_template(
        "eod_after.html", lines=lines, weekdays=WEEKDAYS, **state
    )


def _bases_from_form(form, products):
    return {
        p.sku: float(form.get(f"base_{p.sku}") or p.base_price) for p in products
    }


@bp.post("/eod/report")
def eod_report():
    products = store.list_products()
    try:
        state = _wizard_state(request.form, products)
    except (KeyError, ValueError):
        flash("Counts must be whole numbers", "error")
        return redirect(url_for("main.eod"))

    rows = [
        {"p": p, "suggested": price_for(p.base_price), "status": price_status(p)}
        for p in products
    ]
    return render_template(
        "eod_report.html",
        rows=rows,
        int_fields=REPORT_INTS,
        money_fields=REPORT_MONEY,
        weekdays=WEEKDAYS,
        **state,
    )


@bp.post("/eod/confirm")
def eod_confirm():
    products = store.list_products()
    try:
        state = _wizard_state(request.form, products)
        complaints = state["complaints"]
        bases = _bases_from_form(request.form, products)
        report = {name: int(request.form.get(name) or 0) for name, _ in REPORT_INTS}
        money = {
            name: abs(float(request.form.get(name) or 0)) for name, _ in REPORT_MONEY
        }
    except (KeyError, ValueError):
        flash("Bad form data", "error")
        return redirect(url_for("main.eod"))

    next_number = state["next_number"]
    store.save_counts(next_number, state["counted"])
    store.save_complaints(next_number, complaints)
    store.save_order(next_number, state["order"])

    day = Day(
        day_number=next_number,
        date=date.today().isoformat(),
        revenue=money["income"],
        customers=report["customers"],
        year=year_for(next_number, load_config().days_per_year),
        weekday=state["weekday"],
        notes=request.form.get("notes", ""),
        not_found=sum(nf for nf, _ in complaints.values()),
        too_expensive=sum(te for _, te in complaints.values()),
        **{
            k: v
            for k, v in report.items()
            if k not in ("customers",)
        },
        **{k: v for k, v in money.items() if k != "income"},
    )
    day.expenses = day.total_costs
    store.add_day(day)

    old = state["after"]
    old_bases = {p.sku: p.base_price for p in old}
    after = [
        p.model_copy(update={"base_price": bases.get(p.sku, p.base_price)})
        for p in old
    ]
    store.save_products(after)
    store.save_openings(next_number + 1, after)
    store.save_price_changes(
        next_number, price_changes(after, complaints, old_bases)
    )

    flash(f"Day {next_number} closed — start day report ready", "ok")
    return redirect(url_for("main.dashboard"))


REPORT_DEFAULT_ENTRIES = 6


def _report_row(form, i):
    return {
        "sku": form.get(f"rsku_{i}") or "",
        "new": form.get(f"rnew_{i}") or "",
    }


def _report_row_indices(form):
    return sorted(
        int(k.split("_")[-1])
        for k in form
        if k.startswith("rsku_") and k.split("_")[-1].isdigit()
    )


def _default_report_rows(products):
    return [{"sku": p.sku, "new": ""} for p in products[:REPORT_DEFAULT_ENTRIES]]


def _render_report_form(rows, tab=None, focus_index=None, products=None):
    products = products or store.list_products()
    categories = []
    for p in products:
        if p.category not in categories:
            categories.append(p.category)
    tab = tab if tab in categories else categories[0]
    base = {p.sku: p.base_price for p in products}
    cat_of = {p.sku: p.category for p in products}
    visible, hidden = [], []
    for i, r in enumerate(rows):
        row_cat = cat_of.get(r["sku"])
        row = {**r, "index": i, "base": base.get(r["sku"])}
        if row_cat == tab or (not r["sku"] and i == len(rows) - 1):
            visible.append(row)
        else:
            hidden.append(row)
    return render_template(
        "report_new.html",
        rows=rows,
        visible=visible,
        hidden=hidden,
        tabs=categories,
        tab=tab,
        focus_index=focus_index,
        products=products,
    )


@bp.get("/reports")
def reports():
    prods = {p.sku: p for p in store.list_products()}
    reps = store.list_inflation_reports()
    for rep in reps:
        for it in rep["items"]:
            p = prods.get(it["sku"])
            it["name"] = p.name if p else it["sku"]
            it["base_now"] = p.base_price if p else it["new_base"]
            it["new_sell"] = price_for(it["new_base"])
            it["sell_now"] = price_for(it["base_now"])
        rep["inverted"] = all(
            abs(it["base_now"] - it["old_base"]) < 1e-9 for it in rep["items"]
        )
    return render_template(
        "reports.html", reports=reps, weekdays=WEEKDAYS
    )


@bp.post("/reports/<int:report_id>/revert")
def report_revert(report_id):
    prods = {p.sku: p for p in store.list_products()}
    rep = next(
        (r for r in store.list_inflation_reports() if r["id"] == report_id), None
    )
    if rep is None:
        flash("No such report", "error")
        return redirect(url_for("main.reports"))
    updated = [
        prods[it["sku"]].model_copy(update={"base_price": it["old_base"]})
        for it in rep["items"]
        if it["sku"] in prods
    ]
    store.save_products(updated)
    flash(f"{len(updated)} base price(s) back to normal", "ok")
    return redirect(url_for("main.reports"))


@bp.get("/reports/new")
def report_new():
    products = store.list_products()
    return _render_report_form(_default_report_rows(products), products=products)


@bp.post("/reports/new")
def report_new_step():
    products = store.list_products()
    form = request.form
    rows = [_report_row(form, i) for i in _report_row_indices(form)]
    tab = form.get("tab")
    action = form.get("action") or ""
    focus = None
    if action.startswith("tab:"):
        tab = action[4:]
    elif action == "add":
        new = {"sku": "", "new": ""}
        rows.append(new)
        focus = len(rows) - 1
        if len(rows) == 1:
            rows = _default_report_rows(products) + rows
    return _render_report_form(rows, tab=tab, focus_index=focus, products=products)


@bp.post("/reports/save")
def report_save():
    products = {p.sku: p for p in store.list_products()}
    form = request.form
    items, updated, changes = [], [], []
    for i in _report_row_indices(form):
        sku = form.get(f"rsku_{i}") or ""
        raw = (form.get(f"rnew_{i}") or "").strip()
        p = products.get(sku)
        if p is None or not raw:
            continue
        try:
            new_base = round(float(raw), 2)
        except ValueError:
            flash(f"Not a number: {raw}", "error")
            continue
        if abs(new_base - p.base_price) < 1e-9:
            continue
        items.append(
            {"sku": sku, "old_base": p.base_price, "new_base": new_base}
        )
        updated.append(p.model_copy(update={"base_price": new_base}))
        target = price_for(new_base)
        if abs(target - p.sell_price) > 1e-9:
            changes.append(
                {
                    "sku": sku,
                    "old_price": p.sell_price,
                    "new_price": target,
                    "reason": f"thu inflation base {p.base_price:.2f} → {new_base:.2f}",
                }
            )
    if not items:
        flash("No inflated prices to record", "error")
        return redirect(url_for("main.report_new"))

    days = store.list_days()
    day = max((d.day_number for d in days), default=0) + 1
    store.save_inflation_report(day, items)
    store.save_products(updated)
    store.add_price_changes(day, changes)
    flash(
        f"Inflation report saved — {len(items)} item(s), "
        f"{len(changes)} price change(s) pending",
        "ok",
    )
    return redirect(url_for("main.reports"))
