from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Any
from datetime import datetime

class BlogBase(BaseModel):
    title: str
    content: str
    image_url: Optional[str] = None

class BlogCreate(BlogBase):
    pass

class BlogInDB(BlogBase):
    id: str = Field(alias="_id")
    author: Optional[str] = None
    slug: Optional[str] = None
    tags: Optional[List[str]] = []
    views: Optional[int] = 0
    created_at: Optional[str] = None

    @field_validator("id", mode="before")
    @classmethod
    def convert_objectid(cls, v: Any) -> str:
        return str(v)

    class Config:
        populate_by_name = True

