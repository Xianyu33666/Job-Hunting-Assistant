'use client';

import React from 'react';

interface LoadingProps {
  size?: 'sm' | 'md' | 'lg';
  text?: string;
  className?: string;
}

export function Loading({ size = 'md', text, className = '' }: LoadingProps) {
  const sizes = {
    sm: 'h-6 w-6',
    md: 'h-10 w-10',
    lg: 'h-16 w-16',
  };

  return (
    <div className={`flex flex-col items-center justify-center ${className}`}>
      <div
        className={`
          ${sizes[size]}
          border-4 border-blue-200 border-t-blue-600
          rounded-full animate-spin
        `}
      />
      {text && <p className="mt-3 text-gray-600 text-sm">{text}</p>}
    </div>
  );
}

export function LoadingDots({ className = '' }: { className?: string }) {
  return (
    <span className={`inline-flex items-center ${className}`}>
      <span className="animate-bounce mx-0.5">.</span>
      <span className="animate-bounce mx-0.5 animation-delay-200">.</span>
      <span className="animate-bounce mx-0.5 animation-delay-400">.</span>
    </span>
  );
}
