'use client';

import { useEffect, useState } from 'react';
import { getSearchResult, getThinkingProcess, SearchResult, ThinkingData } from '@/lib/api';

export interface SearchProgressProps {
  taskId: string | null;
  companyName: string;
  onComplete: (result: SearchResult) => void;
  onError: (error: string) => void;
}

interface LogEntry {
  step: string;
  message: string;
  status: 'pending' | 'processing' | 'completed' | 'error';
  timestamp: string;
}

export function SearchProgress({ taskId, companyName, onComplete, onError }: SearchProgressProps) {
  const [progress, setProgress] = useState(0);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [currentStep, setCurrentStep] = useState('初始化');
  const [status, setStatus] = useState<'processing' | 'completed' | 'failed'>('processing');

  useEffect(() => {
    if (!taskId) return;

    let isActive = true;
    const pollInterval = 2000; // 2秒轮询一次

    const poll = async () => {
      try {
        // 获取任务状态
        const result = await getSearchResult(taskId);
        
        if (!isActive) return;

        setProgress(result.progress);
        setStatus(result.status as 'processing' | 'completed' | 'failed');

        // 获取思考日志
        try {
          const thinking = await getThinkingProcess(taskId);
          if (thinking.logs && thinking.logs.length > 0) {
            setLogs(thinking.logs);
            const lastLog = thinking.logs[thinking.logs.length - 1];
            if (lastLog) {
              setCurrentStep(lastLog.step);
            }
          }
        } catch {
          // 忽略日志获取错误
        }

        // 检查任务状态
        if (result.status === 'completed') {
          onComplete(result);
          return;
        } else if (result.status === 'failed') {
          onError(result.error_message || '搜索失败');
          return;
        }

        // 继续轮询
        setTimeout(poll, pollInterval);
      } catch (error) {
        if (!isActive) return;
        onError(error instanceof Error ? error.message : '轮询失败');
      }
    };

    poll();

    return () => {
      isActive = false;
    };
  }, [taskId, onComplete, onError]);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return '✅';
      case 'processing':
        return '🔄';
      case 'error':
        return '❌';
      default:
        return '⏳';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-600';
      case 'processing':
        return 'text-blue-600';
      case 'error':
        return 'text-red-600';
      default:
        return 'text-gray-600';
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6">
      {/* 头部信息 */}
      <div className="mb-6">
        <h2 className="text-xl font-bold text-gray-900">
          正在调研：{companyName}
        </h2>
        <p className="text-gray-500 mt-1">
          {status === 'processing' ? 'AI 正在收集和分析企业信息...' : '调研完成'}
        </p>
      </div>

      {/* 进度条 */}
      <div className="mb-6">
        <div className="flex justify-between mb-2">
          <span className="text-sm font-medium text-gray-700">
            总体进度
          </span>
          <span className="text-sm font-medium text-blue-600">
            {progress}%
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-3">
          <div
            className="bg-blue-600 h-3 rounded-full transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* 当前步骤 */}
      <div className="mb-6 p-4 bg-blue-50 rounded-lg">
        <div className="flex items-center gap-2">
          <span className="animate-spin">🔄</span>
          <span className="font-medium text-blue-900">
            当前步骤：{currentStep}
          </span>
        </div>
      </div>

      {/* 执行日志 */}
      <div className="border rounded-lg overflow-hidden">
        <div className="bg-gray-50 px-4 py-3 border-b">
          <h3 className="font-medium text-gray-900">执行日志</h3>
        </div>
        <div className="max-h-80 overflow-y-auto p-4 space-y-2">
          {logs.length === 0 ? (
            <p className="text-gray-500 text-center py-4">等待日志...</p>
          ) : (
            logs.map((log, index) => (
              <div
                key={index}
                className={`flex items-start gap-2 p-2 rounded ${
                  log.status === 'error' ? 'bg-red-50' : 
                  log.status === 'completed' ? 'bg-green-50' : 'bg-gray-50'
                }`}
              >
                <span className="flex-shrink-0">
                  {getStatusIcon(log.status)}
                </span>
                <div className="flex-1 min-w-0">
                  <p className={`font-medium ${getStatusColor(log.status)}`}>
                    {log.step}
                  </p>
                  {log.message && (
                    <p className="text-sm text-gray-600 mt-1">
                      {log.message}
                    </p>
                  )}
                </div>
                {log.timestamp && (
                  <span className="text-xs text-gray-400 flex-shrink-0">
                    {new Date(log.timestamp).toLocaleTimeString('zh-CN')}
                  </span>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* 提示信息 */}
      <div className="mt-6 text-center text-gray-500 text-sm">
        <p>预计需要 30-60 秒完成调研</p>
        <p className="mt-1">您可以保持此页面打开，完成后会自动跳转</p>
      </div>
    </div>
  );
}
