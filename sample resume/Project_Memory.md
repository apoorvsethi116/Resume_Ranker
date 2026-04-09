# Project Memory: AI Resume Ranker
**Last Updated:** Phase 1 Complete (MVP)

## System Architecture
This project is a microservice-based Full-Stack MERN application with a Python AI engine.

### 1. Frontend (`/client`)
* **Tech:** React (Vite), Tailwind CSS v4.
* **Role:** User Interface. Collects Job Description and up to 2 PDF resumes.
* **Key Logic:** Uses `FormData` to send multipart/form-data to the Node backend. Renders color-coded progress bars based on AI scores.

### 2. Backend (`/server`)
* **Tech:** Node.js, Express, MongoDB (Mongoose), Cloudinary (`multer-storage-cloudinary`).
* **Role:** The Traffic Cop and Database Manager.
* **Key Logic:** * Receives PDFs from React.
    * Uploads PDFs to Cloudinary as `resource_type: 'raw'` (Crucial: prevents Cloudinary from converting PDFs to images).
    * Passes the resulting Cloudinary URL to the Python service.
    * Saves the final scores and candidate data to MongoDB.

### 3. AI Service (`/ai-service`)
* **Tech:** Python, FastAPI, Hugging Face (`sentence-transformers`), PyPDF2.
* **Role:** The Brain.
* **Key Logic:**
    * Downloads the PDF from the Cloudinary URL into memory.
    * Extracts raw text.
    * Uses `all-MiniLM-L6-v2` (running locally via CPU) to convert resume text and JD text into vector embeddings.
    * Calculates Cosine Similarity for the "Semantic Match".
    * Runs a regex/rule-based check for the "ATS Formatting" score.

## Known Edge Cases & Fixes
* **Cloudinary PDF Issue:** Cloudinary tries to make PDFs images. Fixed by forcing `resource_type: 'raw'` in the Multer config. View links prompt a download instead of a browser view because of this, which is expected behavior.
* **NPM Dependency Conflicts:** Cloudinary and Multer-storage had strict version mismatches. Bypassed using `npm install --legacy-peer-deps`.

## Future Upgrade Roadmap
1.  **History Dashboard:** Create a `GET` route to fetch all past processed candidates from MongoDB and display them in a table.
2.  **Batch Processing:** Upgrade the Python logic to use a background queue (like Redis/Celery) so the React UI doesn't freeze when processing 50+ resumes.
3.  **Better ATS Parsing:** Upgrade the Python ATS check from basic regex to named entity recognition (NER) using spaCy to pull out actual skills and years of experience.