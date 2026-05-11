from sqlalchemy.orm import Session
from sqlalchemy import and_, between, func
from models import Transaction, TransactionStatus
from schemas import TransactionFilter
import hashlib
from datetime import datetime
from typing import List, Tuple, Optional


def create_transaction(db: Session, user_id: int, card_id: int, amount: float, currency: str):
    """Create a new transaction with PENDING status"""
    # Generate unique transaction reference
    transaction_ref = hashlib.md5(
        f"{user_id}{card_id}{amount}{datetime.now().timestamp()}".encode()
    ).hexdigest()[:16].upper()

    db_transaction = Transaction(
        user_id=user_id,
        card_id=card_id,
        amount=amount,
        currency=currency,
        status=TransactionStatus.PENDING,
        transaction_reference=transaction_ref
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


def update_transaction_status(
        db: Session,
        transaction_id: int,
        status: TransactionStatus,
        error_message: str = None,
        processing_time_ms: int = None
):
    """Update transaction status"""
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if transaction:
        transaction.status = status
        if error_message:
            transaction.error_message = error_message
        if processing_time_ms:
            transaction.processing_time_ms = processing_time_ms
        db.commit()
        db.refresh(transaction)
    return transaction


def get_transaction_by_id(db: Session, transaction_id: int):
    """Get transaction by ID"""
    return db.query(Transaction).filter(Transaction.id == transaction_id).first()


def get_user_transactions(
        db: Session,
        user_id: int,
        filters: Optional[TransactionFilter] = None,
        skip: int = 0,
        limit: int = 100
) -> Tuple[List[Transaction], int]:
    """Get transactions for a specific user with filters"""
    query = db.query(Transaction).filter(Transaction.user_id == user_id)

    if filters:
        # Date range filter
        if filters.start_date and filters.end_date:
            query = query.filter(
                and_(
                    Transaction.created_at >= filters.start_date,
                    Transaction.created_at <= filters.end_date
                )
            )
        elif filters.start_date:
            query = query.filter(Transaction.created_at >= filters.start_date)
        elif filters.end_date:
            query = query.filter(Transaction.created_at <= filters.end_date)

        # Amount range filter
        if filters.min_amount and filters.max_amount:
            query = query.filter(
                between(Transaction.amount, filters.min_amount, filters.max_amount)
            )
        elif filters.min_amount:
            query = query.filter(Transaction.amount >= filters.min_amount)
        elif filters.max_amount:
            query = query.filter(Transaction.amount <= filters.max_amount)

        # Status filter
        if filters.status:
            query = query.filter(Transaction.status == filters.status)

    total = query.count()
    transactions = query.order_by(Transaction.created_at.desc()).offset(skip).limit(limit).all()

    return transactions, total


def get_all_transactions(
        db: Session,
        skip: int = 0,
        limit: int = 100
) -> Tuple[List[Transaction], int]:
    """Get all transactions (for admin)"""
    total = db.query(Transaction).count()
    transactions = db.query(Transaction).order_by(
        Transaction.created_at.desc()
    ).offset(skip).limit(limit).all()
    return transactions, total


def get_daily_payment_summary(db: Session, date: datetime = None):
    """Get daily payment summary for admin"""
    if not date:
        date = datetime.now()

    # Get the date part only
    date_str = date.strftime('%Y-%m-%d')

    summary = db.query(
        func.count(Transaction.id).label('total_transactions'),
        func.coalesce(func.sum(Transaction.amount), 0).label('total_amount'),
        Transaction.status
    ).filter(
        func.date(Transaction.created_at) == date_str
    ).group_by(Transaction.status).all()

    return summary


def log_payment_attempt(
        db: Session,
        transaction_id: int,
        request_payload: dict,
        response_payload: dict,
        gateway_code: str = None
):
    """Log payment attempt for audit"""
    transaction = get_transaction_by_id(db, transaction_id)
    if transaction:
        # Store log information in description or create a separate log
        log_entry = f"Payment attempt - Gateway: {gateway_code or 'N/A'}, "
        log_entry += f"Request: {request_payload.get('description', 'No description')}"

        if transaction.description:
            transaction.description = f"{transaction.description}\n{log_entry}"
        else:
            transaction.description = log_entry

        db.commit()
        db.refresh(transaction)

    return transaction


def get_transactions_by_status(
        db: Session,
        status: TransactionStatus,
        skip: int = 0,
        limit: int = 100
) -> Tuple[List[Transaction], int]:
    """Get transactions filtered by status"""
    query = db.query(Transaction).filter(Transaction.status == status)
    total = query.count()
    transactions = query.order_by(Transaction.created_at.desc()).offset(skip).limit(limit).all()
    return transactions, total


def get_transactions_by_date_range(
        db: Session,
        start_date: datetime,
        end_date: datetime,
        skip: int = 0,
        limit: int = 100
) -> Tuple[List[Transaction], int]:
    """Get transactions within a date range"""
    query = db.query(Transaction).filter(
        and_(
            Transaction.created_at >= start_date,
            Transaction.created_at <= end_date
        )
    )
    total = query.count()
    transactions = query.order_by(Transaction.created_at.desc()).offset(skip).limit(limit).all()
    return transactions, total


def get_transaction_summary_by_user(
        db: Session,
        user_id: int
) -> dict:
    """Get transaction summary for a specific user"""
    total_transactions = db.query(Transaction).filter(Transaction.user_id == user_id).count()

    success_count = db.query(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.status == TransactionStatus.SUCCESS
    ).count()

    failed_count = db.query(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.status == TransactionStatus.FAILED
    ).count()

    pending_count = db.query(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.status == TransactionStatus.PENDING
    ).count()

    total_amount = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.status == TransactionStatus.SUCCESS
    ).scalar() or 0

    return {
        "total_transactions": total_transactions,
        "successful_transactions": success_count,
        "failed_transactions": failed_count,
        "pending_transactions": pending_count,
        "total_amount_processed": float(total_amount)
    }


def bulk_update_transaction_status(
        db: Session,
        transaction_ids: List[int],
        status: TransactionStatus
) -> int:
    """Bulk update status for multiple transactions"""
    updated_count = db.query(Transaction).filter(
        Transaction.id.in_(transaction_ids)
    ).update(
        {Transaction.status: status},
        synchronize_session=False
    )
    db.commit()
    return updated_count