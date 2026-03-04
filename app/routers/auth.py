from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.db.database import get_database
from app.core.security import verify_password, get_password_hash, create_access_token
from app.schemas.user import UserCreate, UserInDB, Token
from datetime import timedelta
from app.core.config import settings
from bson import ObjectId

router = APIRouter(tags=["Auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme), db=Depends(get_database)):
    from app.core.security import jwt
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("username")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = await db.users.find_one({"username": username})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

async def get_current_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not enough privileges")
    return current_user

@router.post("/register")
async def register_user(user: UserCreate, db=Depends(get_database)):
    existing_user = await db.users.find_one({"username": user.username})
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    hashed_password = get_password_hash(user.password)
    new_user = user.dict()
    new_user["password"] = hashed_password
    new_user["role"] = "customer" # Normal user role by default
    new_user["liked_products"] = []
    await db.users.insert_one(new_user)
    return {"msg": "User created successfully"}

@router.post("/login", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db=Depends(get_database)):
    user = await db.users.find_one({"$or": [{"username": form_data.username}, {"email": form_data.username}]})
    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"username": user["username"], "role": user.get("role", "customer")}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

from pydantic import BaseModel
class UserProfileUpdate(BaseModel):
    email: str = None
    phone: str = None
    address: str = None

@router.put("/profile")
async def update_user_profile(profile_data: UserProfileUpdate, current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    update_fields = {}
    if profile_data.email is not None:
        update_fields["email"] = profile_data.email
    if profile_data.phone is not None:
        update_fields["phone"] = profile_data.phone
    if profile_data.address is not None:
        update_fields["address"] = profile_data.address
        
    if not update_fields:
        return {"msg": "No fields to update"}
        
    result = await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": update_fields}
    )
    
    if result.modified_count == 1 or result.matched_count == 1:
        return {"msg": "Profile updated successfully"}
    raise HTTPException(status_code=400, detail="Failed to update profile")
@router.get("/me")
async def read_users_me(current_user: dict = Depends(get_current_user)):
    # Remove sensitive data
    user_data = current_user.copy()
    user_data.pop("password", None)
    user_data["_id"] = str(user_data["_id"])
    return user_data

@router.post("/liked_products/{product_id}")
async def add_liked_product(product_id: str, current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    # Check if product is already in list to avoid duplicates
    if product_id in current_user.get("liked_products", []):
        return {"msg": "Product already in liked products"}
        
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$addToSet": {"liked_products": product_id}}
    )
    return {"msg": "Product added to liked products"}

@router.delete("/liked_products/{product_id}")
async def remove_liked_product(product_id: str, current_user: dict = Depends(get_current_user), db=Depends(get_database)):
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$pull": {"liked_products": product_id}}
    )
    return {"msg": "Product removed from liked products"}

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

class GoogleToken(BaseModel):
    token: str

@router.post("/google", response_model=Token)
async def google_login(google_data: GoogleToken, db=Depends(get_database)):
    try:
        # Verify the token signature and expiration
        idinfo = id_token.verify_oauth2_token(
            google_data.token, 
            google_requests.Request()
            # Note: For production security, explicitly pass CLIENT_ID here.
        )
        email = idinfo.get("email")
        name = idinfo.get("name")
        
        if not email:
            raise ValueError("No email in token")
            
        # Check if user exists by email
        user = await db.users.find_one({"email": email})
        if not user:
            # Auto-register new user via Google
            base_username = email.split('@')[0]
            # Ensure uniqueness
            existing_un = await db.users.find_one({"username": base_username})
            if existing_un:
                import uuid
                base_username = f"{base_username}_{str(uuid.uuid4())[:6]}"
                
            new_user = {
                "username": base_username, 
                "email": email,
                "name": name,
                "role": "customer",
                "liked_products": []
            }
            result = await db.users.insert_one(new_user)
            user = await db.users.find_one({"_id": result.inserted_id})
            
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"username": user.get("username", email), "role": user.get("role", "customer")}, 
            expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer"}
        
    except ValueError as e:
        print(f"Google Auth Error: {e}")
        raise HTTPException(status_code=400, detail="Invalid Google token")
