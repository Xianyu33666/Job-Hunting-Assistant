'use client';

import React, { useState } from 'react';
import {
  Building2,
  DollarSign,
  Users,
  Briefcase,
  AlertTriangle,
  Newspaper,
  BarChart3,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  MapPin,
  Calendar,
  Globe,
  Scale,
  Shield,
  Gavel,
  TrendingUp,
  TrendingDown,
  Minus
} from 'lucide-react';
import { cn, formatDate, formatSalary, formatNumber, getRiskLevelColor, getRiskLevelText, getRiskLevelEmoji } from '@/lib/utils';
import type { ReportDetails, BasicInfo, SalaryData, ReviewsData, JobOpeningsData, RiskAssessment, NewsItem, StockInfo } from '@/types/report';

interface DetailTabsProps {
  details: ReportDetails;
  className?: string;
}

// 标签类型
type TabType = 'company' | 'salary' | 'reviews' | 'jobs' | 'risks' | 'news' | 'stock';

// 标签配置
const tabs: { id: TabType; label: string; icon: React.ElementType }[] = [
  { id: 'company', label: '企业信息', icon: Building2 },
  { id: 'salary', label: '薪资数据', icon: DollarSign },
  { id: 'reviews', label: '员工评价', icon: Users },
  { id: 'jobs', label: '在招岗位', icon: Briefcase },
  { id: 'risks', label: '风险提示', icon: AlertTriangle },
  { id: 'news', label: '新闻舆情', icon: Newspaper },
];

/**
 * 企业信息详情组件
 */
function CompanyTab({ basicInfo }: { basicInfo?: BasicInfo }) {
  if (!basicInfo) {
    return <div className="text-gray-500 text-sm">暂无企业信息</div>;
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {basicInfo.industry && (
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <Building2 className="w-5 h-5 text-gray-400" />
            <div>
              <div className="text-xs text-gray-500">所属行业</div>
              <div className="text-sm font-medium text-gray-900">{basicInfo.industry}</div>
            </div>
          </div>
        )}
        {basicInfo.scale && (
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <Users className="w-5 h-5 text-gray-400" />
            <div>
              <div className="text-xs text-gray-500">企业规模</div>
              <div className="text-sm font-medium text-gray-900">{basicInfo.scale}</div>
            </div>
          </div>
        )}
        {basicInfo.establishment_date && (
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <Calendar className="w-5 h-5 text-gray-400" />
            <div>
              <div className="text-xs text-gray-500">成立时间</div>
              <div className="text-sm font-medium text-gray-900">{basicInfo.establishment_date}</div>
            </div>
          </div>
        )}
        {basicInfo.listing_status && (
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <BarChart3 className="w-5 h-5 text-gray-400" />
            <div>
              <div className="text-xs text-gray-500">上市状态</div>
              <div className="text-sm font-medium text-gray-900">{basicInfo.listing_status}</div>
            </div>
          </div>
        )}
        {basicInfo.registered_capital && (
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <Scale className="w-5 h-5 text-gray-400" />
            <div>
              <div className="text-xs text-gray-500">注册资本</div>
              <div className="text-sm font-medium text-gray-900">{basicInfo.registered_capital}</div>
            </div>
          </div>
        )}
        {basicInfo.legal_person && (
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <Users className="w-5 h-5 text-gray-400" />
            <div>
              <div className="text-xs text-gray-500">法定代表人</div>
              <div className="text-sm font-medium text-gray-900">{basicInfo.legal_person}</div>
            </div>
          </div>
        )}
      </div>

      {basicInfo.address && (
        <div className="p-3 bg-gray-50 rounded-lg">
          <div className="flex items-center gap-2 text-xs text-gray-500 mb-1">
            <MapPin className="w-3.5 h-3.5" />
            <span>注册地址</span>
          </div>
          <div className="text-sm text-gray-900">{basicInfo.address}</div>
        </div>
      )}

      {basicInfo.website && (
        <div className="p-3 bg-gray-50 rounded-lg">
          <div className="flex items-center gap-2 text-xs text-gray-500 mb-1">
            <Globe className="w-3.5 h-3.5" />
            <span>官方网站</span>
          </div>
          <a
            href={basicInfo.website.startsWith('http') ? basicInfo.website : `https://${basicInfo.website}`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-blue-600 hover:underline flex items-center gap-1"
          >
            {basicInfo.website}
            <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      )}

      {basicInfo.business_scope && (
        <div className="p-3 bg-gray-50 rounded-lg">
          <div className="text-xs text-gray-500 mb-1">经营范围</div>
          <div className="text-sm text-gray-700 leading-relaxed">{basicInfo.business_scope}</div>
        </div>
      )}
    </div>
  );
}

/**
 * 薪资数据详情组件
 */
function SalaryTab({ salaryData }: { salaryData?: SalaryData }) {
  if (!salaryData) {
    return <div className="text-gray-500 text-sm">暂无薪资数据</div>;
  }

  return (
    <div className="space-y-4">
      {/* 薪资概览 */}
      <div className="grid grid-cols-3 gap-3">
        <div className="text-center p-4 bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl border border-green-100">
          <div className="text-2xl font-bold text-green-600">{formatSalary(salaryData.average_monthly)}</div>
          <div className="text-xs text-gray-500 mt-1">平均月薪</div>
        </div>
        <div className="text-center p-4 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl border border-blue-100">
          <div className="text-2xl font-bold text-blue-600">{formatSalary(salaryData.median_monthly)}</div>
          <div className="text-xs text-gray-500 mt-1">中位数</div>
        </div>
        <div className="text-center p-4 bg-gradient-to-br from-purple-50 to-violet-50 rounded-xl border border-purple-100">
          <div className="text-lg font-bold text-purple-600">
            {formatSalary(salaryData.range.min)} - {formatSalary(salaryData.range.max)}
          </div>
          <div className="text-xs text-gray-500 mt-1">薪资范围</div>
        </div>
      </div>

      {/* 样本数量 */}
      <div className="text-center text-sm text-gray-500">
        基于 {formatNumber(salaryData.sample_count)} 份样本数据
      </div>

      {/* 岗位薪资排名 */}
      {salaryData.by_position && salaryData.by_position.length > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-3">各岗位薪资</h4>
          <div className="space-y-2">
            {salaryData.by_position.slice(0, 6).map((item, index) => (
              <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center gap-3">
                  <span className={cn(
                    'w-6 h-6 rounded-full flex items-center justify-center text-xs font-medium',
                    index === 0 ? 'bg-yellow-100 text-yellow-700' :
                    index === 1 ? 'bg-gray-100 text-gray-600' :
                    index === 2 ? 'bg-orange-100 text-orange-700' :
                    'bg-gray-50 text-gray-400'
                  )}>
                    {index + 1}
                  </span>
                  <span className="text-sm text-gray-900">{item.position}</span>
                </div>
                <div className="text-right">
                  <div className="text-sm font-medium text-green-600">{formatSalary(item.average_monthly)}</div>
                  <div className="text-xs text-gray-400">{item.sample_count}份样本</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * 员工评价详情组件
 */
function ReviewsTab({ reviews }: { reviews?: ReviewsData }) {
  if (!reviews) {
    return <div className="text-gray-500 text-sm">暂无员工评价</div>;
  }

  return (
    <div className="space-y-4">
      {/* 评价概览 */}
      <div className="flex items-center justify-between p-4 bg-gradient-to-r from-purple-50 to-pink-50 rounded-xl border border-purple-100">
        <div className="flex items-center gap-3">
          <div className="text-3xl font-bold text-purple-600">{reviews.overall_rating}</div>
          <div>
            <div className="flex items-center gap-1">
              {[1, 2, 3, 4, 5].map((star) => (
                <span key={star} className={star <= Math.round(reviews.overall_rating) ? 'text-yellow-400' : 'text-gray-300'}>
                  ★
                </span>
              ))}
            </div>
            <div className="text-xs text-gray-500 mt-1">基于 {formatNumber(reviews.total_count)} 条评价</div>
          </div>
        </div>
      </div>

      {/* 样例评价 */}
      {reviews.sample_reviews && reviews.sample_reviews.length > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-3">精选评价</h4>
          <div className="space-y-3">
            {reviews.sample_reviews.slice(0, 3).map((review, index) => (
              <div key={index} className="p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-gray-900">{review.position || '员工'}</span>
                    <span className="text-xs text-gray-400">•</span>
                    <span className="text-xs text-gray-500">{review.source}</span>
                  </div>
                  <div className="flex items-center gap-1">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <span key={star} className={star <= Math.round(review.rating) ? 'text-yellow-400 text-sm' : 'text-gray-300 text-sm'}>
                        ★
                      </span>
                    ))}
                  </div>
                </div>
                <p className="text-sm text-gray-700 line-clamp-2">{review.content}</p>
                <div className="text-xs text-gray-400 mt-2">{formatDate(reviews.date || '')}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * 在招岗位详情组件
 */
function JobsTab({ jobs }: { jobs?: JobOpeningsData }) {
  if (!jobs) {
    return <div className="text-gray-500 text-sm">暂无在招岗位</div>;
  }

  return (
    <div className="space-y-4">
      {/* 岗位统计 */}
      <div className="flex items-center justify-between p-4 bg-gradient-to-r from-orange-50 to-red-50 rounded-xl border border-orange-100">
        <div>
          <div className="text-2xl font-bold text-orange-600">{formatNumber(jobs.total_count)}</div>
          <div className="text-xs text-gray-500">个在招岗位</div>
        </div>
        {jobs.categories && jobs.categories.length > 0 && (
          <div className="flex gap-2 flex-wrap justify-end">
            {jobs.categories.slice(0, 4).map((cat, index) => (
              <span key={index} className="px-2 py-1 bg-white rounded-full text-xs text-gray-600 border border-gray-200">
                {cat.name} {cat.count}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* 热门职位 */}
      {jobs.positions && jobs.positions.length > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-3">热门职位</h4>
          <div className="space-y-2">
            {jobs.positions.slice(0, 5).map((job, index) => (
              <div key={index} className="p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors">
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <div className="text-sm font-medium text-gray-900">{job.title}</div>
                    <div className="text-xs text-gray-500 mt-1 flex items-center gap-2">
                      <span>{job.location}</span>
                      <span>•</span>
                      <span>{job.experience_requirement}</span>
                      <span>•</span>
                      <span>{job.education_requirement}</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium text-green-600">
                      {formatSalary(job.salary_range.min)} - {formatSalary(job.salary_range.max)}
                    </div>
                    <div className="text-xs text-gray-400">{job.source}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * 风险提示详情组件
 */
function RisksTab({ risks }: { risks?: RiskAssessment }) {
  if (!risks) {
    return <div className="text-gray-500 text-sm">暂无风险信息</div>;
  }

  const riskColor = getRiskLevelColor(risks.level);
  const riskText = getRiskLevelText(risks.level);
  const riskEmoji = getRiskLevelEmoji(risks.level);

  return (
    <div className="space-y-4">
      {/* 风险等级 */}
      <div className={cn('p-4 rounded-xl border', riskColor)}>
        <div className="flex items-center gap-2">
          <span className="text-2xl">{riskEmoji}</span>
          <div>
            <div className="font-medium">风险等级: {riskText}</div>
            <div className="text-xs opacity-75">基于法律案件、运营风险和负面新闻综合评估</div>
          </div>
        </div>
      </div>

      {/* 法律案件 */}
      {risks.legal_cases && risks.legal_cases.length > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
            <Gavel className="w-4 h-4" />
            法律案件
          </h4>
          <div className="space-y-2">
            {risks.legal_cases.slice(0, 3).map((caseItem, index) => (
              <div key={index} className="p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-medium text-gray-900">{caseItem.case_type}</span>
                  <span className={cn(
                    'px-2 py-0.5 rounded-full text-xs',
                    caseItem.role === 'defendant' ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'
                  )}>
                    {caseItem.role === 'defendant' ? '被告' : '原告'}
                  </span>
                </div>
                {caseItem.description && (
                  <p className="text-xs text-gray-500">{caseItem.description}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 运营风险 */}
      {risks.operational_risks && risks.operational_risks.length > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
            <Shield className="w-4 h-4" />
            运营风险
          </h4>
          <div className="space-y-2">
            {risks.operational_risks.slice(0, 3).map((risk, index) => (
              <div key={index} className="p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-medium text-gray-900">{risk.type}</span>
                  <span className={cn(
                    'px-2 py-0.5 rounded-full text-xs',
                    risk.severity === 'high' ? 'bg-red-100 text-red-700' :
                    risk.severity === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                    'bg-green-100 text-green-700'
                  )}>
                    {risk.severity === 'high' ? '高' : risk.severity === 'medium' ? '中' : '低'}
                  </span>
                </div>
                {risk.description && (
                  <p className="text-xs text-gray-500">{risk.description}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * 新闻舆情详情组件
 */
function NewsTab({ news }: { news?: NewsItem[] }) {
  if (!news || news.length === 0) {
    return <div className="text-gray-500 text-sm">暂无新闻舆情</div>;
  }

  // 统计舆情
  const positive = news.filter(n => n.sentiment === 'positive').length;
  const neutral = news.filter(n => n.sentiment === 'neutral').length;
  const negative = news.filter(n => n.sentiment === 'negative').length;
  const total = news.length;

  return (
    <div className="space-y-4">
      {/* 舆情统计 */}
      <div className="grid grid-cols-3 gap-3">
        <div className="text-center p-3 bg-green-50 rounded-lg border border-green-100">
          <TrendingUp className="w-5 h-5 text-green-600 mx-auto mb-1" />
          <div className="text-lg font-bold text-green-600">{positive}</div>
          <div className="text-xs text-gray-500">正面</div>
        </div>
        <div className="text-center p-3 bg-gray-50 rounded-lg border border-gray-100">
          <Minus className="w-5 h-5 text-gray-600 mx-auto mb-1" />
          <div className="text-lg font-bold text-gray-600">{neutral}</div>
          <div className="text-xs text-gray-500">中性</div>
        </div>
        <div className="text-center p-3 bg-red-50 rounded-lg border border-red-100">
          <TrendingDown className="w-5 h-5 text-red-600 mx-auto mb-1" />
          <div className="text-lg font-bold text-red-600">{negative}</div>
          <div className="text-xs text-gray-500">负面</div>
        </div>
      </div>

      {/* 新闻列表 */}
      <div>
        <h4 className="text-sm font-medium text-gray-700 mb-3">最新新闻</h4>
        <div className="space-y-2">
          {news.slice(0, 5).map((item, index) => (
            <a
              key={index}
              href={item.url || '#'}
              target="_blank"
              rel="noopener noreferrer"
              className="block p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
            >
              <div className="flex items-start gap-2">
                <span className={cn(
                  'flex-shrink-0 w-2 h-2 mt-2 rounded-full',
                  item.sentiment === 'positive' ? 'bg-green-500' :
                  item.sentiment === 'negative' ? 'bg-red-500' : 'bg-gray-400'
                )} />
                <div className="flex-1 min-w-0">
                  <div className="text-sm text-gray-900 line-clamp-2">{item.title}</div>
                  <div className="text-xs text-gray-500 mt-1 flex items-center gap-2">
                    <span>{item.source}</span>
                    <span>•</span>
                    <span>{formatDate(item.date)}</span>
                  </div>
                </div>
              </div>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
}

/**
 * 详情标签切换组件
 */
export function DetailTabs({ details, className }: DetailTabsProps) {
  const [activeTab, setActiveTab] = useState<TabType>('company');
  const [isExpanded, setIsExpanded] = useState(false);

  const renderTabContent = () => {
    switch (activeTab) {
      case 'company':
        return <CompanyTab basicInfo={details.basicInfo} />;
      case 'salary':
        return <SalaryTab salaryData={details.salaryData} />;
      case 'reviews':
        return <ReviewsTab reviews={details.reviews} />;
      case 'jobs':
        return <JobsTab jobs={details.jobs} />;
      case 'risks':
        return <RisksTab risks={details.risks} />;
      case 'news':
        return <NewsTab news={details.news} />;
      default:
        return null;
    }
  };

  return (
    <div className={cn('bg-white rounded-xl border border-gray-200 overflow-hidden', className)}>
      {/* 标签切换 */}
      <div className="border-b border-gray-200">
        <div className="flex items-center gap-1 px-2 py-2 overflow-x-auto scrollbar-hide">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={cn(
                  'flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-lg whitespace-nowrap transition-colors',
                  activeTab === tab.id
                    ? 'bg-blue-50 text-blue-600'
                    : 'text-gray-600 hover:bg-gray-50'
                )}
              >
                <Icon className="w-4 h-4" />
                <span className="hidden sm:inline">{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* 内容区域 */}
      <div className="p-4 sm:p-6">
        {renderTabContent()}
      </div>
    </div>
  );
}

export default DetailTabs;
