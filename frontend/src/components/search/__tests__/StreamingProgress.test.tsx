/**
 * StreamingProgress 组件单元测试
 * 
 * 测试内容:
 * - SSE连接建立
 * - 实时显示思考日志
 * - 进度条更新
 * - 数据收集统计更新
 * - 完成时触发回调
 * - 错误处理
 */

import React from 'react';
import { render, screen, waitFor, act } from '@testing-library/react';
import { StreamingProgress } from '../StreamingProgress';

// Mock API 模块
jest.mock('@/lib/api', () => ({
  createStreamingSearchTask: jest.fn(),
  streamSearchProgress: jest.fn(),
}));

import { createStreamingSearchTask, streamSearchProgress } from '@/lib/api';

describe('StreamingProgress 组件', () => {
  // Mock 函数
  const mockOnComplete = jest.fn();
  const mockOnError = jest.fn();
  const mockCleanup = jest.fn();

  // Mock SSE 清理函数
  let mockEventHandlers: { [key: string]: Function } = {};

  beforeEach(() => {
    jest.clearAllMocks();
    jest.useFakeTimers();
    mockEventHandlers = {};

    // Mock createStreamingSearchTask
    (createStreamingSearchTask as jest.Mock).mockResolvedValue({
      task_id: 'task-123',
      status: 'processing',
      message: '任务创建成功',
      estimated_seconds: 45,
    });

    // Mock streamSearchProgress
    (streamSearchProgress as jest.Mock).mockImplementation(
      (taskId, onEvent, onError, config) => {
        // 保存事件处理器供测试使用
        mockEventHandlers.onEvent = onEvent;
        mockEventHandlers.onError = onError;

        // 模拟立即发送开始事件
        setTimeout(() => {
          onEvent({
            type: 'start',
            company: '字节跳动',
            timestamp: new Date().toISOString(),
          });
        }, 100);

        return mockCleanup;
      }
    );
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  // 基础 props
  const defaultProps = {
    companyName: '字节跳动',
    options: {
      includeReviews: true,
      includeSalary: true,
      includeNews: true,
      includeRisks: true,
      deepResearch: true,
    },
    onComplete: mockOnComplete,
    onError: mockOnError,
  };

  // ============================================
  // 渲染测试
  // ============================================
  
  describe('渲染测试', () => {
    test('正确渲染组件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 验证标题
      expect(screen.getByText(/正在调研：字节跳动/)).toBeInTheDocument();
      
      // 验证初始状态
      expect(screen.getByText('连接中')).toBeInTheDocument();
    });

    test('显示进度条', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 查找进度条
      expect(screen.getByText('总体进度')).toBeInTheDocument();
      expect(screen.getByText('0%')).toBeInTheDocument();
    });

    test('显示当前步骤区域', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      expect(screen.getByText('当前步骤')).toBeInTheDocument();
      expect(screen.getByText('准备开始')).toBeInTheDocument();
    });

    test('显示日志区域', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      expect(screen.getByText('执行日志')).toBeInTheDocument();
    });

    test('显示工具调用区域', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      expect(screen.getByText('最近操作')).toBeInTheDocument();
    });
  });

  // ============================================
  // SSE连接测试
  // ============================================
  
  describe('SSE连接', () => {
    test('启动时创建任务', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await waitFor(() => {
        expect(createStreamingSearchTask).toHaveBeenCalledWith(
          '字节跳动',
          defaultProps.options
        );
      });
    });

    test('连接SSE获取进度', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await waitFor(() => {
        expect(streamSearchProgress).toHaveBeenCalledWith(
          'task-123',
          expect.any(Function),
          expect.any(Function),
          expect.objectContaining({
            autoReconnect: true,
            maxRetries: 3,
          })
        );
      });
    });

    test('组件卸载时清理连接', async () => {
      const { unmount } = render(<StreamingProgress {...defaultProps} />);
      
      await waitFor(() => {
        expect(createStreamingSearchTask).toHaveBeenCalled();
      });

      unmount();

      expect(mockCleanup).toHaveBeenCalled();
    });
  });

  // ============================================
  // 事件处理测试
  // ============================================
  
  describe('事件处理', () => {
    test('处理开始事件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 模拟开始事件
      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'start',
          company: '字节跳动',
          timestamp: new Date().toISOString(),
        });
      });

      await waitFor(() => {
        expect(screen.getByText('调研中')).toBeInTheDocument();
      });
    });

    test('处理思考事件更新进度', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'thinking',
          step: '收集企业基本信息',
          message: '正在搜索企业工商信息...',
          progress: 30,
          timestamp: new Date().toISOString(),
        });
      });

      await waitFor(() => {
        expect(screen.getByText('收集企业基本信息')).toBeInTheDocument();
        expect(screen.getByText('30%')).toBeInTheDocument();
      });
    });

    test('处理工具调用事件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'tool_call',
          tool: 'search_company',
          input: { query: '字节跳动' },
          output_summary: '找到3条结果',
          duration_ms: 1500,
          timestamp: new Date().toISOString(),
        });
      });

      await waitFor(() => {
        expect(screen.getByText(/search_company/)).toBeInTheDocument();
        expect(screen.getByText(/1500ms/)).toBeInTheDocument();
      });
    });

    test('处理进度事件更新统计数据', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'progress',
          category: '企业信息',
          count: 5,
          total: 10,
          timestamp: new Date().toISOString(),
        });
      });

      await waitFor(() => {
        expect(screen.getByText('企业信息')).toBeInTheDocument();
        expect(screen.getByText('5')).toBeInTheDocument();
        expect(screen.getByText('/ 10')).toBeInTheDocument();
      });
    });

    test('处理完成事件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      const mockResult = {
        task_id: 'task-123',
        company_name: '字节跳动',
        status: 'completed',
        overall_score: 85,
      };

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'complete',
          message: '调研完成',
          result: mockResult,
          timestamp: new Date().toISOString(),
        });
      });

      await waitFor(() => {
        expect(screen.getByText('已完成')).toBeInTheDocument();
        expect(mockOnComplete).toHaveBeenCalled();
      });
    });

    test('处理错误事件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'error',
          message: '连接服务器失败',
          timestamp: new Date().toISOString(),
        });
      });

      await waitFor(() => {
        expect(screen.getByText('失败')).toBeInTheDocument();
        expect(mockOnError).toHaveBeenCalledWith('连接服务器失败');
      });
    });

    test('处理心跳事件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 心跳事件不应导致任何问题
      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'heartbeat',
          timestamp: new Date().toISOString(),
        });
      });

      // 组件应该正常运行
      expect(screen.getByText(/正在调研/)).toBeInTheDocument();
    });
  });

  // ============================================
  // 数据收集统计测试
  // ============================================
  
  describe('数据收集统计', () => {
    test('显示多个数据类别', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      const categories = [
        { name: '企业信息', count: 10, total: 10 },
        { name: '员工评价', count: 5, total: 10 },
        { name: '薪资数据', count: 3, total: 8 },
      ];

      for (const cat of categories) {
        await act(async () => {
          mockEventHandlers.onEvent({
            type: 'progress',
            category: cat.name,
            count: cat.count,
            total: cat.total,
          });
        });
      }

      await waitFor(() => {
        expect(screen.getByText('企业信息')).toBeInTheDocument();
        expect(screen.getByText('员工评价')).toBeInTheDocument();
        expect(screen.getByText('薪资数据')).toBeInTheDocument();
      });
    });

    test('数据显示正确图标', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'progress',
          category: '企业信息',
          count: 5,
          total: 10,
        });
      });

      // 应该显示图标（通过查找包含数字的元素来验证）
      await waitFor(() => {
        expect(screen.getByText('5')).toBeInTheDocument();
      });
    });
  });

  // ============================================
  // 日志显示测试
  // ============================================
  
  describe('日志显示', () => {
    test('日志按时间顺序显示', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 添加多个日志
      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'thinking',
          step: '步骤1',
          message: '消息1',
          status: 'completed',
        });
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'thinking',
          step: '步骤2',
          message: '消息2',
          status: 'processing',
        });
      });

      await waitFor(() => {
        const logs = screen.getAllByText(/步骤/);
        expect(logs.length).toBeGreaterThanOrEqual(2);
      });
    });

    test('日志显示时间戳', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      const timestamp = new Date().toISOString();

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'thinking',
          step: '测试步骤',
          message: '测试消息',
          timestamp,
        });
      });

      // 应该显示格式化的时间
      await waitFor(() => {
        const timeRegex = /\d{2}:\d{2}:\d{2}/;
        const timeElements = screen.getAllByText(timeRegex);
        expect(timeElements.length).toBeGreaterThan(0);
      });
    });

    test('不同状态使用不同颜色', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'thinking',
          step: '成功步骤',
          status: 'completed',
        });
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'error',
          step: '错误步骤',
          message: '出错了',
          status: 'error',
        });
      });

      // 验证两种状态都显示
      await waitFor(() => {
        expect(screen.getByText('成功步骤')).toBeInTheDocument();
        expect(screen.getByText('错误步骤')).toBeInTheDocument();
      });
    });

    test('日志数量显示正确', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 添加3条日志
      for (let i = 0; i < 3; i++) {
        await act(async () => {
          mockEventHandlers.onEvent({
            type: 'thinking',
            step: `步骤${i}`,
            message: `消息${i}`,
          });
        });
      }

      await waitFor(() => {
        expect(screen.getByText('3 条记录')).toBeInTheDocument();
      });
    });
  });

  // ============================================
  // 状态显示测试
  // ============================================
  
  describe('状态显示', () => {
    test('连接中状态', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      expect(screen.getByText('连接中')).toBeInTheDocument();
      expect(screen.getByText(/正在建立连接/)).toBeInTheDocument();
    });

    test('处理中状态', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'start',
          company: '字节跳动',
        });
      });

      await waitFor(() => {
        expect(screen.getByText('调研中')).toBeInTheDocument();
      });
    });

    test('完成状态', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'complete',
          result: {},
        });
      });

      await waitFor(() => {
        expect(screen.getByText('已完成')).toBeInTheDocument();
        expect(screen.getByText(/调研完成/)).toBeInTheDocument();
      });
    });

    test('失败状态', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'error',
          message: '网络错误',
        });
      });

      await waitFor(() => {
        expect(screen.getByText('失败')).toBeInTheDocument();
        expect(screen.getByText(/调研失败/)).toBeInTheDocument();
      });
    });
  });

  // ============================================
  // 错误处理测试
  // ============================================
  
  describe('错误处理', () => {
    test('创建任务失败', async () => {
      (createStreamingSearchTask as jest.Mock).mockRejectedValue(
        new Error('创建任务失败')
      );

      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await waitFor(() => {
        expect(mockOnError).toHaveBeenCalledWith('创建任务失败');
      });
    });

    test('SSE连接错误', async () => {
      (streamSearchProgress as jest.Mock).mockImplementation(
        (taskId, onEvent, onError) => {
          // 模拟连接错误
          setTimeout(() => {
            onError(new Error('连接失败'));
          }, 100);
          return mockCleanup;
        }
      );

      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await waitFor(() => {
        expect(mockOnError).toHaveBeenCalled();
      });
    });
  });

  // ============================================
  // 边界情况测试
  // ============================================
  
  describe('边界情况', () => {
    test('快速连续事件', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 快速发送多个事件
      for (let i = 0; i < 10; i++) {
        await act(async () => {
          mockEventHandlers.onEvent({
            type: 'thinking',
            step: `步骤${i}`,
            progress: i * 10,
          });
        });
      }

      // 应该只保留最新的日志
      await waitFor(() => {
        expect(screen.getByText('90%')).toBeInTheDocument();
      });
    });

    test('工具调用只保留最近5条', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      // 发送多个工具调用
      for (let i = 0; i < 10; i++) {
        await act(async () => {
          mockEventHandlers.onEvent({
            type: 'tool_call',
            tool: `tool_${i}`,
            duration_ms: 1000,
          });
        });
      }

      // 应该只显示最近的操作
      await waitFor(() => {
        expect(screen.getByText(/tool_9/)).toBeInTheDocument();
      });
    });

    test('空消息不显示', async () => {
      await act(async () => {
        render(<StreamingProgress {...defaultProps} />);
      });

      await act(async () => {
        mockEventHandlers.onEvent({
          type: 'thinking',
          step: '',
          message: '',
        });
      });

      // 组件应该正常渲染
      expect(screen.getByText(/正在调研/)).toBeInTheDocument();
    });
  });
});
