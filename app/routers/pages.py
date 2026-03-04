from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
import os
from app.db.database import get_database

router = APIRouter(tags=["Pages"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "frontend", "templates"))

@router.get("/", response_class=HTMLResponse)
async def home_page(request: Request, db=Depends(get_database)):
    products = await db.products.find({"is_available": True}).limit(4).to_list(4)
    for p in products:
        p["_id"] = str(p["_id"])
    return templates.TemplateResponse("index.html", {"request": request, "products": products})

@router.get("/shop", response_class=HTMLResponse)
async def shop_page(request: Request, db=Depends(get_database)):
    products = await db.products.find().to_list(100)
    for p in products:
        p["_id"] = str(p["_id"])
    return templates.TemplateResponse("shop.html", {"request": request, "products": products})

@router.get("/shop/{product_id}", response_class=HTMLResponse)
async def product_detail_page(request: Request, product_id: str, db=Depends(get_database)):
    from bson import ObjectId
    try:
        product = await db.products.find_one({"_id": ObjectId(product_id)})
        if product:
             product["_id"] = str(product["_id"])
             return templates.TemplateResponse("product_detail.html", {"request": request, "product": product})
    except:
        pass
    return templates.TemplateResponse("404.html", {"request": request})

@router.get("/cart")
async def cart_page(request: Request):
    return RedirectResponse(url="/profile?tab=cart", status_code=302)

@router.get("/about", response_class=HTMLResponse)
async def about_page(request: Request):
    return templates.TemplateResponse("about.html", {"request": request})

@router.get("/contact", response_class=HTMLResponse)
async def contact_page(request: Request):
    return templates.TemplateResponse("contact.html", {"request": request})

@router.get("/track")
async def track_page(request: Request):
    return RedirectResponse(url="/profile?tab=orders", status_code=302)

@router.get("/privacy-policy", response_class=HTMLResponse)
async def privacy_policy_page(request: Request):
    return templates.TemplateResponse("privacy.html", {"request": request})

@router.get("/terms-and-conditions", response_class=HTMLResponse)
async def terms_page(request: Request):
    return templates.TemplateResponse("terms.html", {"request": request})

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    return templates.TemplateResponse("profile.html", {"request": request})

@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

# Admin routes mapped to a basic HTML which will load JS for dashboard
@router.get("/admin", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    return templates.TemplateResponse("admin/login.html", {"request": request})

@router.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard_page(request: Request):
    return templates.TemplateResponse("admin/dashboard.html", {"request": request})
