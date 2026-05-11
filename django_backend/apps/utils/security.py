import re
import bcrypt
import hashlib
import secrets
from cryptography.fernet import Fernet
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class PasswordManager:
    """Secure password management"""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')

    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """Verify password against hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except Exception:
            return False

    @staticmethod
    def validate_password_strength(password: str) -> dict:
        """Validate password strength"""
        errors = []

        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")

        if not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter")

        if not re.search(r'[a-z]', password):
            errors.append("Password must contain at least one lowercase letter")

        if not re.search(r'\d', password):
            errors.append("Password must contain at least one digit")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append("Password must contain at least one special character")

        return {
            'is_valid': len(errors) == 0,
            'errors': errors,
            'strength': self._calculate_strength(password)
        }

    @staticmethod
    def _calculate_strength(password: str) -> str:
        """Calculate password strength"""
        score = 0
        if len(password) >= 12: score += 1
        if re.search(r'[A-Z]', password): score += 1
        if re.search(r'[a-z]', password): score += 1
        if re.search(r'\d', password): score += 1
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', password): score += 1

        if score >= 4:
            return 'strong'
        elif score >= 3:
            return 'medium'
        else:
            return 'weak'


class CardNumberValidator:
    """Validate and mask card numbers"""

    @staticmethod
    def validate_luhn(card_number: str) -> bool:
        """Validate card number using Luhn algorithm"""

        def digits_of(n):
            return [int(d) for d in str(n)]

        digits = digits_of(card_number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)

        for d in even_digits:
            checksum += sum(digits_of(d * 2))

        return checksum % 10 == 0

    @staticmethod
    def mask_card_number(card_number: str) -> str:
        """Mask card number for display"""
        card_str = str(card_number).replace(' ', '')
        if len(card_str) == 16:
            return f"**** **** **** {card_str[-4:]}"
        elif len(card_str) == 15:
            return f"**** ****** {card_str[-4:]}"
        else:
            return f"**** {card_str[-4:]}"

    @staticmethod
    def get_card_type(card_number: str) -> str:
        """Detect card type from number"""
        patterns = {
            'VISA': r'^4[0-9]{12}(?:[0-9]{3})?$',
            'MASTERCARD': r'^5[1-5][0-9]{14}$',
            'AMEX': r'^3[47][0-9]{13}$',
            'DISCOVER': r'^6(?:011|5[0-9]{2})[0-9]{12}$',
        }

        for card_type, pattern in patterns.items():
            if re.match(pattern, card_number):
                return card_type
        return 'UNKNOWN'


class DataEncryption:
    """Data encryption for sensitive information"""

    def __init__(self):
        key = settings.SECRET_KEY[:32].encode()
        self.cipher = Fernet(Fernet.generate_key())

    def encrypt(self, data: str) -> str:
        """Encrypt sensitive data"""
        if not data:
            return ''
        return self.cipher.encrypt(data.encode()).decode()

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        if not encrypted_data:
            return ''
        return self.cipher.decrypt(encrypted_data.encode()).decode()


class TokenManager:
    """Secure token management"""

    @staticmethod
    def generate_secure_token(length: int = 32) -> str:
        """Generate cryptographically secure token"""
        return secrets.token_urlsafe(length)

    @staticmethod
    def generate_otp() -> str:
        """Generate 6-digit OTP"""
        return str(secrets.randbelow(900000) + 100000)

    @staticmethod
    def hash_token(token: str) -> str:
        """Hash token for storage"""
        return hashlib.sha256(token.encode()).hexdigest()


class InputSanitizer:
    """Sanitize user inputs"""

    @staticmethod
    def sanitize_string(value: str) -> str:
        """Sanitize string input"""
        if not value:
            return ''

        # Remove control characters
        value = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', value)

        # Remove HTML/script tags
        value = re.sub(r'<[^>]*>', '', value)

        # Escape special characters
        value = value.replace('&', '&amp;')
        value = value.replace('<', '&lt;')
        value = value.replace('>', '&gt;')
        value = value.replace('"', '&quot;')
        value = value.replace("'", '&#x27;')

        # Limit length
        return value[:500]

    @staticmethod
    def sanitize_email(email: str) -> str:
        """Validate and sanitize email"""
        email = InputSanitizer.sanitize_string(email).lower()

        # Validate email format
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            raise ValueError("Invalid email format")

        return email

    @staticmethod
    def sanitize_phone(phone: str) -> str:
        """Sanitize phone number"""
        # Remove non-digits
        phone = re.sub(r'\D', '', phone)

        # Validate length
        if len(phone) < 10 or len(phone) > 15:
            raise ValueError("Invalid phone number length")

        return phone