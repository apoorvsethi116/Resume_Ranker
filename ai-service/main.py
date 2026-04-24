# ai-service/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from extractor import extract_text_from_url
from scorer import (
    calculate_semantic_score,
    calculate_ats_score,
    detect_ai_generated_resume,
    get_authenticity_indicators,
)

app = FastAPI(title="AI Resume Screener API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalyzeRequest(BaseModel):
    pdf_url: str | None = None
    jd_text: str
    extracted_text: str | None = None
    check_fake: bool = True  # New optional parameter, defaults to True


@app.post("/analyze")
async def analyze_resume(request: AnalyzeRequest):
    resume_text = (request.extracted_text or "").strip()

    if not resume_text:
        if not request.pdf_url:
            raise HTTPException(status_code=400, detail="pdf_url or extracted_text is required")
        resume_text = extract_text_from_url(request.pdf_url)

    if len(resume_text) < 50:
        raise HTTPException(
            status_code=400,
            detail="Could not extract enough text from the PDF."
        )

    semantic_score = calculate_semantic_score(resume_text, request.jd_text)
    ats_score = calculate_ats_score(resume_text, request.jd_text, strict_mode=True)
    
    # Detect AI-generated/fake resume if requested (default: yes)
    fake_detection_score = 0.0
    is_likely_fake = False
    authenticity_indicators = None
    if request.check_fake:
        fake_detection_score = detect_ai_generated_resume(resume_text)
        is_likely_fake = fake_detection_score >= 6.0  # Flag if score >= 6.0
        authenticity_indicators = get_authenticity_indicators(resume_text)

    return {
        "status": "success",
        "semanticScore": semantic_score,
        "atsScore": ats_score,
        "fakeDetectionScore": fake_detection_score,  # 0-10: 0=human, 10=AI/fake
        "isLikelyFake": is_likely_fake,  # Boolean flag for easy UI integration
        "authenticityIndicators": authenticity_indicators,
        "extractedText": resume_text,
    }