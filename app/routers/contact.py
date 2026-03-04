from fastapi import APIRouter, Depends
from app.db.database import get_database
from app.schemas.contact import EnquiryCreate, FactoryVisitCreate
from app.routers.auth import get_current_admin, get_current_user
from bson import ObjectId
from datetime import datetime

router = APIRouter(tags=["Contact"])

@router.post("/enquiry")
async def create_enquiry(enquiry: EnquiryCreate, db=Depends(get_database)):
    enquiry_dict = enquiry.dict()
    enquiry_dict["created_at"] = datetime.utcnow().isoformat()
    await db.enquiries.insert_one(enquiry_dict)
    return {"msg": "Enquiry submitted successfully"}

@router.post("/visit")
async def create_visit(visit: FactoryVisitCreate, db=Depends(get_database)):
    visit_dict = visit.dict()
    visit_dict["created_at"] = datetime.utcnow().isoformat()
    visit_dict["status"] = "Pending"
    await db.visits.insert_one(visit_dict)
    return {"msg": "Visit requested successfully"}

@router.get("/enquiries", dependencies=[Depends(get_current_admin)])
async def get_enquiries(db=Depends(get_database)):
    enquiries = await db.enquiries.find().sort("created_at", -1).to_list(100)
    for e in enquiries:
        e["_id"] = str(e["_id"])
    return enquiries

@router.get("/visits", dependencies=[Depends(get_current_admin)])
async def get_visits(db=Depends(get_database)):
    visits = await db.visits.find().sort("created_at", -1).to_list(100)
    for v in visits:
        v["_id"] = str(v["_id"])
    return visits

@router.get("/my-enquiries")
async def get_my_enquiries(current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    enquiries = await db.enquiries.find({"email": current_user.get("email")}).sort("created_at", -1).to_list(100)
    for e in enquiries:
        e["_id"] = str(e["_id"])
    return enquiries

@router.get("/my-visits")
async def get_my_visits(current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    visits = await db.visits.find({"email": current_user.get("email")}).sort("created_at", -1).to_list(100)
    for v in visits:
        v["_id"] = str(v["_id"])
    return visits

from pydantic import BaseModel
class AdminUpdateSchema(BaseModel):
    status: str
    admin_notes: str = None

@router.patch("/enquiries/{id}/status", dependencies=[Depends(get_current_admin)])
async def update_enquiry_status(id: str, update_data: AdminUpdateSchema, db=Depends(get_database)):
    result = await db.enquiries.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": update_data.status, "admin_notes": update_data.admin_notes, "responded": True}}
    )
    if result.modified_count == 0:
        return {"msg": "Enquiry not found or already up to date"}
    return {"msg": "Enquiry updated"}

@router.patch("/visits/{id}/status", dependencies=[Depends(get_current_admin)])
async def update_visit_status(id: str, update_data: AdminUpdateSchema, db=Depends(get_database)):
    result = await db.visits.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": update_data.status, "admin_notes": update_data.admin_notes}}
    )
    if result.modified_count == 0:
        return {"msg": "Visit request not found or already up to date"}
    return {"msg": "Visit status updated"}
