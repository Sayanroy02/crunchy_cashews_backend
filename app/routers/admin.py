from fastapi import APIRouter, Depends, HTTPException
from app.db.database import get_database
from app.routers.auth import get_current_admin
from bson import ObjectId
from datetime import datetime

router = APIRouter(tags=["AdminDashboard"])

@router.get("/dashboard", dependencies=[Depends(get_current_admin)])
async def get_dashboard_stats(db=Depends(get_database)):
    total_orders = await db.orders.count_documents({})
    pending_orders = await db.orders.count_documents({"status": {"$in": ["Order placed", "Pending"]}})
    
    # Today's collection
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    cursor = db.orders.find({"created_at": {"$gte": today}, "payment_status": "Paid"})
    todays_collection = sum([doc["total_amount"] async for doc in cursor])
    
    # Unique order customers
    customers = await db.orders.distinct("customer.phone")
    total_customers = len(customers)
    
    total_registered_users = await db.users.count_documents({})
    total_products = await db.products.count_documents({})

    return {
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "todays_collection": todays_collection,
        "total_customers": total_customers,
        "total_registered_users": total_registered_users,
        "total_products": total_products,
    }

@router.get("/orders", dependencies=[Depends(get_current_admin)])
async def get_all_orders(db=Depends(get_database)):
    orders = await db.orders.find().sort("created_at", -1).to_list(200)
    for o in orders:
        o["_id"] = str(o["_id"])
    return orders

@router.get("/users", dependencies=[Depends(get_current_admin)])
async def get_all_users(db=Depends(get_database)):
    users = await db.users.find().sort("_id", -1).to_list(200)
    for u in users:
        u["_id"] = str(u["_id"])
        u.pop("password", None)
    return users

@router.put("/orders/{order_id}/status", dependencies=[Depends(get_current_admin)])
async def update_order_status(order_id: str, status: str, db=Depends(get_database)):
    valid_statuses = ["Pending", "Accepted", "Dispatched", "Shipped", "Delivered", "Cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    update_data = {"status": status}
    if status == "Delivered":
        update_data["delivered_at"] = datetime.utcnow()
        
    result = await db.orders.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": update_data}
    )
    if result.modified_count == 1:
        return {"msg": "Status updated successfully"}
    raise HTTPException(status_code=404, detail="Order not found")
