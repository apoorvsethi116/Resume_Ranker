// server/routes/mainRoutes.js
const express = require('express');
const router = express.Router();
const upload = require('../controllers/upload');
const Job = require('../models/Job');
const Candidate = require('../models/Candidate');
const axios = require('axios');

// Notice we changed upload.single to upload.array('resumes', 2)
router.post('/process', upload.array('resumes', 2), async (req, res) => {
  try {
    const { jobTitle, jobDescription } = req.body;

    // 1. Ensure files were uploaded
    if (!req.files || req.files.length === 0) {
      return res.status(400).json({ error: "Please upload at least one resume." });
    }

    // 2. Save the Job to MongoDB
    const newJob = await Job.create({ title: jobTitle, description: jobDescription });

    // 3. Process each uploaded resume
    // We use Promise.all to handle both files efficiently
    const candidatePromises = req.files.map(async (file, index) => {
      const pdfUrl = file.path;

      try {
        // Call the Python AI Service (we will build this next)
        const aiResponse = await axios.post(`${process.env.PYTHON_SERVICE_URL}/analyze`, {
          pdf_url: pdfUrl,
          jd_text: jobDescription
        });

        // Save Candidate result to MongoDB
        return await Candidate.create({
          jobId: newJob._id,
          candidateName: `Candidate ${index + 1}`, // Temporary name
          pdfUrl: pdfUrl,
          semanticScore: aiResponse.data.semanticScore,
          atsScore: aiResponse.data.atsScore,
          isProcessed: true
        });
      } catch (err) {
        console.error(`Error processing file ${file.originalname}:`, err.message);
        // If Python fails, save candidate with 0 scores so it doesn't break the whole app
        return await Candidate.create({
          jobId: newJob._id,
          candidateName: `Candidate ${index + 1}`,
          pdfUrl: pdfUrl,
          semanticScore: 0,
          atsScore: 0,
          isProcessed: false
        });
      }
    });

    const candidates = await Promise.all(candidatePromises);

    // 4. Sort the candidates by Semantic Score (highest first)
    const sortedCandidates = candidates.sort((a, b) => b.semanticScore - a.semanticScore);

    res.status(200).json({
      message: "Analysis Complete",
      jobId: newJob._id,
      topCandidates: sortedCandidates
    });

  } catch (error) {
    console.error("Route error:", error);
    res.status(500).json({ error: "Failed to process resumes" });
  }
});

module.exports = router;