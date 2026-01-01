from sqlalchemy import Column, Integer, String, TIMESTAMP, ARRAY, Text, Numeric
from sqlalchemy.sql import func
from database import Base

class Photo(Base):
    __tablename__='photos'
    id = Column(Integer, primary_key=True, index=True)
    original_path = Column(String(500), nullable=False)
    web_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500), nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    file_size = Column(Integer, nullable=False)
    upload_date = Column(TIMESTAMP, nullable=False, default=func.now())
    original_format = Column(String(10), nullable=False)
    people = Column(ARRAY(String), default=[], nullable=True, index=True)
    date_taken = Column(TIMESTAMP, nullable=True, index=True)
    latitude = Column(Numeric(10,8), nullable=True)
    longitude = Column(Numeric(11,8), nullable=True)
    location_name = Column(String(255), nullable=True)
    title = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    camera_make = Column(String(100), nullable=True)
    camera_model = Column(String(100), nullable=True)
    file_hash = Column(String(64), unique=True, index=True, nullable=True)
