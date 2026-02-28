'use client';

import React from 'react';
import { ThumbsUp, ThumbsDown, Plus, Minus } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ProsConsProps {
  pros: string[];
  cons: string[];
  className?: string;
}

/**
 * 优缺点对比组件
 */
export function ProsCons({ pros, cons, className }: ProsConsProps) {
  return (
    <div className={cn('grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6', className)}>
      {/* 优点 */}
      <div className="bg-white rounded-xl border border-green-200 overflow-hidden shadow-sm">
        <div className="bg-gradient-to-r from-green-50 to-emerald-50 px-4 sm:px-5 py-3 flex items-center gap-2 border-b border-green-100">
          <ThumbsUp className="w-4 h-4 sm:w-5 sm:h-5 text-green-600" />
          <span className="font-semibold text-green-800 text-sm sm:text-base">优势亮点</span>
          <span className="ml-auto text-xs text-green-600 bg-green-100 px-2 py-0.5 rounded-full">
            {pros.length} 项
          </span>
        </div>
        <div className="p-4 sm:p-5">
          <ul className="space-y-2.5 sm:space-y-3">
            {pros.map((pro, index) => (
              <li key={index} className="flex items-start gap-2.5">
                <div className="flex-shrink-0 w-5 h-5 sm:w-6 sm:h-6 bg-green-100 rounded-full flex items-center justify-center mt-0.5">
                  <Plus className="w-3 h-3 text-green-600" />
                </div>
                <span className="text-gray-700 text-sm sm:text-base">{pro}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* 缺点 */}
      <div className="bg-white rounded-xl border border-red-200 overflow-hidden shadow-sm">
        <div className="bg-gradient-to-r from-red-50 to-orange-50 px-4 sm:px-5 py-3 flex items-center gap-2 border-b border-red-100">
          <ThumbsDown className="w-4 h-4 sm:w-5 sm:h-5 text-red-600" />
          <span className="font-semibold text-red-800 text-sm sm:text-base">需要注意</span>
          <span className="ml-auto text-xs text-red-600 bg-red-100 px-2 py-0.5 rounded-full">
            {cons.length} 项
          </span>
        </div>
        <div className="p-4 sm:p-5">
          <ul className="space-y-2.5 sm:space-y-3">
            {cons.map((con, index) => (
              <li key={index} className="flex items-start gap-2.5">
                <div className="flex-shrink-0 w-5 h-5 sm:w-6 sm:h-6 bg-red-100 rounded-full flex items-center justify-center mt-0.5">
                  <Minus className="w-3 h-3 text-red-600" />
                </div>
                <span className="text-gray-700 text-sm sm:text-base">{con}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

export default ProsCons;
