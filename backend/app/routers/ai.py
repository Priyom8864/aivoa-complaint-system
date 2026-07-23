import io

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.agents.graph import extraction_graph, analysis_graph
from app.agents.groq_client import call_text

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _extract_text_from_upload(file: UploadFile, raw: bytes) -> str:
    """
    Simple, non-production text extraction - the assignment explicitly says
    production-grade OCR/document parsing isn't required. Supports the
    formats named in the reference UI: PDF, DOCX, TXT, EML (treated as text).
    """
    filename = (file.filename or "").lower()

    if filename.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(raw))
        return "\n".join((page.extract_text() or "") for page in reader.pages)

    if filename.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(raw))
        return "\n".join(p.text for p in doc.paragraphs)

    # .txt, .eml, or anything else: decode as plain text
    return raw.decode("utf-8", errors="ignore")


@router.post("/extract-text", response_model=schemas.ExtractionResponse)
def extract_from_text(payload: schemas.ExtractTextRequest):
    if not payload.text.strip():
        raise HTTPException(400, "No text provided")
    result = extraction_graph.invoke({"source_text": payload.text})
    return {"fields": result.get("extracted_fields", {}), "confidence_notes": None}


@router.post("/extract-file", response_model=schemas.ExtractionResponse)
async def extract_from_file(file: UploadFile = File(...)):
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(400, "File exceeds 10MB limit")
    text = _extract_text_from_upload(file, raw)
    if not text.strip():
        raise HTTPException(422, "Could not extract any text from this file")
    result = extraction_graph.invoke({"source_text": text})
    return {"fields": result.get("extracted_fields", {}), "confidence_notes": None}


@router.post("/analyze", response_model=schemas.AnalyzeResponse)
def analyze_complaint(payload: schemas.AnalyzeRequest, db: Session = Depends(get_db)):
    complaint = db.get(models.Complaint, payload.complaint_id)
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    fields = schemas.ComplaintOut.model_validate(complaint).model_dump(
        include=set(schemas.ComplaintFields.model_fields.keys())
    )
    existing = [
        {"id": c.id, "batch_lot_number": c.batch_lot_number, "detailed_description": c.detailed_description}
        for c in db.query(models.Complaint).filter(models.Complaint.id != complaint.id).all()
    ]

    result = analysis_graph.invoke({"fields": fields, "existing_complaints": existing})

    insights = {
        "completeness": result.get("completeness", {}),
        "risk_classification": result.get("risk_classification", {}),
        "root_cause_suggestion": result.get("root_cause_suggestion", ""),
        "capa_recommendation": result.get("capa_recommendation", ""),
        "summary": result.get("summary", ""),
        "duplicate_of": [m["id"] for m in result.get("duplicate_matches", [])] or None,
    }
    complaint.ai_insights = insights
    db.commit()

    return {
        "completeness": insights["completeness"],
        "risk_classification": insights["risk_classification"],
        "root_cause_suggestion": insights["root_cause_suggestion"],
        "capa_recommendation": insights["capa_recommendation"],
        "summary": insights["summary"],
        "duplicate_matches": result.get("duplicate_matches", []),
    }


@router.post("/chat", response_model=schemas.ChatResponse)
def chat_about_complaint(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    complaint = db.get(models.Complaint, payload.complaint_id)
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    history = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.complaint_id == complaint.id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )

    user_msg = models.ChatMessage(complaint_id=complaint.id, role="user", content=payload.message)
    db.add(user_msg)
    db.commit()

    context_lines = "\n".join(f"{m.role}: {m.content}" for m in history)
    system_prompt = (
        "You are the AI assistant embedded in a pharmaceutical QMS complaint form. "
        "Answer questions ONLY about the complaint record below. Be concise and factual. "
        "If asked something the record doesn't cover, say so plainly instead of guessing.\n\n"
        f"Complaint record: {schemas.ComplaintOut.model_validate(complaint).model_dump(mode='json')}"
    )
    reply_text = call_text(system_prompt, f"Conversation so far:\n{context_lines}\n\nuser: {payload.message}")

    assistant_msg = models.ChatMessage(complaint_id=complaint.id, role="assistant", content=reply_text)
    db.add(assistant_msg)
    db.commit()

    full_history = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.complaint_id == complaint.id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )
    return {"reply": reply_text, "history": full_history}
