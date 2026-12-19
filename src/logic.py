import math

from .models import Product

CHEAP = 1.00
EXPENSIVE = 2.50
STEP = 0.50
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
INFLATION_WEEKDAY = 3


def is_inflation_day(day_number: int) -> bool:
    return day_number % 7 == 4


def grid_ceiling(base_price: float) -> float:
    return max(math.floor((base_price * 2 - 0.01) / STEP) * STEP, STEP)


def markup_for(base_price: float) -> float:
    if base_price <= CHEAP:
        return 1.0
    if base_price >= EXPENSIVE:
        return 0.45
    t = (base_price - CHEAP) / (EXPENSIVE - CHEAP)
    return round(1.0 - 0.55 * t, 4)


def price_for(base_price: float) -> float:
    ceiling = base_price * 2 - 0.01
    target = min(base_price * (1 + markup_for(base_price)), ceiling)
    price = math.floor(target / STEP) * STEP
    return round(max(price, STEP), 2)


def on_mark(price: float) -> bool:
    return abs(price * 2 - round(price * 2)) < 1e-6


def order_cases(p: Product) -> int:
    return cases_needed(p)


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


def cases_needed(p: Product) -> int:
    target = (p.max_full_shelf or 0) + p.qty_per_case
    need = max(target - p.total, 0)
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
                "floor_before": p.on_shelf,
                "storage_before": p.in_storage,
                "overflow_before": p.overflow,
                "floor_after": after.on_shelf,
                "storage_after": after.in_storage,
                "overflow_after": after.overflow,
                "cap": p.max_full_shelf,
            }
        )
    return lines


def price_change(
    p: Product, not_found: int = 0, too_expensive: int = 0
) -> dict | None:
    if not_found and too_expensive:
        return None
    if too_expensive:
        new = max(STEP, round(p.sell_price - STEP, 2))
        reason = f"{too_expensive} too expensive"
    elif not_found:
        new = min(grid_ceiling(p.base_price), round(p.sell_price + STEP, 2))
        reason = f"{not_found} not found"
    else:
        return None
    if new == p.sell_price:
        return None
    return {
        "sku": p.sku,
        "name": p.name,
        "old_price": p.sell_price,
        "new_price": new,
        "reason": reason,
    }


def price_changes(
    products: list[Product], complaints: dict[str, tuple[int, int]]
) -> list[dict]:
    out = []
    for p in products:
        not_found, too_expensive = complaints.get(p.sku, (0, 0))
        change = price_change(p, not_found, too_expensive)
        if change:
            out.append(change)
    return out


def base_price_changes(
    products: list[Product], bases: dict[str, float]
) -> list[dict]:
    out = []
    for p in products:
        new_base = bases.get(p.sku, p.base_price)
        if abs(new_base - p.base_price) < 1e-9:
            continue
        target = price_for(new_base)
        if abs(target - p.sell_price) < 1e-9:
            continue
        out.append(
            {
                "sku": p.sku,
                "name": p.name,
                "old_price": p.sell_price,
                "new_price": target,
                "reason": f"base {p.base_price:.2f} → {new_base:.2f}",
            }
        )
    return out


def price_status(p: Product) -> str:
    if p.overpriced:
        return "TOO HIGH"
    return "OFF MARK" if not on_mark(p.sell_price) else "OK"
