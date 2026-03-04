from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.database import connect_to_mongo, close_mongo_connection
import os
from datetime import datetime

app = FastAPI(title=settings.PROJECT_NAME)

# Get absolute path for frontend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

# Ensure static and templates exist (just in case)
os.makedirs(os.path.join(FRONTEND_DIR, "static", "css"), exist_ok=True)
os.makedirs(os.path.join(FRONTEND_DIR, "static", "js"), exist_ok=True)
os.makedirs(os.path.join(FRONTEND_DIR, "static", "images"), exist_ok=True)
os.makedirs(os.path.join(FRONTEND_DIR, "templates"), exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.middleware("http")
async def log_traffic(request: Request, call_next):
    response = await call_next(request)
    
    # We only care about page loads or specific API hits, but for simplicity, let's log everything not static/options
    if request.method in ["GET", "POST"] and not request.url.path.startswith("/static"):
        try:
            from app.db.database import get_database
            db = get_database()
            if db is not None:
                # Capture basic traffic info
                traffic_data = {
                    "ip_address": request.client.host if request.client else "unknown",
                    "path": request.url.path,
                    "method": request.method,
                    "user_agent": request.headers.get("user-agent", "unknown"),
                    "timestamp": datetime.utcnow()
                }
                # Fire and forget
                await db["site_traffic"].insert_one(traffic_data)
        except Exception as e:
            print(f"Error logging traffic: {e}")
            
    return response

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

# Placeholder for routers inclusion
from app.routers import auth, products, orders, admin, contact, pages, cms, traffic, pincodes

app.include_router(auth.router, prefix="/api/auth")
app.include_router(products.router, prefix="/api/products")
app.include_router(orders.router, prefix="/api/orders")
app.include_router(admin.router, prefix="/api/admin")
app.include_router(contact.router, prefix="/api/contact")
app.include_router(cms.router, prefix="/api/cms")
app.include_router(traffic.router, prefix="/api/traffic")
app.include_router(pincodes.router, prefix="/api/pincodes")
app.include_router(pages.router)

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}
