import React, { useState } from 'react';

const CandidateCard = ({ candidate, index }) => {
  const [showResume, setShowResume] = useState(false);
  const [resumeText, setResumeText] = useState('');
  const [loading, setLoading] = useState(false);

  const getColor = (score) => {
    if (score >= 7) return 'bg-emerald-600';
    if (score >= 5) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const isTopMatch = index === 0;

  const handleReadResume = async () => {
    if (showResume) {
      setShowResume(false);
      return;
    }

    setLoading(true);
    try {
      const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:5000';
      console.log('Fetching from:', `${apiUrl}/api/resume/${candidate._id}`);
      
      const response = await fetch(`${apiUrl}/api/resume/${candidate._id}`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      
      const data = await response.json();
      setResumeText(data.extractedText);
      setShowResume(true);
    } catch (error) {
      console.error('Error reading resume:', error);
      alert('Could not load resume text. Try the PDF link instead.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={`p-6 rounded-xl border-2 transition-all hover:shadow-lg ${
      isTopMatch 
        ? 'border-[#6b3562] bg-[#faf9f4]' 
        : 'border-[#d0c8d9] bg-white'
    }`}>
      
      <div className="flex justify-between items-start mb-6">
        <div>
          {isTopMatch && (
            <span className="inline-block bg-[#6b3562] text-[#f0e6c8] text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wide mb-2 shadow-sm border border-[#d8cdad]">
              ★ Top Match
            </span>
          )}
          {candidate.isLikelyFake && (
            <span className="inline-block bg-red-600 text-white text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wide mb-2 shadow-sm border border-red-700 ml-2">
              ⚠ Possibly AI/Fake
            </span>
          )}
          <h3 className="text-2xl font-bold text-gray-900">{candidate.candidateName}</h3>
        </div>
        
        <button 
          onClick={handleReadResume}
          disabled={loading}
          className="px-4 py-2 bg-[#f0e6c8] text-[#562b4f] text-sm font-bold rounded-lg hover:bg-[#d8cdad] transition-colors border border-[#d8cdad] flex items-center gap-1 shadow-sm disabled:opacity-50"
        >
          {loading ? 'Loading...' : showResume ? 'Hide Resume' : 'Read Resume'} ↗
        </button>
      </div>

      {showResume && (
        <div className="mb-6 p-4 bg-gray-50 rounded-lg border border-gray-300 max-h-96 overflow-y-auto">
          <p className="text-sm text-gray-700 whitespace-pre-wrap">{resumeText}</p>
        </div>
      )}

      <div className="space-y-5">
        
        <div>
          <div className="flex justify-between mb-1">
            <span className="text-sm font-semibold text-gray-700">Semantic AI Match</span>
            <span className="text-sm font-bold text-[#6b3562]">{candidate.semanticScore} / 10</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner overflow-hidden">
            <div 
              className={`h-3 rounded-full ${getColor(candidate.semanticScore)} transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(0,0,0,0.1)]`} 
              style={{ width: `${(candidate.semanticScore / 10) * 100}%` }}
            ></div>
          </div>
        </div>

        <div>
          <div className="flex justify-between mb-1">
            <span className="text-sm font-semibold text-gray-700">ATS Formatting</span>
            <span className="text-sm font-bold text-[#6b3562]">{candidate.atsScore} / 10</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner overflow-hidden">
            <div 
              className={`h-3 rounded-full ${getColor(candidate.atsScore)} transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(0,0,0,0.1)]`} 
              style={{ width: `${(candidate.atsScore / 10) * 100}%` }}
            ></div>
          </div>
        </div>

        {candidate.fakeDetectionScore !== undefined && (
          <div>
            <div className="flex justify-between mb-1">
              <span className="text-sm font-semibold text-gray-700">AI-Generated Risk</span>
              <span className="text-sm font-bold text-red-600">{candidate.fakeDetectionScore || 0} / 10</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner overflow-hidden">
              <div 
                className={`h-3 rounded-full transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(0,0,0,0.1)] ${
                  (candidate.fakeDetectionScore || 0) >= 6 ? 'bg-red-600' :
                  (candidate.fakeDetectionScore || 0) >= 4 ? 'bg-yellow-500' :
                  'bg-emerald-600'
                }`}
                style={{ width: `${((candidate.fakeDetectionScore || 0) / 10) * 100}%` }}
              ></div>
            </div>
            <p className="text-xs text-gray-500 mt-1">
              {(candidate.fakeDetectionScore || 0) >= 6 ? "⚠ High risk of AI-generated content" :
               (candidate.fakeDetectionScore || 0) >= 4 ? "⚠ Moderate risk - review carefully" :
               "✓ Low risk - appears human-written"}
            </p>
          </div>
        )}

      </div>
    </div>
  );
};

export default CandidateCard;