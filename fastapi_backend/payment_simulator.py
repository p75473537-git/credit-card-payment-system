import random
import time
import hashlib
from datetime import datetime


class PaymentGatewaySimulator:
    """Simulates a real payment gateway with success/failure scenarios"""

    def __init__(self, success_rate=0.7):
        """
        Initialize the payment simulator

        Args:
            success_rate: float between 0 and 1 (default 0.7 = 70% success rate)
        """
        self.success_rate = success_rate

    def process_payment(self, amount: float, cvv: str):
        """
        Simulate payment processing
        Returns: (success: bool, message: str, gateway_response: dict)
        """
        # Simulate network latency
        processing_time = random.uniform(0.5, 2.0)
        time.sleep(processing_time)

        # Check CVV
        if len(cvv) < 3:
            return False, "Invalid CVV length", {"processing_time_ms": int(processing_time * 1000)}

        # Check amount limits
        if amount > 50000:
            return False, "Amount exceeds daily limit", {"processing_time_ms": int(processing_time * 1000)}

        # Simulate random outcomes based on amount ending
        amount_str = f"{amount:.2f}"
        if amount_str.endswith('.00'):
            success = True
            message = "Payment approved successfully"
            gateway_code = "APPROVED"
        elif amount_str.endswith('.50'):
            success = False
            message = "Payment timeout - Gateway not responding"
            gateway_code = "TIMEOUT"
        elif amount_str.endswith('.99'):
            success = False
            message = "Insufficient funds"
            gateway_code = "DECLINED"
        else:
            # Random outcome with configurable success rate
            success = random.random() < self.success_rate
            if success:
                message = "Payment approved successfully"
                gateway_code = "APPROVED"
            else:
                error_messages = [
                    "Card declined by issuer",
                    "Insufficient funds",
                    "Card expired",
                    "Transaction limit exceeded",
                    "Gateway connection failed"
                ]
                message = random.choice(error_messages)
                gateway_code = "DECLINED"

        # Generate transaction reference
        transaction_ref = hashlib.md5(
            f"{amount}{datetime.now().timestamp()}".encode()
        ).hexdigest()[:16].upper()

        gateway_response = {
            "transaction_reference": transaction_ref,
            "response_code": gateway_code,
            "message": message,
            "processing_time_ms": int(processing_time * 1000),
            "auth_code": hashlib.md5(transaction_ref.encode()).hexdigest()[:6].upper() if success else None
        }

        return success, message, gateway_response