"""
Authentication utilities: JWT tokens and password hashing.
"""
import jwt
from datetime import datetime, timedelta
from typing import Optional, Tuple
from werkzeug.security import generate_password_hash, check_password_hash
from config import get_config


def hash_password(password: str) -> str:
    """Hash a password using werkzeug's secure hashing."""
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    return check_password_hash(password_hash, password)


def create_token(user_id: int, email: str, role: str, expires_in: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    
    Args:
        user_id: User's ID
        email: User's email
        role: User's role ('candidate' or 'admin')
        expires_in: Optional custom expiration time
    
    Returns:
        JWT token string
    """
    config = get_config()
    
    if expires_in is None:
        expires_in = config.JWT_ACCESS_TOKEN_EXPIRES
    
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "exp": datetime.utcnow() + expires_in,
        "iat": datetime.utcnow(),
    }
    
    return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm="HS256")


def verify_token(token: str) -> Tuple[bool, Optional[dict], Optional[str]]:
    """
    Verify a JWT token.
    
    Args:
        token: JWT token string
    
    Returns:
        Tuple of (success, payload, error_message)
    """
    config = get_config()
    
    try:
        payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=["HS256"])
        return True, payload, None
    except jwt.ExpiredSignatureError:
        return False, None, "Token has expired"
    except jwt.InvalidTokenError as e:
        return False, None, f"Invalid token: {str(e)}"


def create_refresh_token(user_id: int) -> str:
    """Create a refresh token with longer expiration."""
    config = get_config()
    
    payload = {
        "user_id": user_id,
        "type": "refresh",
        "exp": datetime.utcnow() + config.JWT_REFRESH_TOKEN_EXPIRES,
        "iat": datetime.utcnow(),
    }
    
    return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm="HS256")

