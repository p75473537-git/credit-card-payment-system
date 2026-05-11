from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional
from enum import Enum


class TransactionStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class PaymentRequest(BaseModel):
    user_id: int
    card_id: int
    amount: float = Field(..., gt=0, le=100000)
    currency: str = "USD"
    description: Optional[str] = None
    cvv: str = Field(..., min_length=3, max_length=4)

    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        if v > 100000:
            raise ValueError('Amount cannot exceed $100,000')
        return round(v, 2)

    @validator('currency')
    def validate_currency(cls, v):
        v = v.upper()
        allowed = ['USD', 'EUR', 'GBP', 'INR']
        if v not in allowed:
            raise ValueError(f'Currency must be one of {allowed}')
        return v


class PaymentResponse(BaseModel):
    transaction_id: int
    transaction_reference: str
    amount: float
    currency: str
    status: TransactionStatus
    message: str
    processing_time_ms: Optional[int] = None
    timestamp: datetime


class TransactionFilter(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    status: Optional[TransactionStatus] = None


class TransactionResponse(BaseModel):
    id: int
    user_id: int
    card_id: int
    amount: float
    currency: str
    status: TransactionStatus
    transaction_reference: str
    description: Optional[str]
    created_at: datetime
    error_message: Optional[str] = None

    class Config:
        from_attributes = True