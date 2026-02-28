'use client';

import React from 'react';
import { Building2, Users, Calendar, TrendingUp } from 'lucide-react';
import ScoreRing from './ScoreRing';
import { type CompanyReport, type DimensionScores } from '@/types/report';
import { formatDate } from '@/lib/utils';

interface CompanyOverviewProps {
  report: CompanyReport;
}

// 维度评分卡片
function DimensionScoreCard({ 
  label, 
  score, 
  maxScore = 100 
}: { 
  label: string; 
  score: number; 
  maxScore?: number;
}) {
  const percentage = (score / maxScore) * 100;
  let colorClass = 'bg-red-500';
  if (percentage >= 80) colorClass = 'bg-green-500';
  else if (percentage >= 60) colorClass = 'bg-yellow-500';
  else if (percentage >= 40) colorClass = 'bg-orange-500';
  
  return (
    <div className="bg-white rounded-lg p-3 sm:p-4 border border-gray-100">
      <div className="text-xs sm:text-sm text-gray-500 mb-1.5 sm:mb-2">{label}</div>
      <div className="flex items-end gap-1.5 sm:gap-2">
        <span className="text-xl sm:text-2xl font-bold">{score}</span>
        <span className="text-gray-400 text-xs sm:text-sm mb-0.5 sm:mb-1">/ {maxScore}</span>
      </div>
      <div className="mt-1.5 sm:mt-2 h-1.5 sm:h-2 bg-gray-100 rounded-full overflow-hidden">
        <div 
          className={`h-full ${colorClass} rounded-full transition-all duration-500`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}

export default function CompanyOverview({ report }: CompanyOverviewProps) {
  const { basic_info, overall_score, dimension_scores, ai_summary } = report;
  
  // 维度标签映射
  const dimensionLabels: Record<keyof DimensionScores, string> = {
    company_stability: '企业稳定性',
    salary_competitiveness: '薪资竞争力',
    work_environment: '工作环境',
    career_growth: '职业发展',
    work_life_balance: '工作生活平衡',
  };
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 企业概览卡片 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="p-4 sm:p-6">
          <div className="flex flex-col md:flex-row gap-4 sm:gap-6">
            {/* Logo区域 */}
            <div className="flex-shrink-0 flex md:block items-center gap-3">
              <div className="w-16 h-16 sm:w-20 sm:h-20 md:w-24 md:h-24 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center text-white text-2xl sm:text-3xl font-bold shadow-lg">
                {basic_info.name.charAt(0)}
              </div>
              {/* 移动端企业名称显示 */}
              <div className="md:hidden flex-1 min-w-0">
                <h2 className="text-lg font-bold text-gray-900 truncate">
                  {basic_info.name}
                </h2>
                <div className="flex flex-wrap gap-2 text-xs text-gray-500 mt-1">
                  {basic_info.industry && (
                    <span className="truncate">{basic_info.industry}</span>
                  )}
                </div>
              </div>
            </div>
            
            {/* 基本信息 */}
            <div className="flex-1 min-w-0">
              <h2 className="text-xl sm:text-2xl font-bold text-gray-900 mb-2 hidden md:block">
                {basic_info.name}
              </h2>
              <div className="flex flex-wrap gap-2 sm:gap-3 text-xs sm:text-sm text-gray-600 mb-3 sm:mb-4">
                {basic_info.industry && (
                  <span className="flex items-center gap-1 bg-gray-50 px-2 sm:px-3 py-1 rounded-full">
                    <Building2 className="w-3 h-3 sm:w-4 sm:h-4" />
                    <span className="truncate max-w-[100px] sm:max-w-none">{basic_info.industry}</span>
                  </span>
                )}
                <span className="flex items-center gap-1 bg-gray-50 px-2 sm:px-3 py-1 rounded-full">
                  <TrendingUp className="w-3 h-3 sm:w-4 sm:h-4" />
                  {basic_info.status}
                </span>
                {basic_info.scale && (
                  <span className="flex items-center gap-1 bg-gray-50 px-2 sm:px-3 py-1 rounded-full">
                    <Users className="w-3 h-3 sm:w-4 sm:h-4" />
                    {basic_info.scale}
                  </span>
                )}
                {basic_info.listing_status && (
                  <span className="flex items-center gap-1 bg-gray-50 px-2 sm:px-3 py-1 rounded-full">
                    <Calendar className="w-3 h-3 sm:w-4 sm:h-4" />
                    {basic_info.listing_status}
                  </span>
                )}
              </div>
              
              {/* AI总结 */}
              <div className="bg-blue-50 border border-blue-100 rounded-lg p-3 sm:p-4">
                <div className="flex items-center gap-2 text-blue-700 font-medium mb-1.5 sm:mb-2">
                  <TrendingUp className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                  <span className="text-sm sm:text-base">AI 智能总结</span>
                </div>
                <p className="text-gray-700 text-xs sm:text-sm leading-relaxed">
                  {ai_summary}
                </p>
              </div>
            </div>
            
            {/* 评分圆环 - 移动端隐藏，在平板及以上显示 */}
            <div className="hidden md:flex flex-shrink-0 items-center justify-center">
              <ScoreRing score={overall_score} size="lg" />
            </div>
          </div>
        </div>
      </div>
      
      {/* 关键指标 */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-2 sm:gap-4">
        {Object.entries(dimension_scores).map(([key, score]) => (
          <DimensionScoreCard 
            key={key}
            label={dimensionLabels[key as keyof DimensionScores]}
            score={score}
          />
        ))}
      </div>
      
      {/* 企业简介 */}
      {basic_info.business_scope && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
          <h3 className="text-base sm:text-lg font-semibold text-gray-900 mb-3 sm:mb-4">经营范围</h3>
          <p className="text-gray-600 text-xs sm:text-sm leading-relaxed">
            {basic_info.business_scope}
          </p>
        </div>
      )}
    </div>
  );
}
