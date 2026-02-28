'use client';

import React from 'react';
import { DollarSign, Users, Briefcase, TrendingUp, Star } from 'lucide-react';
import { cn, formatSalary, getSentimentColor, getSentimentText } from '@/lib/utils';
import type { ReportSummary } from '@/types/report';

interface SummaryCardsProps {
  summary: ReportSummary;
  className?: string;
}

// 评分等级配置
const scoreLevelConfig = {
  excellent: {
    label: '优秀',
    color: 'text-green-600 bg-green-50 border-green-200',
    icon: '🌟',
  },
  good: {
    label: '良好',
    color: 'text-blue-600 bg-blue-50 border-blue-200',
    icon: '👍',
  },
  medium: {
    label: '一般',
    color: 'text-yellow-600 bg-yellow-50 border-yellow-200',
    icon: '🤔',
  },
  poor: {
    label: '较差',
    color: 'text-red-600 bg-red-50 border-red-200',
    icon: '⚠️',
  },
};

// 薪资等级配置
const salaryLevelConfig = {
  high: {
    label: '高于平均',
    color: 'text-green-600',
    bg: 'bg-green-50',
  },
  medium: {
    label: '中等水平',
    color: 'text-yellow-600',
    bg: 'bg-yellow-50',
  },
  low: {
    label: '低于平均',
    color: 'text-red-600',
    bg: 'bg-red-50',
  },
};

/**
 * 核心指标卡片组组件
 */
export function SummaryCards({ summary, className }: SummaryCardsProps) {
  const { score, scoreLevel, salary, jobs, reviews, sentiment } = summary;
  const scoreConfig = scoreLevelConfig[scoreLevel];
  const salaryConfig = salaryLevelConfig[salary.level];
  const sentimentConfig = getSentimentColor(sentiment);

  return (
    <div className={cn('grid grid-cols-2 md:grid-cols-4 gap-3 sm:gap-4', className)}>
      {/* 综合评分卡片 */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 sm:p-5 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center justify-between mb-2">
          <div className="p-2 bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg">
            <Star className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
          </div>
          <span className={cn('text-xs font-medium px-2 py-0.5 rounded-full border', scoreConfig.color)}>
            {scoreConfig.icon} {scoreConfig.label}
          </span>
        </div>
        <div className="text-2xl sm:text-3xl font-bold text-gray-900 mb-1">
          {score}
          <span className="text-sm font-normal text-gray-500 ml-1">分</span>
        </div>
        <div className="text-xs sm:text-sm text-gray-500">综合评分</div>

        {/* 进度条 */}
        <div className="mt-3 h-1.5 bg-gray-100 rounded-full overflow-hidden">
          <div
            className={cn(
              'h-full rounded-full transition-all duration-500',
              scoreLevel === 'excellent' ? 'bg-green-500' :
              scoreLevel === 'good' ? 'bg-blue-500' :
              scoreLevel === 'medium' ? 'bg-yellow-500' : 'bg-red-500'
            )}
            style={{ width: `${score}%` }}
          />
        </div>
      </div>

      {/* 薪资卡片 */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 sm:p-5 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center justify-between mb-2">
          <div className="p-2 bg-gradient-to-br from-green-500 to-emerald-600 rounded-lg">
            <DollarSign className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
          </div>
          <span className={cn('text-xs font-medium px-2 py-0.5 rounded-full', salaryConfig.color, salaryConfig.bg)}>
            {salaryConfig.label}
          </span>
        </div>
        <div className="text-2xl sm:text-3xl font-bold text-gray-900 mb-1">
          {formatSalary(salary.average)}
          <span className="text-sm font-normal text-gray-500 ml-1">/月</span>
        </div>
        <div className="text-xs sm:text-sm text-gray-500">平均薪资</div>
        <div className="mt-2 text-xs text-gray-400">
          范围: {salary.range}
        </div>
      </div>

      {/* 员工评价卡片 */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 sm:p-5 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center justify-between mb-2">
          <div className="p-2 bg-gradient-to-br from-purple-500 to-purple-600 rounded-lg">
            <Users className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
          </div>
          <span className={cn('text-xs font-medium px-2 py-0.5 rounded-full', sentimentConfig)}>
            {getSentimentText(sentiment)}
          </span>
        </div>
        <div className="text-2xl sm:text-3xl font-bold text-gray-900 mb-1">
          {reviews.toLocaleString()}
          <span className="text-sm font-normal text-gray-500 ml-1">条</span>
        </div>
        <div className="text-xs sm:text-sm text-gray-500">员工评价</div>
        <div className="mt-2 flex items-center gap-1">
          <TrendingUp className="w-3 h-3 text-green-500" />
          <span className="text-xs text-gray-400">舆情 {getSentimentText(sentiment)}</span>
        </div>
      </div>

      {/* 在招岗位卡片 */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 sm:p-5 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center justify-between mb-2">
          <div className="p-2 bg-gradient-to-br from-orange-500 to-red-500 rounded-lg">
            <Briefcase className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
          </div>
          {jobs > 0 && (
          <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-orange-50 text-orange-600 border border-orange-200">
            热招中
          </span>
          )}
        </div>
        <div className="text-2xl sm:text-3xl font-bold text-gray-900 mb-1">
          {jobs.toLocaleString()}
          <span className="text-sm font-normal text-gray-500 ml-1">个</span>
        </div>
        <div className="text-xs sm:text-sm text-gray-500">在招岗位</div>
        <div className="mt-2 text-xs text-gray-400">
          {jobs > 0 ? '机会较多' : '暂无在招岗位'}
        </div>
      </div>
    </div>
  );
}

export default SummaryCards;
