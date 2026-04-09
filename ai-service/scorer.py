# ai-service/scorer.py
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import re

print("Loading AI Model (This takes a few seconds on startup)...")
# This runs entirely locally on your CPU!
model = SentenceTransformer('all-MiniLM-L6-v2')

def calculate_semantic_score(resume_text: str, jd_text: str) -> float:
    if not resume_text or not jd_text:
        return 0.0

    # 1. Convert text into mathematical vectors
    embeddings = model.encode([resume_text, jd_text])
    
    # 2. Calculate the Cosine Similarity
    similarity_matrix = cosine_similarity([embeddings[0]], [embeddings[1]])
    
    # 3. Convert the similarity to a 0-10 scale
    raw_score = similarity_matrix[0][0]
    scaled_score = round(float(raw_score) * 10, 1)
    
    return max(0.0, min(scaled_score, 10.0))

def calculate_ats_score(resume_text: str) -> float:
    """
    Rule-based ATS check for standard formatting.
    """
    score = 0.0
    text_lower = resume_text.lower()
    
    # Check 1: Contact Info
    if re.search(r'[\w\.-]+@[\w\.-]+', text_lower): score += 2.0  # Email
    if re.search(r'\d{10}', text_lower): score += 2.0             # Phone
    
    # Check 2: Standard Sections
    if "education" in text_lower: score += 2.0
    if "experience" in text_lower or "work history" in text_lower: score += 2.0
    if "skills" in text_lower: score += 2.0
    
    return min(score, 10.0)