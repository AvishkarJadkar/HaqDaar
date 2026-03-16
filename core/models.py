from sqlalchemy import Column, String, Integer, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    profile_data = Column(JSON, default={}) # Stores serialized UserProfile
    
class Application(Base):
    __tablename__ = "applications"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"))
    scheme_id = Column(String, index=True)
    status = Column(String, default="PENDING")
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    acknowledgement_number = Column(String, nullable=True)
    
class Document(Base):
    __tablename__ = "documents"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"))
    doc_type = Column(String) # e.g. "aadhaar", "death_certificate"
    verified = Column(Boolean, default=False)
    extracted_data = Column(JSON, default={})
    storage_path = Column(String)
