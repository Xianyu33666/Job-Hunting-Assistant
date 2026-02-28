'use client';

import React, { useMemo } from 'react';
import { 
  Building2, 
  User, 
  Coins, 
  Calendar, 
  Activity, 
  Briefcase,
  ExternalLink,
  Target,
  ArrowLeft,
  ChevronRight,
  Sparkles
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Loading } from '@/components/ui/Loading';

/**
 * 企业简要信息接口
 */
export interface CompanyBriefInfo {
  name: string;
  credit_code?: string;
  legal_person?: string;
  registered_capital?: string;
  establishment_date?: string;
  status?: string;
  industry?: string;
  source: string;
  source_url?: string;
  relevance_score: number;
  // 新增字段
  matched_name?: string;  // 原始匹配到的名称（可能是简称）
  aliases?: string[];     // 别名列表
  core_name?: string;     // 核心名称（用于去重）
}

/**
 * CompanySelector 组件 Props
 */
export interface CompanySelectorProps {
  keyword: string;
  companies: CompanyBriefInfo[];
  onSelect: (company: CompanyBriefInfo) => void;
  onBack: () => void;
  isLoading: boolean;
}

/**
 * 获取来源标签样式
 */
function getSourceStyle(source: string): { bg: string; text: string; icon: string } {
  const sourceMap: Record<string, { bg: string; text: string; icon: string }> = {
    '爱企查': { bg: 'bg-blue-100', text: 'text-blue-700', icon: '🔵' },
    '企查查': { bg: 'bg-green-100', text: 'text-green-700', icon: '🟢' },
    '天眼查': { bg: 'bg-orange-100', text: 'text-orange-700', icon: '🟠' },
    '企业数据库': { bg: 'bg-purple-100', text: 'text-purple-700', icon: '🟣' },
    '快速搜索': { bg: 'bg-gray-100', text: 'text-gray-700', icon: '⚡' }
  };
  
  return sourceMap[source] || { bg: 'bg-gray-100', text: 'text-gray-700', icon: '📊' };
}

/**
 * 获取相关度颜色
 */
function getRelevanceColor(score: number): string {
  if (score >= 90) return 'text-green-600 bg-green-50';
  if (score >= 70) return 'text-blue-600 bg-blue-50';
  if (score >= 50) return 'text-yellow-600 bg-yellow-50';
  return 'text-gray-600 bg-gray-50';
}

/**
 * 格式化日期
 */
function formatDate(dateString?: string): string {
  if (!dateString) return '未知';
  
  // 尝试解析日期
  try {
    const date = new Date(dateString);
    if (!isNaN(date.getTime())) {
      return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
      });
    }
  } catch {
    // 解析失败返回原字符串
  }
  
  return dateString;
}

/**
 * 企业卡片骨架屏
 */
function CompanyCardSkeleton() {
  return (
    <Card className="animate-pulse">
      <CardContent className="p-4 sm:p-5">
        <div className="flex items-start justify-between">
          <div className="flex-1 space-y-3">
            <div className="h-5 sm:h-6 bg-gray-200 rounded w-1/2"></div>
            <div className="flex gap-2">
              <div className="h-4 bg-gray-200 rounded w-16 sm:w-20"></div>
              <div className="h-4 bg-gray-200 rounded w-16 sm:w-20"></div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div className="h-4 bg-gray-200 rounded"></div>
              <div className="h-4 bg-gray-200 rounded"></div>
              <div className="h-4 bg-gray-200 rounded"></div>
              <div className="h-4 bg-gray-200 rounded"></div>
            </div>
          </div>
          <div className="h-8 w-8 bg-gray-200 rounded-full ml-2 sm:ml-4"></div>
        </div>
      </CardContent>
    </Card>
  );
}

/**
 * 企业列表选择组件
 */
export function CompanySelector({ 
  keyword, 
  companies, 
  onSelect, 
  onBack, 
  isLoading 
}: CompanySelectorProps) {
  
  // 限制显示数量
  const displayCompanies = useMemo(() => {
    return companies.slice(0, 10);
  }, [companies]);

  // 计算匹配统计
  const matchStats = useMemo(() => {
    const exactMatches = companies.filter(c => 
      c.name.toLowerCase().includes(keyword.toLowerCase()) || 
      c.relevance_score >= 90
    ).length;
    
    return {
      total: companies.length,
      exact: exactMatches,
      fuzzy: companies.length - exactMatches
    };
  }, [companies, keyword]);

  if (isLoading) {
    return (
      <div className="w-full max-w-4xl mx-auto">
        <div className="mb-4 sm:mb-6 flex items-center gap-4">
          <Button variant="ghost" onClick={onBack} className="gap-2 touch-target">
            <ArrowLeft className="w-4 h-4" />
            <span className="hidden sm:inline">返回</span>
          </Button>
        </div>
        
        <div className="text-center mb-6 sm:mb-8">
          <Loading size="lg" text="正在搜索企业..." />
          <p className="text-gray-500 mt-3 sm:mt-4 text-sm sm:text-base px-3">关键词: {keyword}</p>
        </div>
        
        <div className="space-y-3 sm:space-y-4">
          {[1, 2, 3].map((i) => (
            <CompanyCardSkeleton key={i} />
          ))}
        </div>
      </div>
    );
  }

  if (companies.length === 0) {
    return (
      <div className="w-full max-w-4xl mx-auto">
        <div className="mb-4 sm:mb-6 flex items-center gap-4">
          <Button variant="ghost" onClick={onBack} className="gap-2 touch-target">
            <ArrowLeft className="w-4 h-4" />
            <span className="hidden sm:inline">返回</span>
          </Button>
        </div>
        
        <Card className="text-center py-8 sm:py-12 px-4">
          <CardContent>
            <div className="w-12 h-12 sm:w-16 sm:h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Building2 className="w-6 h-6 sm:w-8 sm:h-8 text-gray-400" />
            </div>
            <h3 className="text-base sm:text-lg font-medium text-gray-900 mb-2">
              未找到相关企业
            </h3>
            <p className="text-gray-500 mb-5 sm:mb-6 text-sm sm:text-base px-3">
              没有找到与 "{keyword}" 匹配的企业，请尝试其他关键词
            </p>
            <div className="flex gap-3 justify-center">
              <Button variant="outline" onClick={onBack} className="touch-target">
                重新搜索
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="w-full max-w-4xl mx-auto">
      {/* 头部导航 */}
      <div className="mb-4 sm:mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <Button variant="ghost" onClick={onBack} className="gap-2 touch-target self-start sm:self-center">
          <ArrowLeft className="w-4 h-4" />
          返回搜索
        </Button>
        
        <div className="text-sm text-gray-500 flex flex-wrap items-center gap-2">
          <span>找到 <span className="font-medium text-gray-900">{matchStats.total}</span> 个匹配结果</span>
          {matchStats.exact > 0 && (
            <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs whitespace-nowrap">
              {matchStats.exact} 个精确匹配
            </span>
          )}
        </div>
      </div>

      {/* 标题区域 */}
      <div className="mb-4 sm:mb-6">
        <div className="flex items-center gap-2 sm:gap-3">
          <Sparkles className="w-5 h-5 sm:w-6 sm:h-6 text-blue-600" />
          <h2 className="text-lg sm:text-2xl font-bold text-gray-900">
            请选择目标企业
          </h2>
        </div>
        <p className="text-gray-500 mt-1 sm:mt-2 ml-7 sm:ml-9 text-sm sm:text-base">
          搜索关键词: <span className="font-medium text-gray-700">{keyword}</span>
        </p>
      </div>

      {/* 企业列表 */}
      <div className="space-y-3 sm:space-y-4">
        {displayCompanies.map((company, index) => {
          const sourceStyle = getSourceStyle(company.source);
          const relevanceStyle = getRelevanceColor(company.relevance_score);
          
          return (
            <Card 
              key={`${company.name}-${index}`}
              className="group cursor-pointer transition-all duration-200 hover:shadow-lg hover:border-blue-300"
            >
              <div onClick={() => onSelect(company)}>
                <div className="flex items-start justify-between p-3 sm:p-4 md:p-5">
                  <div className="flex-1 min-w-0">
                    {/* 企业名称和标签 */}
                    <div className="flex items-start gap-2 sm:gap-3 mb-2 sm:mb-3 flex-wrap">
                      <div className="flex-1 min-w-0">
                        {/* 主要企业名称 */}
                        <h3 className="text-base sm:text-lg font-semibold text-gray-900 group-hover:text-blue-600 transition-colors">
                          <Building2 className="w-4 h-4 sm:w-5 sm:h-5 inline mr-1 sm:mr-2 text-gray-400 flex-shrink-0" />
                          {company.name}
                        </h3>
                        
                        {/* 显示原始匹配名称（如果与完整名称不同） */}
                        {company.matched_name && company.matched_name !== company.name && (
                          <p className="text-xs text-gray-500 mt-0.5 ml-6 sm:ml-7">
                            搜索匹配: <span className="text-gray-400">{company.matched_name}</span>
                            <span className="text-green-600 ml-1">→ 已解析为全称</span>
                          </p>
                        )}
                        
                        {/* 显示别名 */}
                        {company.aliases && company.aliases.length > 0 && (
                          <p className="text-xs text-gray-500 mt-0.5 ml-6 sm:ml-7">
                            别名: {company.aliases.slice(0, 3).join('、')}
                          </p>
                        )}
                      </div>
                      
                      <div className="flex items-center gap-2 flex-shrink-0">
                        {/* 数据来源标签 */}
                        <span className={`px-2 py-0.5 sm:px-2.5 sm:py-1 text-xs font-medium rounded-full whitespace-nowrap ${sourceStyle.bg} ${sourceStyle.text}`}>
                          {sourceStyle.icon} <span className="hidden sm:inline">{company.source}</span>
                        </span>
                        
                        {/* 相关度标签 */}
                        <span className={`px-2 py-0.5 sm:py-1 text-xs font-medium rounded-full whitespace-nowrap ${relevanceStyle}`}>
                          <Target className="w-2.5 h-2.5 sm:w-3 sm:h-3 inline mr-0.5 sm:mr-1" />
                          {company.relevance_score}%
                        </span>
                      </div>
                    </div>

                    {/* 企业基本信息网格 */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 sm:gap-3 text-xs sm:text-sm">
                      {company.legal_person && (
                        <div className="flex items-center gap-1.5 sm:gap-2 text-gray-600">
                          <User className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gray-400 flex-shrink-0" />
                          <span className="truncate">
                            法人: {company.legal_person}
                          </span>
                        </div>
                      )}
                      
                      {company.registered_capital && (
                        <div className="flex items-center gap-1.5 sm:gap-2 text-gray-600">
                          <Coins className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gray-400 flex-shrink-0" />
                          <span className="truncate">
                            注册资本: {company.registered_capital}
                          </span>
                        </div>
                      )}
                      
                      {company.establishment_date && (
                        <div className="flex items-center gap-1.5 sm:gap-2 text-gray-600">
                          <Calendar className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gray-400 flex-shrink-0" />
                          <span className="truncate">
                            成立: {formatDate(company.establishment_date)}
                          </span>
                        </div>
                      )}
                      
                      {company.status && (
                        <div className="flex items-center gap-1.5 sm:gap-2 text-gray-600">
                          <Activity className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gray-400 flex-shrink-0" />
                          <span className={`truncate ${company.status === '存续' ? 'text-green-600' : ''}`}>
                            状态: {company.status}
                          </span>
                        </div>
                      )}
                      
                      {company.industry && (
                        <div className="flex items-center gap-1.5 sm:gap-2 text-gray-600 sm:col-span-2 md:col-span-1">
                          <Briefcase className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gray-400 flex-shrink-0" />
                          <span className="truncate">
                            行业: {company.industry}
                          </span>
                        </div>
                      )}
                    </div>

                    {/* 数据来源链接 */}
                    {company.source_url && (
                      <div className="mt-2 sm:mt-3 pt-2 sm:pt-3 border-t border-gray-100">
                        <a
                          href={company.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-xs sm:text-sm text-blue-600 hover:text-blue-700 touch-target"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <ExternalLink className="w-3 h-3" />
                          查看 {company.source} 详情
                        </a>
                      </div>
                    )}
                  </div>

                  {/* 选择指示器 */}
                  <div className="ml-2 sm:ml-4 flex-shrink-0">
                    <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-full bg-gray-100 group-hover:bg-blue-100 flex items-center justify-center transition-colors">
                      <ChevronRight className="w-4 h-4 sm:w-5 sm:h-5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          );
        })}
      </div>

      {/* 底部提示 */}
      {companies.length > 10 && (
        <p className="text-center text-gray-500 text-xs sm:text-sm mt-4 sm:mt-6 px-3">
          仅显示前 10 个最相关的结果，共 {companies.length} 个匹配
        </p>
      )}
      
      <div className="mt-6 sm:mt-8 flex justify-center gap-3 sm:gap-4 px-3">
        <Button variant="outline" onClick={onBack} className="touch-target">
          <ArrowLeft className="w-4 h-4 mr-1.5 sm:mr-2" />
          重新搜索
        </Button>
      </div>
    </div>
  );
}

export default CompanySelector;
