from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class OrderItem(BaseModel):
    product_id: str
    name: str
    quantity: int
    price: float

class OrderCustomerInfo(BaseModel):
    name: str
    phone: str
    address: str

class OrderBase(BaseModel):
    customer: OrderCustomerInfo
    items: List[OrderItem]
    total_amount: float
    payment_mode: str # 'COD' or 'Razorpay'
    status: str = "Order placed" # 'Order placed', 'Accepted', 'Shipped', 'Delivered', 'Cancelled'

class OrderCreate(OrderBase):
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    razorpay_signature: Optional[str] = None

class OrderInDB(OrderBase):
    id: str = Field(alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    payment_status: str = "Pending"

    class Config:
        populate_by_name = True
