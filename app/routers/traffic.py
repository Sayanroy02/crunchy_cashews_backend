from fastapi import APIRouter, Depends
from typing import List, Dict, Any
from app.db.database import get_database
from app.routers.auth import get_current_admin
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/stats")
async def get_traffic_stats(current_admin = Depends(get_current_admin)):
    db = get_database()
    
    # Get total hits
    total_hits = await db["site_traffic"].count_documents({})
    
    # Get total unique visitors (by IP)
    unique_visitors = len(await db["site_traffic"].distinct("ip_address"))
    
    # Get today's hits
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_hits = await db["site_traffic"].count_documents({"timestamp": {"$gte": today}})
    
    # Get popular paths
    pipeline = [
        {"$group": {"_id": "$path", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    popular_paths = []
    async for doc in db["site_traffic"].aggregate(pipeline):
        popular_paths.append({"path": doc["_id"], "hits": doc["count"]})
        
    return {
        "total_page_views": total_hits,
        "unique_visitors": unique_visitors,
        "views_today": today_hits,
        "popular_pages": popular_paths
    }
