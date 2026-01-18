"""
Pydantic schemas for API request/response validation
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ============= Auth Schemas =============

class UserRegister(BaseModel):
    """User registration request"""
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    """User login request"""
    email: EmailStr
    password: str


class JoinFamily(BaseModel):
    """Join existing family by invite code"""
    email: EmailStr
    password: str = Field(..., min_length=6)
    invite_code: str = Field(..., min_length=6, max_length=6)


class Token(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    user_id: str
    family_id: str
    invite_code: str


class UserResponse(BaseModel):
    """User information response"""
    id: UUID
    email: str
    family_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class PasswordResetRequest(BaseModel):
    """Request password reset"""
    email: EmailStr


class PasswordResetResponse(BaseModel):
    """Password reset response"""
    message: str


class ChangePasswordRequest(BaseModel):
    """Change password request"""
    current_password: str
    new_password: str = Field(..., min_length=6)


# ============= Sync Schemas =============

class SyncPullResponse(BaseModel):
    """Response for pull synchronization"""
    changes: Dict[str, Any]
    timestamp: int


class TableChanges(BaseModel):
    """Changes for a single table"""
    created: List[Dict[str, Any]] = []
    updated: List[Dict[str, Any]] = []
    deleted: List[str] = []


class SyncPushRequest(BaseModel):
    """Request for push synchronization"""
    changes: Dict[str, TableChanges]


# ============= File Upload Schemas =============

class FileUploadResponse(BaseModel):
    """File upload response"""
    file_url: str
    filename: str
    size: int


# ============= SOS Request Schemas =============

class SOSRequestCreate(BaseModel):
    """SOS request creation"""
    user_email: EmailStr
    phone_number: str = Field(..., min_length=5, max_length=50)
    message: str = Field(..., min_length=1, max_length=2000)
    request_time: datetime


class SOSRequestResponse(BaseModel):
    """SOS request response"""
    id: UUID
    user_email: str
    phone_number: str
    message: str
    request_time: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True
