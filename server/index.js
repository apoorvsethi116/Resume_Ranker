// server/index.js
require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');

const app = express();
const PORT = process.env.PORT || 5000;

// --- Middleware ---
app.use(cors()); // Allows your React app to make requests to this API
app.use(express.json()); // Allows the server to parse incoming JSON data

// --- Basic Health Check Route ---
app.get('/api/health', (req, res) => {
  res.status(200).json({ status: 'success', message: 'ATS Server is up and running!' });
});

// server/index.js
const mainRoutes = require('./routes/mainRoutes');
app.use('/api', mainRoutes);


// --- MongoDB Connection & Server Start ---
mongoose.connect(process.env.MONGO_URI)
  .then(() => {
    console.log('✅ Successfully connected to MongoDB.');
    
    // Start the server only after DB connects
    app.listen(PORT, () => {
      console.log(`🚀 Server listening on port ${PORT}`);
    });
  })
  .catch((error) => {
    console.error('❌ Error connecting to MongoDB:', error.message);
    process.exit(1); // Exit the application if the database fails to connect
  });