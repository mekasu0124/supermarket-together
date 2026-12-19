from .models import Product

CHEAP = 1.00
EXPENSIVE = 2.50
ADJUST = 0.50
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
INFLATION_WEEKDAY = 3
COVER_DAYS = 2


def is_inflation_day(day_number: int) -> bool:
    return day_number % 7 == 4


def ceiling_for(base_price: float) -> float:
    return round(base_price * 2 - 0.01, 2)


def markup_for(base_price: float) -> float:
    if base_price <= CHEAP:
        return 1.0
    if base_price >= EXPENSIVE:
        return 0.45
    t = (base_price - CHEAP) / (EXPENSIVE - CHEAP)
    return round(1.0 - 0.55 * t, 4)


def price_for(base_price: float) -> float:
    ceiling = ceiling_for(base_price)
    target = min(base_price * (1 + markup_for(base_price)), ceiling)
    return round(max(target, 0.01), 2)


def stock_value(products: list[Product]) -> float:
    return round(sum(p.total * p.base_price for p in products), 2)


def expected_revenue(products: list[Product]) -> float:
    return round(sum(p.total * p.sell_price for p in products), 2)


def year_for(day_number: int, days_per_year: int = 365) -> int:
    return (day_number - 1) // days_per_year + 1


def settle(p: Product, cases: int) -> Product:
    total = p.total + cases * p.qty_per_case
    cap = p.max_full_shelf or 0
    floor = min(cap, total)
    rest = total - floor
    storage = rest // p.qty_per_case * p.qty_per_case
    return p.model_copy(
        update={"on_shelf": floor, "in_storage": storage, "overflow": rest - storage}
    )


def keep_cases_for(p: Product, avg_units: float) -> int:
    qpc = p.qty_per_case or 1
    shelf_cases = max(1, -(-(p.max_full_shelf or 0) // qpc))
    want = -(-int(round(avg_units * COVER_DAYS)) // qpc) if avg_units > 0 else 1
    return max(1, min(want, shelf_cases))


def par_units(p: Product) -> int:
    return (p.max_full_shelf or 0) + max(p.keep_cases, 1) * p.qty_per_case


def cases_needed(p: Product) -> int:
    need = max(par_units(p) - p.total, 0)
    return -(-need // p.qty_per_case) if need else 0


def truck_order(products: list[Product]) -> list[dict]:
    lines = []
    for p in products:
        cases = cases_needed(p)
        after = settle(p, cases)
        lines.append(
            {
                "sku": p.sku,
                "name": p.name,
                "cases": cases,
                "units": cases * p.qty_per_case,
                "cost": round(cases * p.case_price, 2),
                "keep_cases": p.keep_cases,
                "par": par_units(p),
                "total_before": p.total,
                "floor_before": p.on_shelf,
                "storage_before": p.in_storage,
                "overflow_before": p.overflow,
                "floor_after": after.on_shelf,
                "storage_after": after.in_storage,
                "overflow_after": after.overflow,
            }
        )
    return lines


def target_for(
    p: Product, not_found: int = 0, too_expensive: int = 0
) -> float:
    target = price_for(p.base_price)
    if not_found and too_expensive:
        return target
    if too_expensive:
        return max(0.01, round(target - ADJUST, 2))
    if not_found:
        return round(min(ceiling_for(p.base_price), target + ADJUST), 2)
    return target


def price_changes(
    products: list[Product],
    complaints: dict[str, tuple[int, int]],
    old_bases: dict[str, float] | None = None,
) -> list[dict]:
    old_bases = old_bases or {}
    out = []
    for p in products:
        not_found, too_expensive = complaints.get(p.sku, (0, 0))
        new = target_for(p, not_found, too_expensive)
        if abs(new - p.sell_price) < 1e-9:
            continue
        old_base = old_bases.get(p.sku)
        if too_expensive and not not_found:
            reason = f"{too_expensive} too expensive"
        elif not_found and not too_expensive:
            reason = f"{not_found} not found"
        elif old_base is not None and abs(old_base - p.base_price) > 1e-9:
            reason = f"base {old_base:.2f} → {p.base_price:.2f}"
        else:
            reason = "suggested price"
        out.append(
            {
                "sku": p.sku,
                "name": p.name,
                "old_price": p.sell_price,
                "new_price": new,
                "reason": reason,
            }
        )
    return out


def price_status(p: Product) -> str:
    return "TOO HIGH" if p.overpriced else "OK"
