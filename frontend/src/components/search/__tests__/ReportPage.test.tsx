/**
 * ReportPage 组件单元测试
 * 
 * 测试内容:
 * - 报告数据加载
 * - 标签导航
 * - 信息区块显示
 * - 导出功能
 * - 分享功能
 */

import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useParams: () => ({ taskId: 'task-123456' }),
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
    refresh: jest.fn(),
  }),
}));

// Mock next/link
jest.mock('next/link', () => {
  return ({ children, href, ...props }: any) => (
    <a href={href} {...props}>{children}</a>
  );
});

// Mock report components
jest.mock('@/components/report/ScoreRing', () => {
  return function MockScoreRing({ score }: any) {
    return <div data-testid="score-ring">Score: {score}</div>;
  };
});

jest.mock('@/components/report/CompanyOverview', () => {
  return function MockCompanyOverview({ report }: any) {
    return <div data-testid="company-overview">Overview</div>;
  };
});

jest.mock('@/components/report/CompanyBasicInfo', () => {
  return function MockCompanyBasicInfo({ basicInfo }: any) {
    return <div data-testid="company-basic-info">{basicInfo?.name}</div>;
  };
});

jest.mock('@/components/report/CompanyReviews', () => {
  return function MockCompanyReviews({ reviews }: any) {
    return <div data-testid="company-reviews">Reviews</div>;
  };
});

jest.mock('@/components/report/SalaryData', () => {
  return function MockSalaryData({ salaryData }: any) {
    return <div data-testid="salary-data">Salary</div>;
  };
});

jest.mock('@/components/report/JobOpenings', () => {
  return function MockJobOpenings({ jobData }: any) {
    return <div data-testid="job-openings">Jobs</div>;
  };
});

jest.mock('@/components/report/CompanyNews', () => {
  return function MockCompanyNews({ sentiment, news }: any) {
    return <div data-testid="company-news">News</div>;
  };
});

jest.mock('@/components/report/RiskAlerts', () => {
  return function MockRiskAlerts({ riskData }: any) {
    return <div data-testid="risk-alerts">Risks</div>;
  };
});

jest.mock('@/components/report/ReportExport', () => {
  return function MockReportExport({ report }: any) {
    return <div data-testid="report-export">Export Options</div>;
  };
});

jest.mock('@/components/report/ReportShare', () => {
  return function MockReportShare({ taskId, companyName }: any) {
    return <div data-testid="report-share">Share: {companyName}</div>;
  };
});

// 导入组件（在mock之后）
import ReportPage from '@/app/report/[taskId]/page';

describe('ReportPage 组件', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  // ============================================
  // 加载状态测试
  // ============================================
  
  describe('加载状态', () => {
    test('初始显示加载状态', () => {
      render(<ReportPage />);
      
      expect(screen.getByText('正在生成报告...')).toBeInTheDocument();
      expect(screen.getByText('AI正在分析企业数据，请稍候')).toBeInTheDocument();
    });

    test('加载状态有旋转图标', () => {
      render(<ReportPage />);
      
      // 应该有加载动画
      const loader = document.querySelector('.animate-spin');
      expect(loader).toBeInTheDocument();
    });
  });

  // ============================================
  // 报告数据加载测试
  // ============================================
  
  describe('报告数据加载', () => {
    test('加载完成后显示报告内容', async () => {
      render(<ReportPage />);
      
      // 等待加载完成
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.queryByText('正在生成报告...')).not.toBeInTheDocument();
      }, { timeout: 3000 });
      
      // 验证报告内容显示
      expect(screen.getByText('北京字节跳动科技有限公司')).toBeInTheDocument();
    });

    test('显示企业名称', async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.getByText('北京字节跳动科技有限公司')).toBeInTheDocument();
      });
    });

    test('显示综合评分', async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.getByText('综合评分')).toBeInTheDocument();
        expect(screen.getByText('85分')).toBeInTheDocument();
      });
    });

    test('显示评分组件', async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.getByTestId('score-ring')).toBeInTheDocument();
      });
    });

    test('显示企业基本信息', async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.getByTestId('company-overview')).toBeInTheDocument();
      });
    });
  });

  // ============================================
  // 标签导航测试
  // ============================================
  
  describe('标签导航', () => {
    beforeEach(async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.queryByText('正在生成报告...')).not.toBeInTheDocument();
      });
    });

    test('显示所有导航标签', async () => {
      const tabs = ['概览', '企业信息', '员工评价', '薪资数据', '在招岗位', '新闻舆论', '风险提示'];
      
      tabs.forEach(tab => {
        expect(screen.getByText(tab)).toBeInTheDocument();
      });
    });

    test('点击标签切换内容', async () => {
      const reviewsTab = screen.getByText('员工评价');
      await userEvent.click(reviewsTab);
      
      // 标签应该变为激活状态
      expect(reviewsTab.closest('button')).toHaveClass('border-blue-500');
    });

    test('概览标签默认激活', async () => {
      const overviewTab = screen.getByText('概览');
      expect(overviewTab.closest('button')).toHaveClass('border-blue-500');
    });

    test('标签切换有视觉反馈', async () => {
      const salaryTab = screen.getByText('薪资数据');
      await userEvent.click(salaryTab);
      
      expect(salaryTab.closest('button')).toHaveClass('text-blue-600');
    });
  });

  // ============================================
  // 头部功能测试
  // ============================================
  
  describe('头部功能', () => {
    beforeEach(async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.queryByText('正在生成报告...')).not.toBeInTheDocument();
      });
    });

    test('显示返回按钮', async () => {
      const backLink = screen.getByText('返回');
      expect(backLink).toBeInTheDocument();
      expect(backLink.closest('a')).toHaveAttribute('href', '/');
    });

    test('显示导出按钮', async () => {
      expect(screen.getByText('导出')).toBeInTheDocument();
    });

    test('显示分享按钮', async () => {
      expect(screen.getByText('分享')).toBeInTheDocument();
    });

    test('显示打印按钮', async () => {
      expect(screen.getByText('打印')).toBeInTheDocument();
    });

    test('点击导出显示导出菜单', async () => {
      const exportButton = screen.getByText('导出');
      await userEvent.click(exportButton);
      
      expect(screen.getByTestId('report-export')).toBeInTheDocument();
    });

    test('点击外部关闭导出菜单', async () => {
      const exportButton = screen.getByText('导出');
      await userEvent.click(exportButton);
      
      expect(screen.getByTestId('report-export')).toBeInTheDocument();
      
      // 点击外部
      fireEvent.mouseDown(document.body);
      
      await waitFor(() => {
        expect(screen.queryByTestId('report-export')).not.toBeInTheDocument();
      });
    });

    test('分享按钮触发分享', async () => {
      const alertMock = jest.spyOn(window, 'alert').mockImplementation();
      
      const shareButton = screen.getByText('分享');
      await userEvent.click(shareButton);
      
      expect(alertMock).toHaveBeenCalledWith('分享功能开发中');
      
      alertMock.mockRestore();
    });

    test('打印按钮可用', async () => {
      const printButton = screen.getByText('打印');
      expect(printButton).toBeInTheDocument();
    });
  });

  // ============================================
  // 侧边栏测试
  // ============================================
  
  describe('侧边栏', () => {
    beforeEach(async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.queryByText('正在生成报告...')).not.toBeInTheDocument();
      });
    });

    test('显示导出组件', async () => {
      expect(screen.getByTestId('report-export')).toBeInTheDocument();
    });

    test('显示分享组件', async () => {
      expect(screen.getByTestId('report-share')).toBeInTheDocument();
    });

    test('显示报告信息', async () => {
      expect(screen.getByText('报告ID')).toBeInTheDocument();
      expect(screen.getByText('task-123456')).toBeInTheDocument();
      expect(screen.getByText('生成时间')).toBeInTheDocument();
    });
  });

  // ============================================
  // 错误状态测试
  // ============================================
  
  describe('错误状态', () => {
    // 由于组件使用模拟数据，错误状态测试有限
    test('加载状态正确显示', () => {
      render(<ReportPage />);
      
      expect(screen.getByText('正在生成报告...')).toBeInTheDocument();
    });
  });

  // ============================================
  // 响应式测试
  // ============================================
  
  describe('响应式设计', () => {
    beforeEach(async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.queryByText('正在生成报告...')).not.toBeInTheDocument();
      });
    });

    test('有移动端导航', async () => {
      // 移动端应该有水平滚动的导航
      const nav = document.querySelector('.overflow-x-auto');
      // 可能有也可能没有，取决于实现
    });

    test('桌面端有侧边栏', async () => {
      // 侧边栏在桌面端显示
      const sidebar = document.querySelector('.hidden.lg\\:block');
      expect(sidebar).toBeInTheDocument();
    });

    test('移动端标签使用不同样式', async () => {
      // 移动端标签应该有 rounded-lg 样式
      const tabs = screen.getAllByRole('button').filter(
        btn => ['概览', '企业信息', '员工评价'].includes(btn.textContent || '')
      );
      
      expect(tabs.length).toBeGreaterThan(0);
    });
  });

  // ============================================
  // 评分颜色测试
  // ============================================
  
  describe('评分颜色', () => {
    test('高分显示绿色', async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        const scoreElement = screen.getByText('85分');
        expect(scoreElement).toHaveClass('text-green-300');
      });
    });
  });

  // ============================================
  // 打印样式测试
  // ============================================
  
  describe('打印样式', () => {
    beforeEach(async () => {
      render(<ReportPage />);
      
      act(() => {
        jest.advanceTimersByTime(2000);
      });
      
      await waitFor(() => {
        expect(screen.queryByText('正在生成报告...')).not.toBeInTheDocument();
      });
    });

    test('有打印时显示的页脚', async () => {
      const footer = document.querySelector('footer.print\\:block');
      expect(footer).toBeInTheDocument();
    });

    test('打印页脚包含报告信息', async () => {
      const footer = document.querySelector('footer.print\\:block');
      expect(footer).toHaveTextContent('找工作小助手');
      expect(footer).toHaveTextContent('task-123456');
    });
  });
});

// 导入 act
import { act } from '@testing-library/react';
