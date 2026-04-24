// server/models/Candidate.js
const mongoose = require('mongoose');

const candidateSchema = new mongoose.Schema({
  jobId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Job',
    required: [true, 'A candidate must be tied to a specific job'],
  },
  candidateName: {
    type: String,
    default: 'Applicant',
  },
  pdfUrl: {
    type: String,
    required: [true, 'PDF URL from Cloudinary is required'],
  },
  // SHA-256 of the raw PDF bytes — used to detect duplicate uploads
  // before they reach Cloudinary, saving both bandwidth and storage.
  fileHash: {
    type: String,
    index: true,       // fast lookup on every upload check
    default: null,
  },
  extractedText: {
    type: String,
    default: '',
  },
  semanticScore: {
    type: Number,
    default: undefined,
    min: 0,
    max: 10,
  },
  atsScore: {
    type: Number,
    default: undefined,
    min: 0,
    max: 10,
  },
  // New: AI-generated / Fake resume detection score (0-10: 0=human, 10=AI/fake)
  fakeDetectionScore: {
    type: Number,
    default: undefined,
    min: 0,
    max: 10,
  },
  // New: Boolean flag for easy filtering / UI warnings
  isLikelyFake: {
    type: Boolean,
    default: false,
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