from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

import db_helper
from config import settings
# Import schemas to use for type hinting
import schemas

# --- Hashing Setup ---
# Use bcrypt as the hashing algorithm
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- OAuth2 Scheme ---
# This tells FastAPI which URL to use to get the token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against its hashed version."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hashes a plain password."""
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        # Default expiration time if not provided
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

# --- Dependency for getting current user ---

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Decodes JWT token to get the current user.
    This is a dependency that can be used in path operations to protect routes.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        user_type: str = payload.get("type")
        if email is None or user_type is None:
            raise credentials_exception
        
        # We store the email in the 'sub' (subject) field of the JWT
        token_data = schemas.TokenData(email=email, user_type=user_type)

    except JWTError:
        raise credentials_exception
    
    # Fetch user from DB based on type
    user = None
    if token_data.user_type == "student":
        user = db_helper.get_student_by_email(email=token_data.email)
    elif token_data.user_type == "admin":
        user = db_helper.get_admin_by_email(email=token_data.email)

    if user is None:
        raise credentials_exception
    
    # Add user_type to the user dictionary so it can be checked by other dependencies
    user['user_type'] = token_data.user_type
    return user

async def get_current_admin_user(current_user: dict = Depends(get_current_user)):
    """
    Dependency to ensure the logged-in user is an admin.
    Raises an exception if the user is not an admin.
    """
    if current_user.get("user_type") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Admin privileges required."
        )
    return current_user
