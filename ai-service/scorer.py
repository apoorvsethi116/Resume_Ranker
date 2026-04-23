# ai-service/scorer.py
#
# Key changes vs original:
#   1. JD embeddings are cached in a plain dict keyed by MD5(jd_text).
#      Same JD → model.encode() is called exactly once per process lifetime.
#   2. Section extraction patterns are pre-compiled once at import time.
#   3. When a section is empty we skip its encode() call entirely instead
#      of encoding an empty string (which wasted CPU for no signal).
#   4. The full-resume encode is only done when at least one section was found;
#      if sections already covered the resume well it acts as a small boost.

import re
import hashlib
from sentence_transformers import SentenceTransformer, util

print("Loading AI model (first start only — subsequent requests are fast)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# ── In-process JD embedding cache ────────────────────────────────────────────
# dict[md5_hex → tensor]
# Lives for the lifetime of the uvicorn worker — free, no Redis needed.
_jd_cache: dict = {}

def _get_jd_embedding(jd_text: str):
    """Return cached tensor for jd_text, computing it only on first call."""
    key = hashlib.md5(jd_text.encode()).hexdigest()
    if key not in _jd_cache:
        _jd_cache[key] = model.encode(jd_text, convert_to_tensor=True)
    return _jd_cache[key]

# ── Pre-compiled section regex patterns ──────────────────────────────────────
_SECTION_PATTERNS = {
    "skills":     re.compile(r'skills(.*?)(experience|projects|education|$)', re.S),
    "experience": re.compile(r'(experience|work)(.*?)(projects|skills|education|$)', re.S),
    "projects":   re.compile(r'projects(.*?)(experience|skills|education|$)', re.S),
}

def extract_sections(text: str) -> dict:
    sections = {}
    m = _SECTION_PATTERNS["skills"].search(text)
    if m:
        sections["skills"] = m.group(1)
    m = _SECTION_PATTERNS["experience"].search(text)
    if m:
        sections["experience"] = m.group(2)
    m = _SECTION_PATTERNS["projects"].search(text)
    if m:
        sections["projects"] = m.group(1)
    return sections


# ── Semantic score ────────────────────────────────────────────────────────────
#
# Design principles:
#   - Completely field-agnostic: no hard-coded skill lists.
#   - Cosine similarity from sentence-transformers sits in ~0.1–0.6 for good
#     matches. We linearly remap that realistic range onto 0–10 instead of
#     using power scaling, which was crushing good-but-not-identical resumes.
#   - Section-weighted scoring rewards resumes that closely mirror JD language
#     in the most signal-rich sections (skills + experience).
#   - Keyword overlap bonus: extracts meaningful tokens from the JD and checks
#     presence in the resume — handles "React.js", "ReactJS", "react" all
#     correctly because we normalise both sides to alphanum-only tokens.
#   - No penalty for missing hard-coded skills — the JD keyword overlap already
#     captures this in a field-agnostic way.

def _extract_jd_keywords(jd_text: str) -> set:
    """
    Pull meaningful tokens from the JD (length ≥ 3, not stopwords).
    Strips punctuation so 'React.js' → 'reactjs' and 'react' both match.
    """
    stopwords = {
        "the","and","for","with","you","are","will","our","this","that",
        "have","from","not","all","can","but","has","your","we","be",
        "is","in","of","to","a","an","on","at","by","or","as","it",
        "its","was","were","their","they","who","which","would","should",
        "must","may","any","more","also","well","both","each","such",
        "into","than","when","how","about","over","after","within",
        "other","these","those","able","work","team","strong","good",
    }
    tokens = re.findall(r'[a-z0-9]+', jd_text.lower())
    return {t for t in tokens if len(t) >= 3 and t not in stopwords}


def _keyword_overlap_score(resume_text: str, jd_keywords: set) -> float:
    """
    Fraction of JD keywords found anywhere in the resume (0.0–1.0).
    Both sides are normalised to lowercase alphanum so formatting
    differences (React.js vs ReactJS vs react) don't hurt matching.
    """
    if not jd_keywords:
        return 0.0
    resume_norm = " ".join(re.findall(r'[a-z0-9]+', resume_text.lower()))
    hits = sum(1 for kw in jd_keywords if kw in resume_norm)
    return hits / len(jd_keywords)


def _remap(value: float, src_low: float, src_high: float,
           dst_low: float = 0.0, dst_high: float = 10.0) -> float:
    """
    Linearly remap `value` from [src_low, src_high] → [dst_low, dst_high].
    Values outside the source range are clamped.
    """
    value = max(src_low, min(value, src_high))
    ratio = (value - src_low) / (src_high - src_low)
    return dst_low + ratio * (dst_high - dst_low)


def calculate_semantic_score(resume_text: str, jd_text: str) -> float:
    if not resume_text or not jd_text:
        return 0.0

    resume_lower = resume_text.lower()
    jd_lower     = jd_text.lower()

    jd_embedding = _get_jd_embedding(jd_lower)
    sections     = extract_sections(resume_lower)

    # ── 1. Section-weighted cosine similarity (60 % of final score) ──────────
    # Cosine sim realistic range for strong matches: 0.15 – 0.60
    # We remap this window to 0–10 so a 0.45 sim → 7.5, not 2.5.
    COSINE_LOW, COSINE_HIGH = 0.10, 0.60

    weights = {"skills": 0.40, "experience": 0.40, "projects": 0.20}
    weighted_sim   = 0.0
    weight_covered = 0.0

    for section, weight in weights.items():
        content = sections.get(section, "").strip()
        if not content:
            continue
        emb = model.encode(content, convert_to_tensor=True)
        sim = util.cos_sim(emb, jd_embedding).item()
        weighted_sim   += sim * weight
        weight_covered += weight

    # Fall back to full-resume similarity if no sections were detected
    if weight_covered == 0:
        full_emb     = model.encode(resume_lower, convert_to_tensor=True)
        weighted_sim = util.cos_sim(full_emb, jd_embedding).item()
    else:
        # Normalise by actual weight covered so missing sections don't drag down
        weighted_sim /= weight_covered
        # Add a small full-resume nudge (helps when sections are short)
        full_emb  = model.encode(resume_lower, convert_to_tensor=True)
        full_sim  = util.cos_sim(full_emb, jd_embedding).item()
        weighted_sim = 0.85 * weighted_sim + 0.15 * full_sim

    section_component = _remap(weighted_sim, COSINE_LOW, COSINE_HIGH)  # 0–10

    # ── 2. JD keyword overlap bonus (40 % of final score) ────────────────────
    # Purely lexical — catches exact tech names that semantic similarity misses.
    jd_keywords      = _extract_jd_keywords(jd_lower)
    overlap          = _keyword_overlap_score(resume_lower, jd_keywords)
    keyword_component = _remap(overlap, 0.10, 0.65)   # 10–65 % overlap → 0–10

    # ── 3. Combine ────────────────────────────────────────────────────────────
    final = (0.60 * section_component) + (0.40 * keyword_component)

    return round(max(0.0, min(final, 10.0)), 1)


# ── ATS score ─────────────────────────────────────────────────────────────────
#
# Design principles:
#   - Full 0–10 range so scores feel meaningful and differentiated.
#   - Each pillar has a clear max contribution so it's easy to reason about.
#   - Field-agnostic: no hard-coded skill lists.
#   - Pillars: contact info, section coverage, formatting, length, impact signals.
#   - job_keywords param kept for backward compat but scoring works without it.

def calculate_ats_score(resume_text: str, job_keywords: list = None) -> float:
    text = resume_text.lower()
    score = 0.0

    # ── Pillar 1: Contact info (max 2.0) ──────────────────────────────────────
    contact = 0.0
    if re.search(r'[\w\.-]+@[\w\.-]+', text):          contact += 0.7  # email
    if re.search(r'[\+\d][\d\s\-\(\)]{8,}', text):     contact += 0.5  # phone
    if "linkedin" in text:                              contact += 0.5
    if re.search(r'github|portfolio|behance', text):    contact += 0.3
    score += min(contact, 2.0)

    # ── Pillar 2: Section coverage (max 3.0) ──────────────────────────────────
    # Generic labels that appear across all fields — not MERN-specific
    standard_sections = ["education", "experience", "skills", "projects",
                         "certifications", "achievements", "summary", "objective"]
    found = sum(1 for s in standard_sections if s in text)
    # 4+ sections → full marks, scales down gracefully
    section_pts = min(found / 4.0, 1.0) * 3.0
    score += section_pts

    # ── Pillar 3: Formatting quality (max 2.0) ────────────────────────────────
    bullets    = len(re.findall(r'(?m)^\s*[•\-\*\u2022\u25cf]', resume_text))
    line_count = resume_text.count('\n')
    fmt = 0.0
    if bullets >= 8:                     fmt += 1.2
    elif bullets >= 4:                   fmt += 0.8
    elif bullets >= 2:                   fmt += 0.4
    if line_count >= 30:                 fmt += 0.8
    elif line_count >= 15:               fmt += 0.5
    score += min(fmt, 2.0)

    # ── Pillar 4: Content length (max 1.5) ────────────────────────────────────
    word_count = len(text.split())
    if   400 <= word_count <= 800:  score += 1.5   # sweet spot
    elif 300 <= word_count <  400:  score += 1.1
    elif 200 <= word_count <  300:  score += 0.7
    elif 800 <  word_count <= 1100: score += 1.0   # slightly long, still ok
    elif word_count > 1100:         score += 0.5   # too long
    else:                           score += 0.2   # too short

    # ── Pillar 5: Impact signals — numbers & action verbs (max 1.5) ───────────
    numbers = len(re.findall(r'\b\d+[\d,.]*\s*(?:%|x|times|ms|s|k|m|gb|tb|users|requests|hrs?)?\b', text))
    action_verbs = [
        "built","developed","designed","led","improved","reduced","increased",
        "deployed","automated","optimised","optimized","architected","created",
        "implemented","delivered","managed","launched","integrated","migrated",
        "refactored","scaled","achieved","collaborated","contributed","shipped",
    ]
    verb_hits = sum(1 for v in action_verbs if v in text)

    impact = 0.0
    if numbers >= 6:   impact += 0.8
    elif numbers >= 3: impact += 0.5
    elif numbers >= 1: impact += 0.2

    if verb_hits >= 6:   impact += 0.7
    elif verb_hits >= 3: impact += 0.4
    elif verb_hits >= 1: impact += 0.2
    score += min(impact, 1.5)

    # ── Optional: job keyword presence (bonus up to +0.5, no penalty) ─────────
    if job_keywords:
        matches = sum(1 for k in job_keywords if k.lower() in text)
        ratio   = matches / len(job_keywords)
        score  += min(ratio * 0.5, 0.5)

    return round(max(0.0, min(score, 10.0)), 2)