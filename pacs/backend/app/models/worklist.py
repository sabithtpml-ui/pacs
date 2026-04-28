from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.study import StudyMetadata, Site

class WorklistItem(Base):
    __tablename__ = "worklist_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    study_id = Column(Integer, ForeignKey("studies_metadata.id"))
    status = Column(String(50), nullable=False, default="NEW")
    priority = Column(String(20), default="ROUTINE")
    assigned_to = Column(String(255))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    due_date = Column(DateTime)
    site_id = Column(Integer, ForeignKey("sites.id"))
    
    study = relationship("StudyMetadata")
    site = relationship("Site")
    comments = relationship("WorklistComment", back_populates="worklist")

class WorklistComment(Base):
    __tablename__ = "worklist_comments"
    id = Column(Integer, primary_key=True, autoincrement=True)
    worklist_id = Column(Integer, ForeignKey("worklist_items.id"))
    user_id = Column(String(255), nullable=False)
    comment = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    
    worklist = relationship("WorklistItem", back_populates="comments")
