from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime
from typing import Optional, List
from enum import Enum


class TransactionStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class PaymentRequest(BaseModel):
    user_id: int = Field(..., gt=0, description="User ID must be positive")
    card_id: int = Field(..., gt=0, description="Card ID must be positive")
    amount: float = Field(..., gt=0, le=100000, description="Amount between 0 and 100000")
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern="^[A-Z]{3}$",
                          description="3-letter currency code")
    description: Optional[str] = Field(default=None, max_length=500, description="Transaction description")
    cvv: str = Field(..., min_length=3, max_length=4, description="CVV code (3-4 digits)")

    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v: float) -> float:
        """Round amount to 2 decimal places"""
        return round(v, 2)

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Validate currency code"""
        return v.upper()

    @field_validator('cvv')
    @classmethod
    def validate_cvv(cls, v: str) -> str:
        """Validate CVV is numeric"""
        if not v.isdigit():
            raise ValueError('CVV must contain only digits')
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": 1,
                "card_id": 1,
                "amount": 99.99,
                "currency": "USD",
                "description": "Online purchase",
                "cvv": "123"
            }
        }
    )


class PaymentResponse(BaseModel):
    transaction_id: int
    transaction_reference: str
    amount: float
    currency: str
    status: TransactionStatus
    message: str
    processing_time_ms: Optional[int] = None
    timestamp: datetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "transaction_id": 1,
                "transaction_reference": "TXN_20240511_A1B2C3D4",
                "amount": 99.99,
                "currency": "USD",
                "status": "PENDING",
                "message": "Payment is being processed",
                "processing_time_ms": None,
                "timestamp": "2024-05-11T10:30:00"
            }
        }
    )


class TransactionResponse(BaseModel):
    id: int
    user_id: int
    card_id: int
    amount: float
    currency: str
    status: TransactionStatus
    transaction_reference: str
    description: Optional[str] = None
    error_message: Optional[str] = None
    processing_time_ms: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,  # This replaces the old Config class
        json_schema_extra={
            "example": {
                "id": 1,
                "user_id": 1,
                "card_id": 1,
                "amount": 99.99,
                "currency": "USD",
                "status": "SUCCESS",
                "transaction_reference": "TXN_20240511_A1B2C3D4",
                "description": "Online purchase",
                "error_message": None,
                "processing_time_ms": 1234,
                "created_at": "2024-05-11T10:30:00"
            }
        }
    )


class TransactionFilter(BaseModel):
    start_date: Optional[datetime] = Field(default=None, description="Filter by start date")
    end_date: Optional[datetime] = Field(default=None, description="Filter by end date")
    min_amount: Optional[float] = Field(default=None, ge=0, description="Minimum amount filter")
    max_amount: Optional[float] = Field(default=None, ge=0, description="Maximum amount filter")
    status: Optional[TransactionStatus] = Field(default=None, description="Filter by transaction status")

    @field_validator('end_date')
    @classmethod
    def validate_date_range(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """Validate that end_date is after start_date"""
        start_date = info.data.get('start_date')
        if start_date and v and v <= start_date:
            raise ValueError('end_date must be after start_date')
        return v

    @field_validator('max_amount')
    @classmethod
    def validate_amount_range(cls, v: Optional[float], info) -> Optional[float]:
        """Validate that max_amount is greater than min_amount"""
        min_amount = info.data.get('min_amount')
        if min_amount is not None and v is not None and v <= min_amount:
            raise ValueError('max_amount must be greater than min_amount')
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "start_date": "2024-05-01T00:00:00",
                "end_date": "2024-05-31T23:59:59",
                "min_amount": 10.00,
                "max_amount": 1000.00,
                "status": "SUCCESS"
            }
        }
    )


class TransactionSummaryResponse(BaseModel):
    total_transactions: int
    successful_transactions: int
    failed_transactions: int
    pending_transactions: int
    total_amount_processed: float

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_transactions": 150,
                "successful_transactions": 120,
                "failed_transactions": 20,
                "pending_transactions": 10,
                "total_amount_processed": 12500.50
            }
        }
    )


class DailyPaymentSummary(BaseModel):
    date: str
    total_transactions: int
    total_amount: float
    success_count: int
    failed_count: int
    pending_count: int

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "date": "2024-05-11",
                "total_transactions": 50,
                "total_amount": 5000.00,
                "success_count": 40,
                "failed_count": 8,
                "pending_count": 2
            }
        }
    )


class ErrorResponse(BaseModel):
    error: str
    message: str
    status_code: int
    timestamp: datetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "ValidationError",
                "message": "Invalid CVV format",
                "status_code": 400,
                "timestamp": "2024-05-11T10:30:00"
            }
        }
    )