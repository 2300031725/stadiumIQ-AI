import datetime
from fastapi import APIRouter, HTTPException, Depends, status
from jose import jwt, JWTError
import bcrypt
from app.config import settings
from app.models import UserRegister, UserLogin, Token
from app.database import db_instance

def hash_password(password: str) -> str:
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    try:
        pwd_bytes = password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(pwd_bytes, hashed_bytes)
    except Exception:
        return False

from app.security import validate_password_strength, sanitize_html

router = APIRouter(prefix="/auth", tags=["auth"])

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

@router.post("/register", response_model=Token)
async def register(user_in: UserRegister):
    # 1. Sanitize input username to protect against XSS
    sanitized_username = sanitize_html(user_in.username)
    if not sanitized_username or len(sanitized_username) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid username. HTML tags are not allowed."
        )

    # 2. Check password entropy/strength
    try:
        validate_password_strength(user_in.password)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Check if user already exists
    existing = await db_instance.get_one("users", {"username": sanitized_username})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    hashed_password = hash_password(user_in.password)
    user_dict = {
        "username": sanitized_username,
        "hashed_password": hashed_password,
        "role": user_in.role,
        "preferred_language": user_in.preferred_language,
        "accessibility_needed": user_in.accessibility_needed,
        "created_at": datetime.datetime.utcnow().isoformat()
    }
    
    saved_user = await db_instance.save_one("users", user_dict)
    
    # Create access token
    token_data = {
        "sub": saved_user["username"],
        "role": saved_user["role"],
        "preferred_language": saved_user["preferred_language"],
        "accessibility_needed": saved_user["accessibility_needed"]
    }
    token = create_access_token(token_data)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": saved_user["role"],
        "username": saved_user["username"],
        "preferred_language": saved_user["preferred_language"],
        "accessibility_needed": saved_user["accessibility_needed"]
    }

@router.post("/login", response_model=Token)
async def login(user_in: UserLogin):
    user = await db_instance.get_one("users", {"username": user_in.username})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    # Verify password
    if not verify_password(user_in.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
        
    token_data = {
        "sub": user["username"],
        "role": user["role"],
        "preferred_language": user["preferred_language"],
        "accessibility_needed": user["accessibility_needed"]
    }
    token = create_access_token(token_data)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"],
        "username": user["username"],
        "preferred_language": user["preferred_language"],
        "accessibility_needed": user["accessibility_needed"]
    }
