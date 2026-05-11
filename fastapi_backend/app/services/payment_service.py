import random
import asyncio
from ..config import settings
from ..schemas import PaymentRequest, TransactionStatus


async def process_payment_with_bank(payment_request: PaymentRequest):
    """
    Simulate payment processing with a mock bank
    """
    # Simulate network delay
    await asyncio.sleep(random.uniform(1, 3))

    # Determine success/failure based on success rate
    is_success = random.random() < settings.PAYMENT_SUCCESS_RATE

    if is_success:
        return {
            "status": TransactionStatus.SUCCESS,
            "message": "Payment processed successfully",
            "bank_reference": f"BK{random.randint(100000, 999999)}"
        }
    else:
        error_messages = [
            "Insufficient funds",
            "Card declined by bank",
            "Transaction timeout",
            "Bank system error"
        ]
        return {
            "status": TransactionStatus.FAILED,
            "message": random.choice(error_messages)
        }