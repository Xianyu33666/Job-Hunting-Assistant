'use client';

import React from 'react';
import { Sparkles, Lightbulb, Target } from 'lucide-react';
import { cn } from '@/lib/utils';

interface InsightSectionProps {
  insight: string;
  className?: string;
}

/**
 * AI 智能总结组件
 */
export function InsightSection({ insight, className }: InsightSectionProps) {
  return (
    <div className={cn('bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl border border-blue-100 overflow-hidden', className)}>
      {/* 头部 */}
      <div className="bg-gradient-to-r from-blue-500 to-indigo-600 px-4 sm:px-6 py-3 flex items-center gap-2">
        <Sparkles className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
        <span className="text-white font-medium text-sm sm:text-base">AI 智能总结</span>
      </div>

      {/* 内容 */}
      <div className="p-4 sm:p-6">
        <div className="flex gap-3">
          <div className="flex-shrink-0 mt-1">
            <div className="w-8 h-8 sm:w-10 sm:h-10 bg-white rounded-full flex items-center justify-center shadow-sm">
              <Lightbulb className="w-4 h-4 sm:w-5 sm:h-5 text-amber-500" />
            </div>
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-gray-800 text-sm sm:text-base leading-relaxed whitespace-pre-line">
              {insight}
            </p>
          </div>
        </div>

        {/* 适用人群标签 */}
        <div className="mt-4 pt-4 border-t border-blue-100">
          <div className="flex items-center gap-2 text-xs sm:text-sm text-gray-600 mb-2">
            <Target className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
            <span className="font-medium">建议关注人群</span>
          </div>
          <div className="flex flex-wrap gap-2">
            <span className="px-2.5 py-1 bg-white rounded-full text-xs text-gray-600 border border-gray-200">
              技术人员
            </span>
            <span className="px-2.5 py-1 bg-white rounded-full text-xs text-gray-600 border border-gray-200">
              应届生
            </span>
            <span className="px-2.5 py-1 bg-white rounded-full text-xs text-gray-600 border border-gray-200">
              社招生
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default InsightSection;
