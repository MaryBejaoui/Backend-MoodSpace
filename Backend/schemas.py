
from pydantic import BaseModel
from typing import Optional

class CreateUserRequest(BaseModel):
    name: str
    email: str
    password: str
    phonenumber: Optional[str] = None
    birthdate: Optional[str] = None
    profile_image: Optional[str] = None
    
class OAuthUserRequest(BaseModel):
    name: str
    email: str
    oauth_provider: str  # 'google', 'facebook', 'apple'
    oauth_id: str
    profile_image: Optional[str] = None
"""
class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    phonenumber: Optional[str] = None
    birthdate: Optional[date] = None
    
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None

class UserInDB(UserResponse):
    hashed_password: str"""