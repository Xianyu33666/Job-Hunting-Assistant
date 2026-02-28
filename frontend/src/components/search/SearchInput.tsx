'use client';

import React, { useState, useCallback, useRef, useEffect } from 'react';
import { 
  Search, 
  X, 
  Clock,
  TrendingUp,
  Sparkles,
  ArrowRight
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

/**
 * 搜索历史项
 */
interface SearchHistoryItem {
  keyword: string;
  timestamp: number;
}

/**
 * SearchInput 组件 Props
 */
export interface SearchInputProps {
  initialValue?: string;
  onSearch: (keyword: string) => void;
  isLoading?: boolean;
  searchHistory?: SearchHistoryItem[];
  popularSearches?: string[];
  onClearHistory?: () => void;
  onRemoveHistoryItem?: (keyword: string) => void;
}

/**
 * 搜索输入组件
 */
export function SearchInput({
  initialValue = '',
  onSearch,
  isLoading = false,
  searchHistory = [],
  popularSearches = [],
  onClearHistory,
  onRemoveHistoryItem
}: SearchInputProps) {
  const [value, setValue] = useState(initialValue);
  const [isFocused, setIsFocused] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // 点击外部关闭建议
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setShowSuggestions(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // 处理搜索
  const handleSearch = useCallback(() => {
    const trimmed = value.trim();
    if (trimmed && !isLoading) {
      onSearch(trimmed);
      setShowSuggestions(false);
    }
  }, [value, isLoading, onSearch]);

  // 处理键盘事件
  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  }, [handleSearch]);

  // 清空输入
  const handleClear = useCallback(() => {
    setValue('');
    inputRef.current?.focus();
  }, []);

  // 选择历史记录或热门搜索
  const handleSelectSuggestion = useCallback((keyword: string) => {
    setValue(keyword);
    onSearch(keyword);
    setShowSuggestions(false);
  }, [onSearch]);

  // 是否有建议可显示
  const hasSuggestions = searchHistory.length > 0 || popularSearches.length > 0;

  return (
    <div ref={containerRef} className="w-full max-w-2xl mx-auto px-3 sm:px-0">
      {/* 标题 */}
      <div className="text-center mb-6 sm:mb-8">
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
          找工作小助手
        </h1>
        <p className="text-sm sm:text-base text-gray-600 mt-2 px-3 sm:px-0">
          智能企业调研平台，让求职更明智
        </p>
      </div>

      {/* 搜索框 */}
      <div 
        className={`
          relative bg-white rounded-2xl shadow-lg transition-all duration-300
          ${isFocused ? 'ring-4 ring-blue-100 shadow-xl' : ''}
        `}
      >
        <div className="flex items-center">
          <div className="pl-3 sm:pl-5">
            <Search className={`w-5 h-5 sm:w-6 sm:h-6 transition-colors ${isFocused ? 'text-blue-500' : 'text-gray-400'}`} />
          </div>
          
          <input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => {
              setIsFocused(true);
              if (hasSuggestions) {
                setShowSuggestions(true);
              }
            }}
            onBlur={() => setIsFocused(false)}
            placeholder="输入企业名称，如：字节跳动、腾讯、阿里巴巴..."
            className="
              flex-1 px-3 sm:px-4 py-4 sm:py-5 text-base sm:text-lg 
              bg-transparent border-none outline-none
              placeholder:text-gray-400
            "
            disabled={isLoading}
          />
          
          {value && (
            <button
              onClick={handleClear}
              className="p-2 text-gray-400 hover:text-gray-600 transition-colors touch-target"
              disabled={isLoading}
            >
              <X className="w-4 h-5 sm:w-5 sm:h-5" />
            </button>
          )}
          
          <div className="pr-1.5 sm:pr-2">
            <Button
              onClick={handleSearch}
              isLoading={isLoading}
              disabled={!value.trim() || isLoading}
              className="rounded-xl px-4 sm:px-6 text-sm sm:text-base"
            >
              {isLoading ? '搜索中...' : '搜索'}
            </Button>
          </div>
        </div>

        {/* 搜索建议下拉框 */}
        {showSuggestions && hasSuggestions && (
          <Card className="absolute top-full left-0 right-0 mt-2 z-50 shadow-xl border-0 mx-1 sm:mx-0">
            <div className="p-3 sm:p-4 space-y-3 sm:space-y-4">
              {/* 搜索历史 */}
              {searchHistory.length > 0 && (
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2 text-xs sm:text-sm text-gray-500">
                      <Clock className="w-3 h-3 sm:w-4 sm:h-4" />
                      <span>搜索历史</span>
                    </div>
                    {onClearHistory && (
                      <button
                        onClick={onClearHistory}
                        className="text-xs text-blue-600 hover:text-blue-700 touch-target"
                      >
                        清空
                      </button>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {searchHistory.slice(0, 5).map((item) => (
                      <button
                        key={item.keyword}
                        onClick={() => handleSelectSuggestion(item.keyword)}
                        className="
                          group flex items-center gap-1 px-2.5 sm:px-3 py-1.5 
                          bg-gray-100 hover:bg-blue-100 
                          text-gray-700 hover:text-blue-700
                          rounded-full text-xs sm:text-sm transition-colors touch-target
                        "
                      >
                        {item.keyword}
                        {onRemoveHistoryItem && (
                          <span
                            onClick={(e) => {
                              e.stopPropagation();
                              onRemoveHistoryItem(item.keyword);
                            }}
                            className="opacity-0 group-hover:opacity-100 text-gray-400 hover:text-red-500"
                          >
                            <X className="w-2.5 h-2.5 sm:w-3 sm:h-3" />
                          </span>
                        )}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* 热门搜索 */}
              {popularSearches.length > 0 && (
                <div>
                  <div className="flex items-center gap-2 mb-2 text-xs sm:text-sm text-gray-500">
                    <TrendingUp className="w-3 h-3 sm:w-4 sm:h-4" />
                    <span>热门企业</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {popularSearches.map((name) => (
                      <button
                        key={name}
                        onClick={() => handleSelectSuggestion(name)}
                        className="
                          flex items-center gap-1 px-2.5 sm:px-3 py-1.5 
                          bg-blue-50 hover:bg-blue-100 
                          text-blue-700 rounded-full text-xs sm:text-sm
                          transition-colors touch-target
                        "
                      >
                        <Sparkles className="w-2.5 h-2.5 sm:w-3 sm:h-3" />
                        {name}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </Card>
        )}
      </div>

      {/* 输入提示 */}
      <div className="mt-3 sm:mt-4 text-center text-xs sm:text-sm text-gray-500 px-3">
        <p>支持企业名称、简称，品牌名模糊搜索</p>
      </div>

      {/* 快速选择标签（当没有输入时） */}
      {!value && !showSuggestions && popularSearches.length > 0 && (
        <div className="mt-6 sm:mt-8 text-center">
          <p className="text-gray-500 mb-3 sm:mb-4 text-sm">热门企业</p>
          <div className="flex flex-wrap gap-2 sm:gap-3 justify-center px-3">
            {popularSearches.slice(0, 6).map((name) => (
              <button
                key={name}
                onClick={() => handleSelectSuggestion(name)}
                className="
                  px-4 sm:px-5 py-2 sm:py-2.5 bg-white rounded-full border border-gray-200
                  hover:border-blue-500 hover:text-blue-600 hover:shadow-md
                  transition-all duration-200 text-sm touch-target
                "
              >
                {name}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* 功能特性展示 - 小屏幕横向排列 */}
      <div className="mt-8 sm:mt-10 md:mt-12 px-3 sm:px-0">
        {/* 小屏幕：横向排列 */}
        <div className="flex sm:hidden justify-center gap-3">
          <div className="flex flex-col items-center text-center p-2 flex-1 max-w-[100px]">
            <div className="w-9 h-9 bg-blue-100 rounded-lg flex items-center justify-center mb-1.5">
              <Search className="w-4 h-4 text-blue-600" />
            </div>
            <h3 className="font-medium text-gray-900 text-xs mb-0.5">智能搜索</h3>
            <p className="text-[10px] text-gray-500 leading-tight">模糊匹配企业信息</p>
          </div>
          <div className="flex flex-col items-center text-center p-2 flex-1 max-w-[100px]">
            <div className="w-9 h-9 bg-green-100 rounded-lg flex items-center justify-center mb-1.5">
              <Sparkles className="w-4 h-4 text-green-600" />
            </div>
            <h3 className="font-medium text-gray-900 text-xs mb-0.5">AI 分析</h3>
            <p className="text-[10px] text-gray-500 leading-tight">深度智能调研报告</p>
          </div>
          <div className="flex flex-col items-center text-center p-2 flex-1 max-w-[100px]">
            <div className="w-9 h-9 bg-purple-100 rounded-lg flex items-center justify-center mb-1.5">
              <ArrowRight className="w-4 h-4 text-purple-600" />
            </div>
            <h3 className="font-medium text-gray-900 text-xs mb-0.5">多维数据</h3>
            <p className="text-[10px] text-gray-500 leading-tight">全方位企业画像</p>
          </div>
        </div>
        
        {/* sm及以上：三列网格 */}
        <div className="hidden sm:grid grid-cols-3 gap-6 text-center">
          <div className="p-4">
            <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center mx-auto mb-3">
              <Search className="w-6 h-6 text-blue-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-1">智能搜索</h3>
            <p className="text-sm text-gray-500">模糊匹配企业信息</p>
          </div>
          <div className="p-4">
            <div className="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center mx-auto mb-3">
              <Sparkles className="w-6 h-6 text-green-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-1">AI 分析</h3>
            <p className="text-sm text-gray-500">深度智能调研报告</p>
          </div>
          <div className="p-4">
            <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center mx-auto mb-3">
              <ArrowRight className="w-6 h-6 text-purple-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-1">多维数据</h3>
            <p className="text-sm text-gray-500">全方位企业画像</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default SearchInput;
