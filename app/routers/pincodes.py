from fastapi import APIRouter, Depends, HTTPException
from app.db.database import get_database
from app.routers.auth import get_current_admin
from pydantic import BaseModel
from typing import List

router = APIRouter(tags=["Pincodes"])

class PincodeBody(BaseModel):
    pincode: str

@router.get("/", response_model=List[str])
async def get_deliverable_pincodes(db=Depends(get_database)):
    doc = await db.pincodes.find_one({"_id": "deliverable"})
    if not doc:
        return []
    return doc.get("pincodes", [])

@router.post("/check")
async def check_pincode(body: PincodeBody, db=Depends(get_database)):
    doc = await db.pincodes.find_one({"_id": "deliverable"})
    pincodes = doc.get("pincodes", []) if doc else []
    available = body.pincode in pincodes
    return {"pincode": body.pincode, "available": available}

@router.post("/admin/add", dependencies=[Depends(get_current_admin)])
async def add_pincode(body: PincodeBody, db=Depends(get_database)):
    p = body.pincode.strip()
    if len(p) != 6 or not p.isdigit():
        raise HTTPException(status_code=400, detail="Pincode must be exactly 6 digits")
    await db.pincodes.update_one(
        {"_id": "deliverable"},
        {"$addToSet": {"pincodes": p}},
        upsert=True
    )
    return {"msg": f"Pincode {p} added"}

@router.delete("/admin/remove/{pincode}", dependencies=[Depends(get_current_admin)])
async def remove_pincode(pincode: str, db=Depends(get_database)):
    await db.pincodes.update_one(
        {"_id": "deliverable"},
        {"$pull": {"pincodes": pincode}}
    )
    return {"msg": f"Pincode {pincode} removed"}
