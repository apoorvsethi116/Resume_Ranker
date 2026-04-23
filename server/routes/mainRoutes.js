// server/routes/mainRoutes.js
//
// Key changes vs original:
//   1. upload.js now uses memoryStorage — files arrive as req.files[n].buffer
//   2. Each file is SHA-256 hashed before touching Cloudinary.
//      If a Candidate with that hash already exists → reuse scores, skip AI call.
//   3. The Python /analyze endpoint now also accepts pre-extracted text so it
//      can skip PDF re-download when the text is already stored.

const express = require('express');
const router = express.Router();
const { upload, hashBuffer, uploadToCloudinary } = require('../controllers/upload');
const Job = require('../models/Job');
const Candidate = require('../models/Candidate');
const axios = require('axios');
const pdfParse = require('pdf-parse');

async function extractTextFromPdfBuffer(buffer) {
  try {
    const data = await pdfParse(buffer);
    return (data.text || '').trim();
  } catch (error) {
    console.error('PDF parse error:', error);
    return '';
  }
}

router.post('/process', upload.array('resumes', 2), async (req, res) => {
  try {
    const { jobTitle, jobDescription } = req.body;

    if (!req.files || req.files.length === 0) {
      return res.status(400).json({ error: 'Please upload at least one resume.' });
    }

    const newJob = await Job.create({ title: jobTitle, description: jobDescription });

    const candidatePromises = req.files.map(async (file, index) => {
      try {
        const fileHash = hashBuffer(file.buffer);

        const existingCandidate = await Candidate.findOne({ fileHash });

        if (existingCandidate && existingCandidate.extractedText) {
          return await Candidate.create({
            jobId: newJob._id,
            candidateName: existingCandidate.candidateName || `Candidate ${index + 1}`,
            pdfUrl: existingCandidate.pdfUrl,
            fileHash,
            extractedText: existingCandidate.extractedText,
            semanticScore: existingCandidate.semanticScore,
            atsScore: existingCandidate.atsScore,
            isProcessed: true,
          });
        }

        const extractedText = await extractTextFromPdfBuffer(file.buffer);

        const pdfUrl = await uploadToCloudinary(file.buffer, file.originalname);

        const aiResponse = await axios.post(`${process.env.PYTHON_SERVICE_URL}/analyze`, {
          pdf_url: pdfUrl,
          extracted_text: extractedText,
          jd_text: jobDescription,
        });

        return await Candidate.create({
          jobId: newJob._id,
          candidateName: `Candidate ${index + 1}`,
          pdfUrl,
          fileHash,
          extractedText: aiResponse.data.extractedText || extractedText,
          semanticScore: aiResponse.data.semanticScore,
          atsScore: aiResponse.data.atsScore,
          isProcessed: true,
        });
      } catch (error) {
        console.error(`Error processing file ${index}:`, error.message);
        return null;
      }
    });

    const candidates = (await Promise.all(candidatePromises)).filter(c => c !== null);

    res.status(200).json({
      message: 'Analysis Complete',
      jobId: newJob._id,
      topCandidates: candidates.sort((a, b) => (b.semanticScore || 0) - (a.semanticScore || 0)),
    });
  } catch (error) {
    console.error('Route error:', error);
    res.status(500).json({ error: 'Failed to process resumes' });
  }
});

router.get('/resume/:candidateId', async (req, res) => {
  try {
    const candidate = await Candidate.findById(req.params.candidateId);

    if (!candidate) {
      return res.status(404).json({ error: 'Candidate not found' });
    }

    if (!candidate.extractedText || !candidate.extractedText.trim()) {
      return res.status(404).json({ error: 'No resume is stored for this candidate.' });
    }

    return res.json({
      candidateId: candidate._id,
      candidateName: candidate.candidateName,
      extractedText: candidate.extractedText,
      pdfUrl: candidate.pdfUrl,
    });
  } catch (error) {
    console.error('Read resume error:', error);
    res.status(500).json({ error: 'Failed to read resume' });
  }
});

module.exports = router;