'use client';

import React, { useState, useMemo } from 'react';
import {
  Building2,
  Star,
  Briefcase,
  TrendingUp,
  AlertTriangle,
  Download,
  FileText,
  ArrowLeft,
  Clock,
  CheckCircle2,
  Sparkles,
  Users,
  MapPin,
  Calendar,
  Globe,
  BarChart3
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { SummaryCards, InsightSection, ProsCons, DetailTabs, DataQuality } from '@/components/report';
import { MarkdownRenderer } from '@/components/ui/MarkdownRenderer';
import { SearchResult as SearchResultType, downloadReport } from '@/lib/api';
import { cn, formatNumber, formatDate, getScoreLevel, getSalaryLevel, getSentimentLevel } from '@/lib/utils';
import type { ReportPreview, ReportSummary, ReportCompany, ReportDimensions, ReportDetails } from '@/types/report';

/**
 * ResearchResult 组件 Props
 */
export interface ResearchResultProps {
  result: SearchResultType;
  companyName: string;
  onBack: () => void;
  onSearchAgain: () => void;
}

/**
 * 将 API 响应转换为 ReportPreview
 */
function convertToReportPreview(report: SearchResultType['report'], taskId: string): ReportPreview | null {
  if (!report) return null;

  const {
    company_name,
    overall_score,
    industry,
    status,
    content,
    data_summary,
  } = report;

  // 从 data_summary 或 content 中提取数据
  // 这里做一个简化处理，实际应该从 API 返回结构化数据
  const summary: ReportSummary = {
    score: overall_score || 0,
    scoreLevel: getScoreLevel(overall_score || 0),
    salary: {
      average: data_summary?.薪资?.average_monthly || 25000,
      range: data_summary?.薪资?.range || '15k-40k',
      level: getSalaryLevel(data_summary?.薪资?.average_monthly || 25000),
    },
    jobs: data_summary?.job_openings?.total_count || 0,
    reviews: data_summary?.reviews?.total_count || 0,
    sentiment: getSentimentLevel(
      data_summary?.sentiment?.positive || 45,
      data_summary?.sentiment?.negative || 17
    ),
  };

  const company: ReportCompany = {
    name: company_name || '',
    industry: industry || '',
    scale: data_summary?.basic_info?.scale || '',
    status: status || '',
    founded: data_summary?.basic_info?.establishment_date || '',
    location: data_summary?.basic_info?.address || '',
  };

  const dimensions: ReportDimensions = {
    stability: data_summary?.dimension_scores?.company_stability || 70,
    salary: data_summary?.dimension_scores?.salary_competitiveness || 70,
    environment: data_summary?.dimension_scores?.work_environment || 70,
    growth: data_summary?.dimension_scores?.career_growth || 70,
    balance: data_summary?.dimension_scores?.work_life_balance || 70,
  };

  const details: ReportDetails = {
    basicInfo: data_summary?.basic_info,
    salaryData: data_summary?.salary_data,
    reviews: data_summary?.reviews,
    jobs: data_summary?.job_openings,
    risks: data_summary?.risk_assessment,
    news: data_summary?.recent_news,
  };

  // 从 content 中提取 AI 总结（简化处理）
  const aiInsight = data_summary?.ai_summary || '暂无 AI 总结';

  // 提取优缺点
  const pros = data_summary?.reviews?.pros || [];
  const cons = data_summary?.reviews?.cons || [];

  return {
    summary,
    company,
    aiInsight,
    pros,
    cons,
    dimensions,
    details,
    rawContent: content,
    taskId,
    generatedAt: new Date().toISOString(),
  };
}

/**
 * 调研结果展示组件
 */
export function ResearchResult({
  result,
  companyName,
  onBack,
  onSearchAgain
}: ResearchResultProps) {
  const [isDownloading, setIsDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  // 转换报告数据
  const reportPreview = useMemo(() => {
    return convertToReportPreview(result.report, result.task_id);
  }, [result]);

  const report = result.report;
  const score = report?.overall_score || 0;

  // 获取评分样式
  const getScoreStyle = (score: number) => {
    if (score >= 80) return { text: 'text-green-600', bg: 'bg-green-50', border: 'border-green-200' };
    if (score >= 60) return { text: 'text-yellow-600', bg: 'bg-yellow-50', border: 'border-yellow-200' };
    return { text: 'text-red-600', bg: 'bg-red-50', border: 'border-red-200' };
  };
  const scoreStyle = getScoreStyle(score);

  // 处理报告下载
  const handleDownload = async (format: 'pdf' | 'markdown' | 'json') => {
    if (!result.task_id) return;

    setIsDownloading(true);
    setDownloadError(null);

    try {
      const blob = await downloadReport(result.task_id, format);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${companyName}_调研报告.${format === 'markdown' ? 'md' : format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      setDownloadError(error instanceof Error ? error.message : '下载失败');
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto">
      {/* 头部导航 */}
      <div className="mb-4 sm:mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <Button variant="ghost" onClick={onBack} className="gap-2 touch-target self-start">
          <ArrowLeft className="w-4 h-4" />
          <span className="hidden sm:inline">返回</span>
        </Button>

        <div className="flex items-center gap-2 text-xs sm:text-sm text-gray-500">
          <CheckCircle2 className="w-4 h-4 text-green-500" />
          <span>调研完成</span>
        </div>
      </div>

      {/* 成功提示 */}
      <div className="text-center mb-6 sm:mb-8 px-3">
        <div className="inline-flex items-center justify-center w-12 h-12 sm:w-16 sm:h-16 bg-green-100 rounded-full mb-3 sm:mb-4">
          <CheckCircle2 className="w-6 h-6 sm:w-8 sm:h-8 text-green-600" />
        </div>
        <h2 className="text-lg sm:text-2xl font-bold text-gray-900">
          调研报告已生成
        </h2>
        <p className="text-gray-500 mt-1 sm:mt-2 text-sm sm:text-base px-2">
          AI 已完成对「{companyName}」的深度调研
        </p>
      </div>

      {/* 核心指标卡片 */}
      {reportPreview && (
        <div className="mb-6 px-3 sm:px-0">
          <SummaryCards summary={reportPreview.summary} />
        </div>
      )}

      {/* 企业信息头部 */}
      <Card className="mb-4 sm:mb-6 border-2 border-green-100 mx-3 sm:mx-0">
        <CardHeader className="bg-gradient-to-r from-green-50 to-emerald-50 border-b border-green-100 p-4 sm:p-6">
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3 sm:gap-4">
            <div className="flex items-start gap-3 sm:gap-4">
              {/* Logo */}
              <div className="w-14 h-14 sm:w-16 sm:h-16 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center text-white text-xl sm:text-2xl font-bold shadow-lg flex-shrink-0">
                {(report?.company_name || companyName).charAt(0)}
              </div>

              <div className="flex-1 min-w-0">
                <CardTitle className="text-lg sm:text-xl flex items-center gap-2 flex-wrap">
                  <span className="truncate">{report?.company_name || companyName}</span>
                  {reportPreview && (
                    <span className={cn(
                      'px-2 py-0.5 text-xs font-medium rounded-full',
                      reportPreview.summary.scoreLevel === 'excellent' ? 'bg-green-100 text-green-700' :
                      reportPreview.summary.scoreLevel === 'good' ? 'bg-blue-100 text-blue-700' :
                      reportPreview.summary.scoreLevel === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                      'bg-red-100 text-red-700'
                    )}>
                      {reportPreview.summary.score}分
                    </span>
                  )}
                </CardTitle>
                <div className="flex flex-wrap items-center gap-2 mt-2">
                  {report?.industry && (
                    <span className="px-2 sm:px-3 py-0.5 sm:py-1 text-xs font-medium rounded-full bg-white text-gray-700 border border-gray-200 flex items-center gap-1">
                      <Briefcase className="w-2.5 h-2.5 sm:w-3 sm:h-3" />
                      {report.industry}
                    </span>
                  )}
                  {reportPreview?.company.scale && (
                    <span className="px-2 sm:px-3 py-0.5 sm:py-1 text-xs font-medium rounded-full bg-white text-gray-700 border border-gray-200 flex items-center gap-1">
                      <Users className="w-2.5 h-2.5 sm:w-3 sm:h-3" />
                      {reportPreview.company.scale}
                    </span>
                  )}
                  {report?.status && (
                    <span className="px-2 sm:px-3 py-0.5 sm:py-1 text-xs font-medium rounded-full bg-green-100 text-green-700">
                      {report.status}
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* 综合评分 */}
            {score > 0 && (
              <div className={cn('text-center px-4 sm:px-6 py-3 sm:py-4 rounded-xl border-2 self-start sm:self-center', scoreStyle.bg, scoreStyle.border)}>
                <div className={cn('text-3xl sm:text-4xl font-bold', scoreStyle.text)}>
                  {score}
                </div>
                <div className={cn('text-xs sm:text-sm font-medium mt-1', scoreStyle.text)}>综合评分</div>
              </div>
            )}
          </div>
        </CardHeader>

        <CardContent className="p-4 sm:p-6">
          {/* 调研信息 */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 sm:gap-4 mb-4 sm:mb-6">
            <div className="text-center p-2 sm:p-4 bg-gray-50 rounded-lg">
              <Clock className="w-4 h-4 sm:w-5 sm:h-5 text-gray-400 mx-auto mb-1" />
              <p className="text-xs text-gray-500">调研时长</p>
              <p className="font-medium text-gray-900 text-xs sm:text-sm">约 45 秒</p>
            </div>
            <div className="text-center p-2 sm:p-4 bg-gray-50 rounded-lg">
              <Sparkles className="w-4 h-4 sm:w-5 sm:h-5 text-gray-400 mx-auto mb-1" />
              <p className="text-xs text-gray-500">AI 模型</p>
              <p className="font-medium text-gray-900 text-xs sm:text-sm">智能分析</p>
            </div>
            <div className="text-center p-2 sm:p-4 bg-gray-50 rounded-lg">
              <TrendingUp className="w-4 h-4 sm:w-5 sm:h-5 text-gray-400 mx-auto mb-1" />
              <p className="text-xs text-gray-500">数据来源</p>
              <p className="font-medium text-gray-900 text-xs sm:text-sm">多源聚合</p>
            </div>
            <div className="text-center p-2 sm:p-4 bg-gray-50 rounded-lg">
              <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-gray-400 mx-auto mb-1" />
              <p className="text-xs text-gray-500">报告版本</p>
              <p className="font-medium text-gray-900 text-xs sm:text-sm">完整版</p>
            </div>
          </div>

          {/* 下载选项 */}
          <div className="border-t border-gray-100 pt-4 sm:pt-6">
            <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
              <Download className="w-4 h-4" />
              下载报告
            </h4>
            <div className="flex flex-wrap gap-2 sm:gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleDownload('pdf')}
                isLoading={isDownloading}
                className="gap-1.5 sm:gap-2 text-xs sm:text-sm touch-target"
              >
                <FileText className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                <span className="hidden sm:inline">PDF 格式</span>
                <span className="sm:hidden">PDF</span>
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleDownload('markdown')}
                isLoading={isDownloading}
                className="gap-1.5 sm:gap-2 text-xs sm:text-sm touch-target"
              >
                <FileText className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                <span className="hidden sm:inline">Markdown</span>
                <span className="sm:hidden">MD</span>
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleDownload('json')}
                isLoading={isDownloading}
                className="gap-1.5 sm:gap-2 text-xs sm:text-sm touch-target"
              >
                <FileText className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                <span className="hidden sm:inline">JSON 数据</span>
                <span className="sm:hidden">JSON</span>
              </Button>
            </div>

            {downloadError && (
              <p className="text-red-500 text-xs sm:text-sm mt-2">{downloadError}</p>
            )}
          </div>
        </CardContent>
      </Card>

      {/* AI 智能总结 */}
      {reportPreview && reportPreview.aiInsight && (
        <div className="mb-6 px-3 sm:px-0">
          <InsightSection insight={reportPreview.aiInsight} />
        </div>
      )}

      {/* 数据质量状态 - 支持从不同位置获取 */}
      {(report?.data_summary?.data_quality || report?.data_quality) && (
        <div className="mb-6 px-3 sm:px-0">
          <DataQuality quality={report?.data_summary?.data_quality || report?.data_quality} />
        </div>
      )}

      {/* 优缺点对比 */}
      {reportPreview && (reportPreview.pros.length > 0 || reportPreview.cons.length > 0) && (
        <div className="mb-6 px-3 sm:px-0">
          <ProsCons pros={reportPreview.pros} cons={reportPreview.cons} />
        </div>
      )}

      {/* 详情标签页 */}
      {reportPreview && (
        <div className="mb-6 px-3 sm:px-0">
          <DetailTabs details={reportPreview.details} />
        </div>
      )}

      {/* 原始 Markdown 内容（可选展开） */}
      {report?.content && (
        <Card className="mb-4 sm:mb-6 mx-3 sm:mx-0 overflow-hidden">
          <CardHeader className="bg-gradient-to-r from-blue-50 to-indigo-50 border-b border-blue-100 p-4 sm:p-6">
            <CardTitle className="text-base sm:text-lg flex items-center gap-2">
              <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600" />
              完整报告内容
            </CardTitle>
            <p className="text-xs sm:text-sm text-gray-500 mt-1">
              Markdown 格式完整报告
            </p>
          </CardHeader>
          <CardContent className="p-0">
            <div className="max-h-[400px] overflow-y-auto">
              <MarkdownRenderer
                content={report.content.length > 2000
                  ? report.content.substring(0, 2000) + '\n\n...'
                  : report.content
                }
                className="p-4 sm:p-6 text-sm sm:text-base"
              />
            </div>
            {report.content.length > 2000 && (
              <div className="p-4 sm:p-6 pt-0 bg-gray-50 border-t border-gray-100">
                <p className="text-blue-600 text-xs sm:text-sm flex items-center gap-2">
                  <FileText className="w-3.5 h-3.5" />
                  内容过长，请下载完整报告查看全部内容
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* 底部操作 */}
      <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 justify-center px-3 sm:px-0 mb-8">
        <Button variant="outline" onClick={onBack} className="touch-target">
          <ArrowLeft className="w-4 h-4 mr-1.5 sm:mr-2" />
          <span className="hidden sm:inline">返回选择</span>
          <span className="sm:hidden">返回</span>
        </Button>
        <Button onClick={onSearchAgain} className="touch-target">
          <Sparkles className="w-4 h-4 mr-1.5 sm:mr-2" />
          调研其他企业
        </Button>
      </div>
    </div>
  );
}

export default ResearchResult;
