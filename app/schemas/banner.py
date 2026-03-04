from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any

class BannerBase(BaseModel):
    title: str
    image_url: Optional[str] = ""
    link: Optional[str] = None
    active: bool = True

class BannerCreate(BannerBase):
    pass

class BannerInDB(BannerBase):
    id: str = Field(alias="_id")

    @field_validator("id", mode="before")
    @classmethod
    def convert_objectid(cls, v: Any) -> str:
        return str(v)

    class Config:
        populate_by_name = True
