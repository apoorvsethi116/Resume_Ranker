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
from collections import Counter
from sentence_transformers import SentenceTransformer, util

print("Loading AI model (first start only — subsequent requests are fast)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# ── CACHING DISABLED (2025-04-24) ────────────────────────────────────────────
# Removed embedding cache to prevent stale results and incorrect scoring.
# Each request gets fresh embeddings for accuracy.
# Performance impact: negligible for production use (~100-200ms per request)
# Benefit: No cache poisoning, always fresh evaluation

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
    Improved: Also extracts technical terms, job titles, and domain-specific keywords.
    """
    stopwords = {
        "the","and","for","with","you","are","will","our","this","that",
        "have","from","not","all","can","but","has","your","we","be",
        "is","in","of","to","a","an","on","at","by","or","as","it",
        "its","was","were","their","they","who","which","would","should",
        "must","may","any","more","also","well","both","each","such",
        "into","than","when","how","about","over","after","within",
        "other","these","those","able","work","team","strong","good",
        "responsibilities", "requirements", "skills", "about", "us", "company",
        "we", "looking", "experience", "years", "job", "position", "role", "seeking",
    }
    tokens = re.findall(r'[a-z0-9\+\#]+', jd_text.lower())  # Include + and # for C++, C#
    # Keep tokens 3+ chars, OR 2 chars if ALL CAPS in original (like AWS, GCP, API)
    keywords = set()
    for token in tokens:
        if len(token) >= 3 and token not in stopwords:
            keywords.add(token)
        elif len(token) == 2 and token.upper() in jd_text:  # Acronyms
            keywords.add(token)
    return keywords


def _detect_jd_domain(jd_text: str) -> str:
    """
    Detect the domain of the JD (tech, finance, healthcare, etc).
    Returns: 'tech', 'finance', 'healthcare', 'sales', 'operations', 'unknown'
    """
    text = jd_text.lower()
    
    tech_keywords = ["python", "java", "javascript", "react", "node", "aws", "cloud",
                     "developer", "engineer", "backend", "frontend", "api", "database",
                     "software", "devops", "kubernetes", "docker", "sql", "typescript",
                     "fullstack", "architect", "terraform", "ci/cd", "agile"]
    
    finance_keywords = ["financial", "accounting", "tax", "audit", "investment", "banking",
                        "cpa", "analyst", "trading", "risk", "compliance", "portfolio",
                        "equity", "bonds", "derivatives", "forex", "ledger", "gaap"]
    
    healthcare_keywords = ["medical", "nurse", "doctor", "clinical", "pharmaceutical",
                          "patient", "hospital", "therapy", "diagnosis", "dental", "surgery",
                          "nursing", "health", "epidemic", "anatomy", "prescription"]
    
    sales_keywords = ["sales", "business development", "account executive", "territory",
                     "quota", "pipeline", "closing", "deal", "proposal", "pitch", "negotiation",
                     "customer acquisition", "revenue", "client", "enterprise"]
    
    domain_scores = {
        "tech": sum(1 for kw in tech_keywords if kw in text),
        "finance": sum(1 for kw in finance_keywords if kw in text),
        "healthcare": sum(1 for kw in healthcare_keywords if kw in text),
        "sales": sum(1 for kw in sales_keywords if kw in text),
    }
    
    max_domain = max(domain_scores, key=domain_scores.get)
    return max_domain if domain_scores[max_domain] >= 2 else "unknown"


def _check_domain_match(resume_text: str, jd_domain: str) -> float:
    """
    Check if resume is actually from the same domain as JD.
    Returns: 1.0 if match, 0.0 if mismatch, 0.5 if unclear
    """
    if jd_domain == "unknown":
        return 1.0  # Can't determine, give benefit of doubt
    
    text = resume_text.lower()
    
    domain_keywords = {
        "tech": ["python", "java", "javascript", "react", "developer", "engineer", "backend",
                "frontend", "api", "database", "aws", "code", "programming", "software"],
        "finance": ["financial", "accounting", "budget", "investment", "banking", "audit",
                   "tax", "financial planning", "trading", "portfolio"],
        "healthcare": ["medical", "nurse", "clinical", "patient", "hospital", "therapy",
                      "health", "diagnosis", "healthcare", "surgical"],
        "sales": ["sales", "revenue", "client", "negotiation", "closing", "quota",
                 "account", "customer acquisition", "deal"],
    }
    
    domain_kws = domain_keywords.get(jd_domain, [])
    matches = sum(1 for kw in domain_kws if kw in text)
    
    if matches >= 3:
        return 1.0  # Strong match
    elif matches >= 1:
        return 0.5  # Weak match
    else:
        return 0.0  # No match


def _keyword_overlap_score(resume_text: str, jd_keywords: set) -> float:
    """
    Fraction of JD keywords found anywhere in the resume (0.0–1.0).
    Both sides are normalised to lowercase alphanum so formatting
    differences (React.js vs ReactJS vs react) don't hurt matching.
    """
    if not jd_keywords:
        return 0.0
    resume_norm = " ".join(re.findall(r'[a-z0-9\+\#]+', resume_text.lower()))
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
    """
    Industry-standard semantic score (0-10 scale) — 2025 STRICT MODE.
    
    CRITICAL CHANGES (April 2025):
    - Removed caching to prevent stale results
    - Much stricter cosine similarity thresholds (0.25-0.65 instead of 0.10-0.60)
    - Added domain detection: off-domain resumes get 60% penalty
    - Keyword overlap requirement: must have 30%+ keyword overlap to score 5+
    - Result: Off-topic resumes naturally score 0-3 instead of 5+
    """
    if not resume_text or not jd_text:
        return 0.0

    resume_lower = resume_text.lower()
    jd_lower     = jd_text.lower()

    # CRITICAL: No caching - fresh embedding every time
    jd_embedding = model.encode(jd_lower, convert_to_tensor=True)
    sections     = extract_sections(resume_lower)

    # ── DOMAIN CHECK (apply 60% penalty if off-domain) ───────────────────────
    jd_domain = _detect_jd_domain(jd_lower)
    domain_match = _check_domain_match(resume_lower, jd_domain)
    
    if domain_match == 0.0:
        # Resume is from completely different field
        # Maximum score possible is 2.0 (out of 10)
        # Will fail the semantic match significantly
        pass  # Apply penalty below
    
    # ── 1. Section-weighted cosine similarity (60 % of final score) ──────────
    # STRICTER THRESHOLD (2025): 0.25–0.65 instead of 0.10–0.60
    # Rationale: 0.25 = weak semantic match, 0.65 = strong match
    # This prevents off-topic resumes from scoring high
    COSINE_LOW, COSINE_HIGH = 0.25, 0.65  # MUCH STRICTER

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
    # STRICTER REQUIREMENT: Must have 30%+ keyword match to get any credit
    jd_keywords      = _extract_jd_keywords(jd_lower)
    overlap          = _keyword_overlap_score(resume_lower, jd_keywords)
    
    # NEW: If <30% keyword match, max score is 3.0 (even with good semantic match)
    if overlap < 0.30:
        keyword_component = 0.0  # Fail fast if keywords don't match
    else:
        keyword_component = _remap(overlap, 0.30, 1.0)  # 30-100% overlap → 0–10

    # ── 3. Domain penalty ────────────────────────────────────────────────────
    domain_penalty = 1.0
    if domain_match == 0.0:
        domain_penalty = 0.3  # 70% penalty for completely different field
    elif domain_match == 0.5:
        domain_penalty = 0.7  # 30% penalty for weak domain match

    # ── 4. Combine with strict thresholds ────────────────────────────────────
    # Both components must be decent OR result is penalized heavily
    final = ((0.60 * section_component) + (0.40 * keyword_component)) * domain_penalty
    
    # FAIL FAST: If either pillar is too weak, cap the score
    if keyword_component < 2.0:  # <30% keyword overlap
        final = min(final, 2.0)
    if section_component < 2.0:  # <0.25 cosine similarity
        final = min(final, 3.0)

    return round(max(0.0, min(final, 10.0)), 1)


# ── ATS score ─────────────────────────────────────────────────────────────────
#
# Design principles:
#   - Full 0–10 range so scores feel meaningful and differentiated.
#   - Each pillar has a clear max contribution so it's easy to reason about.
#   - Field-agnostic: no hard-coded skill lists.
#   - Pillars: contact info, section coverage, formatting, length, impact signals.
#   - job_keywords param kept for backward compat but scoring works without it.

def calculate_ats_score(resume_text: str, jd_text: str = None, job_keywords: list = None, strict_mode: bool = True) -> float:
    """
    Industry-standard ATS Score (0-10 scale) — 2025 STRICT MODE (April 2025 Update).
    
    CRITICAL CHANGES:
    - Removed caching (fresh evaluation every time)
    - Added domain mismatch detection with 60-80% penalty
    - Stricter keyword matching thresholds (30%+ required)
    - Must have BOTH skills match AND experience match for decent score
    - Fail-fast: if fundamentally wrong field, max score is 2.0
    
    Scoring pillars:
    1. Required Contact Info (1.0 max): Email + Phone MANDATORY
    2. Required Sections (1.5 max): Education + Experience required  
    3. Skills Match to JD (3.0 max): % of JD keywords in skills section
    4. Experience Relevance (2.5 max): % of JD keywords in experience section
    5. Impact Signals (1.5 max): Numbers + action verbs = real work proof
    6. Domain Mismatch Penalty (-4.0 max): Completely different field = fail
    
    Total: 0-10 scale. Off-domain resumes naturally score 0-2.
    """
    text = resume_text.lower()
    score = 0.0
    
    # Extract JD keywords and domain if provided
    jd_keywords_set = set()
    jd_domain = "unknown"
    if jd_text:
        jd_keywords_set = _extract_jd_keywords(jd_text.lower())
        jd_domain = _detect_jd_domain(jd_text.lower())

    # ─────────────────────────────────────────────────────────────────────────
    # EARLY DOMAIN CHECK: If off-domain, cap at 2.0 max
    # ─────────────────────────────────────────────────────────────────────────
    domain_match = _check_domain_match(resume_text, jd_domain)
    if domain_match == 0.0:
        # Completely different field - no point continuing normal scoring
        # Still score contact/sections but with massive penalty
        domain_penalty_applied = True
        max_possible_score = 2.0
    else:
        domain_penalty_applied = False
        max_possible_score = 10.0

    # ─────────────────────────────────────────────────────────────────────────
    # PILLAR 1: MANDATORY CONTACT INFO (max 1.0)
    # Email + Phone REQUIRED
    # ─────────────────────────────────────────────────────────────────────────
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    phone_match = re.search(r'[\+\d][\d\s\-\(\)]{8,}', text)
    
    if email_match:
        score += 0.6
    elif strict_mode:
        score -= 1.0
    
    if phone_match:
        score += 0.4
    elif strict_mode:
        score -= 0.5
    
    score = max(score, 0.0)

    # ─────────────────────────────────────────────────────────────────────────
    # PILLAR 2: MANDATORY SECTIONS (max 1.5)
    # Education + Experience absolutely required
    # ─────────────────────────────────────────────────────────────────────────
    has_education = "education" in text or "degree" in text or "bachelor" in text or "master" in text
    has_experience = "experience" in text or "work" in text or "employment" in text
    has_skills = "skills" in text or "technical" in text
    
    if has_education:
        score += 0.5
    elif strict_mode:
        score -= 1.0
    
    if has_experience:
        score += 0.7
    elif strict_mode:
        score -= 1.5
    
    if has_skills:
        score += 0.3
    elif strict_mode:
        score -= 0.8
    
    score = max(score, 0.0)

    # ─────────────────────────────────────────────────────────────────────────
    # PILLAR 3: SKILLS MATCH TO JD (max 3.0, CRITICAL)
    # ─────────────────────────────────────────────────────────────────────────
    if jd_keywords_set:
        # Extract skills section
        skills_match = re.search(r'skills(.*?)(experience|projects|education|$)', text, re.S)
        skills_section = skills_match.group(1).lower() if skills_match else text
        
        # Count matches in skills section
        skills_keywords_found = sum(1 for kw in jd_keywords_set if kw in skills_section)
        skills_match_ratio = skills_keywords_found / len(jd_keywords_set) if jd_keywords_set else 0
        
        # STRICTER THRESHOLDS (2025):
        # Must have 40%+ to get decent points
        if skills_match_ratio >= 0.80:
            score += 3.0
        elif skills_match_ratio >= 0.60:
            score += 2.0
        elif skills_match_ratio >= 0.40:
            score += 1.0
        elif skills_match_ratio >= 0.20:
            score += 0.3
        else:
            # <20% match = almost no relevant skills
            score -= 1.0 if strict_mode else 0.0
            
        # FAIL FAST: If skills match <40%, penalize hard
        if skills_match_ratio < 0.40:
            max_possible_score = min(max_possible_score, 3.0)
    else:
        # No JD provided, minimal bonus
        tech_terms = len(re.findall(r'(?:python|java|javascript|react|node|aws|docker|kubernetes|sql|database|typescript|golang|rust)', text))
        if tech_terms >= 5:
            score += 1.0
        elif tech_terms >= 3:
            score += 0.3

    score = max(score, 0.0)

    # ─────────────────────────────────────────────────────────────────────────
    # PILLAR 4: EXPERIENCE RELEVANCE (max 2.5)
    # Does experience section mention JD keywords?
    # ─────────────────────────────────────────────────────────────────────────
    if jd_keywords_set:
        # Extract experience section
        exp_match = re.search(r'(experience|work|employment)(.*?)(projects|skills|education|$)', text, re.S)
        exp_section = exp_match.group(2).lower() if exp_match else text
        
        # Count JD keyword matches in experience
        exp_keywords_found = sum(1 for kw in jd_keywords_set if kw in exp_section)
        exp_match_ratio = exp_keywords_found / len(jd_keywords_set) if jd_keywords_set else 0
        
        # STRICTER THRESHOLDS (2025):
        # Experience should closely match JD keywords
        if exp_match_ratio >= 0.70:
            score += 2.5
        elif exp_match_ratio >= 0.50:
            score += 1.5
        elif exp_match_ratio >= 0.30:
            score += 0.7
        elif exp_match_ratio >= 0.15:
            score += 0.2
        else:
            # Experience mentions almost NO JD keywords = MAJOR RED FLAG
            score -= 1.5 if strict_mode else 0.0
            
        # FAIL FAST: If experience match <30%, further penalize
        if exp_match_ratio < 0.30:
            max_possible_score = min(max_possible_score, 2.5)

    score = max(score, 0.0)

    # ─────────────────────────────────────────────────────────────────────────
    # PILLAR 5: IMPACT SIGNALS (max 1.5)
    # Real work proof: numbers + action verbs
    # ─────────────────────────────────────────────────────────────────────────
    numbers = len(re.findall(r'\b\d+[\d,.]*\s*(?:%|x|times|ms|s|k|m|gb|tb|users|customers|requests|hrs?)?\b', text))
    action_verbs = [
        "built","developed","designed","led","improved","reduced","increased",
        "deployed","automated","optimised","optimized","architected","created",
        "implemented","delivered","managed","launched","integrated","migrated",
        "refactored","scaled","achieved","collaborated","contributed","shipped",
    ]
    verb_hits = sum(1 for v in action_verbs if f" {v} " in f" {text} ")
    
    impact = 0.0
    if numbers >= 8:
        impact += 0.9
    elif numbers >= 5:
        impact += 0.6
    elif numbers >= 3:
        impact += 0.3
    elif numbers >= 1:
        impact += 0.1
    else:
        impact -= 0.2 if strict_mode else 0.0

    if verb_hits >= 8:
        impact += 0.6
    elif verb_hits >= 5:
        impact += 0.4
    elif verb_hits >= 3:
        impact += 0.2
    elif verb_hits >= 1:
        impact += 0.1
    else:
        impact -= 0.3 if strict_mode else 0.0

    score += min(max(impact, 0.0), 1.5)

    # ─────────────────────────────────────────────────────────────────────────
    # PILLAR 6: DOMAIN MISMATCH PENALTY (max -4.0)
    # If completely different field, apply massive penalty
    # ─────────────────────────────────────────────────────────────────────────
    if jd_text and jd_keywords_set:
        if domain_match == 0.0:
            # Tech JD but zero tech keywords, or finance JD from non-finance, etc.
            score -= 4.0
        elif domain_match == 0.5:
            # Weak domain match
            score -= 1.5

    # ─────────────────────────────────────────────────────────────────────────
    # FINAL: Apply max score cap based on domain match
    # ─────────────────────────────────────────────────────────────────────────
    score = max(0.0, min(score, max_possible_score))
    
    return round(score, 2)


# ── AI-Generated / Fake Resume Detection ──────────────────────────────────────
#
# Design principles:
#   - Detects common traits of AI-generated or fake resumes.
#   - Returns a score 0-10 where 0 = likely human, 10 = likely AI/fake.
#   - Checks for: generic language, lack of specifics, repetitive patterns,
#     suspicious phrasing, missing concrete details, unnatural balance.
#   - Safe to call alongside other scores; does not break existing logic.

_GENERIC_PHRASES = [
    "proven track record", "results-driven", "innovative thinker", "team player",
    "detail-oriented", "highly motivated", "excellent communication skills",
    "dynamic professional", "strong work ethic", "quick learner", "collaborative",
    "stakeholder management", "best practices", "synergize", "leverage",
    "paradigm shift", "core competencies", "passion for excellence",
    "driven individual", "passionate about", "seeking opportunities", "thrive in fast-paced",
    "cross-functional teams", "results oriented", "value addition", "think outside the box",
    "self starter", "problem solver", "ability to work independently",
]

_SUSPICIOUS_PATTERNS = [
    r"responsible for.*(?:and|,)\s*responsible for",  # duplicate structure
    r"\b(\w+)\s+(?:my\s+)?(\w+)\s+\1\b",  # repeated words like "leadership leadership"
    r"(?:managed|led|oversaw).*\d+\s*(?:people|team members|staff|engineers).*(?:managed|led|oversaw)",  # suspicious repetition
]

# ── Modern Hiring Indicators (2025+) ──────────────────────────────────────────
# These detect REAL skills and trajectory that pure AI detection might miss

_MODERN_TECH_STACK = {
    "frontend": ["react", "vue", "angular", "svelte", "next", "astro", "remix"],
    "backend": ["python", "node", "java", "golang", "rust", "fastapi", "django", "express"],
    "cloud": ["aws", "gcp", "azure", "lambda", "ec2", "s3", "cloud", "kubernetes", "docker"],
    "database": ["postgresql", "mongodb", "dynamodb", "redis", "cassandra", "elasticsearch"],
    "mobile": ["react native", "flutter", "swift", "kotlin", "ios", "android"],
    "ai_ml": ["tensorflow", "pytorch", "scikit-learn", "huggingface", "llm", "gpt", "ml", "machine learning"],
}

_LEARNING_AGILITY_SIGNALS = [
    "learned", "mastered", "improved", "optimized", "refactored",
    "adopted", "migrated", "upgraded", "modernized", "transformed",
]

_AI_TEMPLATED_OPENERS = [
    "highly motivated professional",
    "results-driven professional",
    "detail-oriented professional",
    "experienced professional",
    "passionate and driven",
    "dynamic and accomplished",
    "seasoned professional",
]

_REMOTE_WORK_INDICATORS = [
    "remote", "distributed team", "asynchronous", "slack", "async communication",
    "timezone", "global team", "hybrid",
]

_MODERN_CERTIFICATIONS = [
    "aws certified", "gcp professional", "kubernetes certified",
    "certified kubernetes application developer", "ckad",
    "aws solutions architect", "google cloud professional",
    "hashicorp certified", "terraform", "bootcamp", "coursera",
    "udacity", "codecademy",
]

def _detect_modern_hiring_signals(resume_text: str) -> dict:
    """
    Detect modern hiring indicators (2025 reality check).
    Returns dict with signal counts and flags.
    """
    text = resume_text.lower()
    
    # Count tech stack diversity
    tech_mentions = 0
    for category, techs in _MODERN_TECH_STACK.items():
        for tech in techs:
            if tech in text:
                tech_mentions += 1
    
    # Count learning agility signals
    learning_signals = sum(1 for signal in _LEARNING_AGILITY_SIGNALS if signal in text)
    
    # Check for remote work experience (critical in 2025)
    has_remote_experience = any(indicator in text for indicator in _REMOTE_WORK_INDICATORS)
    
    # Check for modern certifications
    has_modern_certs = any(cert in text for cert in _MODERN_CERTIFICATIONS)
    
    # Check for open source / community involvement
    has_community = any(keyword in text for keyword in ["github", "open source", "contributed to", "maintainer", "stackoverflow", "npm package", "library"])
    
    # Track employment pattern (stability vs growth)
    years_pattern = re.findall(r'20\d{2}', text)
    job_titles_pattern = len(re.findall(r'(?:engineer|developer|architect|manager|lead|director|specialist)', text))
    
    return {
        "tech_mentions": tech_mentions,
        "learning_signals": learning_signals,
        "has_remote_experience": has_remote_experience,
        "has_modern_certs": has_modern_certs,
        "has_community_involvement": has_community,
        "job_progression_depth": min(job_titles_pattern / 2, 3),  # Max 3 levels
    }

def detect_ai_generated_resume(resume_text: str) -> float:
    """
    Detect if a resume is likely AI-generated or fake (0-10 scale).
    0 = Likely human-written, 10 = Highly likely AI/fake.
    
    2025 ENHANCEMENT: Incorporates modern hiring signals.
    Resumes with strong modern work evidence (remote, learning, community)
    get credibility boost even if they trigger some flags.
    """
    if not resume_text or len(resume_text) < 100:
        return 0.0  # Too short to judge
    
    text = resume_text.lower()
    text_words = text.split()
    word_count = len(text_words)
    flags = 0.0
    max_flags = 10.0

    # Normalize once for pattern checks
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    normalized_text = " ".join(lines).lower()
    
    # ── FIRST: Check for modern hiring signals (small credibility adjustment only) ──
    modern_signals = _detect_modern_hiring_signals(resume_text)
    credibility_score = (
        (modern_signals["tech_mentions"] * 0.35) +
        (modern_signals["learning_signals"] * 0.25) +
        (0.4 if modern_signals["has_remote_experience"] else 0.0) +
        (0.4 if modern_signals["has_modern_certs"] else 0.0) +
        (0.5 if modern_signals["has_community_involvement"] else 0.0) +
        min(modern_signals["job_progression_depth"] * 0.2, 0.6)
    )
    # Cap the credibility effect so buzzwords cannot hide AI-like writing.
    credibility_boost = min(credibility_score, 1.5)

    # ── 0. Template-like opening / boilerplate structure ──────────────────────
    if lines:
        opening_block = " ".join(lines[:2]).lower()
        if any(phrase in opening_block for phrase in _AI_TEMPLATED_OPENERS):
            flags += 0.8

    if len(lines) >= 8:
        bullet_starts = [re.sub(r'^[•\-*\u2022\u25cf\d\)\.\s]+', '', line).split(" ", 1)[0] for line in lines if line]
        repeated_starts = sum(1 for token in set(bullet_starts) if bullet_starts.count(token) >= 3)
        if repeated_starts >= 2:
            flags += 0.7
    
    # ── 1. Generic phrase frequency (max 2.0) ───────────────────────────────
    generic_count = sum(1 for phrase in _GENERIC_PHRASES if phrase in text)
    if generic_count >= 8:
        flags += 2.4
    elif generic_count >= 5:
        flags += 2.0
    elif generic_count >= 3:
        flags += 1.4
    elif generic_count >= 1:
        flags += 0.8

    # Repeated AI-ish buzzwords across the full resume raise suspicion further.
    weak_buzzwords = ["innovative", "results", "synergy", "impact", "passion", "dynamic", "optimized", "leverage"]
    buzzword_hits = sum(normalized_text.count(word) for word in weak_buzzwords)
    if buzzword_hits >= 12:
        flags += 0.8
    elif buzzword_hits >= 8:
        flags += 0.5
    
    # ── 2. Lack of concrete details (max 2.0) ────────────────────────────────
    # Check for specific dates, metrics, versions, tool names, etc.
    date_pattern = r'\b(?:20\d{2}|19\d{2})|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)'
    dates_found = len(re.findall(date_pattern, text))
    
    tool_patterns = r'(?:python|java|javascript|c\+\+|rust|go|typescript|react|vue|angular|node|django|flask|fastapi|mongodb|postgres|mysql|aws|azure|gcp|docker|kubernetes|git|linux|windows)'
    tools_found = len(re.findall(tool_patterns, text))
    
    metrics = len(re.findall(r'\b\d+\s*%|\$\d+[km]?|\d+\s*(?:users|customers|employees|team members|requests|apis|features)', text))
    company_mentions = len(re.findall(r'\bat\s+[A-Z][A-Za-z0-9&\-\.]+', resume_text)) + len(re.findall(r'\b[A-Z][A-Za-z0-9&\-\.]+\s+(?:inc|llc|ltd|corp|co)\b', resume_text, re.I))
    project_specifics = len(re.findall(r'\b(?:latency|throughput|revenue|conversion|retention|churn|availability|sla|accuracy|precision|recall|cost|traffic|tickets|deployments)\b', text))
    
    # If missing concrete details across the board, raise risk aggressively.
    if dates_found < 2:
        flags += 0.8
    if metrics < 2:
        flags += 0.8
    if tools_found < 3 and ("software" in text or "engineer" in text or "developer" in text):
        flags += 0.5
    if company_mentions == 0 and len(lines) >= 5:
        flags += 0.4
    if project_specifics < 2 and ("experience" in text or "projects" in text):
        flags += 0.4
    
    # ── 3. Suspicious repetitive patterns (max 1.5) ───────────────────────────
    for pattern in _SUSPICIOUS_PATTERNS:
        if re.search(pattern, text):
            flags += 0.5

    # Generic AI-generated bullet rhythm: same sentence starts or repeated structure.
    if len(lines) >= 6:
        bulletish_lines = [line for line in lines if re.match(r'^[•\-*\u2022\u25cf\d\)\.\s]+', line)]
        if len(bulletish_lines) >= 4:
            first_words = [re.sub(r'^[•\-*\u2022\u25cf\d\)\.\s]+', '', line).split(' ', 1)[0].lower() for line in bulletish_lines if line]
            common_first = Counter(first_words).most_common(1)[0][1] if first_words else 0
            if common_first >= 3:
                flags += 0.6
    
    # ── 4. Unnatural phrase balance (max 1.5) ─────────────────────────────────
    # Check if every section has nearly identical length / structure
    sections = re.split(r'\n\n+', resume_text)
    if len(sections) > 2:
        section_lengths = [len(s.split()) for s in sections if len(s.strip()) > 0]
        if section_lengths:
            avg_len = sum(section_lengths) / len(section_lengths)
            # Very uniform sections suggest templating
            variance = sum((l - avg_len) ** 2 for l in section_lengths) / len(section_lengths)
            std_dev = variance ** 0.5
            if std_dev < avg_len * 0.15 and len(section_lengths) > 3:  # Too uniform
                flags += 1.0
    
    # ── 5. Frequency of common weak words (max 1.5) ──────────────────────────
    weak_fillers = ["very", "really", "quite", "somewhat", "rather", "basically", "essentially", "actually"]
    filler_count = sum(text.count(f" {word} ") for word in weak_fillers)
    filler_ratio = filler_count / (word_count / 100.0) if word_count > 0 else 0
    if filler_ratio > 2.0:
        flags += 1.0
    elif filler_ratio > 1.0:
        flags += 0.5
    
    # ── 6. Keyword stuffing / repetition (max 0.5) ────────────────────────────
    # Check for word repetition that's too high
    words = re.findall(r'\b[a-z]{4,}\b', text)  # 4+ char words
    if len(words) > 20:
        word_freq = Counter(words)
        most_common_freq = word_freq.most_common(1)[0][1] if word_freq else 0
        repetition_rate = most_common_freq / len(words)
        if repetition_rate > 0.08:  # Same word appearing too often
            flags += 0.5
    
    # ── 7. Missing punctuation / poor grammar (max 1.0) ──────────────────────
    # Very AI-generated resumes often have suspicious comma/period patterns
    total_chars = len(resume_text)
    punctuation_count = len(re.findall(r'[.,;:!?\-]', resume_text))
    punct_ratio = punctuation_count / (total_chars / 100.0) if total_chars > 0 else 0
    if punct_ratio < 1.0:  # Too little punctuation
        flags += 0.5
    elif punct_ratio > 4.0:  # Too much punctuation
        flags += 0.3
    
    # ── 8. Small bonus for genuinely grounded resumes ───────────────────────
    # Keep this conservative so buzzwords do not wash out risk.
    if dates_found >= 5 and tools_found >= 5 and metrics >= 5 and company_mentions >= 1:
        flags = max(0.0, flags - 0.8)
    
    # ── 2025 CREDIBILITY BOOST: Very small adjustment only ──────────────────
    # Real-world resumes can still mention modern skills, but this should not
    # overpower the strongest AI-generation signals.
    if credibility_boost >= 1.0:
        flags = max(0.0, flags - (credibility_boost * 0.2))

    # ── 9. Final AI-pattern floor/ceiling tuning ─────────────────────────────
    # If a resume is highly generic and low-detail, it should land in the high-risk band.
    generic_density = generic_count / max(word_count / 100.0, 1)
    if generic_density >= 4.0 and metrics < 3 and dates_found < 3:
        flags += 1.2
    elif generic_density >= 2.5 and metrics < 4:
        flags += 0.7
    
    return round(min(max(flags, 0.0), max_flags), 1)


def get_authenticity_indicators(resume_text: str) -> dict:
    """
    Explainable authenticity signals for recruiter-facing output.
    Returns evidence-based indicators in addition to numeric risk score.
    """
    if not resume_text or len(resume_text) < 80:
        return {
            "verdict": "insufficient_data",
            "confidence": "low",
            "redFlags": ["Resume text too short to evaluate authenticity reliably."],
            "greenFlags": [],
            "summary": "Not enough extracted content to determine if the resume is genuine.",
        }

    text = resume_text.lower()
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    word_count = len(text.split())

    # Core signals used by industry screening teams.
    generic_count = sum(1 for phrase in _GENERIC_PHRASES if phrase in text)
    dates_found = len(re.findall(r'\b(?:20\d{2}|19\d{2})|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)', text))
    metrics_found = len(re.findall(r'\b\d+\s*%|\$\d+[km]?|\d+\s*(?:users|customers|employees|team members|requests|apis|features)', text))
    tools_found = len(re.findall(r'(?:python|java|javascript|typescript|react|node|aws|azure|gcp|docker|kubernetes|sql|postgres|mongodb|django|fastapi|flask|git)', text))
    company_mentions = len(re.findall(r'\bat\s+[A-Z][A-Za-z0-9&\-\.]+', resume_text)) + len(re.findall(r'\b[A-Z][A-Za-z0-9&\-\.]+\s+(?:inc|llc|ltd|corp|co)\b', resume_text, re.I))

    templated_opening = False
    if lines:
        opening_block = " ".join(lines[:2]).lower()
        templated_opening = any(phrase in opening_block for phrase in _AI_TEMPLATED_OPENERS)

    repetitive_pattern_hits = sum(1 for pattern in _SUSPICIOUS_PATTERNS if re.search(pattern, text))

    modern_signals = _detect_modern_hiring_signals(resume_text)
    risk_score = detect_ai_generated_resume(resume_text)

    red_flags = []
    green_flags = []

    if generic_count >= 4:
        red_flags.append("Heavy use of generic resume phrases that often appear in AI-generated drafts.")
    if templated_opening:
        red_flags.append("Opening summary matches common AI/template resume patterns.")
    if dates_found < 2:
        red_flags.append("Very few timeline details (dates/months), reducing verifiability.")
    if metrics_found < 2:
        red_flags.append("Low quantified impact (few measurable outcomes).")
    if tools_found < 3 and ("developer" in text or "engineer" in text):
        red_flags.append("Role claims are not backed by enough concrete tools/technology mentions.")
    if company_mentions == 0 and len(lines) >= 5:
        red_flags.append("No clear employer/company references found in experience section.")
    if repetitive_pattern_hits > 0:
        red_flags.append("Repeated linguistic patterns suggest templated or machine-generated phrasing.")

    if metrics_found >= 4:
        green_flags.append("Multiple quantified outcomes increase authenticity confidence.")
    if dates_found >= 4:
        green_flags.append("Strong chronological detail supports a real career timeline.")
    if tools_found >= 6:
        green_flags.append("Concrete and diverse tool stack suggests genuine hands-on experience.")
    if company_mentions >= 1:
        green_flags.append("Employer/entity references improve traceability.")
    if modern_signals["has_community_involvement"]:
        green_flags.append("Open-source/community footprint is a positive authenticity signal.")

    if risk_score >= 7.0:
        verdict = "likely_not_genuine"
        confidence = "high"
    elif risk_score >= 5.0:
        verdict = "needs_manual_review"
        confidence = "medium"
    elif risk_score >= 3.0:
        verdict = "likely_genuine_but_review"
        confidence = "medium"
    else:
        verdict = "likely_genuine"
        confidence = "high"

    # Avoid empty explanation blocks in UI.
    if not red_flags:
        red_flags.append("No strong synthetic-text red flags detected.")
    if not green_flags:
        green_flags.append("Limited grounding signals found; keep normal recruiter review in place.")

    summary = (
        f"Verdict: {verdict.replace('_', ' ')}. "
        f"AI risk score {risk_score}/10 with {len(red_flags)} red-flag indicators and "
        f"{len(green_flags)} positive authenticity indicators."
    )

    return {
        "verdict": verdict,
        "confidence": confidence,
        "redFlags": red_flags[:5],
        "greenFlags": green_flags[:5],
        "summary": summary,
        "wordCount": word_count,
    }