import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy.orm import Session
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from pwdlib import PasswordHash

from core.database import get_db
from core.config import ACCESS_TOKEN_EXPIRE_MINUTES, DELIVERY_AGENT
from models.user import UserModel
from schemas.user_schema import UserRegister, UserLogin


password_hasher = PasswordHash.recommended()
security = HTTPBearer(auto_error=False)


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:

    @staticmethod
    def create_user(
        db: Session,
        data: UserRegister,
        role: str = DELIVERY_AGENT
    ):

        existing = db.query(UserModel).filter(
            or_(
                UserModel.username == data.username,
                UserModel.email == data.email
            )
        ).first()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Username or email already exists"
            )

        user = UserModel(
            username=data.username,
            email=data.email,
            hashed_password=password_hasher.hash(data.password),
            role=role
        )

        db.add(user)

        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail="Username or email already exists"
            )

        db.refresh(user)

        return user

    @staticmethod
    def login(db: Session, data: UserLogin):

        user = db.query(UserModel).filter(
            UserModel.username == data.username.lower()
        ).first()

        if not user or not password_hasher.verify(
            data.password,
            user.hashed_password
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid username or password"
            )

        token = secrets.token_urlsafe(32)

        user.token_hash = hash_token(token)

        user.token_expires_at = utc_now() + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

        db.commit()

        return {
            "access_token": token,
            "token_type": "bearer",
            "role": user.role,
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }

    @staticmethod
    def logout(db: Session, user: UserModel):

        user.token_hash = None
        user.token_expires_at = None

        db.commit()

        return {"message": "Logged out successfully"}


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    user = db.query(UserModel).filter(
        UserModel.token_hash == hash_token(credentials.credentials)
    ).first()

    if (
        not user
        or not user.token_expires_at
        or user.token_expires_at <= utc_now()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return user


def require_roles(*allowed_roles):

    def check_role(
        user: UserModel = Depends(get_current_user)
    ):

        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Access denied: insufficient permissions"
            )

        return user

    return check_role
