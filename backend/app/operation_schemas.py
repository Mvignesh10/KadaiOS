"""Structured inputs for shop operations and future voice actions."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

Unit = Literal["pack", "pcs", "kg", "g", "l", "ml", "box"]
Category = Literal["grocery", "dairy", "vegetables", "fruits", "snacks", "beverages", "household", "personal_care", "other"]
Payment = Literal["cash", "upi"]
ExpenseCategory = Literal["electricity", "rent", "transport", "wholesale", "wages", "packaging", "maintenance", "other"]
Reason = Literal["damage", "expired", "missing", "recount", "other"]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Price = Annotated[StrictInt, Field(ge=0, le=1_000_000_000)]
Amount = Annotated[StrictInt, Field(gt=0, le=1_000_000_000)]
Quantity = Annotated[StrictInt, Field(ge=0, le=1_000_000_000)]
PositiveQuantity = Annotated[StrictInt, Field(gt=0, le=1_000_000_000)]
Id = Annotated[StrictInt, Field(gt=0, le=9_007_199_254_740_991)]


class OperationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Operation(OperationInput):
    operation_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{12,100}$")]


class ShopSelection(OperationInput):
    shop_id: Id


class ProductUpdate(Operation):
    name: Name
    category: Category
    purchase_price_paise: Price
    selling_price_paise: Amount
    low_stock_threshold_milli: Quantity
    barcode: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=65)] | None = None


class ProductCreate(ProductUpdate):
    unit: Unit
    opening_stock_milli: Quantity = 0
    expiry_date: date | None = None


class StockAddition(Operation):
    product_id: Id
    quantity_milli: PositiveQuantity
    purchase_price_paise: Price | None = None
    purchase_date: date
    expiry_date: date | None = None


class StockAdjustment(Operation):
    product_id: Id
    quantity_milli: Quantity
    mode: Literal["remove", "set"]
    reason: Reason


class BillItem(OperationInput):
    product_id: Id
    quantity_milli: PositiveQuantity


class BillDraft(OperationInput):
    items: list[BillItem] = Field(min_length=1, max_length=100)
    payment_method: Literal["cash", "upi", "credit"]
    customer_name: Name | None = None


class BillConfirmation(BillDraft, Operation):
    quote: Annotated[str, StringConstraints(pattern="^[0-9a-f]{64}$")]


class MoneyEntry(Operation):
    amount_paise: Amount
    transaction_date: date
    payment_method: Payment


class ExpenseEntry(MoneyEntry):
    category: ExpenseCategory
    description: Description | None = None


class IncomeEntry(MoneyEntry):
    description: Description
