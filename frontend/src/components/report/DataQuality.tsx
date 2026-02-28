'use client';

import React from 'react';
import { AlertTriangle, CheckCircle, Info, Database, ExternalLink } from 'lucide-react';
import { cn } from '@/lib/utils';

interface DataQualityProps {
  quality: {
    quality_score?: number;
    sources?: string[];
    details?: {
      has_basic_info?: boolean;
      has_salary_data?: boolean;
      has_reviews?: boolean;
      has_news?: boolean;
      has_risks?: boolean;
      salary_sample_count?: number;
      review_count?: number;
      news_count?: number;
      risk_count?: number;
    };
    is_reliable?: boolean;
  } | null;
  className?: string;
}

/**
 * 数据质量状态组件 - 显示数据来源和可靠性
 */
export function DataQuality({ quality, className }: DataQualityProps) {
  if (!quality) {
    return null;
  }

  const { quality_score = 0, sources = [], details = {}, is_reliable = false } = quality;

  // 可靠性标签
  const reliabilityConfig = is_reliable
    ? {
        label: '数据可靠',
        icon: CheckCircle,
        color: 'text-green-600 bg-green-50 border-green-200',
      }
    : {
        label: '数据不足',
        icon: AlertTriangle,
        color: 'text-amber-600 bg-amber-50 border-amber-200',
      };

  const ReliabilityIcon = reliabilityConfig.icon;

  return (
    <div className={cn('rounded-lg border p-4', reliabilityConfig.color, className)}>
      {/* 头部：可靠性状态 */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <ReliabilityIcon className="w-5 h-5" />
          <span className="font-medium">{reliabilityConfig.label}</span>
        </div>
        <span className="text-sm">
          质量评分: <span className="font-semibold">{quality_score}</span>/40
        </span>
      </div>

      {/* 数据来源 */}
      {sources.length > 0 && (
        <div className="mb-3">
          <div className="flex items-center gap-1.5 text-xs font-medium text-gray-600 mb-2">
            <Database className="w-3.5 h-3.5" />
            <span>数据来源</span>
          </div>
          <div className="flex flex-wrap gap-2">
            {sources.map((source, index) => (
              <span
                key={index}
                className="inline-flex items-center gap-1 px-2 py-1 bg-white rounded-full text-xs border"
              >
                <CheckCircle className="w-3 h-3 text-green-500" />
                {source}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* 数据详情 */}
      <div className="text-xs text-gray-600 space-y-1">
        <div className="flex items-center gap-2">
          {details.has_basic_info ? (
            <CheckCircle className="w-3 h-3 text-green-500" />
          ) : (
            <AlertTriangle className="w-3 h-3 text-amber-500" />
          )}
          <span>企业信息: {details.has_basic_info ? '已获取' : '未找到'}</span>
        </div>
        <div className="flex items-center gap-2">
          {details.has_salary_data ? (
            <CheckCircle className="w-3 h-3 text-green-500" />
          ) : (
            <AlertTriangle className="w-3 h-3 text-amber-500" />
          )}
          <span>
            薪资数据: {details.has_salary_data ? `${details.salary_sample_count || 0}份样本` : '未找到'}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {details.has_reviews ? (
            <CheckCircle className="w-3 h-3 text-green-500" />
          ) : (
            <AlertTriangle className="w-3 h-3 text-amber-500" />
          )}
          <span>
            员工评价: {details.has_reviews ? `${details.review_count || 0}条评价` : '未找到'}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {details.has_news ? (
            <CheckCircle className="w-3 h-3 text-green-500" />
          ) : (
            <AlertTriangle className="w-3 h-3 text-amber-500" />
          )}
          <span>
            新闻舆情: {details.has_news ? `${details.news_count || 0}篇` : '未找到'}
          </span>
        </div>
      </div>

      {/* 提示 */}
      {!is_reliable && (
        <div className="mt-3 pt-3 border-t border-amber-200 text-xs text-amber-700">
          <p className="flex items-start gap-1.5">
            <Info className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
            <span>
              当前数据来源较少，评分可能不够准确。建议配置企业信息 API
             （天眼查/企查查）以获取更完整的数据。
            </span>
          </p>
        </div>
      )}
    </div>
  );
}

export default DataQuality;
