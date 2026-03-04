from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class TestimonialBase(BaseModel):
    name: str
    city: str
    state: str
    description: str
    rating: int = Field(default=5, ge=1, le=5)

class TestimonialCreate(TestimonialBase):
    pass

class TestimonialInDB(TestimonialBase):
    id: str = Field(alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    approved: bool = False

    class Config:
        populate_by_name = True
