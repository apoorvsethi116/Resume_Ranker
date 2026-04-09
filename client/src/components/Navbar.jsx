import React from 'react';

const Navbar = () => {
    return (
        // Changed bg-white to a very slight tint of our UI background and updated border
        <nav className="bg-white border-b border-[#d0c8d9] shadow-sm sticky top-0 z-50">

            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

                <div className="flex justify-between items-center h-16">

                    {/* Left Side: Brand & Logo */}
                    <div className="flex items-center gap-3">
                        {/* Your custom icon with a gold border matching the hoodie text */}
                        <div className="w-10 h-10 rounded-full overflow-hidden border-2 border-[#f0e6c8] shadow-md">
                            <img
                                src="/Gemini_Generated_Image_.png"
                                alt="Profile"
                                className="w-full h-full object-cover"
                            />
                        </div>
                        <span className="text-xl font-bold text-gray-900 tracking-tight">
                            {/* "Ranker" now uses your Deep Plum/Burgundy color */}
                            Resume<span className="text-[#6b3562]">Ranker</span>
                        </span>
                    </div>

                    {/* Right Side: User Profile Placeholder */}
                    <div className="flex items-center gap-4">
                        <span className="text-sm font-semibold text-[#6b3562] hidden sm:block">
                            HR Dashboard
                        </span>
                        
                        {/* Circular avatar using the Deep Plum as background and Gold as text */}
                        <div className="w-9 h-9 rounded-full bg-[#6b3562] border border-[#f0e6c8] flex items-center justify-center shadow-sm">
                            <span className="text-xs font-bold text-[#f0e6c8]">HR</span>
                        </div>
                    </div>

                </div>
            </div>
        </nav>
    );
};

export default Navbar;