'use client';

/**
 * 会话调研历史组件
 * 
 * 显示当前会话中所有已调研的企业，支持：
 * - 查看已完成的调研结果
 * - 显示调研状态（进行中/已完成/失败）
 * - 点击已完成的企业查看详细报告
 */

import React from 'react';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import type { ResearchHistoryItem } from '@/lib/api';

interface SessionHistoryProps {
  history: ResearchHistoryItem[];
  keyword: string;
  onViewResult: (companyName: string) => void;
  onBackToList: () => void;
  onNewSearch: () => void;
  isLoading?: boolean;
}

export function SessionHistory({
  history,
  keyword,
  onViewResult,
  onBackToList,
  onNewSearch,
  isLoading = false,
}: SessionHistoryProps) {
  const completedCount = history.filter(h => h.status === 'completed').length;
  const processingCount = history.filter(h => h.status === 'processing').length;
  const failedCount = history.filter(h => h.status === 'failed').length;

  const formatTime = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleString('zh-CN', {
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return isoString;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <Badge variant="success">已完成</Badge>;
      case 'processing':
        return <Badge variant="warning">调研中</Badge>;
      case 'failed':
        return <Badge variant="danger">失败</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      {/* 头部 */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">调研历史</h2>
          <p className="text-sm text-gray-500 mt-1">
            关键词: <span className="font-medium">{keyword}</span>
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={onBackToList}>
            返回企业列表
          </Button>
          <Button variant="outline" onClick={onNewSearch}>
            新搜索
          </Button>
        </div>
      </div>

      {/* 统计信息 */}
      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4 text-center">
          <div className="text-2xl font-bold text-green-600">{completedCount}</div>
          <div className="text-sm text-gray-500">已完成</div>
        </Card>
        <Card className="p-4 text-center">
          <div className="text-2xl font-bold text-yellow-600">{processingCount}</div>
          <div className="text-sm text-gray-500">调研中</div>
        </Card>
        <Card className="p-4 text-center">
          <div className="text-2xl font-bold text-red-600">{failedCount}</div>
          <div className="text-sm text-gray-500">失败</div>
        </Card>
      </div>

      {/* 历史列表 */}
      {history.length === 0 ? (
        <Card className="p-8 text-center">
          <div className="text-gray-400 mb-4">
            <svg
              className="mx-auto h-12 w-12"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
          </div>
          <p className="text-gray-500">暂无调研记录</p>
          <p className="text-sm text-gray-400 mt-1">选择企业开始调研</p>
          <Button className="mt-4" onClick={onBackToList}>
            返回企业列表
          </Button>
        </Card>
      ) : (
        <div className="space-y-3">
          {history.map((item, index) => (
            <Card
              key={`${item.task_id}-${index}`}
              className={`p-4 transition-all ${
                item.status === 'completed'
                  ? 'hover:shadow-md cursor-pointer'
                  : ''
              }`}
              onClick={() => {
                if (item.status === 'completed') {
                  onViewResult(item.company_name);
                }
              }}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="font-medium text-gray-900 truncate">
                      {item.company_name}
                    </h3>
                    {getStatusBadge(item.status)}
                  </div>
                  
                  <div className="mt-1 text-sm text-gray-500">
                    <span>开始时间: {formatTime(item.started_at)}</span>
                    {item.completed_at && (
                      <span className="ml-4">
                        完成时间: {formatTime(item.completed_at)}
                      </span>
                    )}
                  </div>
                  
                  {item.report_summary && (
                    <p className="mt-2 text-sm text-gray-600 line-clamp-2">
                      {item.report_summary}
                    </p>
                  )}
                </div>
                
                {item.status === 'completed' && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="ml-4 flex-shrink-0"
                    onClick={(e) => {
                      e.stopPropagation();
                      onViewResult(item.company_name);
                    }}
                    disabled={isLoading}
                  >
                    查看报告
                  </Button>
                )}
                
                {item.status === 'processing' && (
                  <div className="ml-4 flex-shrink-0">
                    <div className="animate-spin h-5 w-5 border-2 border-blue-500 border-t-transparent rounded-full" />
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export default SessionHistory;
