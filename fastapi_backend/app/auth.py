from jose import jwt, JWTError
from jose.exceptions import ExpiredSignatureError
import os
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

load_dotenv()

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'django-insecure-key-change-in-production')
ALGORITHM = "HS256"


def verify_token(token: str):
    """
    Verify JWT token and extract user information
    Returns user data dict or None if invalid
    """
    try:
        # Decode the JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        # Extract user information
        user_id = payload.get('user_id')
        email = payload.get('email')

        if user_id is None:
            logger.warning("Token missing user_id")
            return None

        return {
            'user_id': int(user_id),
            'email': email
        }

    except ExpiredSignatureError:
        logger.warning("Token has expired")
        return None
    except JWTError as e:
        logger.warning(f"Invalid JWT token: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error verifying token: {e}")
        return None


def extract_user_from_token(token: str):
    """Alias for verify_token for clarity"""
    return verify_token(token)