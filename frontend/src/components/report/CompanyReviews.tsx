'use client';

import React from 'react';
import { 
  ThumbsUp, 
  ThumbsDown, 
  MessageSquare,
  TrendingUp,
  Users
} from 'lucide-react';
import RatingStars from './RatingStars';
import { type ReviewsData } from '@/types/report';
import { formatRelativeTime } from '@/lib/utils';
import { DataBadge, type DataBadgeLevel } from '@/components/ui/DataBadge';

interface CompanyReviewsProps {
  reviews: ReviewsData;
  dataLabel?: {
    type: DataBadgeLevel;
    sampleCount?: number;
    source?: string;
  };
}

// 评价维度分析
const dimensionLabels: Record<string, string> = {
  work_environment: '工作环境',
  salary_benefits: '薪资福利',
  career_growth: '晋升机会',
  work_life_balance: '工作压力',
  management: '管理水平',
  culture: '企业文化',
};

// 评分进度条
function RatingBar({ 
  label, 
  score,
  maxScore = 5
}: { 
  label: string;
  score: number;
  maxScore?: number;
}) {
  const percentage = (score / maxScore) * 100;
  let colorClass = 'bg-red-400';
  if (score >= 4) colorClass = 'bg-green-400';
  else if (score >= 3) colorClass = 'bg-yellow-400';
  else if (score >= 2) colorClass = 'bg-orange-400';
  
  return (
    <div className="flex items-center gap-2 sm:gap-3">
      <span className="text-xs sm:text-sm text-gray-600 w-16 sm:w-20 flex-shrink-0">{label}</span>
      <div className="flex-1 h-1.5 sm:h-2 bg-gray-100 rounded-full overflow-hidden min-w-[60px]">
        <div 
          className={`h-full ${colorClass} rounded-full transition-all duration-500`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <span className="text-xs sm:text-sm font-medium text-gray-900 w-8 text-right">
        {score.toFixed(1)}
      </span>
    </div>
  );
}

// 标签云
function TagCloud({ 
  tags, 
  type 
}: { 
  tags: string[];
  type: 'pros' | 'cons';
}) {
  if (tags.length === 0) return null;
  
  return (
    <div className="flex flex-wrap gap-1.5 sm:gap-2">
      {tags.map((tag, index) => (
        <span 
          key={index}
          className={`px-2 sm:px-3 py-0.5 sm:py-1 rounded-full text-xs sm:text-sm ${
            type === 'pros' 
              ? 'bg-green-50 text-green-700 border border-green-200' 
              : 'bg-red-50 text-red-700 border border-red-200'
          }`}
        >
          {tag}
        </span>
      ))}
    </div>
  );
}

// 单条评价
function ReviewCard({ review }: { review: ReviewsData['sample_reviews'][0] }) {
  const sourceColors: Record<string, string> = {
    '看准网': 'bg-blue-50 text-blue-700',
    '脉脉': 'bg-purple-50 text-purple-700',
    'Boss直聘': 'bg-green-50 text-green-700',
    '拉勾': 'bg-orange-50 text-orange-700',
    '智联招聘': 'bg-gray-50 text-gray-700',
  };
  
  return (
    <div className="bg-white rounded-lg border border-gray-100 p-3 sm:p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-2 sm:mb-3">
        <div className="flex items-center gap-2 flex-wrap">
          <RatingStars rating={review.rating} size="sm" />
          {review.position && (
            <span className="text-xs sm:text-sm text-gray-500">{review.position}</span>
          )}
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full ${sourceColors[review.source] || 'bg-gray-50 text-gray-600'}`}>
          {review.source}
        </span>
      </div>
      
      <p className="text-gray-700 text-xs sm:text-sm leading-relaxed mb-2 sm:mb-3">
        {review.content}
      </p>
      
      <div className="flex items-center justify-between text-xs text-gray-400">
        <span>{formatRelativeTime(review.date)}</span>
        {review.helpful_count !== undefined && (
          <div className="flex items-center gap-1">
            <ThumbsUp className="w-3 h-3" />
            <span>{review.helpful_count}人觉得有用</span>
          </div>
        )}
      </div>
    </div>
  );
}

export default function CompanyReviews({ reviews, dataLabel }: CompanyReviewsProps) {
  // 根据样本量确定默认标签
  const getDefaultLabel = (): DataBadgeLevel => {
    if (reviews.total_count >= 50) return 'estimated';
    if (reviews.total_count >= 10) return 'unverified';
    return 'reference';
  };
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 整体评分概览 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
        <div className="flex flex-col md:flex-row gap-4 sm:gap-6">
          {/* 左侧：总体评分 */}
          <div className="flex-shrink-0 text-center md:text-left flex md:block items-center gap-4">
            <div>
              <div className="text-3xl sm:text-4xl font-bold text-gray-900 mb-1">
                {reviews.overall_rating.toFixed(1)}
              </div>
              <RatingStars rating={reviews.overall_rating} size="md" showValue={false} />
              <div className="text-xs sm:text-sm text-gray-500 mt-1 sm:mt-2">
                基于 {reviews.total_count.toLocaleString()} 条评价
              </div>
            </div>
          </div>
          
          {/* 右侧：维度评分 */}
          <div className="flex-1 space-y-2 sm:space-y-3">
            {Object.entries(reviews.dimension_ratings).map(([key, score]) => (
              <RatingBar 
                key={key}
                label={dimensionLabels[key] || key}
                score={score}
              />
            ))}
          </div>
        </div>
      </div>
      
      {/* 评价标签 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 sm:gap-4">
        {/* 正面评价 */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
          <div className="flex items-center gap-2 mb-3 sm:mb-4">
            <div className="w-7 h-7 sm:w-8 sm:h-8 bg-green-50 rounded-lg flex items-center justify-center">
              <ThumbsUp className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-green-500" />
            </div>
            <h4 className="font-semibold text-gray-900 text-sm sm:text-base">员工认可</h4>
          </div>
          <TagCloud tags={reviews.pros} type="pros" />
        </div>
        
        {/* 负面评价 */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
          <div className="flex items-center gap-2 mb-3 sm:mb-4">
            <div className="w-7 h-7 sm:w-8 sm:h-8 bg-red-50 rounded-lg flex items-center justify-center">
              <ThumbsDown className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-red-500" />
            </div>
            <h4 className="font-semibold text-gray-900 text-sm sm:text-base">待改善</h4>
          </div>
          <TagCloud tags={reviews.cons} type="cons" />
        </div>
      </div>
      
      {/* 精选评价列表 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <MessageSquare className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
              <h3 className="text-base sm:text-lg font-semibold text-gray-900">精选评价</h3>
            </div>
            <div className="flex-shrink-0">
              {/* 数据可信度标签 */}
              <DataBadge 
                level={dataLabel?.type || getDefaultLabel()}
                source={dataLabel?.source || "看准网/脉脉"}
                sampleSize={dataLabel?.sampleCount || reviews.total_count}
                size="sm"
              />
            </div>
          </div>
        </div>
        
        <div className="p-3 sm:p-6 space-y-3 sm:space-y-4">
          {reviews.sample_reviews.map((review) => (
            <ReviewCard key={review.id} review={review} />
          ))}
        </div>
        
        {reviews.total_count > reviews.sample_reviews.length && (
          <div className="px-4 sm:px-6 py-3 sm:py-4 border-t border-gray-100 text-center">
            <button className="text-blue-600 hover:text-blue-700 text-xs sm:text-sm font-medium">
              查看更多评价 ({reviews.total_count - reviews.sample_reviews.length}条)
            </button>
          </div>
        )}
        
        {/* 数据来源说明 */}
        <div className="px-4 sm:px-6 py-2.5 sm:py-3 bg-gray-50 border-t border-gray-100">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-xs text-gray-500">
            <span>数据来源: 看准网、脉脉、Boss直聘等职场社区</span>
            <span>* 评价为主观感受，仅供参考</span>
          </div>
        </div>
      </div>
    </div>
  );
}
