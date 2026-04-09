// server/models/Candidate.js
const mongoose = require('mongoose');

const candidateSchema = new mongoose.Schema({
  jobId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Job',
    required: [true, 'A candidate must be tied to a specific job'],
  },
  // We make the name optional initially, as we might not know it until we read the PDF
  candidateName: {
    type: String,
    default: 'Applicant', 
  },
  pdfUrl: {
    type: String,
    required: [true, 'PDF URL from Cloudinary is required'],
  },
  extractedText: {
    type: String,
    default: '',
  },
  semanticScore: {
    type: Number,
    default: 0,
    min: 0,
    max: 10,
  },
  atsScore: {
    type: Number,
    default: 0,
    min: 0,
    max: 10,
  },
  isProcessed: {
    type: Boolean,
    default: false,
  },
  uploadedAt: {
    type: Date,
    default: Date.now,
  }
});

module.exports = mongoose.model('Candidate', candidateSchema);