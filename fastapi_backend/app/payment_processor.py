import random
import uuid
from datetime import datetime
from .schemas import PaymentRequest, PaymentResponse, TransactionStatus
import logging

logger = logging.getLogger(__name__)


async def process_payment(payment_request: PaymentRequest) -> PaymentResponse:
    """
    Process payment with 80% success rate for demo
    In production, integrate with actual payment gateway like Stripe, Braintree, etc.
    """
    # Generate unique transaction ID
    transaction_id = str(uuid.uuid4())

    # Simulate payment processing delay
    import asyncio
    await asyncio.sleep(1.5)  # Simulate network/processing delay

    # Simulate payment outcome (80% success rate for demo)
    # In production, this would call an actual payment gateway API
    random_seed = random.random()
    is_successful = random_seed < 0.8

    if is_successful:
        status = TransactionStatus.SUCCESS
        message = "Payment processed successfully"
        logger.info(f"Payment successful: {transaction_id} for amount ${payment_request.amount}")
    else:
        status = TransactionStatus.FAILED
        # Different failure scenarios for realism
        failure_type = random.randint(1, 3)
        if failure_type == 1:
            message = "Payment failed - insufficient funds"
        elif failure_type == 2:
            message = "Payment failed - card declined"
        else:
            message = "Payment failed - processing error"
        logger.error(f"Payment failed: {transaction_id} - {message}")

    # Create response
    response = PaymentResponse(
        transaction_id=transaction_id,
        status=status,
        amount=round(payment_request.amount, 2),
        message=message,
        timestamp=datetime.utcnow()
    )

    # In production, you would:
    # 1. Store transaction in database
    # 2. Send webhook to Django backend
    # 3. Update user balance
    # 4. Send email notifications

    return response


def validate_payment_request(payment_request: PaymentRequest) -> tuple[bool, str]:
    """
    Validate payment request before processing
    Returns (is_valid, error_message)
    """
    if payment_request.amount <= 0:
        return False, "Amount must be greater than 0"

    if payment_request.amount > 100000:
        return False, "Amount exceeds maximum limit"

    if payment_request.user_id <= 0:
        return False, "Invalid user ID"

    if payment_request.card_id <= 0:
        return False, "Invalid card ID"

    return True, ""