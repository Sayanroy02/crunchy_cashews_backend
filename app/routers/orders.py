from fastapi import APIRouter, Depends, HTTPException
from app.db.database import get_database
from app.schemas.order import OrderCreate, OrderInDB
from app.services.payment import create_razorpay_order, verify_razorpay_payment
from app.routers.auth import get_current_user
from bson import ObjectId
from datetime import datetime

router = APIRouter(tags=["Orders"])


@router.post("/")
async def create_order(order: OrderCreate, db=Depends(get_database)):
    order_dict = order.dict()
    
    # Check COD or Razorpay
    if order.payment_mode == "Razorpay":
        # Create Razorpay Order
        amount_in_paise = int(order.total_amount * 100)
        rzp_order = create_razorpay_order(amount=amount_in_paise)
        order_dict["razorpay_order_id"] = rzp_order["id"]
        order_dict["payment_status"] = "Pending"
    else:
        order_dict["payment_status"] = "COD"
        order_dict["status"] = "Accepted"  # Auto accepted for COD
        
    order_dict["created_at"] = datetime.utcnow()
    result = await db.orders.insert_one(order_dict)
    
    response = {"order_id": str(result.inserted_id)}
    if order.payment_mode == "Razorpay":
        response["razorpay_order_id"] = rzp_order["id"]
        
    return response

@router.post("/verify")
async def verify_payment(order_id: str, razorpay_payment_id: str, razorpay_signature: str, db=Depends(get_database)):
    order = await db.orders.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    is_valid = verify_razorpay_payment(
        razorpay_order_id=order["razorpay_order_id"],
        razorpay_payment_id=razorpay_payment_id,
        razorpay_signature=razorpay_signature
    )
    
    if is_valid:
        await db.orders.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {
                "payment_status": "Paid",
                "razorpay_payment_id": razorpay_payment_id,
                "status": "Accepted"
            }}
        )
        return {"msg": "Payment verified successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid signature")

@router.get("/track/{order_id}")
async def track_order(order_id: str, phone: str = None, db=Depends(get_database)):
    try:
        order = await db.orders.find_one({"_id": ObjectId(order_id)})
        if order:
            if phone and order["customer"]["phone"] != phone:
                raise HTTPException(status_code=403, detail="Phone number mismatch")
            order["_id"] = str(order["_id"])
            if "created_at" in order and hasattr(order["created_at"], "isoformat"):
                order["created_at"] = order["created_at"].isoformat()
            return order
    except HTTPException:
        raise
    except Exception:
        pass
    raise HTTPException(status_code=404, detail="Order not found")

@router.get("/my-orders")
async def get_my_orders(db=Depends(get_database), current_user=Depends(get_current_user)):
    """Get all orders for the logged-in user (matched by email)."""
    user_email = current_user.get("email") or current_user.get("sub")
    orders = await db.orders.find({"customer.email": user_email}).sort("created_at", -1).to_list(100)
    for o in orders:
        o["_id"] = str(o["_id"])
        if "created_at" in o and hasattr(o["created_at"], "isoformat"):
            o["created_at"] = o["created_at"].isoformat()
        if "cancelled_at" in o and hasattr(o["cancelled_at"], "isoformat"):
            o["cancelled_at"] = o["cancelled_at"].isoformat()
        if "delivered_at" in o and hasattr(o["delivered_at"], "isoformat"):
            o["delivered_at"] = o["delivered_at"].isoformat()
    return orders

@router.put("/cancel/{order_id}")
async def cancel_order(order_id: str, db=Depends(get_database), current_user=Depends(get_current_user)):
    """Allow customer to cancel an order if it hasn't been dispatched yet."""
    try:
        order = await db.orders.find_one({"_id": ObjectId(order_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid order ID")
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    cancellable = {"Pending", "Accepted", "Order placed"}
    current_status = order.get("status", "")
    if current_status not in cancellable:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel — order is already '{current_status}'. Only Pending/Accepted orders can be cancelled."
        )
    result = await db.orders.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"status": "Cancelled", "cancelled_at": datetime.utcnow()}}
    )
    if result.modified_count == 1:
        return {"msg": "Order cancelled successfully"}
    raise HTTPException(status_code=500, detail="Failed to cancel order")
