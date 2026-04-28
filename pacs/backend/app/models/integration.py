from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class IntegrationConfig(Base):
    __tablename__ = "integration_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True) # e.g., 'WEBHOOK_NOTIFIER'
    description = Column(String)
    enabled = Column(Boolean, default=False)
    
    # Connection Details
    target_url = Column(String)
    secret_key = Column(String) # For signing hmac or auth headers
    config_data = Column(JSON, default={}) # For flexible extra params
    
    last_sync_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class IntegrationLog(Base):
    __tablename__ = "integration_logs"

    id = Column(Integer, primary_key=True, index=True)
    integration_config_id = Column(Integer, ForeignKey("integration_configs.id"))
    
    event_type = Column(String) # e.g., 'STUDY_FINALIZED'
    status = Column(String) # 'SUCCESS', 'FAILED'
    request_data = Column(JSON)
    response_data = Column(JSON)
    error_message = Column(Text)
    
    executed_at = Column(DateTime, default=datetime.utcnow)

    config = relationship("IntegrationConfig")
