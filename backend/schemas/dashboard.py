from pydantic import BaseModel


class Metric(BaseModel):
    label: str
    value: str
    change: str
    tone: str


class PricePoint(BaseModel):
    date: str
    amazon: int
    flipkart: int


class Insight(BaseModel):
    title: str
    summary: str
    confidence: str
    category: str


class DashboardResponse(BaseModel):
    sample_data: bool = True
    last_scan: str
    metrics: list[Metric]
    price_trend: list[PricePoint]
    insights: list[Insight]
