'use client';

import React, { useEffect, useState, useRef, useCallback } from 'react';
import { 
  X, 
  Brain, 
  Database, 
  Search, 
  FileText,
  CheckCircle2,
  AlertCircle,
  Clock,
  Zap,
  ArrowLeft
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { SearchResult, subscribeSearchProgress, cancelSearchTask } from '@/lib/api';

/**
 * 日志条目类型
 */
interface LogEntry {
  step: string;
  message: string;
  status: 'pending' | 'processing' | 'completed' | 'error';
  timestamp: string;
  type: 'log' | 'thinking' | 'tool_call';
}

/**
 * 工具调用条目类型
 */
interface ToolCallEntry {
  tool: string;
  input: Record<string, unknown>;
  output_summary: string;
  duration_ms: number;
  timestamp: string;
}

/**
 * ResearchProgress 组件 Props
 */
export interface ResearchProgressProps {
  taskId: string | null;
  companyName: string;
  onComplete: (result: SearchResult) => void;
  onError: (error: string) => void;
  onCancel?: () => void;
}

/**
 * 步骤图标映射
 */
const STEP_ICONS: Record<string, React.ElementType> = {
  '搜索': Search,
  '数据': Database,
  '分析': Brain,
  '报告': FileText,
  '完成': CheckCircle2,
  '错误': AlertCircle,
  '工具': Search,
};

/**
 * 工具名称映射（更友好的显示名称）
 */
const TOOL_NAMES: Record<string, string> = {
  'search_company': '🔍 企业搜索',
  'search_reviews': '💬 评价查询',
  'search_salary': '💰 薪资查询',
  'search_news': '📰 新闻查询',
  'search_risks': '⚠️ 风险查询',
  'fuzzy_search': '🔎 模糊搜索',
  'llm_analyze': '🤖 AI分析',
  'generate_report': '📝 报告生成',
};

/**
 * 获取工具显示名称
 */
function getToolDisplayName(tool: string): string {
  return TOOL_NAMES[tool] || `🔧 ${tool}`;
}

/**
 * 获取步骤图标
 */
function getStepIcon(step: string): React.ElementType {
  for (const [key, Icon] of Object.entries(STEP_ICONS)) {
    if (step.includes(key)) {
      return Icon;
    }
  }
  return Brain;
}

/**
 * 获取状态样式
 */
function getStatusStyle(status: string): { icon: string; color: string; bg: string } {
  switch (status) {
    case 'completed':
      return { icon: '✅', color: 'text-green-600', bg: 'bg-green-50' };
    case 'processing':
      return { icon: '🔄', color: 'text-blue-600', bg: 'bg-blue-50' };
    case 'error':
      return { icon: '❌', color: 'text-red-600', bg: 'bg-red-50' };
    default:
      return { icon: '⏳', color: 'text-gray-600', bg: 'bg-gray-50' };
  }
}

/**
 * 格式化时间
 */
function formatTime(timestamp: string): string {
  try {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  } catch {
    return '';
  }
}

/**
 * 增强版研究进度组件
 */
export function ResearchProgress({
  taskId,
  companyName,
  onComplete,
  onError,
  onCancel
}: ResearchProgressProps) {
  const [progress, setProgress] = useState(0);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [toolCalls, setToolCalls] = useState<ToolCallEntry[]>([]);
  const [currentStep, setCurrentStep] = useState('初始化');
  const [status, setStatus] = useState<'processing' | 'completed' | 'failed' | 'cancelling'>('processing');
  const [elapsedTime, setElapsedTime] = useState(0);
  const [isUsingSSE, setIsUsingSSE] = useState(false);
  const logsEndRef = useRef<HTMLDivElement>(null);
  const unsubscribeRef = useRef<(() => void) | null>(null);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  // 自动滚动到底部
  const scrollToBottom = useCallback(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [logs, toolCalls, scrollToBottom]);

  // 计时器
  useEffect(() => {
    timerRef.current = setInterval(() => {
      setElapsedTime(prev => prev + 1);
    }, 1000);

    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    };
  }, []);

  // 格式化已用时间
  const formatElapsedTime = useCallback((seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    if (mins > 0) {
      return `${mins}分${secs}秒`;
    }
    return `${secs}秒`;
  }, []);

  // 主效果：订阅任务进度
  useEffect(() => {
    if (!taskId) return;

    let isActive = true;

    // 尝试使用 SSE
    try {
      const unsubscribe = subscribeSearchProgress(taskId, {
        onProgress: (p) => {
          if (!isActive) return;
          setProgress(p);
          setIsUsingSSE(true);
        },
        onLog: (log) => {
          if (!isActive) return;
          const newLog: LogEntry = {
            step: log.step,
            message: log.message,
            status: log.status as LogEntry['status'],
            timestamp: log.timestamp,
            type: 'log'
          };
          setLogs(prev => {
            // 避免重复日志
            const exists = prev.some(l =>
              l.step === newLog.step &&
              l.message === newLog.message &&
              l.timestamp === newLog.timestamp
            );
            if (exists) return prev;

            const newLogs = [...prev, newLog];
            setCurrentStep(newLog.step);
            return newLogs;
          });
        },
        // 处理AI思考事件
        onThinking: (thinking) => {
          if (!isActive) return;
          const newLog: LogEntry = {
            step: thinking.step,
            message: thinking.message,
            status: 'processing',
            timestamp: thinking.timestamp,
            type: 'thinking'
          };
          setLogs(prev => {
            // 避免重复
            const exists = prev.some(l =>
              l.step === newLog.step &&
              l.message === newLog.message
            );
            if (exists) return prev;

            const newLogs = [...prev, newLog];
            setCurrentStep(newLog.step);
            // 更新进度
            if (thinking.progress > 0) {
              setProgress(thinking.progress);
            }
            return newLogs;
          });
        },
        // 处理工具调用事件
        onToolCall: (toolCall) => {
          if (!isActive) return;
          // 添加到工具调用列表
          setToolCalls(prev => {
            // 避免重复
            const exists = prev.some(t =>
              t.tool === toolCall.tool &&
              t.timestamp === toolCall.timestamp
            );
            if (exists) return prev;
            return [...prev, toolCall];
          });
          // 同时作为日志记录
          const newLog: LogEntry = {
            step: getToolDisplayName(toolCall.tool),
            message: toolCall.output_summary || `执行完成 (${toolCall.duration_ms}ms)`,
            status: 'completed',
            timestamp: toolCall.timestamp,
            type: 'tool_call'
          };
          setLogs(prev => [...prev, newLog]);
          setCurrentStep(newLog.step);
        },
        onComplete: (result) => {
          if (!isActive) return;
          setStatus('completed');
          setProgress(100);
          onComplete(result);
        },
        onError: (error) => {
          if (!isActive) return;
          setStatus('failed');
          onError(error);
        }
      });

      unsubscribeRef.current = unsubscribe;
    } catch {
      // SSE 不支持或失败，使用轮询
      setIsUsingSSE(false);
    }

    return () => {
      isActive = false;
      if (unsubscribeRef.current) {
        unsubscribeRef.current();
      }
    };
  }, [taskId, onComplete, onError]);

  // 取消任务
  const handleCancel = useCallback(async () => {
    if (!taskId || status === 'cancelling') return;
    
    setStatus('cancelling');
    
    try {
      await cancelSearchTask(taskId);
      if (unsubscribeRef.current) {
        unsubscribeRef.current();
      }
      onCancel?.();
    } catch (error) {
      console.error('取消任务失败:', error);
      setStatus('processing');
    }
  }, [taskId, status, onCancel]);

  // 渲染当前步骤卡片
  const renderCurrentStep = () => {
    const Icon = getStepIcon(currentStep);
    
    return (
      <Card className="bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200">
        <CardContent className="p-3 sm:p-4">
          <div className="flex items-center gap-2 sm:gap-3">
            <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
              <Icon className="w-4 h-4 sm:w-5 sm:h-5 text-blue-600" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs text-gray-600">当前步骤</p>
              <p className="font-medium text-blue-900 text-sm truncate">{currentStep}</p>
            </div>
            <div className="animate-spin flex-shrink-0">
              <Zap className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
            </div>
          </div>
        </CardContent>
      </Card>
    );
  };

  // 渲染进度条
  const renderProgressBar = () => (
    <div className="mb-4 sm:mb-6">
      <div className="flex justify-between mb-2">
        <span className="text-xs sm:text-sm font-medium text-gray-700">
          调研进度
        </span>
        <div className="flex items-center gap-2 sm:gap-3">
          {isUsingSSE && (
            <span className="text-xs text-green-600 flex items-center gap-1">
              <Zap className="w-3 h-3" />
              实时
            </span>
          )}
          <span className="text-xs sm:text-sm font-medium text-blue-600">
            {progress}%
          </span>
        </div>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2 sm:h-3 overflow-hidden">
        <div
          className="bg-gradient-to-r from-blue-500 to-indigo-600 h-full rounded-full transition-all duration-500 ease-out"
          style={{ width: `${progress}%` }}
        />
      </div>
    </div>
  );

  // 渲染日志列表
  const renderLogs = () => (
    <Card className="overflow-hidden">
      <CardHeader className="bg-gray-50 border-b border-gray-200 py-2.5 sm:py-3 px-3 sm:px-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-xs sm:text-sm font-medium text-gray-700 flex items-center gap-2">
            <Brain className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
            AI 思考过程
          </CardTitle>
          <span className="text-xs text-gray-500">
            {logs.length} 条记录
          </span>
        </div>
      </CardHeader>
      <div className="max-h-60 sm:max-h-80 overflow-y-auto p-3 sm:p-4 space-y-2">
        {logs.length === 0 ? (
          <div className="text-center py-6 sm:py-8">
            <Brain className="w-10 h-10 sm:w-12 sm:h-12 text-gray-300 mx-auto mb-2 sm:mb-3" />
            <p className="text-gray-500 text-sm">AI 正在初始化...</p>
          </div>
        ) : (
          logs.map((log, index) => {
            const style = getStatusStyle(log.status);
            const Icon = getStepIcon(log.step);
            
            return (
              <div
                key={index}
                className={`flex items-start gap-2 sm:gap-3 p-2 sm:p-3 rounded-lg ${style.bg} transition-all duration-300`}
              >
                <span className="flex-shrink-0 text-base sm:text-lg">{style.icon}</span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-1.5 sm:gap-2">
                    <Icon className={`w-3.5 h-3.5 sm:w-4 sm:h-4 ${style.color} flex-shrink-0`} />
                    <p className={`font-medium ${style.color} text-xs sm:text-sm truncate`}>
                      {log.step}
                    </p>
                  </div>
                  {log.message && (
                    <p className="text-xs sm:text-sm text-gray-600 mt-0.5 sm:mt-1">
                      {log.message}
                    </p>
                  )}
                </div>
                {log.timestamp && (
                  <span className="text-xs text-gray-400 flex-shrink-0 hidden sm:inline">
                    {formatTime(log.timestamp)}
                  </span>
                )}
              </div>
            );
          })
        )}
        <div ref={logsEndRef} />
      </div>
    </Card>
  );

  return (
    <div className="w-full max-w-4xl mx-auto px-3 sm:px-0">
      {/* 头部信息 */}
      <div className="mb-4 sm:mb-6 flex items-center justify-between">
        <Button 
          variant="ghost" 
          onClick={handleCancel}
          disabled={status === 'cancelling'}
          className="gap-1.5 sm:gap-2 touch-target text-xs sm:text-sm"
        >
          <ArrowLeft className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
          <span className="hidden sm:inline">{status === 'cancelling' ? '取消中...' : '取消调研'}</span>
          <span className="sm:hidden">取消</span>
        </Button>
        
        <div className="text-xs sm:text-sm text-gray-500">
          步骤 3/3: AI 深度调研
        </div>
      </div>

      {/* 主卡片 */}
      <Card className="shadow-lg">
        <CardHeader className="border-b border-gray-100 px-4 sm:px-6 py-3 sm:py-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div className="min-w-0">
              <CardTitle className="text-base sm:text-xl flex items-center gap-2">
                <Brain className="w-5 h-5 sm:w-6 sm:h-6 text-blue-600 flex-shrink-0" />
                <span className="truncate">正在调研：{companyName}</span>
              </CardTitle>
              <p className="text-gray-500 mt-0.5 sm:mt-1 text-xs sm:text-sm">
                {status === 'processing' ? 'AI 正在收集和分析企业信息...' : 
                 status === 'cancelling' ? '正在取消调研...' : '调研完成'}
              </p>
            </div>
            <div className="flex items-center gap-1.5 sm:gap-2 text-xs sm:text-sm text-gray-500 flex-shrink-0">
              <Clock className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
              <span>{formatElapsedTime(elapsedTime)}</span>
            </div>
          </div>
        </CardHeader>
        
        <CardContent className="p-3 sm:p-6 space-y-4 sm:space-y-6">
          {/* 当前步骤 */}
          {renderCurrentStep()}
          
          {/* 进度条 */}
          {renderProgressBar()}
          
          {/* 日志 */}
          {renderLogs()}
          
          {/* 提示信息 */}
          <div className="text-center text-gray-500 text-xs sm:text-sm space-y-0.5 sm:space-y-1">
            <p>预计需要 30-60 秒完成调研</p>
            <p className="text-xs opacity-75">完成后会自动跳转到报告页面</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default ResearchProgress;
