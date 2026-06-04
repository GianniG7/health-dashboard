from sqlalchemy import Column, Integer, Float, String, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from db.database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    data_source = Column(String, default="garmin", nullable=False)
    garmin_email = Column(String, unique=True, nullable=True)
    garmin_password_encrypted = Column(Text, nullable=True)
    oura_token = Column(Text, nullable=True)
    whoop_email = Column(String, unique=True, nullable=True)
    whoop_password_encrypted = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    heart_rates = relationship("HeartRate", back_populates="user", cascade="all, delete-orphan")
    hrvs = relationship("HRV", back_populates="user", cascade="all, delete-orphan")
    stresses = relationship("Stress", back_populates="user", cascade="all, delete-orphan")
    body_batteries = relationship("BodyBattery", back_populates="user", cascade="all, delete-orphan")
    sleep_sessions = relationship("SleepSession", back_populates="user", cascade="all, delete-orphan")
    daily_stats_list = relationship("DailyStats", back_populates="user", cascade="all, delete-orphan")


class HeartRate(Base):
    __tablename__ = "heart_rates"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    value = Column(Integer)
    user = relationship("User", back_populates="heart_rates")


class HRV(Base):
    __tablename__ = "hrvs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    value = Column(Float)
    user = relationship("User", back_populates="hrvs")


class Stress(Base):
    __tablename__ = "stresses"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    value = Column(Integer)
    user = relationship("User", back_populates="stresses")


class BodyBattery(Base):
    __tablename__ = "body_batteries"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    value = Column(Integer)
    user = relationship("User", back_populates="body_batteries")


class SleepSession(Base):
    __tablename__ = "sleep_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    sleep_start = Column(DateTime)
    sleep_end = Column(DateTime)
    duration_seconds = Column(Integer)
    sleep_score = Column(Integer)
    user = relationship("User", back_populates="sleep_sessions")
    stages = relationship("SleepStage", back_populates="session", cascade="all, delete-orphan")


class SleepStage(Base):
    __tablename__ = "sleep_stages"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("sleep_sessions.id"), nullable=False)
    stage_type = Column(String)
    duration_seconds = Column(Integer)
    session = relationship("SleepSession", back_populates="stages")


class DailyStats(Base):
    __tablename__ = "daily_stats"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    steps = Column(Integer)
    calories = Column(Float)
    resting_hr = Column(Integer)
    vo2_max = Column(Float, nullable=True)
    user = relationship("User", back_populates="daily_stats_list")
