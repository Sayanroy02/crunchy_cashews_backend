from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from app.db.database import get_database
from app.schemas.product import ProductCreate, ProductUpdate, ProductInDB
from app.routers.auth import get_current_admin
from bson import ObjectId
import os
import shutil

router = APIRouter(tags=["Products"])

@router.get("/")
async def get_products(db=Depends(get_database)):
    products = await db.products.find().to_list(100)
    for p in products:
        p["_id"] = str(p["_id"])
    return products

@router.get("/{id}")
async def get_product(id: str, db=Depends(get_database)):
    product = await db.products.find_one({"_id": ObjectId(id)})
    if product:
        product["_id"] = str(product["_id"])
        return product
    raise HTTPException(status_code=404, detail="Product not found")

@router.post("/", dependencies=[Depends(get_current_admin)])
async def create_product(
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    stock: int = Form(...),
    discount: float = Form(0.0),
    is_available: bool = Form(True),
    category: str = Form("Cashew"),
    file: UploadFile = File(None),
    db=Depends(get_database)
):
    image_url = None
    if file:
        file_location = f"../frontend-next/public/images/products/{file.filename}"
        os.makedirs(os.path.dirname(file_location), exist_ok=True)
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(file.file, file_object)
        image_url = f"/images/products/{file.filename}"

    product = ProductCreate(name=name, description=description, price=price, stock=stock, discount=discount, is_available=is_available, category=category, image_url=image_url)
    product_dict = product.dict()
    result = await db.products.insert_one(product_dict)
    return {"id": str(result.inserted_id)}

@router.delete("/{id}", dependencies=[Depends(get_current_admin)])
async def delete_product(id: str, db=Depends(get_database)):
    result = await db.products.delete_one({"_id": ObjectId(id)})
    if result.deleted_count == 1:
        return {"msg": "Deleted successfully"}
    raise HTTPException(status_code=404, detail="Product not found")

@router.put("/{id}", dependencies=[Depends(get_current_admin)])
async def update_product(
    id: str,
    name: str = Form(None),
    description: str = Form(None),
    price: float = Form(None),
    stock: int = Form(None),
    discount: float = Form(None),
    is_available: bool = Form(None),
    category: str = Form(None),
    image_url: str = Form(None),
    file: UploadFile = File(None),
    db=Depends(get_database)
):
    update_data = {}
    if name is not None: update_data["name"] = name
    if description is not None: update_data["description"] = description
    if price is not None: update_data["price"] = price
    if stock is not None: update_data["stock"] = stock
    if discount is not None: update_data["discount"] = discount
    if is_available is not None: update_data["is_available"] = is_available
    if category is not None: update_data["category"] = category

    # Handle image: new file upload takes priority, then image_url field
    if file and file.filename:
        file_location = f"../frontend-next/public/images/products/{file.filename}"
        os.makedirs(os.path.dirname(file_location), exist_ok=True)
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(file.file, file_object)
        update_data["image_url"] = f"/images/products/{file.filename}"
    elif image_url is not None:
        update_data["image_url"] = image_url

    if not update_data:
        raise HTTPException(status_code=400, detail="No data provided to update")

    result = await db.products.update_one({"_id": ObjectId(id)}, {"$set": update_data})
    if result.modified_count >= 0:
        return {"msg": "Updated successfully"}
    raise HTTPException(status_code=404, detail="Product not found")

