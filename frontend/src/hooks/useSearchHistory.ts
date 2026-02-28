'use client';

import { useState, useEffect, useCallback } from 'react';

const STORAGE_KEY = 'company_search_history';
const MAX_HISTORY_ITEMS = 10;

export interface SearchHistoryItem {
  keyword: string;
  timestamp: number;
  resultCount?: number;
}

/**
 * 搜索历史管理 Hook
 */
export function useSearchHistory() {
  const [history, setHistory] = useState<SearchHistoryItem[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);

  // 从 localStorage 加载历史记录
  useEffect(() => {
    if (typeof window === 'undefined') return;
    
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        setHistory(parsed);
      }
    } catch (error) {
      console.error('加载搜索历史失败:', error);
    }
    setIsLoaded(true);
  }, []);

  // 保存到 localStorage
  const saveHistory = useCallback((newHistory: SearchHistoryItem[]) => {
    if (typeof window === 'undefined') return;
    
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(newHistory));
    } catch (error) {
      console.error('保存搜索历史失败:', error);
    }
  }, []);

  /**
   * 添加搜索记录
   */
  const addHistory = useCallback((keyword: string, resultCount?: number) => {
    if (!keyword.trim()) return;

    setHistory(prev => {
      // 移除重复项
      const filtered = prev.filter(item => item.keyword !== keyword.trim());
      
      // 添加新记录到开头
      const newItem: SearchHistoryItem = {
        keyword: keyword.trim(),
        timestamp: Date.now(),
        resultCount
      };
      
      const newHistory = [newItem, ...filtered].slice(0, MAX_HISTORY_ITEMS);
      saveHistory(newHistory);
      
      return newHistory;
    });
  }, [saveHistory]);

  /**
   * 删除单条历史记录
   */
  const removeHistory = useCallback((keyword: string) => {
    setHistory(prev => {
      const newHistory = prev.filter(item => item.keyword !== keyword);
      saveHistory(newHistory);
      return newHistory;
    });
  }, [saveHistory]);

  /**
   * 清空所有历史记录
   */
  const clearHistory = useCallback(() => {
    setHistory([]);
    saveHistory([]);
  }, [saveHistory]);

  /**
   * 获取热门搜索建议
   */
  const getPopularSearches = useCallback((): string[] => {
    return [
      '字节跳动',
      '腾讯',
      '阿里巴巴',
      '美团',
      '百度',
      '京东',
      '小米',
      '网易'
    ];
  }, []);

  return {
    history,
    isLoaded,
    addHistory,
    removeHistory,
    clearHistory,
    popularSearches: getPopularSearches()
  };
}

export default useSearchHistory;
