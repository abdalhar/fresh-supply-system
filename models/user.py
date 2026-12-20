from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime
from core.database import Base


class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False
    )

    email = Column(
        String(150),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(String, nullable=False)

    role = Column(
        String(30),
        nullable=False,
        default="delivery_agent"
    )

    token_hash = Column(
        String(64),
        unique=True,
        nullable=True
    )

    token_expires_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )
