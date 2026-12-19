import json
from datetime import date

from sqlalchemy import Column, Date, Float, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .models import Day, Product
from .paths import SEED_FILE, db_url


class Base(DeclarativeBase):
    pass


class ProductRow(Base):
    __tablename__ = "products"

    sku = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    storage = Column(String, default="d")
    shelf_type = Column(String, default="full")
    base_price = Column(Float, nullable=False)
    case_price = Column(Float, nullable=False)
    qty_per_case = Column(Integer, nullable=False)
    sell_price = Column(Float, nullable=False)
    priced = Column(Integer, default=1)
    max_full_shelf = Column(Integer)
    max_half_shelf = Column(Integer)
    keep_cases = Column(Integer, default=1)
    on_shelf = Column(Integer, default=0)
    in_storage = Column(Integer, default=0)
    overflow = Column(Integer, default=0)


class DayRow(Base):
    __tablename__ = "days"

    day_number = Column(Integer, primary_key=True)
    date = Column(Date, default=date.today)
    revenue = Column(Float, default=0.0)
    expenses = Column(Float, default=0.0)
    customers = Column(Integer, default=0)
    year = Column(Integer, default=1)
    weekday = Column(Integer, default=0)
    notes = Column(String, default="")
    not_found = Column(Integer, default=0)
    too_expensive = Column(Integer, default=0)
    times_robbed = Column(Integer, default=0)
    filthiness = Column(Integer, default=0)
    robber_loss = Column(Float, default=0.0)
    bought_cost = Column(Float, default=0.0)
    rent = Column(Float, default=0.0)
    electricity = Column(Float, default=0.0)
    wages = Column(Float, default=0.0)
    other_costs = Column(Float, default=0.0)


class DayCountRow(Base):
    __tablename__ = "day_counts"

    day_number = Column(Integer, primary_key=True)
    sku = Column(String, primary_key=True)
    on_shelf = Column(Integer, default=0)
    in_storage = Column(Integer, default=0)
    overflow = Column(Integer, default=0)
    open_shelf = Column(Integer, default=0)
    open_storage = Column(Integer, default=0)
    open_overflow = Column(Integer, default=0)
    base_price = Column(Float, default=0.0)
    sell_price = Column(Float, default=0.0)


class NotFoundRow(Base):
    __tablename__ = "not_found"

    day_number = Column(Integer, primary_key=True)
    sku = Column(String, primary_key=True)
    qty = Column(Integer, default=0)


class TooExpensiveRow(Base):
    __tablename__ = "too_expensive"

    day_number = Column(Integer, primary_key=True)
    sku = Column(String, primary_key=True)
    qty = Column(Integer, default=0)


class OrderRow(Base):
    __tablename__ = "orders"

    day_number = Column(Integer, primary_key=True)
    sku = Column(String, primary_key=True)
    cases = Column(Integer, default=0)
    units = Column(Integer, default=0)
    cost = Column(Float, default=0.0)


class InflationReportRow(Base):
    __tablename__ = "inflation_reports"

    id = Column(Integer, primary_key=True)
    day_number = Column(Integer, default=0)
    date = Column(Date, default=date.today)


class InflationItemRow(Base):
    __tablename__ = "inflation_items"

    report_id = Column(Integer, primary_key=True)
    sku = Column(String, primary_key=True)
    old_base = Column(Float, default=0.0)
    new_base = Column(Float, default=0.0)


class PriceChangeRow(Base):
    __tablename__ = "price_changes"

    day_number = Column(Integer, primary_key=True)
    sku = Column(String, primary_key=True)
    old_price = Column(Float, default=0.0)
    new_price = Column(Float, default=0.0)
    reason = Column(String, default="")
    done = Column(Integer, default=0)


class FurnitureRow(Base):
    __tablename__ = "furniture"

    sku = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    price = Column(Float, default=0.0)
    kwh = Column(Float, default=0.0)
    count = Column(Integer, default=0)


FURNITURE_SEED = (
    ("checkout_right", "Checkout (Right)", 1000, 0.0, 1),
    ("checkout_left", "Checkout (Left)", 1000, 0.0, 0),
    ("self_checkout", "Self-checkout", 2500, 0.15, 0),
    ("storage_shelf", "Storage Shelf", 300, 0.0, 2),
    ("storage_shelf_unlabeled", "Storage Shelf (Unlabeled)", 300, 0.0, 0),
    ("product_shelf", "Product Shelf", 250, 0.0, 2),
    ("product_shelf_half", "Product Shelf (Half)", 175, 0.0, 1),
    ("corner_shelf_big", "Corner Shelf (Big)", 600, 0.0, 0),
    ("corner_shelf_small", "Corner Shelf (Small)", 300, 0.0, 0),
    ("pegboard_shelf", "Pegboard Shelf", 325, 0.0, 0),
    ("produce_shelf_a", "Produce Shelf A", 300, 0.0, 0),
    ("produce_shelf_b", "Produce Shelf B", 300, 0.0, 0),
    ("produce_shelf_b_half", "Produce Shelf B (Half)", 175, 0.0, 0),
    ("basic_fridge", "Basic Fridge", 350, 0.4, 0),
    ("double_fridge", "Double Fridge", 600, 0.8, 2),
    ("freezer", "Freezer", 350, 1.0, 0),
    ("standing_freezer", "Standing Freezer", 1400, 2.0, 0),
)


_engine = None
_Session = None


DAY_INTS = (
    "customers",
    "year",
    "weekday",
    "not_found",
    "too_expensive",
    "times_robbed",
    "filthiness",
)
DAY_FLOATS = ("robber_loss", "bought_cost", "rent", "electricity", "wages", "other_costs")


def _migrate(engine) -> None:
    with engine.begin() as conn:
        cols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(days)")}
        for name in DAY_INTS:
            if name not in cols:
                conn.exec_driver_sql(
                    f"ALTER TABLE days ADD COLUMN {name} INTEGER DEFAULT 0"
                )
        for name in DAY_FLOATS:
            if name not in cols:
                conn.exec_driver_sql(
                    f"ALTER TABLE days ADD COLUMN {name} FLOAT DEFAULT 0.0"
                )
        ccols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(day_counts)")}
        for name in ("open_shelf", "open_storage", "open_overflow"):
            if name not in ccols:
                conn.exec_driver_sql(
                    f"ALTER TABLE day_counts ADD COLUMN {name} INTEGER DEFAULT 0"
                )
        for name in ("base_price", "sell_price"):
            if name not in ccols:
                conn.exec_driver_sql(
                    f"ALTER TABLE day_counts ADD COLUMN {name} FLOAT DEFAULT 0.0"
                )
        qcols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(products)")}
        if "shelf_type" not in qcols:
            conn.exec_driver_sql(
                "ALTER TABLE products ADD COLUMN shelf_type VARCHAR DEFAULT 'full'"
            )
        if "priced" not in qcols:
            conn.exec_driver_sql(
                "ALTER TABLE products ADD COLUMN priced INTEGER DEFAULT 1"
            )
        if "keep_cases" not in qcols:
            conn.exec_driver_sql(
                "ALTER TABLE products ADD COLUMN keep_cases INTEGER DEFAULT 1"
            )
        pcols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(price_changes)")}
        if pcols and "done" not in pcols:
            conn.exec_driver_sql(
                "ALTER TABLE price_changes ADD COLUMN done INTEGER DEFAULT 0"
            )



def session():
    global _engine, _Session
    if _engine is None:
        _engine = create_engine(db_url())
        _Session = sessionmaker(bind=_engine, expire_on_commit=False)
        Base.metadata.create_all(_engine)
        _migrate(_engine)
    return _Session()


def to_model(row: ProductRow) -> Product:
    return Product(
        sku=row.sku,
        name=row.name,
        category=row.category,
        storage=row.storage,
        shelf_type=row.shelf_type or "full",
        base_price=row.base_price,
        case_price=row.case_price,
        qty_per_case=row.qty_per_case,
        sell_price=row.sell_price,
        priced=bool(row.priced if row.priced is not None else 1),
        max_full_shelf=row.max_full_shelf,
        max_half_shelf=row.max_half_shelf,
        keep_cases=row.keep_cases or 1,
        on_shelf=row.on_shelf,
        in_storage=row.in_storage,
        overflow=row.overflow,
    )


def seed_from_json() -> int:
    if not SEED_FILE.exists():
        return 0
    data = json.loads(SEED_FILE.read_text())
    with session() as s:
        if s.scalars(select(ProductRow)).first() is not None:
            return 0
        n = 0
        for category, items in data.items():
            for sku, v in items.items():
                s.add(
                    ProductRow(
                        sku=sku,
                        name=v["name"],
                        category=category,
                        storage=v.get("storage", "d"),
                        shelf_type=v.get("shelf_type", "full"),
                        base_price=v["base_price"],
                        case_price=v["case_price"],
                        qty_per_case=v["qty_per_case"],
                        sell_price=v["sell_price"],
                        priced=int(v.get("priced", True)),
                        max_full_shelf=v.get("max_full_shelf"),
                        max_half_shelf=v.get("max_half_shelf"),
                        keep_cases=v.get("keep_cases", 1),
                        on_shelf=v.get("on_shelf", 0),
                        in_storage=v.get("in_storage", 0),
                        overflow=v.get("overflow", 0),
                    )
                )
                n += 1
        s.commit()
        return n


def export_json() -> None:
    products = list_products()
    data: dict = {}
    for p in products:
        data.setdefault(p.category, {})[p.sku] = {
            "name": p.name,
            "storage": p.storage,
            "shelf_type": p.shelf_type,
            "base_price": p.base_price,
            "case_price": p.case_price,
            "qty_per_case": p.qty_per_case,
            "sell_price": p.sell_price,
            "priced": p.priced,
            "max_full_shelf": p.max_full_shelf,
            "max_half_shelf": p.max_half_shelf,
            "keep_cases": p.keep_cases,
            "on_shelf": p.on_shelf,
            "in_storage": p.in_storage,
            "overflow": p.overflow,
        }
    SEED_FILE.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n")


PRODUCT_ORDER = (
    "pasta_penne",
    "water_bottle",
    "honey_cereals",
    "rice",
    "salt",
    "sugar",
    "emmental_cheese",
    "gruyere_cheese",
    "skimmed_cheese",
    "fruit_yoghurt",
    "vanilla_yoghurt",
    "milk_brick",
    "cola_pack",
    "soda_pack",
    "decaf_soda_pack",
    "soda_bottle",
    "cola_bottle",
    "sugar_free_soda_bottle",
    "premium_soda",
)


def _product_key(sku: str) -> tuple[int, str]:
    if sku in PRODUCT_ORDER:
        return (PRODUCT_ORDER.index(sku), "")
    return (len(PRODUCT_ORDER), sku)


def list_products() -> list[Product]:
    with session() as s:
        rows = s.scalars(select(ProductRow).order_by(ProductRow.sku))
        return sorted((to_model(r) for r in rows), key=lambda p: _product_key(p.sku))


def add_products(products: list[Product]) -> None:
    with session() as s:
        for p in products:
            s.add(
                ProductRow(
                    sku=p.sku,
                    name=p.name,
                    category=p.category,
                    storage=p.storage,
                    shelf_type=p.shelf_type,
                    base_price=p.base_price,
                    case_price=p.case_price,
                    qty_per_case=p.qty_per_case,
                    sell_price=p.sell_price,
                    priced=int(p.priced),
                    max_full_shelf=p.max_full_shelf,
                    max_half_shelf=p.max_half_shelf,
                    keep_cases=p.keep_cases,
                    on_shelf=p.on_shelf,
                    in_storage=p.in_storage,
                    overflow=p.overflow,
                )
            )
        s.commit()
    export_json()


def save_products(products: list[Product]) -> None:
    with session() as s:
        for p in products:
            row = s.get(ProductRow, p.sku)
            if row is None:
                continue
            for field in Product.model_fields:
                setattr(row, field, getattr(p, field))
        s.commit()
    export_json()


def list_days() -> list[Day]:
    with session() as s:
        rows = s.scalars(select(DayRow).order_by(DayRow.day_number.desc()))
        return [
            Day(
                day_number=r.day_number,
                date=str(r.date),
                revenue=r.revenue or 0.0,
                expenses=r.expenses or 0.0,
                customers=r.customers or 0,
                year=r.year or 1,
                weekday=r.weekday or 0,
                notes=r.notes or "",
                not_found=r.not_found or 0,
                too_expensive=r.too_expensive or 0,
                times_robbed=r.times_robbed or 0,
                filthiness=r.filthiness or 0,
                robber_loss=r.robber_loss or 0.0,
                bought_cost=r.bought_cost or 0.0,
                rent=r.rent or 0.0,
                electricity=r.electricity or 0.0,
                wages=r.wages or 0.0,
                other_costs=r.other_costs or 0.0,
            )
            for r in rows
        ]


def add_day(day: Day) -> None:
    with session() as s:
        row = s.get(DayRow, day.day_number)
        if row is None:
            row = DayRow(day_number=day.day_number)
            s.add(row)
        row.date = date.fromisoformat(day.date)
        for field in Day.model_fields:
            if field == "date":
                continue
            setattr(row, field, getattr(day, field))
        s.commit()


def save_counts(day_number: int, products: list[Product]) -> None:
    with session() as s:
        for p in products:
            row = s.get(DayCountRow, (day_number, p.sku))
            if row is None:
                row = DayCountRow(day_number=day_number, sku=p.sku)
                s.add(row)
            row.on_shelf = p.on_shelf
            row.in_storage = p.in_storage
            row.overflow = p.overflow
            row.base_price = p.base_price
            row.sell_price = p.sell_price
        s.commit()


def _save_report_table(model, day_number: int, quantities: dict[str, int]) -> None:
    with session() as s:
        for sku, qty in quantities.items():
            row = s.get(model, (day_number, sku))
            if row is None:
                row = model(day_number=day_number, sku=sku)
                s.add(row)
            row.qty = qty
        s.commit()


def _list_report_table(model, day_number: int) -> dict[str, int]:
    with session() as s:
        rows = s.scalars(select(model).where(model.day_number == day_number))
        return {r.sku: r.qty for r in rows}


def save_complaints(day_number: int, complaints: dict[str, tuple[int, int]]) -> None:
    _save_report_table(
        NotFoundRow, day_number, {sku: nf for sku, (nf, _) in complaints.items()}
    )
    _save_report_table(
        TooExpensiveRow, day_number, {sku: te for sku, (_, te) in complaints.items()}
    )


def list_not_found(day_number: int) -> dict[str, int]:
    return _list_report_table(NotFoundRow, day_number)


def list_too_expensive(day_number: int) -> dict[str, int]:
    return _list_report_table(TooExpensiveRow, day_number)


def day_sales(day_number: int) -> dict[str, int]:
    opening = list_openings(day_number)
    closing = list_counts(day_number)
    return {
        sku: max(sum(op) - sum(closing.get(sku, (0, 0, 0))), 0)
        for sku, op in opening.items()
    }


def save_price_changes(day_number: int, changes: list[dict]) -> None:
    with session() as s:
        s.query(PriceChangeRow).filter(
            PriceChangeRow.day_number == day_number
        ).delete()
        for c in changes:
            s.add(
                PriceChangeRow(
                    day_number=day_number,
                    sku=c["sku"],
                    old_price=c["old_price"],
                    new_price=c["new_price"],
                    reason=c["reason"],
                )
            )
        s.commit()


def add_price_changes(day_number: int, changes: list[dict]) -> None:
    with session() as s:
        for c in changes:
            row = s.get(PriceChangeRow, (day_number, c["sku"]))
            if row is None:
                row = PriceChangeRow(day_number=day_number, sku=c["sku"])
                s.add(row)
            row.old_price = c["old_price"]
            row.new_price = c["new_price"]
            row.reason = c["reason"]
            row.done = 0
        s.commit()


def list_price_changes(
    day_number: int | None = None, pending_first: bool = False
) -> list[dict]:
    with session() as s:
        q = select(PriceChangeRow).order_by(PriceChangeRow.day_number.desc())
        if day_number is not None:
            q = q.where(PriceChangeRow.day_number == day_number)
        rows = list(s.scalars(q))
        if pending_first:
            rows.sort(key=lambda r: (r.done, -r.day_number))
        return [
            {
                "day_number": r.day_number,
                "sku": r.sku,
                "old_price": r.old_price,
                "new_price": r.new_price,
                "reason": r.reason,
                "done": bool(r.done),
            }
            for r in rows
        ]


def mark_price_changes_done(day_number: int | None = None) -> int:
    with session() as s:
        rows = s.scalars(select(PriceChangeRow).where(PriceChangeRow.done == 0))
        n = 0
        for r in rows:
            if day_number is not None and r.day_number != day_number:
                continue
            r.done = 1
            n += 1
        s.commit()
        return n


def list_counts(day_number: int) -> dict[str, tuple[int, int, int]]:
    with session() as s:
        rows = s.scalars(
            select(DayCountRow).where(DayCountRow.day_number == day_number)
        )
        return {r.sku: (r.on_shelf, r.in_storage, r.overflow) for r in rows}


def save_openings(day_number: int, products: list[Product]) -> None:
    with session() as s:
        for p in products:
            row = s.get(DayCountRow, (day_number, p.sku))
            if row is None:
                row = DayCountRow(day_number=day_number, sku=p.sku)
                s.add(row)
            row.open_shelf = p.on_shelf
            row.open_storage = p.in_storage
            row.open_overflow = p.overflow
        s.commit()


def list_openings(day_number: int) -> dict[str, tuple[int, int, int]]:
    with session() as s:
        rows = s.scalars(
            select(DayCountRow).where(DayCountRow.day_number == day_number)
        )
        return {r.sku: (r.open_shelf, r.open_storage, r.open_overflow) for r in rows}


def save_order(day_number: int, lines: list[dict]) -> None:
    with session() as s:
        for line in lines:
            row = s.get(OrderRow, (day_number, line["sku"]))
            if row is None:
                row = OrderRow(day_number=day_number, sku=line["sku"])
                s.add(row)
            row.cases = line["cases"]
            row.units = line["units"]
            row.cost = line["cost"]
        s.commit()


def list_orders(day_number: int | None = None) -> list[dict]:
    with session() as s:
        q = select(OrderRow).order_by(OrderRow.day_number, OrderRow.sku)
        if day_number is not None:
            q = q.where(OrderRow.day_number == day_number)
        return [
            {
                "day_number": r.day_number,
                "sku": r.sku,
                "cases": r.cases,
                "units": r.units,
                "cost": r.cost,
            }
            for r in s.scalars(q)
        ]


def seed_furniture() -> None:
    with session() as s:
        if s.scalars(select(FurnitureRow)).first() is not None:
            return
        for sku, name, price, kwh, count in FURNITURE_SEED:
            s.add(
                FurnitureRow(
                    sku=sku, name=name, price=price, kwh=kwh, count=count
                )
            )
        s.commit()


def list_furniture() -> list[dict]:
    with session() as s:
        rows = s.scalars(
            select(FurnitureRow).order_by(FurnitureRow.price, FurnitureRow.name)
        )
        return [
            {
                "sku": r.sku,
                "name": r.name,
                "price": r.price,
                "kwh": r.kwh,
                "count": r.count,
            }
            for r in rows
        ]


def save_furniture(items: list[dict]) -> None:
    with session() as s:
        for item in items:
            row = s.get(FurnitureRow, item["sku"])
            if row is None:
                continue
            row.count = item["count"]
            row.price = item["price"]
        s.commit()


def save_inflation_report(day_number: int, items: list[dict]) -> int:
    with session() as s:
        rep = InflationReportRow(day_number=day_number, date=date.today())
        s.add(rep)
        s.flush()
        for it in items:
            s.add(
                InflationItemRow(
                    report_id=rep.id,
                    sku=it["sku"],
                    old_base=it["old_base"],
                    new_base=it["new_base"],
                )
            )
        s.commit()
        return rep.id


def list_inflation_reports() -> list[dict]:
    with session() as s:
        reps = list(
            s.scalars(
                select(InflationReportRow).order_by(InflationReportRow.id.desc())
            )
        )
        out = []
        for r in reps:
            items = list(
                s.scalars(
                    select(InflationItemRow).where(
                        InflationItemRow.report_id == r.id
                    )
                )
            )
            out.append(
                {
                    "id": r.id,
                    "day_number": r.day_number,
                    "date": str(r.date),
                    "items": [
                        {
                            "sku": i.sku,
                            "old_base": i.old_base,
                            "new_base": i.new_base,
                        }
                        for i in items
                    ],
                }
            )
        return out
