from sqlalchemy import Column, Integer, String, Date, Text, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    sites = relationship("Site", back_populates="tenant")

class Site(Base):
    __tablename__ = "sites"
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    name = Column(String(255), nullable=False)
    location = Column(Text)
    tenant = relationship("Tenant", back_populates="sites")
    studies = relationship("StudyMetadata", back_populates="site")

class StudyMetadata(Base):
    __tablename__ = "studies_metadata"
    id = Column(Integer, primary_key=True, autoincrement=True)
    orthanc_id = Column(String(64), unique=True, nullable=False)
    study_uid = Column(String(255))
    patient_name = Column(String(255), index=True)
    patient_id = Column(String(128))
    study_date = Column(Date, index=True)
    modality = Column(String(20), index=True)
    description = Column(Text)
    site_id = Column(Integer, ForeignKey("sites.id"), index=True)
    thumbnail_url = Column(Text)
    num_series = Column(Integer, default=0)
    num_instances = Column(Integer, default=0)
    ingested_at = Column(DateTime, server_default=func.now())
    site = relationship("Site", back_populates="studies")
    series = relationship("SeriesMetadata", back_populates="study")

class SeriesMetadata(Base):
    __tablename__ = "series_metadata"
    id = Column(Integer, primary_key=True, autoincrement=True)
    study_id = Column(Integer, ForeignKey("studies_metadata.id"))
    orthanc_id = Column(String(64), unique=True, nullable=False)
    series_uid = Column(String(255))
    series_number = Column(Integer)
    series_description = Column(Text)
    num_instances = Column(Integer, default=0)
    study = relationship("StudyMetadata", back_populates="series")
