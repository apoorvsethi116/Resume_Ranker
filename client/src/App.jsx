import { useState } from 'react';
import axios from 'axios';
import Navbar from './components/Navbar';
import UploadSection from './components/UploadSection';
import CandidateCard from './components/CandidateCard';

function App() {
  // --- STATE (The Boss's Memory) ---
  const [jobTitle, setJobTitle] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [files, setFiles] = useState([]);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  // --- LOGIC ---
  const handleFileChange = (e) => {
    const selectedFiles = Array.from(e.target.files).slice(0, 2); // Max 2
    setFiles(selectedFiles);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (files.length === 0) return alert("Please upload at least one resume!");

    setLoading(true);
    setResults(null);

    const formData = new FormData();
    formData.append('jobTitle', jobTitle);
    formData.append('jobDescription', jobDescription);
    files.forEach(file => {
      formData.append('resumes', file);
    });

    try {
      // Calling your Node.js Backend!
      const response = await axios.post('http://localhost:5000/api/process', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setResults(response.data.topCandidates);
    } catch (error) {
      console.error("Error:", error);
      alert("Failed to process resumes. Is the server running?");
    } finally {
      setLoading(false);
    }
  };

  // --- UI ---
  return (
    <div className="min-h-screen bg-[#eae6ef] font-sans">
      <Navbar />

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <div className="text-center mb-10">
          <h1 className="text-3xl font-extrabold text-gray-900 tracking-tight mb-2">Evaluate Candidates</h1>
          <p className="text-gray-500 max-w-2xl mx-auto">Upload a job description and up to two resumes. Our AI will analyze semantic matches and ATS formatting.</p>
        </div>
        
        {/* We pass the State and Logic down to the component here */}
        <UploadSection 
          jobTitle={jobTitle}
          setJobTitle={setJobTitle}
          jobDescription={jobDescription}
          setJobDescription={setJobDescription}
          handleFileChange={handleFileChange}
          handleSubmit={handleSubmit}
          loading={loading}
          files={files}
        />
        {/* --- RESULTS DASHBOARD --- */}
        {/* This entire block only renders if 'results' is not null */}
        {results && (
          <div className="mt-12">
            <h2 className="text-2xl font-extrabold text-gray-900 mb-6 flex items-center gap-2">
              <svg className="w-6 h-6 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
              Analysis Results
            </h2>
            
            {/* Grid layout: 1 column on mobile, 2 columns side-by-side on desktop */}
            <div className="grid gap-6 md:grid-cols-2">
              {results.map((candidate, index) => (
                <CandidateCard 
                  key={candidate._id || index} 
                  candidate={candidate} 
                  index={index} 
                />
              ))}
            </div>
          </div>
        )}
        {/* The CandidateCard section will go here next! */}

      </main>
    </div>
  );
}

export default App;