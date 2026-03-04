from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not isinstance(v, str):
            raise ValueError("Invalid ObjectId")
        return v

class UserBase(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    role: str = "customer" # 'customer' or 'admin'
    phone: Optional[str] = None
    address: Optional[str] = None
    liked_products: List[str] = []

class UserCreate(UserBase):
    password: str

class UserInDB(UserBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {str: str}

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
