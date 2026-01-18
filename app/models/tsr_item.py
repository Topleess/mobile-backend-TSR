"""
TSR Item model - Technical Means of Rehabilitation
"""
from tortoise import fields
from app.models.base import WatermelonDBModel

class TSRItem(WatermelonDBModel):
    """
    TSR (Technical Means of Rehabilitation) Item
    Tracks items like wheelchairs, prostheses, or consumables.
    """
    
    user = fields.ForeignKeyField(
        "models.User",
        related_name="tsr_items",
        on_delete=fields.CASCADE
    )
    
    # Override ID to match Frontend generated IDs (NanoID)
    id = fields.CharField(pk=True, max_length=50)
    
    # Match Frontend Item.ts fields
    title = fields.CharField(max_length=500)
    subtitle = fields.CharField(max_length=500, null=True)
    date = fields.CharField(max_length=500, null=True) 
    category = fields.CharField(max_length=500, default='Расходники')
    status = fields.CharField(max_length=500, default='normal')
    icon_type = fields.CharField(max_length=500, default='drop')
    lifespan_percentage = fields.IntField(default=100)
    
    # Details
    lifespan_start = fields.CharField(max_length=500, null=True)
    lifespan_end = fields.CharField(max_length=500, null=True)
    classifier_code = fields.CharField(max_length=500, null=True)
    tru_code = fields.CharField(max_length=500, null=True)
    notes = fields.TextField(null=True)
    
    # Enhanced TSR fields
    item_type = fields.CharField(max_length=500, null=True)
    item_subtype = fields.CharField(max_length=500, null=True)
    quantity = fields.IntField(default=1)
    purchase_date = fields.CharField(max_length=500, null=True)
    replacement_info = fields.TextField(null=True)
    is_consumable = fields.BooleanField(default=False)
    
    # Consumption tracking
    consumption_quantity = fields.IntField(null=True)
    consumption_hours = fields.IntField(null=True)
    replacement_month_period = fields.IntField(null=True)
    
    class Meta:
        table = "tsr_items"
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.title} ({self.category})"
