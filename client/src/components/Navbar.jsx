import React from 'react';

const Navbar = () => {
  return (
    // 1. The outer wrapper: white background, a subtle bottom border, and a soft shadow.
    // 'sticky top-0 z-50' keeps it pinned to the top of the screen when scrolling.
    <nav className="bg-white border-b border-gray-200 shadow-sm sticky top-0 z-50">
      
      {/* 2. The Container: This limits the width so it doesn't stretch too far on huge monitors. */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* 3. Flexbox: 'flex justify-between' pushes the logo left and the profile right */}
        <div className="flex justify-between items-center h-16">
          
          {/* Left Side: Brand & Logo */}
          <div className="flex items-center gap-3">
            {/* A CSS-drawn logo icon */}
            <div className="w-8 h-8 bg-indigo-600 text-white rounded-md flex items-center justify-center font-bold text-lg shadow-inner">
              R
            </div>
            <span className="text-xl font-bold text-gray-900 tracking-tight">
              Resume<span className="text-indigo-600">Ranker</span>
            </span>
          </div>

          {/* Right Side: User Profile Placeholder */}
          <div className="flex items-center gap-4">
            <span className="text-sm font-medium text-gray-500 hidden sm:block">
              HR Dashboard
            </span>
            {/* Circular avatar */}
            <div className="w-9 h-9 rounded-full bg-indigo-50 border border-indigo-100 flex items-center justify-center">
              <span className="text-sm font-bold text-indigo-700">HR</span>
            </div>
          </div>

        </div>
      </div>
    </nav>
  );
};

export default Navbar;