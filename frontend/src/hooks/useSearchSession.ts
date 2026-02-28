/**
 * 搜索会话管理 Hook
 * 
 * 功能：
 * - 创建搜索会话
 * - 管理会话状态
 * - 处理企业选择和调研
 * - 支持返回企业列表和查看历史
 */

import { useState, useCallback, useEffect, useRef } from 'react';
import {
  createSearchSession,
  getSession,
  getSessionCompanies,
  startSessionResearch,
  getSessionHistory,
  getSessionResearchResult,
  pollSearchResult,
  type SearchSession,
  type SessionCompany,
  type ResearchHistoryItem,
  type SearchResult,
  type ThinkingData,
} from '@/lib/api';

export type SessionStep = 
  | 'input'        // 输入关键词
  | 'searching'    // 搜索中
  | 'listing'      // 显示企业列表
  | 'researching'  // 调研中
  | 'result'       // 查看结果
  | 'history';     // 查看历史

export interface UseSearchSessionReturn {
  // 状态
  step: SessionStep;
  session: SearchSession | null;
  companies: SessionCompany[];
  selectedCompany: SessionCompany | null;
  currentTaskId: string | null;
  researchProgress: number;
  researchResult: SearchResult | null;
  thinkingData: ThinkingData | null;
  researchHistory: ResearchHistoryItem[];
  isLoading: boolean;
  error: string | null;

  // 操作
  search: (keyword: string) => Promise<void>;
  selectCompany: (company: SessionCompany) => void;
  startResearch: (deepResearch?: boolean) => Promise<void>;
  backToList: () => void;
  backToInput: () => void;
  viewHistory: () => void;
  viewResearchedCompany: (companyName: string) => Promise<void>;
  clearError: () => void;
  reset: () => void;
}

const STORAGE_KEY = 'search_session_id';

export function useSearchSession(): UseSearchSessionReturn {
  // 核心状态
  const [step, setStep] = useState<SessionStep>('input');
  const [session, setSession] = useState<SearchSession | null>(null);
  const [companies, setCompanies] = useState<SessionCompany[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<SessionCompany | null>(null);
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const [researchProgress, setResearchProgress] = useState(0);
  const [researchResult, setResearchResult] = useState<SearchResult | null>(null);
  const [thinkingData, setThinkingData] = useState<ThinkingData | null>(null);
  const [researchHistory, setResearchHistory] = useState<ResearchHistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 取消轮询的引用
  const pollCancelRef = useRef<boolean>(false);

  // 尝试恢复会话
  useEffect(() => {
    const savedSessionId = sessionStorage.getItem(STORAGE_KEY);
    if (savedSessionId) {
      restoreSession(savedSessionId);
    }
  }, []);

  // 恢复会话
  const restoreSession = async (sessionId: string) => {
    try {
      const sessionData = await getSession(sessionId);
      setSession(sessionData);
      setCompanies(sessionData.companies);
      setResearchHistory(sessionData.research_history);
      
      if (sessionData.companies.length > 0) {
        setStep('listing');
      }
    } catch {
      // 会话不存在或已过期，清除存储
      sessionStorage.removeItem(STORAGE_KEY);
    }
  };

  // 搜索企业
  const search = useCallback(async (keyword: string) => {
    if (!keyword.trim()) {
      setError('请输入搜索关键词');
      return;
    }

    setIsLoading(true);
    setError(null);
    setStep('searching');

    try {
      const sessionData = await createSearchSession(keyword);
      setSession(sessionData);
      setCompanies(sessionData.companies);
      setResearchHistory(sessionData.research_history);
      
      // 保存会话ID
      sessionStorage.setItem(STORAGE_KEY, sessionData.session_id);
      
      if (sessionData.companies.length === 0) {
        setError('未找到匹配的企业，请尝试其他关键词');
        setStep('input');
      } else {
        setStep('listing');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '搜索失败');
      setStep('input');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // 选择企业
  const selectCompany = useCallback((company: SessionCompany) => {
    setSelectedCompany(company);
    setResearchResult(null);
    setResearchProgress(0);
    setThinkingData(null);
  }, []);

  // 开始调研
  const startResearch = useCallback(async (deepResearch: boolean = true) => {
    if (!session || !selectedCompany) {
      setError('请先选择企业');
      return;
    }

    setIsLoading(true);
    setError(null);
    setStep('researching');
    setResearchProgress(0);
    pollCancelRef.current = false;

    try {
      // 发起调研
      const task = await startSessionResearch(
        session.session_id,
        selectedCompany.name,
        deepResearch
      );
      
      setCurrentTaskId(task.task_id);

      // 轮询等待结果
      const result = await pollSearchResult(
        task.task_id,
        (progress) => {
          if (!pollCancelRef.current) {
            setResearchProgress(progress.progress);
          }
        },
        (thinking) => {
          if (!pollCancelRef.current) {
            setThinkingData(thinking);
          }
        },
        120, // 最多等待 4 分钟
        2000
      );

      if (!pollCancelRef.current) {
        setResearchResult(result);
        setResearchProgress(100);
        setStep('result');

        // 刷新历史
        const historyData = await getSessionHistory(session.session_id);
        setResearchHistory(historyData.history);
        
        // 刷新企业列表（更新调研状态）
        const companiesData = await getSessionCompanies(session.session_id);
        setCompanies(companiesData.companies);
      }
    } catch (err) {
      if (!pollCancelRef.current) {
        setError(err instanceof Error ? err.message : '调研失败');
        setStep('listing');
      }
    } finally {
      setIsLoading(false);
    }
  }, [session, selectedCompany]);

  // 返回企业列表
  const backToList = useCallback(async () => {
    pollCancelRef.current = true;
    setSelectedCompany(null);
    setResearchResult(null);
    setThinkingData(null);
    setResearchProgress(0);
    
    // 刷新企业列表
    if (session) {
      try {
        const companiesData = await getSessionCompanies(session.session_id);
        setCompanies(companiesData.companies);
      } catch {
        // 忽略错误
      }
    }
    
    setStep('listing');
  }, [session]);

  // 返回输入页面（新搜索）
  const backToInput = useCallback(() => {
    pollCancelRef.current = true;
    setSession(null);
    setCompanies([]);
    setSelectedCompany(null);
    setResearchResult(null);
    setThinkingData(null);
    setResearchHistory([]);
    setResearchProgress(0);
    setCurrentTaskId(null);
    sessionStorage.removeItem(STORAGE_KEY);
    setStep('input');
  }, []);

  // 查看历史
  const viewHistory = useCallback(async () => {
    if (!session) return;

    setIsLoading(true);
    try {
      const historyData = await getSessionHistory(session.session_id);
      setResearchHistory(historyData.history);
      setStep('history');
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取历史失败');
    } finally {
      setIsLoading(false);
    }
  }, [session]);

  // 查看已调研企业的结果
  const viewResearchedCompany = useCallback(async (companyName: string) => {
    if (!session) return;

    setIsLoading(true);
    setError(null);

    try {
      const result = await getSessionResearchResult(session.session_id, companyName);
      
      if (result.status === 'completed' && result.result) {
        // 找到对应的企业
        const company = companies.find(c => c.name === companyName);
        if (company) {
          setSelectedCompany(company);
        }
        
        setResearchResult({
          task_id: result.task_id || '',
          status: 'completed',
          progress: 100,
          report: result.result as SearchResult['report'],
        });
        setResearchProgress(100);
        setStep('result');
      } else if (result.status === 'processing') {
        setError(`企业 "${companyName}" 正在调研中...`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取调研结果失败');
    } finally {
      setIsLoading(false);
    }
  }, [session, companies]);

  // 清除错误
  const clearError = useCallback(() => {
    setError(null);
  }, []);

  // 重置所有状态
  const reset = useCallback(() => {
    pollCancelRef.current = true;
    setStep('input');
    setSession(null);
    setCompanies([]);
    setSelectedCompany(null);
    setCurrentTaskId(null);
    setResearchProgress(0);
    setResearchResult(null);
    setThinkingData(null);
    setResearchHistory([]);
    setIsLoading(false);
    setError(null);
    sessionStorage.removeItem(STORAGE_KEY);
  }, []);

  return {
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
  };
}

export default useSearchSession;
