import React from 'react';

const UploadSection = ({ 
  jobTitle, 
  setJobTitle, 
  jobDescription, 
  setJobDescription, 
  handleFileChange, 
  handleSubmit, 
  loading, 
  files 
}) => {
  return (
    // Updated border to match our new UI border color
    <div className="bg-white p-8 rounded-xl shadow-sm border border-[#d0c8d9] mb-8 transition-all hover:shadow-md">
      <h2 className="text-xl font-bold text-gray-800 mb-6">Job Details & Candidates</h2>
      
      <form onSubmit={handleSubmit} className="space-y-6">
        
        {/* Job Title Input */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-2">Job Title</label>
          <input 
            type="text" 
            required
            // focus:ring updated to Burgundy (#6b3562)
            className="w-full border border-gray-300 p-3 rounded-lg focus:ring-2 focus:ring-[#6b3562] focus:border-[#6b3562] outline-none transition-all bg-gray-50 hover:bg-white text-gray-800"
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            placeholder="e.g. Senior MERN Developer"
          />
        </div>

        {/* Job Description Input */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-2">Job Description</label>
          <textarea 
            required
            rows="5"
            // focus:ring updated to Burgundy
            className="w-full border border-gray-300 p-3 rounded-lg focus:ring-2 focus:ring-[#6b3562] focus:border-[#6b3562] outline-none transition-all bg-gray-50 hover:bg-white resize-none text-gray-800"
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            placeholder="Paste the core requirements and responsibilities here..."
          />
        </div>

        {/* File Upload Area - Updated to Gold/Cream palette (#f0e6c8) */}
        <div className="bg-[#faf9f4] border-2 border-dashed border-[#d8cdad] rounded-lg p-6 text-center">
          <label className="block text-sm font-semibold text-[#562b4f] mb-2">Upload Candidate Resumes (Max 2 PDFs)</label>
          <input 
            type="file" 
            multiple 
            accept="application/pdf"
            onChange={handleFileChange}
            // Styled the file picker button with the Burgundy/Gold combo
            className="block w-full text-sm text-gray-500
              file:mr-4 file:py-2 file:px-4
              file:rounded-full file:border-0
              file:text-sm file:font-semibold
              file:bg-[#6b3562] file:text-[#f0e6c8]
              hover:file:bg-[#562b4f] transition-all cursor-pointer mt-3"
          />
          <p className="text-xs text-[#6b3562] mt-3 font-medium">
            {files.length === 0 ? "No files selected." : `${files.length} file(s) ready for analysis.`}
          </p>
        </div>

        {/* Submit Button - Updated to Primary Burgundy */}
        <button 
          type="submit" 
          disabled={loading}
          className={`w-full font-bold py-3 px-4 rounded-lg shadow-sm transition-all flex justify-center items-center gap-2
            ${loading 
              ? 'bg-[#8e6086] cursor-not-allowed text-white' 
              : 'bg-[#6b3562] hover:bg-[#562b4f] hover:shadow-md text-white'
            }`}
        >
          {loading ? (
            <>
              <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
              AI is Analyzing...
            </>
          ) : 'Run AI Analysis'}
        </button>

      </form>
    </div>
  );
};

export default UploadSection;