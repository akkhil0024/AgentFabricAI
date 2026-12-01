from datetime import datetime

from sqlalchemy import(
    String,
    Boolean,
    JSON,
    Text,
    DateTime,
    func
)

from sqlalchemy.orm import(
    Mapped,
    mapped_column
)

from shared.database import Base

class Agent(Base):
    __tablename__ = "agents"