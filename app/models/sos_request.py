"""
SOS Request model - emergency requests from users
"""
from tortoise import fields

from app.models.base import WatermelonDBModel


class SOSRequest(WatermelonDBModel):
    """
    SOS Request model for emergency assistance requests
    """
    
    user_email = fields.CharField(max_length=255, index=True)
    phone_number = fields.CharField(max_length=50)
    message = fields.TextField()
    request_time = fields.DatetimeField()
    
    # Optional foreign key to User if authenticated
    user = fields.ForeignKeyField(
        "models.User",
        related_name="sos_requests",
        on_delete=fields.SET_NULL,
        null=True
    )
    
    class Meta:
        table = "sos_requests"
    
    def __str__(self):
        return f"SOS Request from {self.user_email} at {self.request_time}"
