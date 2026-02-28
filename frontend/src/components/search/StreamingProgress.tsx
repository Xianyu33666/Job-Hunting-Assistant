'use client';

import { useEffect, useState, useCallback, useRef } from 'react';
import { 
  streamSearchProgress, 
  createStreamingSearchTask, 
  SSEEvent, 
  SearchResult 
} from '@/lib/api';

interface StreamingProgressProps {
  companyName: string;
  options?: {
    includeReviews?: boolean;
    includeSalary?: boolean;
    includeNews?: boolean;
    includeRisks?: boolean;
    deepResearch?: boolean;
  };
  onComplete: (result: SearchResult) => void;
  onError: (error: string) => void;
}

/** 日志条目 */
interface LogEntry {
  id: string;
  step: string;
  message: string;
  status: 'pending' | 'processing' | 'completed' | 'error' | 'skipped';
  timestamp: string;
  icon?: string;
}

/** 数据收集统计 */
interface DataStats {
  category: string;
  count: number;
  total: number;
  icon: string;
}

/** 工具调用记录 */
interface ToolCallRecord {
  id: string;
  tool: string;
  input: string;
  output: string;
  duration_ms: number;
  timestamp: string;
}

export function StreamingProgress({ 
  companyName, 
  options = {},
  onComplete, 
  onError 
}: StreamingProgressProps) {
  // 任务状态
  const [taskId, setTaskId] = useState<string | null>(null);
  const [isConnecting, setIsConnecting] = useState(false);
  
  // 进度状态
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState('准备开始');
  const [status, setStatus] = useState<'connecting' | 'processing' | 'completed' | 'failed'>('connecting');
  
  // 日志和数据
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [dataStats, setDataStats] = useState<DataStats[]>([]);
  const [toolCalls, setToolCalls] = useState<ToolCallRecord[]>([]);
  const [thinking, setThinking] = useState('');
  
  // 用于自动滚动日志
  const logsEndRef = useRef<HTMLDivElement>(null);
  
  // 生成唯一ID
  const generateId = () => `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

  // 滚动日志到底部
  const scrollToBottom = () => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [logs]);

  // 添加日志条目
  const addLog = useCallback((step: string, message: string, status: LogEntry['status'] = 'processing', icon?: string) => {
    setLogs(prev => {
      // 检查是否已存在相同的步骤，如果存在则更新
      const existingIndex = prev.findIndex(l => l.step === step);
      if (existingIndex >= 0) {
        const newLogs = [...prev];
        newLogs[existingIndex] = {
          ...newLogs[existingIndex],
          message,
          status,
          timestamp: new Date().toISOString(),
          icon: icon || newLogs[existingIndex].icon
        };
        return newLogs;
      }
      // 添加新日志
      return [...prev, {
        id: generateId(),
        step,
        message,
        status,
        timestamp: new Date().toISOString(),
        icon
      }];
    });
  }, []);

  // 更新数据收集统计
  const updateDataStats = useCallback((category: string, count: number, total: number) => {
    setDataStats(prev => {
      const existingIndex = prev.findIndex(s => s.category === category);
      const iconMap: Record<string, string> = {
        '企业信息': '🏢',
        '员工评价': '💬',
        '薪资数据': '💰',
        '新闻舆情': '📰',
        '风险信息': '⚠️',
        'AI分析': '🧠',
      };
      
      if (existingIndex >= 0) {
        const newStats = [...prev];
        newStats[existingIndex] = { ...newStats[existingIndex], count, total };
        return newStats;
      }
      
      return [...prev, { category, count, total, icon: iconMap[category] || '📊' }];
    });
  }, []);

  // 添加工具调用记录
  const addToolCall = useCallback((tool: string, input: Record<string, unknown>, output: string, duration_ms: number) => {
    const inputStr = JSON.stringify(input).slice(0, 100);
    setToolCalls(prev => [...prev.slice(-4), {  // 只保留最近5条
      id: generateId(),
      tool,
      input: inputStr,
      output,
      duration_ms,
      timestamp: new Date().toISOString()
    }]);
  }, []);

  // 处理SSE事件
  const handleEvent = useCallback((event: SSEEvent) => {
    switch (event.type) {
      case 'start':
        setStatus('processing');
        setCurrentStep('开始调研');
        addLog('start', `开始调研：${event.company || companyName}`, 'completed', '🚀');
        break;

      case 'thinking':
        setCurrentStep(event.step || '思考中');
        setThinking(event.message || '');
        if (event.progress !== undefined) {
          setProgress(event.progress);
        }
        addLog(
          event.step || 'thinking', 
          event.message || '', 
          (event.metadata?.status as LogEntry['status']) || 'processing',
          '🤔'
        );
        break;

      case 'tool_call':
        if (event.tool) {
          addToolCall(
            event.tool,
            event.input || {},
            event.output_summary || '',
            event.duration_ms || 0
          );
          addLog(
            `tool_${event.tool}`,
            `执行工具：${event.tool} (${event.duration_ms}ms)`,
            'completed',
            '🔧'
          );
        }
        break;

      case 'progress':
        if (event.category) {
          updateDataStats(event.category, event.count || 0, event.total || 0);
          addLog(
            `progress_${event.category}`,
            typeof event.details === 'string' ? event.details : `${event.category}: ${event.count}/${event.total}`,
            'processing',
            '📈'
          );
        }
        break;

      case 'partial_result':
        if (event.category) {
          addLog(
            `result_${event.category}`,
            `收到${event.category}中间结果`,
            'completed',
            '📝'
          );
        }
        break;

      case 'complete':
        setStatus('completed');
        setProgress(100);
        setCurrentStep('调研完成');
        addLog('complete', event.message || '调研完成', 'completed', '✅');
        
        // 构造SearchResult并回调
        if (event.result) {
          const result: SearchResult = {
            task_id: event.result.task_id,
            status: 'completed',
            progress: 100,
            company_info: event.result.company_name,
            report: {
              company_name: event.result.company_name,
              overall_score: event.result.overall_score,
            }
          };
          onComplete(result);
        }
        break;

      case 'error':
        setStatus('failed');
        setCurrentStep('发生错误');
        addLog('error', event.message || '未知错误', 'error', '❌');
        onError(event.message || '调研失败');
        break;

      case 'heartbeat':
        // 心跳事件，无需处理
        break;
    }
  }, [companyName, addLog, updateDataStats, addToolCall, onComplete, onError]);

  // 启动流式调研
  useEffect(() => {
    let cleanup: (() => void) | null = null;

    const startStreaming = async () => {
      try {
        setIsConnecting(true);
        setStatus('connecting');
        
        // 创建流式任务
        const response = await createStreamingSearchTask(companyName, options);
        setTaskId(response.task_id);
        
        // 连接SSE
        cleanup = streamSearchProgress(
          response.task_id,
          handleEvent,
          (error) => {
            console.error('SSE错误:', error);
            onError(error.message);
          },
          {
            autoReconnect: true,
            maxRetries: 3,
            retryInterval: 3000,
          }
        );
        
      } catch (error) {
        setIsConnecting(false);
        setStatus('failed');
        onError(error instanceof Error ? error.message : '启动流式调研失败');
      }
    };

    startStreaming();

    return () => {
      if (cleanup) {
        cleanup();
      }
    };
  }, [companyName, options, handleEvent, onError]);

  // 获取状态图标
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return '✅';
      case 'processing': return '🔄';
      case 'error': return '❌';
      case 'skipped': return '⏭️';
      default: return '⏳';
    }
  };

  // 获取状态颜色
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'text-green-600 bg-green-50';
      case 'processing': return 'text-blue-600 bg-blue-50';
      case 'error': return 'text-red-600 bg-red-50';
      case 'skipped': return 'text-gray-500 bg-gray-50';
      default: return 'text-gray-600 bg-gray-50';
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 max-w-4xl mx-auto">
      {/* 头部信息 */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-2">
          <h2 className="text-xl font-bold text-gray-900">
            正在调研：{companyName}
          </h2>
          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
            status === 'connecting' ? 'bg-yellow-100 text-yellow-700' :
            status === 'processing' ? 'bg-blue-100 text-blue-700' :
            status === 'completed' ? 'bg-green-100 text-green-700' :
            'bg-red-100 text-red-700'
          }`}>
            {status === 'connecting' ? '连接中' :
             status === 'processing' ? '调研中' :
             status === 'completed' ? '已完成' :
             '失败'}
          </span>
        </div>
        <p className="text-gray-500">
          {thinking || 'AI正在收集和分析企业信息...'}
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
        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
          <div
            className="bg-gradient-to-r from-blue-500 to-blue-600 h-3 rounded-full transition-all duration-500 ease-out"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* 当前步骤和工具调用 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        {/* 当前步骤 */}
        <div className="p-4 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg border border-blue-100">
          <div className="flex items-center gap-2 mb-2">
            <span className="animate-spin text-lg">⚡</span>
            <span className="font-semibold text-blue-900">
              当前步骤
            </span>
          </div>
          <p className="text-blue-800 font-medium">
            {currentStep}
          </p>
        </div>

        {/* 最近工具调用 */}
        <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-lg">🔧</span>
            <span className="font-semibold text-gray-700">
              最近操作
            </span>
          </div>
          {toolCalls.length > 0 ? (
            <div className="space-y-1">
              {toolCalls.slice(-1).map(tc => (
                <div key={tc.id} className="text-sm">
                  <span className="text-gray-600">{tc.tool}</span>
                  <span className="text-gray-400 ml-2">({tc.duration_ms}ms)</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-400 text-sm">等待工具调用...</p>
          )}
        </div>
      </div>

      {/* 已收集数据统计 */}
      {dataStats.length > 0 && (
        <div className="mb-6">
          <h3 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <span>📊</span>
            数据收集统计
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {dataStats.map(stat => (
              <div 
                key={stat.category} 
                className="p-3 bg-gray-50 rounded-lg border border-gray-100"
              >
                <div className="flex items-center gap-2 mb-1">
                  <span>{stat.icon}</span>
                  <span className="text-sm text-gray-600">{stat.category}</span>
                </div>
                <div className="flex items-baseline gap-1">
                  <span className="text-xl font-bold text-gray-900">{stat.count}</span>
                  <span className="text-sm text-gray-400">/ {stat.total}</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-1.5 mt-2">
                  <div
                    className="bg-green-500 h-1.5 rounded-full transition-all duration-300"
                    style={{ width: `${Math.min((stat.count / stat.total) * 100, 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 执行日志 */}
      <div className="border rounded-lg overflow-hidden">
        <div className="bg-gray-50 px-4 py-3 border-b flex justify-between items-center">
          <h3 className="font-semibold text-gray-900 flex items-center gap-2">
            <span>📝</span>
            执行日志
          </h3>
          <span className="text-xs text-gray-500">
            {logs.length} 条记录
          </span>
        </div>
        <div className="max-h-80 overflow-y-auto p-4 space-y-2">
          {logs.length === 0 ? (
            <div className="text-center py-8">
              <div className="animate-spin inline-block w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full mb-2" />
              <p className="text-gray-500">正在初始化...</p>
            </div>
          ) : (
            logs.map((log) => (
              <div
                key={log.id}
                className={`flex items-start gap-3 p-3 rounded-lg transition-all duration-200 ${getStatusColor(log.status)}`}
              >
                <span className="flex-shrink-0 text-lg">
                  {log.icon || getStatusIcon(log.status)}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm">
                    {log.step}
                  </p>
                  {log.message && (
                    <p className="text-sm opacity-80 mt-1 break-words">
                      {log.message}
                    </p>
                  )}
                </div>
                {log.timestamp && (
                  <span className="text-xs opacity-60 flex-shrink-0">
                    {new Date(log.timestamp).toLocaleTimeString('zh-CN', { 
                      hour: '2-digit', 
                      minute: '2-digit', 
                      second: '2-digit' 
                    })}
                  </span>
                )}
              </div>
            ))
          )}
          <div ref={logsEndRef} />
        </div>
      </div>

      {/* 提示信息 */}
      <div className="mt-6 text-center">
        {status === 'processing' ? (
          <div className="flex items-center justify-center gap-2 text-gray-500 text-sm">
            <span className="animate-pulse">●</span>
            <span>AI 正在实时分析，请稍候...</span>
            <span className="animate-pulse">●</span>
          </div>
        ) : status === 'completed' ? (
          <p className="text-green-600 font-medium">
            ✅ 调研完成！正在加载报告...
          </p>
        ) : status === 'failed' ? (
          <p className="text-red-600 font-medium">
            ❌ 调研失败，请稍后重试
          </p>
        ) : (
          <p className="text-gray-500 text-sm">
            正在建立连接...
          </p>
        )}
      </div>
    </div>
  );
}

export default StreamingProgress;
