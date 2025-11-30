from jose import jwt, JWTError
from fastapi import Depends, HTTPException, APIRouter
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import bcrypt
from datetime import datetime, timedelta, timezone
from starlette import status
from sqlalchemy.orm import Session
from typing import Annotated
from models import User
from database import get_db
from schemas import CreateUserRequest,OAuthUserRequest
router = APIRouter(
    prefix='/auth', 
    tags=['auth']
)

SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")

db_dependency = Annotated[Session, Depends(get_db)]        
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    pwd_bytes = plain_password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(pwd_bytes, hashed_bytes)

#Registration
@router.post("/register", status_code=status.HTTP_201_CREATED)
async def create_user(db: db_dependency, create_user_request: CreateUserRequest):
    # Check if user already exists
    existing_user = db.query(User).filter(
        User.email == create_user_request.email
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Parse birthdate if provided
    birthdate_obj = None
    if create_user_request.birthdate:
        try:
            birthdate_obj = datetime.fromisoformat(create_user_request.birthdate.replace('Z', '+00:00')).date()
        except Exception as e:
            print(f"Error parsing birthdate: {e}")
    
    create_user_model = User(
        name=create_user_request.name,
        email=create_user_request.email,
        phonenumber=create_user_request.phonenumber,
        birthdate=birthdate_obj,
        profile_image=create_user_request.profile_image,
        hashed_password=hash_password(create_user_request.password),
    )
    
    try:
        db.add(create_user_model)
        db.commit()
        db.refresh(create_user_model)
        
        return {
            "message": "User created successfully",
            "user": {
                "id": create_user_model.id,
                "name": create_user_model.name,
                "email": create_user_model.email,
                "phonenumber": create_user_model.phonenumber,
                "birthdate": create_user_model.birthdate.isoformat() if create_user_model.birthdate else None,
                "profile_image": create_user_model.profile_image
            }
        }
    except Exception as e:
        db.rollback()
        print(f"Database error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )
  
# OAuth


@router.post("/oauth/login", status_code=status.HTTP_200_OK)
async def oauth_login(db: db_dependency, oauth_data: OAuthUserRequest):
    # Check if user exists by email or oauth_id
    user = db.query(User).filter(
        (User.email == oauth_data.email) | 
        ((User.oauth_provider == oauth_data.oauth_provider) & (User.oauth_id == oauth_data.oauth_id))
    ).first()
    
    if user:
        # Update existing user info if needed
        user.name = oauth_data.name
        user.profile_image = oauth_data.profile_image or user.profile_image
        db.commit()
        db.refresh(user)
    else:
        # Create new user
        user = User(
            name=oauth_data.name,
            email=oauth_data.email,
            oauth_provider=oauth_data.oauth_provider,
            oauth_id=oauth_data.oauth_id,
            profile_image=oauth_data.profile_image,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id},
        expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "profile_image": user.profile_image
        }
    }
# LogIn
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# login endpoint
@router.post("/token")
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: db_dependency
):
    # Find user by email (username field contains email)
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id},
        expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }