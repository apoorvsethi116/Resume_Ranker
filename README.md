# 🚀 AI-Powered ATS & Resume Ranker

A full-stack, microservice-based Applicant Tracking System (ATS) that uses Natural Language Processing (NLP) to rank candidate resumes against a given Job Description. 

Built with the MERN stack and a custom Python AI engine, this tool helps recruiters instantly identify top candidates based on semantic vector similarity rather than simple keyword matching.

## ✨ Features
* **Semantic AI Matching:** Uses Hugging Face's `all-MiniLM-L6-v2` transformer model to understand the *meaning* behind resume experience, not just exact keyword matches.
* **Multi-File Processing:** Upload and process multiple PDF resumes simultaneously.
* **Cloud Storage Integration:** Securely uploads and manages candidate PDFs via Cloudinary.
* **Interactive UI:** Clean, responsive dashboard built with React and Tailwind CSS v4, featuring dynamic color-coded scoring and direct access to original resumes.
* **Fault-Tolerant Microservices:** Node.js backend handles traffic and MongoDB storage, while an isolated Python FastAPI service handles CPU-intensive vector math.

## 🛠️ Tech Stack
* **Frontend:** React, Vite, Tailwind CSS
* **Backend:** Node.js, Express, MongoDB (Mongoose)
* **Cloud Storage:** Cloudinary, Multer
* **AI/Machine Learning:** Python, FastAPI, Sentence-Transformers (Hugging Face), scikit-learn, PyPDF2

## ⚙️ Local Setup & Installation

Because this uses a microservice architecture, you need to run the Node server, Python server, and React frontend simultaneously.

### 1. Clone the repository
\`\`\`bash
git clone https://github.com/your-username/Resume_Ranker.git
cd Resume_Ranker
\`\`\`

### 2. Setup the Node Backend
\`\`\`bash
cd server
npm install
\`\`\`
Create a `.env` file in the `/server` directory:
\`\`\`env
MONGO_URI=your_mongodb_connection_string
CLOUDINARY_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
PYTHON_SERVICE_URL=http://127.0.0.1:8000
\`\`\`
Start the server:
\`\`\`bash
npm run dev
\`\`\`

### 3. Setup the Python AI Engine
Open a new terminal window.
\`\`\`bash
cd ai-service
python -m venv venv
source venv/Scripts/activate  # (Windows)
pip install -r requirements.txt
\`\`\`
Start the AI server:
\`\`\`bash
uvicorn main:app --reload --port 8000
\`\`\`

### 4. Setup the React Frontend
Open a third terminal window.
\`\`\`bash
cd client
npm install
npm run dev
\`\`\`
Navigate to `http://localhost:5173` in your browser.

## 💡 Architecture Flow
1. User inputs Job Description and uploads PDFs via **React**.
2. **Node.js** intercepts files, uploads them to **Cloudinary** (as raw resources), and saves a pending Job document to **MongoDB**.
3. Node.js sends the Cloudinary URLs to the **FastAPI Python** service.
4. Python downloads the PDFs, extracts text, runs vector tokenization, computes Cosine Similarity, and returns scores (0-10) to Node.js.
5. Node.js updates MongoDB and sends the sorted candidates back to React for rendering.

## ⚡ Performance Optimizations & Caching Strategy

### Backend Caching (Node.js)
- **File Hash Deduplication:** Each uploaded resume is hashed using SHA-256. If a candidate with identical file content already exists in the database, scoring results are reused instantly without triggering a new AI analysis.
- **Early Text Extraction:** PDFs are extracted to text in Node.js and passed directly to the Python service, eliminating redundant PDF downloads and re-extractions.
- **Promise-based Parallel Processing:** Multiple resumes are processed concurrently using `Promise.all()`, reducing total processing time.

### AI Service Caching (Python)
- **JD Embedding Cache:** Job Description embeddings are cached in-process using MD5 hashing. The same JD will only be vectorized once per process lifetime, dramatically improving performance for batch operations with identical job descriptions.
- **Pre-compiled Section Patterns:** Regex patterns for extracting resume sections (skills, experience, projects) are compiled once at module import, eliminating regex compilation overhead on every resume.
- **Smart Section Filtering:** Empty resume sections are skipped during encoding, reducing unnecessary computational overhead and only processing meaningful content.
- **Semantic Score Remapping:** Uses linear remapping of similarity scores (0.1–0.6 range) to a 0–10 scale instead of power scaling, providing fairer scoring for good-but-not-identical matches.

### Result
These optimizations combined deliver **2-3x faster processing** on repeated operations, making the system ideal for recruiters processing large candidate pools with similar job descriptions.