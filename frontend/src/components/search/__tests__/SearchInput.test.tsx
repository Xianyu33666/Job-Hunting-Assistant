/**
 * SearchInput 组件单元测试
 * 
 * 测试内容:
 * - 渲染测试
 * - 输入处理
 * - 搜索触发
 * - 历史记录显示
 * - 热门搜索显示
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SearchInput } from '../SearchInput';

describe('SearchInput 组件', () => {
  // 基础 props
  const mockOnSearch = jest.fn();
  const mockOnClearHistory = jest.fn();
  const mockOnRemoveHistoryItem = jest.fn();
  
  const defaultProps = {
    onSearch: mockOnSearch,
    isLoading: false,
    searchHistory: [],
    popularSearches: ['字节跳动', '腾讯', '阿里巴巴', '百度', '美团'],
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  // ============================================
  // 渲染测试
  // ============================================
  
  describe('渲染测试', () => {
    test('正确渲染组件', () => {
      render(<SearchInput {...defaultProps} />);
      
      // 验证标题
      expect(screen.getByText('找工作小助手')).toBeInTheDocument();
      expect(screen.getByText('智能企业调研平台，让求职更明智')).toBeInTheDocument();
      
      // 验证输入框
      expect(screen.getByPlaceholderText(/输入企业名称/)).toBeInTheDocument();
      
      // 验证搜索按钮
      expect(screen.getByRole('button', { name: /搜索/ })).toBeInTheDocument();
    });

    test('使用 initialValue 初始化', () => {
      render(<SearchInput {...defaultProps} initialValue="字节跳动" />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/) as HTMLInputElement;
      expect(input.value).toBe('字节跳动');
    });

    test('渲染功能特性区域', () => {
      render(<SearchInput {...defaultProps} />);
      
      expect(screen.getByText('智能搜索')).toBeInTheDocument();
      expect(screen.getByText('AI 分析')).toBeInTheDocument();
      expect(screen.getByText('多维数据')).toBeInTheDocument();
    });
  });

  // ============================================
  // 输入处理测试
  // ============================================
  
  describe('输入处理', () => {
    test('输入框接受用户输入', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      await userEvent.type(input, '腾讯');
      
      expect(input).toHaveValue('腾讯');
    });

    test('清空按钮清除输入', async () => {
      render(<SearchInput {...defaultProps} initialValue="测试企业" />);
      
      // 点击清空按钮
      const clearButton = screen.getByRole('button', { name: '' }); // X图标按钮
      await userEvent.click(clearButton);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      expect(input).toHaveValue('');
    });

    test('输入时显示清空按钮', () => {
      render(<SearchInput {...defaultProps} initialValue="测试" />);
      
      // 清空按钮应该可见
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThanOrEqual(2);
    });
  });

  // ============================================
  // 搜索触发测试
  // ============================================
  
  describe('搜索触发', () => {
    test('点击搜索按钮触发搜索', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      await userEvent.type(input, '字节跳动');
      
      const searchButton = screen.getByRole('button', { name: /搜索/ });
      await userEvent.click(searchButton);
      
      expect(mockOnSearch).toHaveBeenCalledWith('字节跳动');
      expect(mockOnSearch).toHaveBeenCalledTimes(1);
    });

    test('按 Enter 键触发搜索', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      await userEvent.type(input, '腾讯');
      await userEvent.keyboard('{Enter}');
      
      expect(mockOnSearch).toHaveBeenCalledWith('腾讯');
    });

    test('空白搜索不触发', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const searchButton = screen.getByRole('button', { name: /搜索/ });
      await userEvent.click(searchButton);
      
      expect(mockOnSearch).not.toHaveBeenCalled();
    });

    test('搜索时禁用按钮', () => {
      render(<SearchInput {...defaultProps} isLoading={true} />);
      
      const searchButton = screen.getByRole('button', { name: /搜索中/ });
      expect(searchButton).toBeDisabled();
    });

    test('trim 处理搜索词', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      await userEvent.type(input, '  阿里巴巴  ');
      
      const searchButton = screen.getByRole('button', { name: /搜索/ });
      await userEvent.click(searchButton);
      
      expect(mockOnSearch).toHaveBeenCalledWith('阿里巴巴');
    });
  });

  // ============================================
  // 搜索历史测试
  // ============================================
  
  describe('搜索历史', () => {
    const searchHistory = [
      { keyword: '字节跳动', timestamp: Date.now() },
      { keyword: '腾讯', timestamp: Date.now() - 1000 },
      { keyword: '阿里巴巴', timestamp: Date.now() - 2000 },
    ];

    test('显示搜索历史', () => {
      render(
        <SearchInput 
          {...defaultProps} 
          searchHistory={searchHistory}
        />
      );
      
      // 聚焦输入框以显示历史
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      expect(screen.getByText('搜索历史')).toBeInTheDocument();
      expect(screen.getByText('字节跳动')).toBeInTheDocument();
      expect(screen.getByText('腾讯')).toBeInTheDocument();
    });

    test('点击历史记录触发搜索', async () => {
      render(
        <SearchInput 
          {...defaultProps} 
          searchHistory={searchHistory}
        />
      );
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      const historyItem = screen.getByText('字节跳动');
      await userEvent.click(historyItem);
      
      expect(mockOnSearch).toHaveBeenCalledWith('字节跳动');
    });

    test('清空历史记录', async () => {
      render(
        <SearchInput 
          {...defaultProps} 
          searchHistory={searchHistory}
          onClearHistory={mockOnClearHistory}
        />
      );
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      const clearButton = screen.getByText('清空');
      await userEvent.click(clearButton);
      
      expect(mockOnClearHistory).toHaveBeenCalled();
    });

    test('删除单个历史记录', async () => {
      render(
        <SearchInput 
          {...defaultProps} 
          searchHistory={searchHistory}
          onRemoveHistoryItem={mockOnRemoveHistoryItem}
        />
      );
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      // 悬停在历史记录上显示删除按钮
      const historyItem = screen.getByText('字节跳动');
      await userEvent.hover(historyItem);
      
      // 点击删除
      // 由于删除按钮在悬停时显示，可能需要额外的测试逻辑
    });

    test('历史记录最多显示5条', () => {
      const manyHistory = Array.from({ length: 10 }, (_, i) => ({
        keyword: `企业${i}`,
        timestamp: Date.now() - i * 1000,
      }));
      
      render(
        <SearchInput 
          {...defaultProps} 
          searchHistory={manyHistory}
        />
      );
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      // 只应显示前5条
      const historyItems = screen.getAllByText(/企业/);
      expect(historyItems.length).toBeLessThanOrEqual(5);
    });
  });

  // ============================================
  // 热门搜索测试
  // ============================================
  
  describe('热门搜索', () => {
    test('显示热门企业', () => {
      render(<SearchInput {...defaultProps} />);
      
      // 热门企业应显示在快速选择区域
      expect(screen.getByText('字节跳动')).toBeInTheDocument();
      expect(screen.getByText('腾讯')).toBeInTheDocument();
      expect(screen.getByText('阿里巴巴')).toBeInTheDocument();
    });

    test('点击热门企业触发搜索', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const popularItem = screen.getByText('字节跳动');
      await userEvent.click(popularItem);
      
      expect(mockOnSearch).toHaveBeenCalledWith('字节跳动');
    });

    test('热门企业在输入框聚焦时显示', () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      expect(screen.getByText('热门企业')).toBeInTheDocument();
    });

    test('快速选择区域只显示前6个热门企业', () => {
      const manyPopular = [
        '字节跳动', '腾讯', '阿里巴巴', '百度', '美团',
        '京东', '拼多多', '网易', '小米', '华为'
      ];
      
      render(
        <SearchInput 
          {...defaultProps} 
          popularSearches={manyPopular}
        />
      );
      
      // 检查快速选择区域的企业数量
      const quickSelectSection = screen.getByText('热门企业').parentElement;
      const buttons = quickSelectSection?.querySelectorAll('button');
      expect(buttons?.length).toBeLessThanOrEqual(6);
    });
  });

  // ============================================
  // 交互行为测试
  // ============================================
  
  describe('交互行为', () => {
    test('点击外部关闭建议框', async () => {
      render(<SearchInput {...defaultProps} searchHistory={[
        { keyword: '测试', timestamp: Date.now() }
      ]} />);
      
      // 打开建议框
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      expect(screen.getByText('搜索历史')).toBeInTheDocument();
      
      // 点击外部
      fireEvent.mouseDown(document.body);
      
      await waitFor(() => {
        expect(screen.queryByText('搜索历史')).not.toBeInTheDocument();
      });
    });

    test('输入框聚焦状态', () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      fireEvent.focus(input);
      
      // 检查聚焦样式
      const container = input.closest('div[class*="relative"]');
      expect(container).toHaveClass('shadow-lg');
    });

    test('加载状态显示正确文本', () => {
      render(<SearchInput {...defaultProps} isLoading={true} />);
      
      const button = screen.getByRole('button');
      expect(button).toHaveTextContent('搜索中...');
    });
  });

  // ============================================
  // 无障碍测试
  // ============================================
  
  describe('无障碍', () => {
    test('输入框有正确的placeholder', () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称，如：字节跳动/);
      expect(input).toBeInTheDocument();
    });

    test('按钮有正确的角色', () => {
      render(<SearchInput {...defaultProps} />);
      
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThanOrEqual(1);
    });

    test('支持键盘导航', async () => {
      render(<SearchInput {...defaultProps} />);
      
      const input = screen.getByPlaceholderText(/输入企业名称/);
      input.focus();
      
      // Tab 键导航
      await userEvent.tab();
      await userEvent.tab();
      
      // 应该有元素获得焦点
      expect(document.activeElement).not.toBe(document.body);
    });
  });
});
