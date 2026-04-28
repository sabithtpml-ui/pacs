from sqlalchemy import Column, BigInteger, String, DateTime, func, JSON
from app.database import Base

class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(String(255), index=True)
    user_email = Column(String(255))
    action = Column(String(64), nullable=False)
    resource_type = Column(String(64))
    resource_id = Column(String(255))
    ip_address = Column(String(64))
    timestamp = Column(DateTime, server_default=func.now(), index=True)
    details = Column(JSON)
