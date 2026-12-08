from pydantic import BaseModel, Field
from datetime import datetime, timezone


class WeightHistory(BaseModel):
    user_id: int
    weight_kg: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
 