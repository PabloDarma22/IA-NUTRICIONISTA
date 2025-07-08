from pydantic import BaseModel, Field


class User(BaseModel):
    telegram_id: int 
    sex: str 
    name: str 
    age: int 
    height_cm: str 
    weight_kg: str 
    has_diabetes: str 
    goal: str 