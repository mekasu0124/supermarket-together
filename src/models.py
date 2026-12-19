from typing import Literal

from pydantic import BaseModel


class Product(BaseModel):
    sku: str
    name: str
    category: str
    storage: Literal["d", "r", "f"] = "d"
    shelf_type: Literal["full", "half"] = "full"
    base_price: float
    case_price: float
    qty_per_case: int
    sell_price: float
    priced: bool = True
    max_full_shelf: int | None = None
    max_half_shelf: int | None = None
    keep_cases: int = 1
    on_shelf: int = 0
    in_storage: int = 0
    overflow: int = 0

    @property
    def ceiling(self) -> float:
        return round(self.base_price * 2 - 0.01, 2)

    @property
    def overpriced(self) -> bool:
        return self.sell_price >= self.base_price * 2

    @property
    def total(self) -> int:
        return self.on_shelf + self.in_storage + self.overflow

    @property
    def shelf_cap(self) -> int:
        if self.shelf_type == "half":
            return self.max_half_shelf or (self.max_full_shelf or 0) // 2
        return self.max_full_shelf or 0

    @property
    def shelf_space(self) -> int:
        return max(self.shelf_cap - self.on_shelf, 0)

    @property
    def unit_profit(self) -> float:
        return round(self.sell_price - self.base_price, 2)


class Day(BaseModel):
    day_number: int
    date: str
    revenue: float = 0.0
    expenses: float = 0.0
    customers: int = 0
    year: int = 1
    weekday: int = 0
    notes: str = ""
    not_found: int = 0
    too_expensive: int = 0
    times_robbed: int = 0
    filthiness: int = 0
    robber_loss: float = 0.0
    bought_cost: float = 0.0
    rent: float = 0.0
    electricity: float = 0.0
    wages: float = 0.0
    other_costs: float = 0.0

    @property
    def profit(self) -> float:
        return round(self.revenue - self.expenses, 2)

    @property
    def balance(self) -> float:
        return round(self.revenue - self.total_costs, 2)

    @property
    def total_costs(self) -> float:
        return round(
            self.bought_cost
            + self.rent
            + self.electricity
            + self.wages
            + self.other_costs
            + self.robber_loss,
            2,
        )
