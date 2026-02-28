'use client';

import React from 'react';
import { getScoreColor, getScoreBgColor } from '@/lib/utils';

interface ScoreRingProps {
  score: number;
  size?: 'xs' | 'sm' | 'md' | 'lg';
  showLabel?: boolean;
  className?: string;
}

export default function ScoreRing({ 
  score, 
  size = 'md', 
  showLabel = true,
  className = ''
}: ScoreRingProps) {
  // 计算圆环参数
  const dimensions = {
    xs: { width: 48, stroke: 3, font: 'text-xs' },
    sm: { width: 60, stroke: 4, font: 'text-sm' },
    md: { width: 80, stroke: 6, font: 'text-lg' },
    lg: { width: 120, stroke: 8, font: 'text-2xl' },
  }[size];
  
  const { width, stroke, font } = dimensions;
  const radius = (width - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  
  const colorClass = getScoreBgColor(score);
  
  return (
    <div className={`flex flex-col items-center ${className}`}>
      <div className="relative" style={{ width, height: width }}>
        {/* 背景圆环 */}
        <svg 
          className="transform -rotate-90" 
          width={width} 
          height={width}
        >
          <circle
            cx={width / 2}
            cy={width / 2}
            r={radius}
            fill="none"
            stroke="#e5e7eb"
            strokeWidth={stroke}
          />
          <circle
            cx={width / 2}
            cy={width / 2}
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className={`${colorClass} transition-all duration-1000 ease-out`}
          />
        </svg>
        {/* 分数文字 */}
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={`font-bold ${font} ${getScoreColor(score)}`}>
            {score}
          </span>
        </div>
      </div>
      {showLabel && (
        <span className="text-xs sm:text-sm text-gray-500 mt-1">综合评分</span>
      )}
    </div>
  );
}
