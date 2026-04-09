import React from 'react';

const CandidateCard = ({ candidate, index }) => {
  // We'll keep the logic color-coded (Green/Yellow/Red) for quick HR scanning,
  // but we'll use a slightly more muted Emerald to match the sophisticated theme.
  const getColor = (score) => {
    if (score >= 7) return 'bg-emerald-600';
    if (score >= 5) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const isTopMatch = index === 0;

  return (
    // Top Match now gets a Plum border (#6b3562) and a very soft Gold background (#faf9f4)
    <div className={`p-6 rounded-xl border-2 transition-all hover:shadow-lg ${
      isTopMatch 
        ? 'border-[#6b3562] bg-[#faf9f4]' 
        : 'border-[#d0c8d9] bg-white'
    }`}>
      
      {/* Header: Rank, Name, and Resume Link */}
      <div className="flex justify-between items-start mb-6">
        <div>
          {isTopMatch && (
            // Badge updated to Plum background with Gold text
            <span className="inline-block bg-[#6b3562] text-[#f0e6c8] text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wide mb-2 shadow-sm border border-[#d8cdad]">
              ★ Top Match
            </span>
          )}
          <h3 className="text-2xl font-bold text-gray-900">{candidate.candidateName}</h3>
        </div>
        
        {/* "Read Resume" button updated to Gold theme (#f0e6c8) */}
        <a 
          href={candidate.pdfUrl} 
          target="_blank" 
          rel="noreferrer" 
          className="px-4 py-2 bg-[#f0e6c8] text-[#562b4f] text-sm font-bold rounded-lg hover:bg-[#d8cdad] transition-colors border border-[#d8cdad] flex items-center gap-1 shadow-sm"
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
            <span className="text-sm font-bold text-[#6b3562]">{candidate.semanticScore} / 10</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 shadow-inner overflow-hidden">
            <div 
              className={`h-3 rounded-full ${getColor(candidate.semanticScore)} transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(0,0,0,0.1)]`} 
              style={{ width: `${(candidate.semanticScore / 10) * 100}%` }}
            ></div>
          </div>
        </div>

        {/* ATS Score */}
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

      </div>
    </div>
  );
};

export default CandidateCard;