'use client';

import React, { useMemo } from 'react';
import { 
  Building2, 
  User, 
  Coins, 
  Calendar, 
  Activity, 
  Briefcase,
  FileText,
  Clock,
  Search,
  Shield,
  TrendingUp,
  MessageSquare,
  ArrowLeft,
  Play,
  Sparkles,
  ExternalLink,
  CheckCircle2
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { CompanyBriefInfo } from './CompanySelector';

/**
 * CompanyConfirmCard 组件 Props
 */
export interface CompanyConfirmCardProps {
  company: CompanyBriefInfo & {
    matched_name?: string;
    aliases?: string[];
    core_name?: string;
  };
  onConfirm: () => void;
  onBack: () => void;
  isLoading: boolean;
  estimatedTime?: number;
}

/**
 * 调研维度配置
 */
const RESEARCH_DIMENSIONS = [
  {
    key: 'basic',
    title: '基本信息',
    icon: Building2,
    description: '工商注册、股权结构、法人代表',
    color: 'blue'
  },
  {
    key: 'risks',
    title: '风险信息',
    icon: Shield,
    description: '法律诉讼、经营异常、失信信息',
    color: 'red'
  },
  {
    key: 'finance',
    title: '经营状况',
    icon: TrendingUp,
    description: '财务数据、融资历史，投资动态',
    color: 'green'
  },
  {
    key: 'reviews',
    title: '员工评价',
    icon: MessageSquare,
    description: '工作体验、薪资福利、面试反馈',
    color: 'purple'
  }
];

/**
 * 获取来源标签样式
 */
function getSourceStyle(source: string): { bg: string; text: string; border: string } {
  const sourceMap: Record<string, { bg: string; text: string; border: string }> = {
    '爱企查': { bg: 'bg-blue-50', text: 'text-blue-700', border: 'border-blue-200' },
    '企查查': { bg: 'bg-green-50', text: 'text-green-700', border: 'border-green-200' },
    '天眼查': { bg: 'bg-orange-50', text: 'text-orange-700', border: 'border-orange-200' },
    '企业数据库': { bg: 'bg-purple-50', text: 'text-purple-700', border: 'border-purple-200' }
  };
  
  return sourceMap[source] || { bg: 'bg-gray-50', text: 'text-gray-700', border: 'border-gray-200' };
}

/**
 * 格式化日期
 */
function formatDate(dateString?: string): string {
  if (!dateString) return '未知';
  
  try {
    const date = new Date(dateString);
    if (!isNaN(date.getTime())) {
      return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
      });
    }
  } catch {
    // 解析失败返回原字符串
  }
  
  return dateString;
}

/**
 * 企业确认卡片组件
 */
export function CompanyConfirmCard({ 
  company, 
  onConfirm, 
  onBack, 
  isLoading,
  estimatedTime = 45
}: CompanyConfirmCardProps) {
  
  const sourceStyle = useMemo(() => getSourceStyle(company.source), [company.source]);
  
  // 根据数据完整度估算调研时间
  const calculatedTime = useMemo(() => {
    let baseTime = 30;
    if (company.credit_code) baseTime += 5;
    if (company.legal_person) baseTime += 5;
    if (company.registered_capital) baseTime += 5;
    return Math.max(estimatedTime, baseTime);
  }, [company, estimatedTime]);

  return (
    <div className="w-full max-w-4xl mx-auto">
      {/* 头部导航 */}
      <div className="mb-4 sm:mb-6 flex items-center justify-between">
        <Button variant="ghost" onClick={onBack} className="gap-2 touch-target">
          <ArrowLeft className="w-4 h-4" />
          <span className="hidden sm:inline">返回列表</span>
        </Button>
        
        <div className="text-xs sm:text-sm text-gray-500">
          步骤 2/3: 确认目标企业
        </div>
      </div>

      {/* 确认标题 */}
      <div className="text-center mb-6 sm:mb-8 px-3">
        <div className="inline-flex items-center justify-center w-12 h-12 sm:w-16 sm:h-16 bg-blue-100 rounded-full mb-3 sm:mb-4">
          <CheckCircle2 className="w-6 h-6 sm:w-8 sm:h-8 text-blue-600" />
        </div>
        <h2 className="text-lg sm:text-2xl font-bold text-gray-900">
          确认调研目标
        </h2>
        <p className="text-gray-500 mt-1 sm:mt-2 text-sm sm:text-base px-2">
          请确认以下企业信息，AI 将基于此开展深度调研
        </p>
      </div>

      {/* 企业信息卡片 */}
      <Card className="mb-4 sm:mb-6 border-2 border-blue-100 mx-3 sm:mx-0">
        <CardHeader className="bg-gradient-to-r from-blue-50 to-indigo-50 border-b border-blue-100 p-4 sm:p-6">
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3 sm:gap-4">
            <div className="flex-1 min-w-0">
              {/* 企业完整名称 */}
              <CardTitle className="text-lg sm:text-xl flex items-start gap-2">
                <Building2 className="w-5 h-5 sm:w-6 sm:h-6 text-blue-600 flex-shrink-0 mt-0.5" />
                <span className="break-all">{company.name}</span>
              </CardTitle>
              
              {/* 显示原始匹配名称（如果不同） */}
              {company.matched_name && company.matched_name !== company.name && (
                <div className="mt-1.5 ml-7 sm:ml-8">
                  <span className="text-xs sm:text-sm text-gray-500">
                    搜索关键词匹配: 
                    <span className="text-gray-400 line-through ml-1">{company.matched_name}</span>
                  </span>
                  <span className="text-xs text-green-600 ml-2">
                    ✓ 已自动解析为工商注册全称
                  </span>
                </div>
              )}
              
              {/* 显示别名 */}
              {company.aliases && company.aliases.length > 0 && (
                <div className="mt-1 ml-7 sm:ml-8">
                  <span className="text-xs text-gray-500">
                    别名/简称: {company.aliases.slice(0, 3).join('、')}
                  </span>
                </div>
              )}
              
              <div className="flex flex-wrap items-center gap-2 mt-2">
                <span className={`px-2 sm:px-3 py-0.5 sm:py-1 text-xs font-medium rounded-full border ${sourceStyle.bg} ${sourceStyle.text} ${sourceStyle.border}`}>
                  数据来源: {company.source}
                </span>
                {company.relevance_score >= 90 && (
                  <span className="px-2 sm:px-3 py-0.5 sm:py-1 text-xs font-medium rounded-full bg-green-100 text-green-700 border border-green-200 whitespace-nowrap">
                    <Sparkles className="w-2.5 h-2.5 sm:w-3 sm:h-3 inline mr-0.5" />
                    高相关度匹配
                  </span>
                )}
              </div>
            </div>
            
            {company.source_url && (
              <a
                href={company.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-blue-600 hover:text-blue-700 text-xs sm:text-sm flex items-center gap-1 self-start sm:self-center touch-target flex-shrink-0"
              >
                <ExternalLink className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                <span className="hidden sm:inline">查看详情</span>
              </a>
            )}
          </div>
        </CardHeader>
        
        <CardContent className="p-4 sm:p-6">
          {/* 企业信息网格 */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-6">
            {company.legal_person && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-lg bg-blue-50 flex items-center justify-center flex-shrink-0">
                  <User className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600" />
                </div>
                <div>
                  <p className="text-xs sm:text-sm text-gray-500">法定代表人</p>
                  <p className="font-medium text-gray-900 text-sm sm:text-base">{company.legal_person}</p>
                </div>
              </div>
            )}
            
            {company.registered_capital && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-lg bg-green-50 flex items-center justify-center flex-shrink-0">
                  <Coins className="w-4 h-4 sm:w-5 sm:h-5 text-green-600" />
                </div>
                <div>
                  <p className="text-xs sm:text-sm text-gray-500">注册资本</p>
                  <p className="font-medium text-gray-900 text-sm sm:text-base">{company.registered_capital}</p>
                </div>
              </div>
            )}
            
            {company.establishment_date && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-lg bg-purple-50 flex items-center justify-center flex-shrink-0">
                  <Calendar className="w-4 h-4 sm:w-5 sm:h-5 text-purple-600" />
                </div>
                <div>
                  <p className="text-xs sm:text-sm text-gray-500">成立日期</p>
                  <p className="font-medium text-gray-900 text-sm sm:text-base">{formatDate(company.establishment_date)}</p>
                </div>
              </div>
            )}
            
            {company.status && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-lg bg-orange-50 flex items-center justify-center flex-shrink-0">
                  <Activity className="w-4 h-4 sm:w-5 sm:h-5 text-orange-600" />
                </div>
                <div>
                  <p className="text-xs sm:text-sm text-gray-500">经营状态</p>
                  <p className={`font-medium text-sm sm:text-base ${company.status === '存续' ? 'text-green-600' : 'text-gray-900'}`}>
                    {company.status}
                  </p>
                </div>
              </div>
            )}
            
            {company.credit_code && (
              <div className="flex items-start gap-3 sm:col-span-1">
                <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-lg bg-gray-50 flex items-center justify-center flex-shrink-0">
                  <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-gray-600" />
                </div>
                <div className="min-w-0">
                  <p className="text-xs sm:text-sm text-gray-500">统一社会信用代码</p>
                  <p className="font-medium text-gray-900 font-mono text-xs sm:text-sm truncate">{company.credit_code}</p>
                </div>
              </div>
            )}
            
            {company.industry && (
              <div className="flex items-start gap-3 sm:col-span-1">
                <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-lg bg-indigo-50 flex items-center justify-center flex-shrink-0">
                  <Briefcase className="w-4 h-4 sm:w-5 sm:h-5 text-indigo-600" />
                </div>
                <div>
                  <p className="text-xs sm:text-sm text-gray-500">所属行业</p>
                  <p className="font-medium text-gray-900 text-sm sm:text-base">{company.industry}</p>
                </div>
              </div>
            )}
          </div>
          
          {/* 相关度信息 */}
          <div className="mt-4 sm:mt-6 pt-4 sm:pt-6 border-t border-gray-100">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <span className="text-xs sm:text-sm text-gray-500">匹配相关度</span>
              <div className="flex items-center gap-2">
                <div className="w-24 sm:w-32 h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-blue-500 to-green-500 rounded-full"
                    style={{ width: `${company.relevance_score}%` }}
                  />
                </div>
                <span className="text-sm font-medium text-gray-900">
                  {company.relevance_score}%
                </span>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* 调研维度预览 */}
      <Card className="mb-4 sm:mb-6 mx-3 sm:mx-0">
        <CardHeader className="p-4 sm:p-6 pb-0">
          <CardTitle className="text-base sm:text-lg flex items-center gap-2">
            <Search className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600" />
            调研内容预览
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 sm:p-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
            {RESEARCH_DIMENSIONS.map((dim) => {
              const Icon = dim.icon;
              const colorClasses: Record<string, { bg: string; text: string }> = {
                blue: { bg: 'bg-blue-50', text: 'text-blue-600' },
                red: { bg: 'bg-red-50', text: 'text-red-600' },
                green: { bg: 'bg-green-50', text: 'text-green-600' },
                purple: { bg: 'bg-purple-50', text: 'text-purple-600' }
              };
              const colors = colorClasses[dim.color];
              
              return (
                <div 
                  key={dim.key}
                  className="flex items-start gap-3 p-3 sm:p-4 rounded-lg border border-gray-100 hover:border-gray-200 transition-colors"
                >
                  <div className={`w-8 h-8 sm:w-10 sm:h-10 rounded-lg ${colors.bg} flex items-center justify-center flex-shrink-0`}>
                    <Icon className={`w-4 h-4 sm:w-5 sm:h-5 ${colors.text}`} />
                  </div>
                  <div>
                    <h4 className="font-medium text-gray-900 text-sm sm:text-base">{dim.title}</h4>
                    <p className="text-xs sm:text-sm text-gray-500">{dim.description}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* 预计时间提示 */}
      <div className="flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-6 text-xs sm:text-sm text-gray-500 mb-6 sm:mb-8 px-3">
        <div className="flex items-center gap-2">
          <Clock className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
          <span>预计调研时长: <span className="font-medium text-gray-700">{calculatedTime}-{calculatedTime + 15} 秒</span></span>
        </div>
        <div className="flex items-center gap-2">
          <Sparkles className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
          <span>AI 智能分析</span>
        </div>
      </div>

      {/* 操作按钮 */}
      <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 justify-center px-3 sm:px-0">
        <Button 
          variant="outline" 
          onClick={onBack}
          disabled={isLoading}
          className="min-w-[120px] sm:min-w-[140px] touch-target"
        >
          <ArrowLeft className="w-4 h-4 mr-1.5 sm:mr-2" />
          重新选择
        </Button>
        
        <Button 
          onClick={onConfirm}
          isLoading={isLoading}
          disabled={isLoading}
          className="min-w-[160px] sm:min-w-[180px] touch-target"
        >
          {isLoading ? (
            '正在启动...'
          ) : (
            <>
              <Play className="w-4 h-4 mr-1.5 sm:mr-2" />
              开始深度调研
            </>
          )}
        </Button>
      </div>
    </div>
  );
}

export default CompanyConfirmCard;
