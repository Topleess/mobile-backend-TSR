"""
SOS request endpoints - emergency assistance requests
"""
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, HTTPException, status, Depends

from app.api.v1.schemas import SOSRequestCreate, SOSRequestResponse
from app.models.sos_request import SOSRequest
from app.models.user import User
from app.core.dependencies import get_current_user


router = APIRouter(prefix="/sos", tags=["SOS Requests"])


@router.post("", response_model=SOSRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_sos_request(data: SOSRequestCreate):
    """
    Create a new SOS request
    
    Accepts emergency requests from users with their contact information
    and message. Can be used by both authenticated and unauthenticated users.
    """
    # Try to find user by email for linking
    user = await User.filter(email=data.user_email).first()
    
    # Create SOS request
    sos_request = await SOSRequest.create(
        user_email=data.user_email,
        phone_number=data.phone_number,
        message=data.message,
        request_time=datetime.now(timezone.utc),
        user_id=user.id if user else None
    )
    
    return SOSRequestResponse(
        id=sos_request.id,
        user_email=sos_request.user_email,
        phone_number=sos_request.phone_number,
        message=sos_request.message,
        request_time=sos_request.request_time,
        created_at=sos_request.created_at
    )


@router.get("/list", response_model=List[SOSRequestResponse])
async def list_sos_requests(current_user: User = Depends(get_current_user)):
    """
    List all SOS requests (for authenticated users)
    
    This endpoint can be used by administrators or to show users their own requests.
    Currently returns all requests - in production, you may want to filter by user or role.
    """
    # Get all SOS requests (not deleted)
    requests = await SOSRequest.filter(deleted_at=None).all()
    
    return [
        SOSRequestResponse(
            id=req.id,
            user_email=req.user_email,
            phone_number=req.phone_number,
            message=req.message,
            request_time=req.request_time,
            created_at=req.created_at
        )
        for req in requests
    ]
