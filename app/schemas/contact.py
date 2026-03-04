from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class EnquiryBase(BaseModel):
    name: str
    email: str
    phone: str
    message: str

class EnquiryCreate(EnquiryBase):
    pass

class EnquiryInDB(EnquiryBase):
    id: str = Field(alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    responded: bool = False
    status: str = "Pending"
    admin_notes: Optional[str] = None

    class Config:
        populate_by_name = True

class FactoryVisitBase(BaseModel):
    name: str
    email: str
    phone: str
    preferred_date: str
    visitors_count: int

class FactoryVisitCreate(FactoryVisitBase):
    pass

class FactoryVisitInDB(FactoryVisitBase):
    id: str = Field(alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "Pending" # 'Pending', 'Approved', 'Rejected', 'Rescheduled'
    admin_notes: Optional[str] = None

    class Config:
        populate_by_name = True
