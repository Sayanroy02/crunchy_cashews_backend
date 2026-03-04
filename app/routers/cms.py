from fastapi import APIRouter, Depends, HTTPException, status, Body, Form, UploadFile, File
import os
import shutil
from pathlib import Path
from datetime import datetime
from app.core.config import settings

# Absolute path to the frontend public folder (computed from this file's location)
# This file is at: backend/app/routers/cms.py
# Frontend public is at: frontend-next/public/
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent  # Goes up: routers -> app -> backend -> project-root
_FRONTEND_PUBLIC = _PROJECT_ROOT / "frontend-next" / "public"

from typing import List
from app.db.database import get_database
from app.schemas.banner import BannerCreate, BannerInDB
from app.schemas.blog import BlogCreate, BlogInDB
from app.schemas.testimonial import TestimonialCreate, TestimonialInDB
from bson import ObjectId
from app.routers.auth import get_current_admin

router = APIRouter()

# --- BANNERS ---

@router.get("/banners", response_model=List[BannerInDB])
async def get_active_banners():
    db = get_database()
    banners = await db["banners"].find({"active": True}).to_list(10)
    return banners

@router.get("/admin/banners", response_model=List[BannerInDB])
async def get_all_banners(current_admin = Depends(get_current_admin)):
    db = get_database()
    banners = await db["banners"].find().to_list(100)
    return banners

@router.post("/admin/banners", response_model=BannerInDB)
async def create_banner(
    title: str = Form(...),
    link: str = Form(None),
    file: UploadFile = File(...),
    current_admin = Depends(get_current_admin)
):
    db = get_database()
    active_count = await db["banners"].count_documents({"active": True})
    if active_count >= 6:
        raise HTTPException(status_code=400, detail="Maximum of 6 active banners reached. Deactivate an existing banner first.")
        
    image_url = ""
    if file:
        contents = await file.read()
        if settings.CLOUDINARY_CLOUD_NAME:
            try:
                from app.utils.cloudinary import upload_image
                image_url = upload_image(contents, folder="crunchycashews/banners")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Cloudinary upload failed: {e}")
        else:
            save_dir = _FRONTEND_PUBLIC / "images" / "banners"
            save_dir.mkdir(parents=True, exist_ok=True)
            file_location = save_dir / file.filename
            with open(file_location, "wb+") as file_object:
                file_object.write(contents)
            image_url = f"/images/banners/{file.filename}"

    banner_dict = {
        "title": title,
        "link": link,
        "image_url": image_url,
        "active": True
    }
    
    new_banner = await db["banners"].insert_one(banner_dict)
    created_banner = await db["banners"].find_one({"_id": new_banner.inserted_id})
    return created_banner

@router.delete("/admin/banners/{id}")
async def delete_banner(id: str, current_admin = Depends(get_current_admin)):
    db = get_database()
    result = await db["banners"].delete_one({"_id": ObjectId(id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Banner not found")
    return {"message": "Banner deleted successfully"}

# --- BLOGS ---

@router.get("/blogs", response_model=List[BlogInDB])
async def get_all_blogs():
    db = get_database()
    blogs = await db["blogs"].find().sort("created_at", -1).to_list(100)
    for b in blogs:
        b["_id"] = str(b["_id"])
    return blogs

@router.get("/blogs/{id}", response_model=BlogInDB)
async def get_blog(id: str):
    db = get_database()
    blog = await db["blogs"].find_one({"_id": ObjectId(id)})
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    blog["_id"] = str(blog["_id"])
    return blog

@router.post("/admin/blogs", response_model=BlogInDB)
async def create_blog(
    title: str = Form(...),
    author: str = Form(...),
    slug: str = Form(...),
    content: str = Form(...),
    tags: str = Form(""),
    file: UploadFile = File(None),
    current_admin = Depends(get_current_admin)
):
    db = get_database()
    
    image_url = ""
    if file and file.filename:
        contents = await file.read()
        if settings.CLOUDINARY_CLOUD_NAME:
            try:
                from app.utils.cloudinary import upload_image
                image_url = upload_image(contents, folder="crunchycashews/blogs")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Cloudinary upload failed: {e}")
        else:
            save_dir = _FRONTEND_PUBLIC / "images" / "blogs"
            save_dir.mkdir(parents=True, exist_ok=True)
            file_location = save_dir / file.filename
            with open(file_location, "wb+") as file_object:
                file_object.write(contents)
            image_url = f"/images/blogs/{file.filename}"
    blog_dict = {
        "title": title,
        "author": author,
        "slug": slug,
        "content": content,
        "tags": [t.strip() for t in tags.split(",") if t.strip()],
        "image_url": image_url,
        "views": 0,
        "created_at": datetime.utcnow().isoformat(),
    }
    
    new_blog = await db["blogs"].insert_one(blog_dict)
    created_blog = await db["blogs"].find_one({"_id": new_blog.inserted_id})
    return created_blog

@router.put("/admin/blogs/{id}")
async def update_blog(
    id: str,
    title: str = Form(...),
    author: str = Form(...),
    slug: str = Form(...),
    content: str = Form(...),
    tags: str = Form(""),
    file: UploadFile = File(None),
    current_admin = Depends(get_current_admin)
):
    db = get_database()
    update_data = {
        "title": title,
        "author": author,
        "slug": slug,
        "content": content,
        "tags": [t.strip() for t in tags.split(",") if t.strip()],
    }
    if file and file.filename:
        contents = await file.read()
        if settings.CLOUDINARY_CLOUD_NAME:
            try:
                from app.utils.cloudinary import upload_image
                update_data["image_url"] = upload_image(contents, folder="crunchycashews/blogs")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Cloudinary upload failed: {e}")
        else:
            save_dir = _FRONTEND_PUBLIC / "images" / "blogs"
            save_dir.mkdir(parents=True, exist_ok=True)
            file_location = save_dir / file.filename
            with open(file_location, "wb+") as file_object:
                file_object.write(await file.read())
            update_data["image_url"] = f"/images/blogs/{file.filename}"
    result = await db["blogs"].update_one({"_id": ObjectId(id)}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Blog not found")
    updated = await db["blogs"].find_one({"_id": ObjectId(id)})
    updated["_id"] = str(updated["_id"])
    return updated

@router.delete("/admin/blogs/{id}")
async def delete_blog(id: str, current_admin = Depends(get_current_admin)):
    db = get_database()
    result = await db["blogs"].delete_one({"_id": ObjectId(id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Blog not found")
    return {"message": "Blog deleted successfully"}

# --- TESTIMONIALS ---

@router.get("/testimonials", response_model=List[TestimonialInDB])
async def get_approved_testimonials():
    db = get_database()
    testimonials = await db["testimonials"].find({"approved": True}).sort("created_at", -1).to_list(100)
    for t in testimonials:
        t["_id"] = str(t["_id"])
        if "created_at" in t and hasattr(t["created_at"], "isoformat"):
            t["created_at"] = t["created_at"].isoformat()
    return testimonials

@router.post("/testimonials", response_model=TestimonialInDB)
async def submit_testimonial(testimonial: TestimonialCreate):
    db = get_database()
    testi_dict = testimonial.dict()
    testi_dict["approved"] = False
    testi_dict["created_at"] = datetime.utcnow()
    new_testi = await db["testimonials"].insert_one(testi_dict)
    created_testi = await db["testimonials"].find_one({"_id": new_testi.inserted_id})
    if created_testi:
        created_testi["_id"] = str(created_testi["_id"])
        if "created_at" in created_testi and hasattr(created_testi["created_at"], "isoformat"):
            created_testi["created_at"] = created_testi["created_at"].isoformat()
    return created_testi

@router.get("/admin/testimonials", response_model=List[TestimonialInDB])
async def get_all_testimonials(current_admin = Depends(get_current_admin)):
    db = get_database()
    testimonials = await db["testimonials"].find().sort("created_at", -1).to_list(100)
    for t in testimonials:
        t["_id"] = str(t["_id"])
        if "created_at" in t and hasattr(t["created_at"], "isoformat"):
            t["created_at"] = t["created_at"].isoformat()
    return testimonials

@router.patch("/admin/testimonials/{id}/approve")
async def approve_testimonial(id: str, current_admin = Depends(get_current_admin)):
    db = get_database()
    result = await db["testimonials"].update_one(
        {"_id": ObjectId(id)},
        {"$set": {"approved": True}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Testimonial not found or already approved")
    return {"message": "Testimonial approved successfully"}

@router.delete("/admin/testimonials/{id}")
async def delete_testimonial(id: str, current_admin = Depends(get_current_admin)):
    db = get_database()
    result = await db["testimonials"].delete_one({"_id": ObjectId(id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Testimonial not found")
    return {"message": "Testimonial deleted successfully"}
