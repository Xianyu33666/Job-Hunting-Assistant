'use client';

import React from 'react';

interface ScoreCardProps {
  score: number;
  maxScore?: number;
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
  className?: string;
}

export function ScoreCard({
  score,
  maxScore = 100,
  size = 'md',
  showLabel = true,
  className = '',
}: ScoreCardProps) {
  const percentage = (score / maxScore) * 100;

  const getScoreColor = () => {
    if (percentage >= 80) return 'text-green-600';
    if (percentage >= 60) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getScoreBg = () => {
    if (percentage >= 80) return 'bg-green-50 border-green-200';
    if (percentage >= 60) return 'bg-yellow-50 border-yellow-200';
    return 'bg-red-50 border-red-200';
  };

  const getScoreLabel = () => {
    if (percentage >= 90) return '优秀';
    if (percentage >= 80) return '良好';
    if (percentage >= 70) return '一般';
    if (percentage >= 60) return '及格';
    return '较差';
  };

  const sizes = {
    sm: { container: 'p-3', score: 'text-2xl', label: 'text-xs' },
    md: { container: 'p-4', score: 'text-4xl', label: 'text-sm' },
    lg: { container: 'p-6', score: 'text-6xl', label: 'text-base' },
  };

  return (
    <div
      className={`
        inline-flex flex-col items-center justify-center
        rounded-2xl border-2 ${getScoreBg()}
        ${sizes[size].container}
        ${className}
      `}
    >
      <div className={`font-bold ${getScoreColor()} ${sizes[size].score}`}>
        {score}
        <span className="text-lg text-gray-400">/{maxScore}</span>
      </div>
      {showLabel && (
        <div className={`mt-1 font-medium ${getScoreColor()} ${sizes[size].label}`}>
          {getScoreLabel()}
        </div>
      )}
    </div>
  );
}
