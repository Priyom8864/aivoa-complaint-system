from datetime import date, datetime
from typing import Optional, List, Any
from pydantic import BaseModel, ConfigDict


# ---------- Complaint form fields (shared by extraction output + create/update) ----------

class ComplaintFields(BaseModel):
    complaint_source: Optional[str] = None
    customer_name: Optional[str] = None

    product_name: Optional[str] = None
    product_strength: Optional[str] = None
    batch_lot_number: Optional[str] = None
    manufacturing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    quantity_affected: Optional[float] = None
    quantity_unit: Optional[str] = "kg"

    complaint_type: Optional[str] = None
    complaint_date: Optional[date] = None
    detailed_description: Optional[str] = None

    initial_severity: Optional[str] = None
    priority: Optional[str] = None


class ComplaintCreate(ComplaintFields):
    source_text: Optional[str] = None


class ComplaintUpdate(ComplaintFields):
    status: Optional[str] = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    role: str
    content: str
    created_at: datetime


class ComplaintOut(ComplaintFields):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: str
    source_text: Optional[str] = None
    ai_insights: Optional[dict] = None
    created_at: datetime
    updated_at: datetime


# ---------- AI endpoints ----------

class ExtractTextRequest(BaseModel):
    text: str


class ExtractionResponse(BaseModel):
    fields: ComplaintFields
    confidence_notes: Optional[str] = None


class AnalyzeRequest(BaseModel):
    complaint_id: str


class AnalyzeResponse(BaseModel):
    completeness: dict
    risk_classification: dict
    root_cause_suggestion: str
    capa_recommendation: str
    summary: str
    duplicate_matches: List[dict]


class ChatRequest(BaseModel):
    complaint_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str
    history: List[ChatMessageOut]
