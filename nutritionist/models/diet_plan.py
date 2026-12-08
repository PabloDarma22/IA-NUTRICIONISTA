from pydantic import BaseModel, Field
from datetime import datetime, timezone


class DietPlan(BaseModel):
    user_id: int
    details: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


    
