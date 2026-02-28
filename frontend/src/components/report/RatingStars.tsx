'use client';

import React from 'react';
import { Star } from 'lucide-react';

interface RatingStarsProps {
  rating: number;
  maxRating?: number;
  size?: 'sm' | 'md' | 'lg';
  showValue?: boolean;
}

export default function RatingStars({ 
  rating, 
  maxRating = 5, 
  size = 'md',
  showValue = true 
}: RatingStarsProps) {
  const fullStars = Math.floor(rating);
  const hasHalfStar = rating % 1 >= 0.5;
  const emptyStars = maxRating - fullStars - (hasHalfStar ? 1 : 0);
  
  const sizeClass = {
    sm: 'w-3 h-3',
    md: 'w-4 h-4',
    lg: 'w-6 h-6',
  }[size];
  
  const textSize = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-base',
  }[size];
  
  return (
    <div className="flex items-center gap-1">
      <div className="flex">
        {/* 完整星星 */}
        {Array.from({ length: fullStars }).map((_, i) => (
          <Star 
            key={`full-${i}`} 
            className={`${sizeClass} fill-yellow-400 text-yellow-400`} 
          />
        ))}
        {/* 半星 */}
        {hasHalfStar && (
          <div className="relative">
            <Star className={`${sizeClass} text-gray-300`} />
            <div className="absolute inset-0 overflow-hidden w-1/2">
              <Star className={`${sizeClass} fill-yellow-400 text-yellow-400`} />
            </div>
          </div>
        )}
        {/* 空星星 */}
        {Array.from({ length: emptyStars }).map((_, i) => (
          <Star 
            key={`empty-${i}`} 
            className={`${sizeClass} text-gray-300`} 
          />
        ))}
      </div>
      {showValue && (
        <span className={`${textSize} text-gray-600 ml-1`}>
          {rating.toFixed(1)}
        </span>
      )}
    </div>
  );
}
