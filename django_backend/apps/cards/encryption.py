from cryptography.fernet import Fernet
import base64
import os

# Get encryption key from environment
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')
if not ENCRYPTION_KEY:
    # Generate a key for development (in production, use environment variable)
    ENCRYPTION_KEY = Fernet.generate_key()

cipher = Fernet(ENCRYPTION_KEY)


def encrypt_card_data(card_number):
    """Encrypt card number"""
    encrypted = cipher.encrypt(card_number.encode())
    return base64.b64encode(encrypted).decode()


def decrypt_card_data(encrypted_data):
    """Decrypt card number"""
    decrypted = cipher.decrypt(base64.b64decode(encrypted_data))
    return decrypted.decode()