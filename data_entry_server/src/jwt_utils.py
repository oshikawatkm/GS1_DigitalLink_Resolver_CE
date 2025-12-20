"""
JWT (JSON Web Token) utilities for authentication

This module provides functions for generating and verifying JWT tokens
for secure API authentication.
"""

import jwt
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple


# JWT Configuration
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = int(os.environ.get('JWT_EXPIRATION_HOURS', '24'))  # Default: 24 hours


def get_jwt_secret() -> str:
    """
    Get the JWT secret key from environment variables.

    Returns:
        str: JWT secret key

    Raises:
        ValueError: If JWT_SECRET_KEY is not set
    """
    secret = os.environ.get('JWT_SECRET_KEY')
    if not secret:
        raise ValueError(
            "JWT_SECRET_KEY environment variable is not set. "
            "Please set it to a strong random string."
        )
    return secret


def generate_jwt_token(username: str, additional_claims: Optional[Dict] = None) -> Dict:
    """
    Generate a JWT token for the given username.

    Args:
        username: Username to include in the token
        additional_claims: Optional additional claims to include in the token

    Returns:
        dict: Dictionary containing:
            - token: The JWT token string
            - token_type: Always "Bearer"
            - expires_in: Expiration time in seconds
            - expires_at: ISO formatted expiration timestamp

    Example:
        >>> result = generate_jwt_token("admin")
        >>> print(result['token'])
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'
    """
    try:
        # Calculate expiration time
        expiration_time = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)

        # Create payload
        payload = {
            'sub': username,  # Subject (username)
            'iat': datetime.utcnow(),  # Issued at
            'exp': expiration_time,  # Expiration time
        }

        # Add additional claims if provided
        if additional_claims:
            payload.update(additional_claims)

        # Generate token
        token = jwt.encode(
            payload,
            get_jwt_secret(),
            algorithm=JWT_ALGORITHM
        )

        # Calculate expires_in (seconds until expiration)
        expires_in = int((expiration_time - datetime.utcnow()).total_seconds())

        return {
            'token': token,
            'token_type': 'Bearer',
            'expires_in': expires_in,
            'expires_at': expiration_time.isoformat() + 'Z'
        }

    except Exception as e:
        raise RuntimeError(f"Failed to generate JWT token: {str(e)}")


def verify_jwt_token(token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
    """
    Verify and decode a JWT token.

    Args:
        token: JWT token string to verify

    Returns:
        tuple: (is_valid, payload, error_message)
            - is_valid: True if token is valid, False otherwise
            - payload: Decoded token payload if valid, None otherwise
            - error_message: Error message if invalid, None if valid

    Example:
        >>> is_valid, payload, error = verify_jwt_token(token_string)
        >>> if is_valid:
        ...     print(f"Username: {payload['sub']}")
        ... else:
        ...     print(f"Error: {error}")
    """
    try:
        # Decode and verify token
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[JWT_ALGORITHM]
        )

        return True, payload, None

    except jwt.ExpiredSignatureError:
        return False, None, "Token has expired"

    except jwt.InvalidTokenError as e:
        return False, None, f"Invalid token: {str(e)}"

    except ValueError as e:
        # JWT_SECRET_KEY not set
        return False, None, str(e)

    except Exception as e:
        return False, None, f"Token verification failed: {str(e)}"


def get_token_expiration_info(token: str) -> Optional[Dict]:
    """
    Get expiration information from a token without full verification.
    Useful for checking if a token is about to expire.

    Args:
        token: JWT token string

    Returns:
        dict or None: Dictionary with expiration info if token can be decoded,
                      None if token is malformed
            - exp: Expiration timestamp
            - iat: Issued at timestamp
            - time_until_expiration: Seconds until expiration (negative if expired)
            - is_expired: Boolean indicating if token is expired
    """
    try:
        # Decode without verification (just to read claims)
        payload = jwt.decode(
            token,
            options={"verify_signature": False}
        )

        if 'exp' not in payload:
            return None

        expiration_time = datetime.fromtimestamp(payload['exp'])
        issued_time = datetime.fromtimestamp(payload['iat']) if 'iat' in payload else None

        time_until_expiration = (expiration_time - datetime.utcnow()).total_seconds()

        return {
            'exp': payload['exp'],
            'iat': payload.get('iat'),
            'expiration_time': expiration_time.isoformat() + 'Z',
            'time_until_expiration': int(time_until_expiration),
            'is_expired': time_until_expiration < 0
        }

    except Exception:
        return None


def extract_username_from_token(token: str) -> Optional[str]:
    """
    Extract username from a token without full verification.

    Args:
        token: JWT token string

    Returns:
        str or None: Username if found, None otherwise
    """
    is_valid, payload, _ = verify_jwt_token(token)
    if is_valid and payload:
        return payload.get('sub')
    return None


# Token refresh functionality (for future use)
def should_refresh_token(token: str, refresh_threshold_hours: int = 1) -> bool:
    """
    Check if a token should be refreshed based on remaining time.

    Args:
        token: JWT token string
        refresh_threshold_hours: Hours before expiration to trigger refresh

    Returns:
        bool: True if token should be refreshed, False otherwise
    """
    info = get_token_expiration_info(token)
    if not info:
        return True  # If we can't read the token, it should be refreshed

    if info['is_expired']:
        return True

    # Check if token expires within threshold
    threshold_seconds = refresh_threshold_hours * 3600
    return info['time_until_expiration'] < threshold_seconds
