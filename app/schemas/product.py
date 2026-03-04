from pydantic import BaseModel, Field
from typing import Optional

class ProductBase(BaseModel):
    name: str
    description: str
    price: float
    discount: float = 0.0
    stock: int
    is_available: bool = True
    image_url: Optional[str] = None
    category: Optional[str] = "Cashew"

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    discount: Optional[float] = None
    stock: Optional[int] = None
    is_available: Optional[bool] = None
    image_url: Optional[str] = None
    category: Optional[str] = None

class ProductInDB(ProductBase):
    id: str = Field(alias="_id")

    class Config:
        populate_by_name = True
