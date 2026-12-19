from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class CompetitorInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    website: HttpUrl


class ProductInput(BaseModel):
    brand: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=100)
    ram_gb: int = Field(gt=0, le=128)
    storage_gb: int = Field(gt=0, le=4096)
    category: str = Field(default="Smartphones", min_length=1, max_length=80)


class Observation(BaseModel):
    competitor: str = Field(min_length=2, max_length=80)
    product: ProductInput
    external_id: str = Field(min_length=1, max_length=200)
    source_url: HttpUrl
    observed_at: datetime
    price: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    mrp: Decimal | None = Field(default=None, gt=0, le=10000000, decimal_places=2)
    conditional_offer: str = Field(default="", max_length=500)
    availability: Literal["in_stock", "out_of_stock", "unknown"] = "unknown"

    @field_validator("observed_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Use an ISO timestamp with timezone")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def valid_mrp(self):
        if self.mrp is not None and self.mrp < self.price:
            raise ValueError("MRP cannot be below regular price")
        return self


class ReviewInput(BaseModel):
    competitor: str = Field(min_length=2, max_length=80)
    product: ProductInput
    external_id: str = Field(min_length=1, max_length=200)
    source_url: HttpUrl
    observed_at: datetime
    review_id: str = Field(min_length=1, max_length=200)
    rating: int = Field(ge=1, le=5)
    body: str = Field(min_length=3, max_length=4000)

    @field_validator("observed_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Use an ISO timestamp with timezone")
        return value.astimezone(timezone.utc)


class ImportBatch(BaseModel):
    observations: list[Observation] = Field(default_factory=list, max_length=1000)
    reviews: list[ReviewInput] = Field(default_factory=list, max_length=1000)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    use_llm: bool = False
