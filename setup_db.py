import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.security import get_password_hash
from app.core.config import settings

async def setup():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]
    
    # Create Admin
    admin_exists = await db.users.find_one({"username": "admin"})
    if not admin_exists:
        await db.users.insert_one({
            "username": "admin",
            "password": get_password_hash("admin123"),
            "role": "admin"
        })
        print("Admin user created (admin / admin123)")
    else:
        print("Admin user already exists")

    # Create dummy product if empty
    product_count = await db.products.count_documents({})
    if product_count == 0:
        await db.products.insert_many([
            {
                "name": "W240 Premium Cashews (500g)",
                "description": "Large, white whole cashew nuts perfectly roasted.",
                "price": 850,
                "stock": 100,
                "category": "Cashew",
                "image_url": None
            },
            {
                "name": "W320 Standard Cashews (1kg)",
                "description": "Standard size cashews for daily snacking and cooking.",
                "price": 1200,
                "stock": 150,
                "category": "Cashew",
                "image_url": None
            }
        ])
        print("Dummy products created")
        
    client.close()

if __name__ == "__main__":
    asyncio.run(setup())
