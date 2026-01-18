"""
Authentication endpoints - register, login, join family
"""
from fastapi import APIRouter, HTTPException, status

from app.api.v1.schemas import (
    UserRegister,
    UserLogin,
    Token,
    UserResponse,
    PasswordResetRequest,
    PasswordResetResponse,
    ChangePasswordRequest,
)
from app.core.dependencies import get_current_user
from app.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
)
from app.core.mail import send_reset_email
from app.models.family import Family
from app.models.user import User
from app.models.password_reset import PasswordResetToken
from fastapi import Depends
import secrets
from datetime import datetime, timedelta, timezone


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(data: UserRegister):
    """
    Register new user and auto-create a family
    """
    # Check if user already exists
    existing_user = await User.filter(email=data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create family (without patient data for now)
    family = await Family.create()
    
    # Create user
    password_hash = get_password_hash(data.password)
    user = await User.create(
        email=data.email,
        password_hash=password_hash,
        family_id=family.id,
    )
    
    # Generate JWT token
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return Token(
        access_token=access_token,
        user_id=str(user.id),
        family_id=str(family.id),
        invite_code=family.invite_code,
    )


@router.post("/login", response_model=Token)
async def login(data: UserLogin):
    """
    Login user with email and password
    """
    # Find user
    user = await User.filter(email=data.email).prefetch_related("family").first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Check if user is deleted
    if user.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account has been deleted"
        )
    
    # Verify password
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Generate JWT token
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return Token(
        access_token=access_token,
        user_id=str(user.id),
        family_id=str(user.family_id),
        invite_code=user.family.invite_code,
    )





@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current user information
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        family_id=current_user.family_id,
        created_at=current_user.created_at,
    )

# Password reset endpoint disabled - email service not available
@router.post("/password-reset/request", response_model=PasswordResetResponse)
async def request_password_reset(data: PasswordResetRequest):
    """
    Request password reset email
    """
    user = await User.filter(email=data.email).first()
    # We always return success to prevent email enumeration
    if user:
        # Generate token
        token = secrets.token_urlsafe(32)
        # Save token
        await PasswordResetToken.create(
            user=user,
            token=token,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24)
        )
        # Send email (mocked)
        await send_reset_email(user.email, token)
    
    return PasswordResetResponse(
        message="If an account exists with this email, you will receive password reset instructions."
    )


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Change current user password
    """
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password"
        )
    
    current_user.password_hash = get_password_hash(data.new_password)
    await current_user.save()
    
    return {"message": "Password updated successfully"}
