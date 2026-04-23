// server/controllers/upload.js
//
// Strategy: buffer files in memory first so mainRoutes can compute a SHA-256
// hash and check MongoDB *before* deciding whether to push to Cloudinary.
// Only novel files (new hash) are uploaded; duplicates reuse the existing URL.

// Uses multer memoryStorage so we can hash files before uploading to Cloudinary.
// No external streaming library needed — Node's built-in Readable.from() handles
// Buffer → stream conversion.
// multer-storage-cloudinary is no longer used and can be uninstalled:
//   npm uninstall multer-storage-cloudinary

const cloudinary = require('cloudinary').v2;
const multer = require('multer');
const crypto = require('crypto');
const { Readable } = require('stream'); // built-in, no install needed

cloudinary.config({
  cloud_name: process.env.CLOUDINARY_NAME,
  api_key:    process.env.CLOUDINARY_API_KEY,
  api_secret: process.env.CLOUDINARY_API_SECRET,
});

// ── 1. Keep files in RAM as Buffer objects ────────────────────────────────────
const upload = multer({ storage: multer.memoryStorage() });

// ── 2. SHA-256 hash of the raw bytes ─────────────────────────────────────────
function hashBuffer(buffer) {
  return crypto.createHash('sha256').update(buffer).digest('hex');
}

// ── 3. Stream a Buffer up to Cloudinary ──────────────────────────────────────
function uploadToCloudinary(buffer, filename) {
  return new Promise((resolve, reject) => {
    const uploadStream = cloudinary.uploader.upload_stream(
      {
        folder:          'resumes',
        resource_type:   'raw',
        allowed_formats: ['pdf'],
        public_id:       `resume-${Date.now()}-${filename}`,
      },
      (error, result) => {
        if (error) return reject(error);
        resolve(result.secure_url);
      }
    );

    // Readable.from() converts any iterable/Buffer into a readable stream.
    // Available since Node 12 — no extra package required.
    Readable.from(buffer).pipe(uploadStream);
  });
}

module.exports = { upload, hashBuffer, uploadToCloudinary };