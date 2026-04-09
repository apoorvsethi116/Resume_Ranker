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
    <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-100 mb-8 transition-all hover:shadow-md">
      <h2 className="text-xl font-bold text-gray-800 mb-6">Job Details & Candidates</h2>
      
      <form onSubmit={handleSubmit} className="space-y-6">
        
        {/* Job Title Input */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-2">Job Title</label>
          <input 
            type="text" 
            required
            className="w-full border border-gray-300 p-3 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition-all bg-gray-50 hover:bg-white"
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
            className="w-full border border-gray-300 p-3 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition-all bg-gray-50 hover:bg-white resize-none"
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            placeholder="Paste the core requirements and responsibilities here..."
          />
        </div>

        {/* File Upload Area */}
        <div className="bg-indigo-50 border-2 border-dashed border-indigo-200 rounded-lg p-6 text-center">
          <label className="block text-sm font-semibold text-indigo-900 mb-2">Upload Candidate Resumes (Max 2 PDFs)</label>
          <input 
            type="file" 
            multiple 
            accept="application/pdf"
            onChange={handleFileChange}
            className="block w-full text-sm text-gray-500
              file:mr-4 file:py-2 file:px-4
              file:rounded-full file:border-0
              file:text-sm file:font-semibold
              file:bg-indigo-100 file:text-indigo-700
              hover:file:bg-indigo-200 transition-all cursor-pointer mt-3"
          />
          <p className="text-xs text-indigo-600 mt-3 font-medium">
            {files.length === 0 ? "No files selected." : `${files.length} file(s) ready for analysis.`}
          </p>
        </div>

        {/* Submit Button */}
        <button 
          type="submit" 
          disabled={loading}
          className={`w-full font-bold py-3 px-4 rounded-lg shadow-sm transition-all flex justify-center items-center gap-2
            ${loading 
              ? 'bg-indigo-400 cursor-not-allowed text-white' 
              : 'bg-indigo-600 hover:bg-indigo-700 hover:shadow-md text-white'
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