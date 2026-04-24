# Resume Ranker: Semantic Matching & AI Fake Detection Explained

## Part 1: Semantic Matching (The Smart JD-Resume Alignment)

### **What is Semantic Matching?**
Traditional ATS systems use keyword matching: "If resume contains 'React', give points." This breaks when:
- Resume says "ReactJS" but JD says "React.js"
- Resume describes React work but doesn't explicitly say "React"
- Candidate has different terminology for the same skill

**Semantic Matching understands MEANING**, not just keywords. It answers: *"Does this resume talk about what the JD needs, even if the words are different?"*

---

## How It Works: The 3-Layer Calculation

### **Layer 1: Section-Weighted Cosine Similarity (60% of score)**

#### **The Math (Simplified)**
```
Cosine Similarity = (Vector A · Vector B) / (|A| × |B|)
Result: 0 (completely different) to 1 (identical meaning)
```

#### **Real Example: React Developer Job**

**Job Description snippet:**
```
"We need an expert in React to build interactive web frontends. 
Strong JavaScript skills required. Experience with component lifecycle 
and state management essential."
```

**Resume A (Human-written):**
```
"Built 5 customer-facing web apps using React and Redux for state management.
Optimized component render performance, reducing load time by 40%."
```

**Resume B (Generic/AI-generated):**
```
"Worked on React projects. Good at JavaScript. Familiar with web development."
```

**What happens:**
1. System converts JD to a "semantic vector" (384 dimensions of meaning)
2. System extracts **Skills**, **Experience**, and **Projects** sections from each resume
3. For Resume A's Experience: "Built 5 customer-facing web apps using React..."
   - Converts to vector → Compares with JD vector → Cosine similarity: **0.52** ✅
4. For Resume B's Experience: "Worked on React projects..."
   - Converts to vector → Compares with JD vector → Cosine similarity: **0.28** ⚠️

**Why the difference?**
- Resume A has **specificity**: "5 apps", "Redux", "render performance", "40%"
- Resume A uses **JD language**: "state management", "component", "optimize"
- Resume B is vague: "Worked on", "Familiar with"

#### **Section Weighting (Modern Hiring Reality)**
```
Skills:      40% weight (most critical for screening)
Experience:  40% weight (proof of capability)
Projects:    20% weight (nice-to-have, shows portfolio)
```

**Why these weights?**
- In modern hiring (2025+), hiring managers filter by **explicit skills first**
- Experience section proves you didn't just list buzzwords
- Projects are secondary (not everyone has portfolio links)

#### **The Cosine Range Reality**
```
0.10 - 0.60 = realistic match range
└─ 0.10: "Completely different field"
└─ 0.30: "Some overlap, but not ideal fit"
└─ 0.45: "Strong match!"
└─ 0.60: "Perfect alignment"
```

We **remap this to 0-10 scale** so a 0.45 score becomes **7.5/10** (strong match), not 2.5/10 (which would bury good candidates).

---

### **Layer 2: JD Keyword Overlap Bonus (40% of score)**

Semantic similarity can miss **exact tech names**. Solution: keyword matching on steroids.

#### **Real Example: The "React vs ReactJS" Problem**

**JD requires:** Python, FastAPI, PostgreSQL, Docker

**Resume says:** Python, fast api, postgres, docker (lowercase, different formatting)

**Traditional regex:** No match ❌

**Our system:**
1. Extract JD keywords: `["python", "fastapi", "postgresql", "docker"]`
2. Normalize resume: `["python", "fastapi", "postgres", "docker"]`
3. Normalize both to alphanum only: `react.js` → `reactjs`, `C++` → `c`, `node.js` → `nodejs`
4. Match: 4/4 keywords found = **100% overlap** ✅

**Why this matters in 2025:**
- Candidates use shorthand: "Node" instead of "Node.js", "DB" instead of "Database"
- Different tool variations exist: Python 3.9 vs Python 3.11, React 17 vs React 18
- Our bonus handles this, catching **real matches that pure semantics might miss**

#### **Calculation:**
```python
overlap = keywords_found / total_jd_keywords
10-65% overlap → 0-10 scale

Example:
50% overlap → remapped to 5.0
100% overlap → remapped to 10.0
```

---

### **Final Semantic Score = Combination**

```
Final = (0.60 × Section_Component) + (0.40 × Keyword_Component)

Example:
Section Component (semantic similarity): 7.5/10
Keyword Component (exact matches):       8.0/10
─────────────────────────────────────────────────────
Final = (0.60 × 7.5) + (0.40 × 8.0) = 4.5 + 3.2 = 7.7/10 ✅
```

---

## Real-World Hiring Scenario: Why Semantic Matching Matters Now

### **Scenario: Senior Full-Stack Developer Role**

**Job Description:**
```
5+ years building scalable web applications
Strong Python backend (Django/FastAPI)
React/Vue frontend skills
AWS deployment experience
PostgreSQL databases
```

**Candidate Resume:**
```
Full-Stack Developer, TechCorp (2019-2024)
• Architected microservices using Python and FastAPI
• Built dynamic frontends with React and TypeScript
• Deployed on AWS EC2, RDS, and S3
• Managed PostgreSQL databases with 10M+ records
• Led team of 3 engineers, reduced latency by 35%

Key Stack: Python, FastAPI, React, AWS, PostgreSQL
```

**Semantic Score Breakdown:**
```
Skills Section: "FastAPI, React, AWS, PostgreSQL"
  vs JD Skills: "Python, Django/FastAPI, React, AWS, PostgreSQL"
  → Cosine sim: 0.58 → remapped to 9.2/10

Experience Section: "Architected microservices using Python and FastAPI..."
  vs JD Requirements: "5+ years, scalable applications, Python backend"
  → Cosine sim: 0.52 → remapped to 8.8/10

Keyword Overlap: 
  JD keywords: [python, django, fastapi, react, vue, aws, postgresql, microservices]
  Found in resume: [python, fastapi, react, aws, postgresql, microservices]
  Match rate: 6/8 = 75% → remapped to 6.5/10

Final = (0.60 × 8.9) + (0.40 × 6.5) = 5.34 + 2.6 = 7.94/10 ✅
```

**Why this works in 2025:**
- ✅ Catches that candidate has relevant tech (even if they used "FastAPI" not "Django/FastAPI")
- ✅ Detects they understand the domain (microservices, scaling, DevOps)
- ✅ Not fooled by keyword stuffing (semantic layer enforces meaning)
- ✅ Handles years of experience naturally (contextual, not just count)

---

---

## Part 2: AI-Generated Resume Detection

### **Why This Matters in 2025**

**The Problem:**
- ChatGPT became mainstream in late 2022
- By 2025, ~30-40% of resumes likely have AI involvement
- AI-written resumes are often:
  - **Generic**: Same buzzwords across all roles
  - **Inflated**: Vague claims without proof
  - **Unnatural**: Perfect grammar, formulaic language
  - **Unverifiable**: No concrete dates, metrics, or details

**The Solution:** Our detection system flags suspicious resumes so recruiters can dig deeper.

---

### **How AI Detection Works: 8-Point Audit**

### **Check 1: Generic Phrase Frequency (Max +2.0 flags)**

**Red Flag Phrases:**
```python
[
  "proven track record", "results-driven", "innovative thinker",
  "team player", "detail-oriented", "highly motivated",
  "excellent communication skills", "dynamic professional",
  "strong work ethic", "quick learner", "synergize", "leverage",
  "paradigm shift", "core competencies", "passion for excellence"
]
```

#### **Real Example:**

**Resume A (Human-written):**
```
"Led a 3-person team to rebuild the checkout flow in 6 weeks.
Reduced cart abandonment from 8.5% to 4.2%.
Debugged a subtle race condition in payment processing.
Learned Stripe API by reading docs + trial-and-error for 2 days."
```
Generic phrase count: 0 → No flags added ✅

**Resume B (AI-generated):**
```
"Proved track record of results-driven development with innovative thinking.
Excellent communication skills and strong work ethic.
Team player with passion for excellence and synergistic solutions.
Leveraged best practices for paradigm-shifting outcomes."
```
Generic phrase count: 8 → **+2.0 flags** ⚠️

**Why this matters in 2025:**
- Job boards and LinkedIn are flooded with AI-generated profiles
- Recruiters need to spot candidates who can't explain their work
- Generic language masks inexperience

---

### **Check 2: Lack of Concrete Details (Max +2.0 flags)**

System checks for three types of specifics:

#### **A) Dates** (Years, months, specific timelines)
```regex
2024, 2023, January, Feb, Q3 2022, etc.
```

Human-written resumes have 5-10 dates naturally.
AI resumes often have 0-2 dates (vague like "2022-Present").

#### **B) Tools/Technologies** (Specific tools, versions, frameworks)
```
Python, JavaScript, React, Django, PostgreSQL, AWS, Docker,
Kubernetes, MongoDB, Node.js, TypeScript, Webpack, etc.
```