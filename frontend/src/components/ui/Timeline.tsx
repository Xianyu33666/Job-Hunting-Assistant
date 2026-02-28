'use client';

import React from 'react';

interface TimelineProps {
  children: React.ReactNode;
  className?: string;
}

export function Timeline({ children, className = '' }: TimelineProps) {
  return (
    <div className={`relative ${className}`}>
      <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gray-200" />
      <div className="space-y-6">{children}</div>
    </div>
  );
}

interface TimelineItemProps {
  children: React.ReactNode;
  status?: 'pending' | 'processing' | 'completed' | 'error' | 'skipped';
  icon?: React.ReactNode;
  className?: string;
}

export function TimelineItem({
  children,
  status = 'pending',
  icon,
  className = '',
}: TimelineItemProps) {
  const statusStyles = {
    pending: 'bg-gray-200 text-gray-400',
    processing: 'bg-blue-500 text-white animate-pulse',
    completed: 'bg-green-500 text-white',
    error: 'bg-red-500 text-white',
    skipped: 'bg-yellow-500 text-white',
  };

  const statusIcons = {
    pending: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <circle cx="12" cy="12" r="10" strokeWidth="2" />
      </svg>
    ),
    processing: (
      <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
      </svg>
    ),
    completed: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
      </svg>
    ),
    error: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
      </svg>
    ),
    skipped: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 9l-3 3m0 0l3 3m-3-3h8m11 5a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  };

  return (
    <div className={`relative flex items-start gap-4 ${className}`}>
      <div
        className={`
          relative z-10 flex items-center justify-center w-8 h-8 rounded-full
          ${statusStyles[status]}
          transition-all duration-300
        `}
      >
        {icon || statusIcons[status]}
      </div>
      <div className="flex-1 pt-1">{children}</div>
    </div>
  );
}

export function TimelineContent({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={`text-sm ${className}`}>{children}</div>;
}

export function TimelineTitle({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <h4 className={`font-medium text-gray-900 ${className}`}>{children}</h4>;
}

export function TimelineDescription({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <p className={`text-gray-500 mt-1 ${className}`}>{children}</p>;
}
