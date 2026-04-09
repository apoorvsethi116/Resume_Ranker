import React from 'react';

const CandidateCard = ({ candidate, index }) => {
  // Logic to determine progress bar color
  const getColor = (score) => {
    if (score >= 7) return 'bg-emerald-500';
    if (score >= 5) return 'bg-yellow-400';
    return 'bg-red-500';
  };

  // The #1 ranked candidate gets special styling
  const isTopMatch = index === 0;

  return (
    <div className={`p-6 rounded-xl border-2 transition-all hover:shadow-lg ${isTopMatch ? 'border-emerald-500 bg-emerald-50' : 'border-gray-200 bg-white'}`}>
      
      {/* Header: Rank, Name, and Resume Link */}
      <div className="flex justify-between items-start mb-6">
        <div>
          {isTopMatch && (
            <span className="inline-block bg-emerald-500 text-white text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wide mb-2 shadow-sm">
              ★ Top Match
            </span>
          )}
          <h3 className="text-2xl font-bold text-gray-900">{candidate.candidateName}</h3>
        </div>
        
        {/* The button to read the original uploaded resume */}
        <a 
          href={candidate.pdfUrl} 
          target="_blank" 
          rel="noreferrer" 
          className="px-4 py-2 bg-indigo-50 text-indigo-700 text-sm font-semibold rounded-lg hover:bg-indigo-100 transition-colors border border-indigo-200 flex items-center gap-1"
        >
          Read Resume ↗
        </a>
      </div>

      {/* Scores Section */}
      <div className="space-y-5">
        
        {/* Semantic Score */}
        <div>
          <div className="flex justify-between mb-1">
            <span className="text-sm font-semibold text-gray-700">Semantic AI Match</span>
            <span className="text-sm font-bold text-gray-900">{candidate.semanticScore} / 10</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner overflow-hidden">
            <div 
              className={`h-3 rounded-full ${getColor(candidate.semanticScore)} transition-all duration-1000 ease-out`} 
              style={{ width: `${(candidate.semanticScore / 10) * 100}%` }}
            ></div>
          </div>
        </div>

        {/* ATS Score */}
        <div>
          <div className="flex justify-between mb-1">
            <span className="text-sm font-semibold text-gray-700">ATS Formatting</span>
            <span className="text-sm font-bold text-gray-900">{candidate.atsScore} / 10</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner overflow-hidden">
            <div 
              className={`h-3 rounded-full ${getColor(candidate.atsScore)} transition-all duration-1000 ease-out`} 
              style={{ width: `${(candidate.atsScore / 10) * 100}%` }}
            ></div>
          </div>
        </div>

      </div>
    </div>
  );
};

export default CandidateCard;