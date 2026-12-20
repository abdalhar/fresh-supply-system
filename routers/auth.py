from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from core.config import ADMIN

from models.user import UserModel

from schemas.user_schema import (
    UserRegister,
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse
)

from services.auth_service import (
    AuthService,
    get_current_user,
    require_roles
)


router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    data: UserRegister,
    db: Session = Depends(get_db)
):
    return AuthService.create_user(db, data)


@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):
    return AuthService.login(db, data)


@router.get("/me", response_model=UserResponse)
def get_profile(
    user: UserModel = Depends(get_current_user)
):
    return user


@router.get("/users", response_model=list[UserResponse])
def get_users(
    db: Session = Depends(get_db),
    admin: UserModel = Depends(require_roles(ADMIN))
):
    return db.query(UserModel).all()


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=201
)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    admin: UserModel = Depends(require_roles(ADMIN))
):
    return AuthService.create_user(db, data, data.role)


@router.post("/logout")
def logout(
    db: Session = Depends(get_db),
    user: UserModel = Depends(get_current_user)
):
    return AuthService.logout(db, user)
