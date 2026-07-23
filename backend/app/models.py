import enum
import uuid
from datetime import datetime, date

from sqlalchemy import (
    Column, String, Text, Date, DateTime, Enum, Numeric, JSON, ForeignKey
)
from sqlalchemy.orm import relationship

from app.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())


class ComplaintStatus(str, enum.Enum):
    pending_triage = "Pending Triage"
    under_review = "Under Review"
    investigating = "Investigating"
    capa_initiated = "CAPA Initiated"
    closed = "Closed"


class SeverityLevel(str, enum.Enum):
    minor = "Minor"
    major = "Major"
    critical = "Critical"


class PriorityLevel(str, enum.Enum):
    low = "Low"
    medium = "Medium"
    high = "High"
    urgent = "Urgent"


class Complaint(Base):
    """
    Maps directly to the four sections in the reference UI:
    1. Origin & Customer Details
    2. Product & Batch Identification
    3. Complaint Details
    4. Initial Assessment & Priority
    """
    __tablename__ = "complaints"

    id = Column(String, primary_key=True, default=gen_id)
    status = Column(Enum(ComplaintStatus), default=ComplaintStatus.pending_triage, nullable=False)

    # 1. Origin & Customer Details
    complaint_source = Column(String, nullable=True)   # e.g. Email, Phone, Portal, Distributor
    customer_name = Column(String, nullable=True)

    # 2. Product & Batch Identification
    product_name = Column(String, nullable=True)
    product_strength = Column(String, nullable=True)
    batch_lot_number = Column(String, nullable=True)
    manufacturing_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    quantity_affected = Column(Numeric, nullable=True)
    quantity_unit = Column(String, default="kg", nullable=True)

    # 3. Complaint Details
    complaint_type = Column(String, nullable=True)     # e.g. Discoloration, Contamination, Packaging Defect
    complaint_date = Column(Date, nullable=True)
    detailed_description = Column(Text, nullable=True)

    # 4. Initial Assessment & Priority
    initial_severity = Column(Enum(SeverityLevel), nullable=True)
    priority = Column(Enum(PriorityLevel), nullable=True)

    # Raw source text/document the AI extracted this from (for audit + duplicate detection)
    source_text = Column(Text, nullable=True)

    # Bonus AI outputs, stored as JSON so we don't need a migration per new insight
    ai_insights = Column(JSON, nullable=True)
    # shape: {
    #   "completeness": {"score": 0-100, "missing_fields": [...]},
    #   "risk_classification": {"level": "...", "reasoning": "..."},
    #   "root_cause_suggestion": "...",
    #   "capa_recommendation": "...",
    #   "summary": "...",
    #   "duplicate_of": ["<complaint_id>", ...] | null
    # }

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    chat_messages = relationship(
        "ChatMessage", back_populates="complaint", cascade="all, delete-orphan"
    )


class ChatMessage(Base):
    """Stores the 'Ask me anything about this complaint' conversation history."""
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=gen_id)
    complaint_id = Column(String, ForeignKey("complaints.id"), nullable=False)
    role = Column(String, nullable=False)  # "user" | "assistant"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="chat_messages")
