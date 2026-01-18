from tortoise import fields
from app.models.base import WatermelonDBModel

class PasswordResetToken(WatermelonDBModel):
    user = fields.ForeignKeyField(
        "models.User",
        related_name="password_resets",
        on_delete=fields.CASCADE
    )
    token = fields.CharField(max_length=255, unique=True, index=True)
    expires_at = fields.DatetimeField()
    used_at = fields.DatetimeField(null=True)
    
    class Meta:
        table = "password_reset_tokens"
