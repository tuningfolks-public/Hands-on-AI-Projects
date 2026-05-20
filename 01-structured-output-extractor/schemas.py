from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


class Invoice(BaseModel):
    invoice_number: str
    date: Optional[str] = None
    vendor_name: Optional[str] = None
    total_amount: Optional[float] = None
    due_date: Optional[str] = None
    line_items: list[str] = Field(default_factory=list)
    currency: str = "USD"


class NewsArticle(BaseModel):
    title: str
    author: Optional[str] = None
    publication_date: Optional[str] = None
    source: Optional[str] = None
    summary: str
    topics: list[str] = Field(default_factory=list)
    sentiment: str = Field(description="positive, negative, or neutral")


class Feedback(BaseModel):
    sentiment: str = Field(description="positive, negative, or neutral")
    rating: Optional[float] = Field(default=None, ge=1, le=5)
    topics: list[str] = Field(default_factory=list)
    key_complaint: Optional[str] = None
    key_praise: Optional[str] = None
    would_recommend: Optional[bool] = None
