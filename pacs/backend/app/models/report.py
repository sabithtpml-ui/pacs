from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, func
from sqlalchemy.orm import relationship
from app.database import Base

class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, autoincrement=True)
    study_id = Column(Integer, ForeignKey("studies_metadata.id"))
    worklist_id = Column(Integer, ForeignKey("worklist_items.id"))
    author_id = Column(String(255), nullable=False)
    status = Column(String(20), default="DRAFT") # DRAFT, FINALIZED, SIGNED
    content = Column(Text)
    pdf_url = Column(Text)
    signing_type = Column(String(20)) # DIGITAL, MANUAL
    signature_data = Column(Text) # Base64 drawing
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class ShareLink(Base):
    __tablename__ = "share_links"
    id = Column(Integer, primary_key=True, autoincrement=True)
    study_id = Column(Integer, ForeignKey("studies_metadata.id"))
    token = Column(String(255), unique=True, nullable=False)
    created_by = Column(String(255))
    expires_at = Column(DateTime, nullable=False)
    access_count = Column(Integer, default=0)
    revoked = Column(Boolean, default=False)
    username = Column(String(255))
    password = Column(String(255))
