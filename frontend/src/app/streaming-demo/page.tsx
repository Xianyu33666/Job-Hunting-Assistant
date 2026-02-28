'use client';

import { useState } from 'react';
import { StreamingProgress } from '@/components/search/StreamingProgress';
import { SearchResult } from '@/lib/api';

/**
 * SSE 流式调研演示页面
 * 
 * 展示如何使用 StreamingProgress 组件进行实时流式调研
 */
export default function StreamingDemoPage() {
  const [companyName, setCompanyName] = useState('字节跳动');
  const [isSearching, setIsSearching] = useState(false);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [error, setError] = useState<string>('');

  const handleComplete = (searchResult: SearchResult) => {
    setIsSearching(false);
    setResult(searchResult);
    console.log('调研完成:', searchResult);
  };

  const handleError = (err: string) => {
    setIsSearching(false);
    setError(err);
    console.error('调研失败:', err);
  };

  const startSearch = () => {
    if (!companyName.trim()) return;
    setIsSearching(true);
    setResult(null);
    setError('');
  };

  const reset = () => {
    setIsSearching(false);
    setResult(null);
    setError('');
  };

  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-4xl mx-auto px-4">
        {/* 页面标题 */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            🔴 SSE 流式调研演示
          </h1>
          <p className="text-gray-600">
            实时查看 AI 调研过程，体验 Server-Sent Events 技术
          </p>
        </div>

        {/* 输入区域 */}
        {!isSearching && !result && !error && (
          <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  企业名称
                </label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="输入企业名称，如：字节跳动"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  onKeyDown={(e) => e.key === 'Enter' && startSearch()}
                />
              </div>

              <div className="flex gap-4">
                <button
                  onClick={startSearch}
                  disabled={!companyName.trim()}
                  className="flex-1 bg-blue-600 text-white py-3 px-6 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
                >
                  开始流式调研
                </button>
              </div>

              <div className="text-sm text-gray-500 space-y-1">
                <p>💡 提示：此演示使用 SSE (Server-Sent Events) 技术，可以实时看到：</p>
                <ul className="list-disc list-inside ml-4 space-y-1">
                  <li>AI 的思考步骤和推理过程</li>
                  <li>工具调用详情（搜索、分析等）</li>
                  <li>数据收集进度</li>
                  <li>中间结果和最终报告</li>
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* 错误显示 */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-6 mb-8">
            <div className="flex items-center gap-3">
              <span className="text-2xl">❌</span>
              <div>
                <h3 className="font-semibold text-red-900">调研失败</h3>
                <p className="text-red-700">{error}</p>
              </div>
            </div>
            <button
              onClick={reset}
              className="mt-4 text-red-600 hover:text-red-700 font-medium"
            >
              ← 返回重试
            </button>
          </div>
        )}

        {/* 流式进度组件 */}
        {isSearching && (
          <StreamingProgress
            companyName={companyName}
            options={{
              includeReviews: true,
              includeSalary: true,
              includeNews: true,
              includeRisks: true,
              deepResearch: false,
            }}
            onComplete={handleComplete}
            onError={handleError}
          />
        )}

        {/* 结果展示 */}
        {result && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <div className="flex items-center gap-3 mb-4">
              <span className="text-3xl">✅</span>
              <div>
                <h2 className="text-xl font-bold text-gray-900">
                  调研完成！
                </h2>
                <p className="text-gray-600">
                  企业：{result.company_info || companyName}
                </p>
              </div>
            </div>

            {result.report && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-blue-50 p-4 rounded-lg">
                    <span className="text-sm text-gray-600">综合评分</span>
                    <p className="text-2xl font-bold text-blue-600">
                      {result.report.overall_score || 0}/100
                    </p>
                  </div>
                  <div className="bg-green-50 p-4 rounded-lg">
                    <span className="text-sm text-gray-600">任务ID</span>
                    <p className="text-sm font-mono text-green-600 truncate">
                      {result.task_id}
                    </p>
                  </div>
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={() => window.open(`/report/${result.task_id}`, '_blank')}
                    className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    查看完整报告
                  </button>
                  <button
                    onClick={reset}
                    className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                  >
                    重新调研
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* 技术说明 */}
        <div className="mt-12 bg-white rounded-xl shadow p-6">
          <h3 className="font-semibold text-gray-900 mb-4">📚 技术说明</h3>
          <div className="grid md:grid-cols-2 gap-6 text-sm text-gray-600">
            <div>
              <h4 className="font-medium text-gray-900 mb-2">后端实现</h4>
              <ul className="space-y-1 list-disc list-inside">
                <li>FastAPI StreamingResponse</li>
                <li>SSEManager 连接管理</li>
                <li>Agent 事件推送</li>
                <li>自动重连和超时处理</li>
              </ul>
            </div>
            <div>
              <h4 className="font-medium text-gray-900 mb-2">前端实现</h4>
              <ul className="space-y-1 list-disc list-inside">
                <li>EventSource API</li>
                <li>自动重连机制</li>
                <li>实时UI更新</li>
                <li>组件化设计</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
