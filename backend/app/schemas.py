"""Pydantic schemas for request validation and API responses."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

from app.config import ALLOWED_LANGUAGES

LanguageCode = Literal["ta", "en", "ml", "te", "kn", "hi"]


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    database: str
    shops_count: int
    products_count: int
    public_demo: bool = False


class ShopBase(BaseModel):
    """Shared fields for a shop profile."""

    shop_name: str = Field(..., min_length=2, max_length=120)
    owner_name: str = Field(..., min_length=2, max_length=100)
    business_category: str = Field(..., min_length=2, max_length=80)
    location: str = Field(..., min_length=2, max_length=120)
    preferred_language: LanguageCode = "ta"

    @field_validator("shop_name", "owner_name", "business_category", "location")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Field must contain at least 2 non-whitespace characters.")
        return cleaned


class ShopCreate(ShopBase):
    """Request payload for creating a new business profile."""

    set_active: bool = True


class ShopResponse(ShopBase):
    """Persisted shop profile response."""

    id: int
    is_demo: bool
    created_at: str


class ProductResponse(BaseModel):
    """Product inventory item."""

    id: int
    shop_id: int
    name: str
    category: str
    unit: str
    quantity: float
    purchase_price: float
    selling_price: float
    stock_threshold: float
    expiry_date: Optional[str] = None
    is_low_stock: bool


class InventoryResponse(BaseModel):
    """Current stock and prices in fixed-precision integer units."""

    shop_id: int
    product_id: int
    name: str
    category: str
    unit: str
    barcode: str | None
    created_at: str
    updated_at: str
    purchase_price_paise: int
    selling_price_paise: int
    low_stock_threshold_milli: int
    quantity_milli: int
    available_quantity_milli: int
    expired_quantity_milli: int
    next_expiry_date: str | None
    is_low_stock: bool
    is_near_expiry: bool
    archived_at: str | None = None
    localized_names: dict[LanguageCode, str] = Field(default_factory=dict)


class BatchResponse(BaseModel):
    id: int
    shop_id: int
    product_id: int
    quantity_milli: int
    purchase_date: str
    expiry_date: str | None
    is_expired: bool
    purchase_price_paise: int | None = None


class TransactionResponse(BaseModel):
    id: int
    kind: Literal["sale", "expense", "income"]
    title: str
    occurred_at: str
    amount_paise: int


class ActivityResponse(BaseModel):
    """Recent shop activity entry."""

    id: int
    shop_id: int
    activity_type: str
    title: str
    amount: Optional[float] = None
    created_at: str


class DashboardProduct(BaseModel):
    id: int
    name: str
    unit: str
    localized_names: dict[LanguageCode, str]


class DashboardAlert(BaseModel):
    kind: Literal["out_of_stock", "low_stock", "near_expiry", "expired"]
    product: DashboardProduct
    quantity_milli: int | None = None
    days_until_expiry: int | None = None


class DashboardEvent(BaseModel):
    id: int
    kind: Literal["sale", "expense", "income", "stock_in", "stock_out"]
    occurred_at: str
    title: str | None = None
    amount_paise: int | None = None
    product: DashboardProduct | None = None
    quantity_milli: int | None = None
    movement: Literal["opening", "purchase", "sale", "adjustment"] | None = None


class DashboardResponse(BaseModel):
    """Aggregated business dashboard payload."""

    shop: ShopResponse
    shop_name: str
    business_date: str
    language_code: LanguageCode
    language_name: str
    today_sales: float
    today_expenses: float
    today_sales_paise: int
    today_expenses_paise: int
    today_received_paise: int
    outstanding_paise: int
    today_net_flow_paise: int
    today_bill_count: int
    product_count: int
    available_product_count: int
    low_stock_count: int
    out_of_stock_count: int
    near_expiry_count: int
    alerts: list[DashboardAlert]
    recent_events: list[DashboardEvent]
    recent_transactions: list[TransactionResponse]
    low_stock_alerts: list[ProductResponse]
    recent_activity: list[ActivityResponse]
    intelligence: dict


class PreferencesResponse(BaseModel):
    """Application preferences stored in SQLite."""

    active_shop_id: Optional[int]
    preferred_language: LanguageCode
    preferred_language_name: str
    onboarding_completed: bool
    updated_at: str


class PreferencesUpdate(BaseModel):
    """Partial update payload for application preferences."""

    active_shop_id: Optional[int] = None
    preferred_language: Optional[LanguageCode] = None
    onboarding_completed: Optional[bool] = None


def language_display_name(code: str) -> str:
    """Return human-readable English name for a language code."""
    return ALLOWED_LANGUAGES.get(code, "Tamil")
