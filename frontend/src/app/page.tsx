'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { Search } from 'lucide-react';

export default function Home() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || query.trim().length < 2) return;
    
    setLoading(true);
    router.push(`/search?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <main className="min-h-screen-mobile bg-gradient-to-b from-blue-50 to-white flex flex-col items-center justify-center p-3 sm:p-4 md:p-8 overflow-x-hidden-mobile">
      <div className="text-center mb-8 sm:mb-10 md:mb-12 px-3">
        <h1 className="text-responsive-4xl font-bold text-gray-900 mb-3 sm:mb-4">
          找工作小助手
        </h1>
        <p className="text-responsive-base sm:text-lg text-gray-600">
          智能企业调研平台，让求职更明智
        </p>
      </div>

      <form onSubmit={handleSearch} className="w-full max-w-md-responsive px-3 sm:px-4">
        <div className="relative">
          <div className="flex items-center">
            <div className="flex-1">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="输入企业名称，如：字节跳动、腾讯..."
                className="w-full px-4 sm:px-5 py-3 sm:py-4 text-base sm:text-lg rounded-full border-2 border-gray-200 focus:border-blue-500 focus:outline-none shadow-lg touch-target"
                minLength={2}
                required
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="absolute right-1.5 sm:right-2 top-1/2 -translate-y-1/2 px-4 sm:px-6 py-2 sm:py-2.5 bg-blue-600 text-white rounded-full hover:bg-blue-700 disabled:opacity-50 transition touch-target flex items-center justify-center min-w-[70px] sm:min-w-auto"
            >
              {loading ? (
                <span className="text-sm sm:text-base">搜索中...</span>
              ) : (
                <span className="hidden sm:inline">搜索</span>
              )}
              <Search className="w-5 h-5 sm:hidden" />
            </button>
          </div>
        </div>
      </form>

      <div className="mt-8 sm:mt-10 md:mt-12 text-gray-500 text-sm px-3">
        <p className="mb-2 sm:mb-3">热门企业：</p>
        <div className="flex flex-wrap gap-2 sm:gap-3 justify-center">
          {['字节跳动', '腾讯', '阿里巴巴', '美团', '百度'].map((company) => (
            <button
              key={company}
              onClick={() => router.push(`/search?q=${encodeURIComponent(company)}`)}
              className="px-3 sm:px-4 py-1.5 sm:py-2 bg-white rounded-full border hover:border-blue-500 hover:text-blue-600 transition text-sm touch-target"
            >
              {company}
            </button>
          ))}
        </div>
      </div>

      {/* 功能特性展示 - 小屏幕横向排列，大屏幕网格布局 */}
      <div className="mt-8 sm:mt-10 md:mt-12 max-w-4xl px-3">
        {/* 小屏幕：横向排列 */}
        <div className="flex md:hidden justify-center gap-2 sm:gap-4">
          <div className="flex flex-col items-center text-center p-2 flex-1 max-w-[100px]">
            <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center mb-1.5">
              <Search className="w-5 h-5 text-blue-600" />
            </div>
            <h3 className="font-medium text-gray-900 text-xs mb-0.5">智能搜索</h3>
            <p className="text-[10px] text-gray-500 leading-tight">模糊匹配企业信息</p>
          </div>
          <div className="flex flex-col items-center text-center p-2 flex-1 max-w-[100px]">
            <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center mb-1.5">
              <svg className="w-5 h-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <h3 className="font-medium text-gray-900 text-xs mb-0.5">AI 分析</h3>
            <p className="text-[10px] text-gray-500 leading-tight">深度智能调研报告</p>
          </div>
          <div className="flex flex-col items-center text-center p-2 flex-1 max-w-[100px]">
            <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center mb-1.5">
              <svg className="w-5 h-5 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
            </div>
            <h3 className="font-medium text-gray-900 text-xs mb-0.5">多维数据</h3>
            <p className="text-[10px] text-gray-500 leading-tight">全方位企业画像</p>
          </div>
        </div>
        
        {/* 大屏幕：网格布局 */}
        <div className="hidden md:grid grid-cols-3 gap-6 text-center">
          <div className="p-4">
            <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center mx-auto mb-3">
              <Search className="w-6 h-6 text-blue-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-1">智能搜索</h3>
            <p className="text-sm text-gray-500">模糊匹配企业信息</p>
          </div>
          <div className="p-4">
            <div className="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center mx-auto mb-3">
              <svg className="w-6 h-6 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <h3 className="font-medium text-gray-900 mb-1">AI 分析</h3>
            <p className="text-sm text-gray-500">深度智能调研报告</p>
          </div>
          <div className="p-4">
            <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center mx-auto mb-3">
              <svg className="w-6 h-6 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
            </div>
            <h3 className="font-medium text-gray-900 mb-1">多维数据</h3>
            <p className="text-sm text-gray-500">全方位企业画像</p>
          </div>
        </div>
      </div>
    </main>
  );
}