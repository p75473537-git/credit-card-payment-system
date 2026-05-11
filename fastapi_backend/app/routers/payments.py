from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional
import random
import uuid
from datetime import datetime
from ..schemas import PaymentRequest, PaymentResponse, TransactionStatus
from ..dependencies import get_current_user
from ..database import get_db_connection, get_db_cursor
from ..services.payment_service import process_payment_with_bank

router = APIRouter()


@router.post("/process-payment", response_model=PaymentResponse)
async def process_payment(
        payment_request: PaymentRequest,
        user_id: int = Depends(get_current_user)
):
    """
    Process a payment transaction
    """
    # Validate card belongs to user
    with get_db_connection() as conn:
        with get_db_cursor(conn) as cursor:
            cursor.execute(
                "SELECT id, masked_number, last_four FROM cards WHERE id = %s AND user_id = %s AND is_active = 1",
                (payment_request.card_id, user_id)
            )
            card = cursor.fetchone()

            if not card:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Card not found or inactive"
                )

            # Create transaction record with PENDING status
            transaction_id = f"TXN{uuid.uuid4().hex[:12].upper()}"
            cursor.execute(
                """
                INSERT INTO transactions (transaction_id, user_id, card_id, amount, currency, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (transaction_id, user_id, payment_request.card_id,
                 payment_request.amount, payment_request.currency,
                 TransactionStatus.PENDING, datetime.now())
            )
            conn.commit()

    # Process payment with mock bank
    payment_result = await process_payment_with_bank(payment_request)

    # Update transaction status
    with get_db_connection() as conn:
        with get_db_cursor(conn) as cursor:
            cursor.execute(
                "UPDATE transactions SET status = %s WHERE transaction_id = %s",
                (payment_result["status"], transaction_id)
            )
            conn.commit()

    return PaymentResponse(
        transaction_id=transaction_id,
        status=payment_result["status"],
        message=payment_result["message"],
        amount=payment_request.amount,
        currency=payment_request.currency,
        timestamp=datetime.now().isoformat()
    )