from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="student")
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    year: Mapped[str | None] = mapped_column(String(30), nullable=True)
    organisation: Mapped[str | None] = mapped_column(String(160), nullable=True)
    analytics_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Hackathon(Base):
    __tablename__ = "hackathons"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(180), index=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(80), default="General")
    poster_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    organiser_name: Mapped[str] = mapped_column(String(160))
    event_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    deadline: Mapped[str | None] = mapped_column(String(40), nullable=True)
    mode: Mapped[str] = mapped_column(String(20), default="Offline")
    venue: Mapped[str | None] = mapped_column(String(240), nullable=True)
    eligibility: Mapped[str | None] = mapped_column(Text, nullable=True)
    team_size: Mapped[str | None] = mapped_column(String(80), nullable=True)
    prize: Mapped[str | None] = mapped_column(String(160), nullable=True)
    registration_url: Mapped[str] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    owner = relationship("User")
    events = relationship("Engagement", back_populates="hackathon", cascade="all, delete-orphan")
    interests = relationship("HackathonInterest", back_populates="hackathon", cascade="all, delete-orphan")

class Engagement(Base):
    __tablename__ = "engagements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(ForeignKey("hackathons.id"), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(20)) # view or click
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    hackathon = relationship("Hackathon", back_populates="events")
    user = relationship("User")

class HackathonInterest(Base):
    __tablename__ = "hackathon_interests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    unique_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    access_token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    hackathon_id: Mapped[int] = mapped_column(ForeignKey("hackathons.id"), index=True)
    student_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), index=True)
    phone: Mapped[str] = mapped_column(String(40))
    student_unique_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    department: Mapped[str] = mapped_column(String(100), default="")
    year: Mapped[str] = mapped_column(String(30), default="")
    consented_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    hackathon = relationship("Hackathon", back_populates="interests")
