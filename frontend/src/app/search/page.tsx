'use client';

import { useEffect, Suspense, useCallback, useState } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';

// API 和 Hooks
import { useSearchSession, type SessionStep } from '@/hooks/useSearchSession';
import { useSearchHistory } from '@/hooks/useSearchHistory';
import type { CompanyBriefInfo } from '@/lib/api';

// 组件
import { SearchInput } from '@/components/search/SearchInput';
import { CompanySelector } from '@/components/search/CompanySelector';
import { CompanyConfirmCard } from '@/components/search/CompanyConfirmCard';
import { ResearchProgress } from '@/components/search/ResearchProgress';
import { ResearchResult } from '@/components/search/ResearchResult';
import { SessionHistory } from '@/components/search/SessionHistory';
import { Loading } from '@/components/ui/Loading';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { ArrowLeft } from 'lucide-react';

/**
 * 搜索页面内容组件（使用会话管理）
 */
function SearchContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const urlKeyword = searchParams.get('q') || '';
  
  // 搜索历史管理
  const { 
    history: searchHistoryList, 
    addHistory, 
    removeHistory, 
    clearHistory,
    popularSearches 
  } = useSearchHistory();

  // 会话管理
  const {
    step,
    session,
    companies,
    selectedCompany,
    currentTaskId,
    researchProgress,
    researchResult,
    thinkingData,
    researchHistory,
    isLoading,
    error,
    search,
    selectCompany,
    startResearch,
    backToList,
    backToInput,
    viewHistory,
    viewResearchedCompany,
    clearError,
    reset,
  } = useSearchSession();

  // 确认弹窗状态
  const [showConfirm, setShowConfirm] = useState(false);

  // 同步 URL 参数
  const syncUrl = useCallback((step: SessionStep, keyword?: string) => {
    const params = new URLSearchParams();
    if (keyword) params.set('q', keyword);
    if (step !== 'input') params.set('step', step);
    
    const url = `/search${params.toString() ? `?${params.toString()}` : ''}`;
    router.replace(url, { scroll: false });
  }, [router]);

  // URL 参数初始化
  useEffect(() => {
    if (urlKeyword && step === 'input' && !isLoading && !session) {
      search(urlKeyword);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 步骤变化时同步 URL
  useEffect(() => {
    if (session?.keyword) {
      syncUrl(step, session.keyword);
    } else if (step === 'input') {
      syncUrl('input');
    }
  }, [step, session?.keyword, syncUrl]);

  // 执行搜索
  const handleSearch = useCallback(async (keyword: string) => {
    await search(keyword);
    addHistory(keyword, 0);
  }, [search, addHistory]);

  // 选择企业并显示确认
  const handleSelectCompany = useCallback((company: CompanyBriefInfo) => {
    // 转换为 SessionCompany 格式
    const sessionCompany = companies.find(c => c.name === company.name);
    if (sessionCompany) {
      selectCompany(sessionCompany);
      setShowConfirm(true);
    }
  }, [companies, selectCompany]);

  // 开始调研
  const handleStartResearch = useCallback(async () => {
    setShowConfirm(false);
    await startResearch(true);
  }, [startResearch]);

  // 取消确认
  const handleCancelConfirm = useCallback(() => {
    setShowConfirm(false);
  }, []);

  // 调研完成
  const handleResearchComplete = useCallback(() => {
    // 结果已由 hook 管理
  }, []);

  // 调研错误
  const handleResearchError = useCallback(() => {
    // 错误已由 hook 管理
  }, []);

  // 取消调研
  const handleCancelResearch = useCallback(() => {
    backToList();
  }, [backToList]);

  // 返回企业列表（从结果页）
  const handleBackToListFromResult = useCallback(() => {
    backToList();
  }, [backToList]);

  // 渲染已调研企业计数徽章
  const renderResearchedBadge = () => {
    const completedCount = researchHistory.filter(h => h.status === 'completed').length;
    if (completedCount === 0) return null;
    
    return (
      <Button
        variant="ghost"
        size="sm"
        onClick={viewHistory}
        className="flex items-center gap-1 touch-target"
      >
        <span className="hidden sm:inline">已调研</span>
        <Badge variant="default">{completedCount}</Badge>
      </Button>
    );
  };

  // 渲染内容
  const renderContent = () => {
    switch (step) {
      case 'input':
        return (
          <div className="min-h-screen-mobile bg-gradient-to-br from-blue-50 via-white to-indigo-50 p-3 sm:p-4">
            <div className="max-w-4xl mx-auto pt-12 sm:pt-16 md:pt-20">
              <SearchInput
                initialValue=""
                onSearch={handleSearch}
                isLoading={isLoading}
                searchHistory={searchHistoryList}
                popularSearches={popularSearches}
                onClearHistory={clearHistory}
                onRemoveHistoryItem={removeHistory}
              />
              
              {error && (
                <div className="mt-4 sm:mt-6 max-w-2xl mx-auto p-3 sm:p-4 bg-red-50 border border-red-200 text-red-600 rounded-xl">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="text-base sm:text-lg">⚠️</span>
                      <span className="text-sm sm:text-base">{error}</span>
                    </div>
                    <button
                      onClick={clearError}
                      className="text-red-400 hover:text-red-600 touch-target p-1"
                    >
                      ✕
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        );

      case 'searching':
        return (
          <div className="min-h-screen-mobile bg-gradient-to-br from-blue-50 via-white to-indigo-50 p-3 sm:p-4">
            <div className="max-w-4xl mx-auto pt-12 sm:pt-16 md:pt-20 text-center">
              <Loading size="lg" text="正在搜索企业..." />
            </div>
          </div>
        );

      case 'listing':
        // 转换为 CompanyBriefInfo 格式以兼容 CompanySelector
        const companiesForSelector: CompanyBriefInfo[] = companies.map(c => ({
          name: c.name,
          source: c.source,
          source_url: c.source_url,
          relevance_score: c.relevance_score,
          // 额外字段
          credit_code: undefined,
          legal_person: undefined,
          registered_capital: undefined,
          establishment_date: undefined,
          status: c.is_researched ? '已调研' : undefined,
          industry: undefined,
        }));

        return (
          <div className="min-h-screen-mobile bg-gradient-to-br from-gray-50 via-white to-blue-50 p-3 sm:p-4">
            <div className="max-w-4xl mx-auto pt-6 sm:pt-8 pb-8 sm:pb-12">
              {/* 顶部操作栏 */}
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
                <div className="flex items-center gap-2">
                  {renderResearchedBadge()}
                </div>
              </div>

              <CompanySelector
                keyword={session?.keyword || ''}
                companies={companiesForSelector}
                onSelect={handleSelectCompany}
                onBack={backToInput}
                isLoading={isLoading}
              />
              
              {/* 确认弹窗 - 移动端全屏居中 */}
              {showConfirm && selectedCompany && (
                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-3 sm:p-4">
                  <div className="bg-white rounded-2xl shadow-2xl max-w-lg w-full max-h-[90vh] overflow-y-auto">
                    <div className="p-4 sm:p-6">
                      <h3 className="text-base sm:text-lg font-semibold mb-4">确认调研</h3>
                      <CompanyConfirmCard
                        company={{
                          name: selectedCompany.name,
                          source: selectedCompany.source,
                          relevance_score: selectedCompany.relevance_score,
                        }}
                        onConfirm={handleStartResearch}
                        onBack={handleCancelConfirm}
                        isLoading={isLoading}
                      />
                    </div>
                  </div>
                </div>
              )}
              
              {error && (
                <div className="mt-4 sm:mt-6 p-3 sm:p-4 bg-red-50 border border-red-200 text-red-600 rounded-xl">
                  <div className="flex items-center justify-between">
                    <span className="text-sm sm:text-base">{error}</span>
                    <button onClick={clearError} className="text-red-400 hover:text-red-600 touch-target p-1">✕</button>
                  </div>
                </div>
              )}
            </div>
          </div>
        );

      case 'researching':
        return (
          <div className="min-h-screen-mobile bg-gradient-to-br from-gray-50 via-white to-blue-50 p-3 sm:p-4">
            <div className="max-w-4xl mx-auto pt-6 sm:pt-8 pb-8 sm:pb-12">
              <ResearchProgress
                taskId={currentTaskId}
                companyName={selectedCompany?.name || ''}
                onComplete={handleResearchComplete}
                onError={handleResearchError}
                onCancel={handleCancelResearch}
              />
            </div>
          </div>
        );

      case 'result':
        if (!researchResult) return null;
        
        return (
          <div className="min-h-screen-mobile bg-gradient-to-br from-gray-50 via-white to-green-50 p-3 sm:p-4">
            <div className="max-w-4xl mx-auto pt-6 sm:pt-8 pb-8 sm:pb-12">
              {/* 结果页操作栏 */}
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4 sm:mb-6">
                <div className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-3">
                  <Button variant="outline" onClick={handleBackToListFromResult} className="touch-target">
                    <ArrowLeft className="w-4 h-4 mr-1.5 sm:mr-2" />
                    <span className="hidden sm:inline">返回企业列表</span>
                    <span className="sm:hidden">返回</span>
                  </Button>
                  {renderResearchedBadge()}
                </div>
                <Button variant="outline" onClick={backToInput} className="touch-target">
                  新搜索
                </Button>
              </div>

              <ResearchResult
                result={researchResult}
                companyName={selectedCompany?.name || ''}
                onBack={handleBackToListFromResult}
                onSearchAgain={backToInput}
              />
            </div>
          </div>
        );

      case 'history':
        return (
          <div className="min-h-screen-mobile bg-gradient-to-br from-gray-50 via-white to-purple-50 p-3 sm:p-4">
            <div className="max-w-4xl mx-auto pt-6 sm:pt-8 pb-8 sm:pb-12">
              <SessionHistory
                history={researchHistory}
                keyword={session?.keyword || ''}
                onViewResult={viewResearchedCompany}
                onBackToList={backToList}
                onNewSearch={backToInput}
                isLoading={isLoading}
              />
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return renderContent();
}

// 引入 ArrowLeft 图标 - 已在上方导入

/**
 * 搜索页面（带 Suspense）
 */
export default function SearchPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen-mobile bg-gradient-to-br from-blue-50 via-white to-indigo-50 p-3 sm:p-4">
        <div className="max-w-4xl mx-auto pt-12 sm:pt-16 md:pt-20 text-center">
          <Loading size="lg" text="加载中..." />
        </div>
      </div>
    }>
      <SearchContent />
    </Suspense>
  );
}
