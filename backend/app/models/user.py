from uuid import uuid4

from sqlalchemy import Column, DateTime, String, Text

from app.database import Base
from app.utils.time import utc_now


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False, unique=True, index=True)
    hashed_password = Column(Text, nullable=False)
    role = Column(String(20), default="admin", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
