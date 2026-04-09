# ai-service/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from extractor import extract_text_from_url
from scorer import calculate_semantic_score, calculate_ats_score

app = FastAPI(title="AI Resume Screener API")

# Allow the Node server to talk to this Python server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Define the expected JSON payload from Node.js
class AnalyzeRequest(BaseModel):
    pdf_url: str
    jd_text: str

@app.post("/analyze")
async def analyze_resume(request: AnalyzeRequest):
    # 1. Extract Text from the Cloudinary URL
    resume_text = extract_text_from_url(request.pdf_url)
    
    if len(resume_text) < 50:
        raise HTTPException(status_code=400, detail="Could not extract enough text from PDF.")

    # 2. Calculate Scores
    semantic_score = calculate_semantic_score(resume_text, request.jd_text)
    ats_score = calculate_ats_score(resume_text)
    
    # 3. Send the numbers back to Node.js
    return {
        "status": "success",
        "semanticScore": semantic_score,
        "atsScore": ats_score
    }