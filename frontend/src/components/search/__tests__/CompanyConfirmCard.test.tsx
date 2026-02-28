/**
 * CompanyConfirmCard 组件单元测试
 * 
 * 测试内容:
 * - 确认卡片显示
 * - 企业信息展示
 * - 开始调研按钮
 * - 返回按钮
 * - 调研维度预览
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CompanyConfirmCard } from '../CompanyConfirmCard';
import type { CompanyBriefInfo } from '../CompanySelector';

describe('CompanyConfirmCard 组件', () => {
  // Mock 企业数据
  const mockCompany: CompanyBriefInfo = {
    name: '北京字节跳动科技有限公司',
    credit_code: '91110108MA003KXXXX',
    legal_person: '张利东',
    registered_capital: '1000万元人民币',
    establishment_date: '2012-03-09',
    status: '存续',
    industry: '软件和信息技术服务业',
    source: '爱企查',
    source_url: 'https://aiqicha.baidu.com/company/xxx',
    relevance_score: 95,
  };

  // Mock 函数
  const mockOnConfirm = jest.fn();
  const mockOnBack = jest.fn();

  // 基础 props
  const defaultProps = {
    company: mockCompany,
    onConfirm: mockOnConfirm,
    onBack: mockOnBack,
    isLoading: false,
    estimatedTime: 45,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  // ============================================
  // 渲染测试
  // ============================================
  
  describe('渲染测试', () => {
    test('正确渲染确认卡片', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 验证标题
      expect(screen.getByText('确认调研目标')).toBeInTheDocument();
      expect(screen.getByText('请确认以下企业信息，AI 将基于此开展深度调研')).toBeInTheDocument();
      
      // 验证步骤指示器
      expect(screen.getByText('步骤 2/3: 确认目标企业')).toBeInTheDocument();
    });

    test('显示企业名称', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText(mockCompany.name)).toBeInTheDocument();
    });

    test('显示确认图标', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 应该有 CheckCircle2 图标区域
      const iconContainer = screen.getByText('确认调研目标').previousElementSibling;
      expect(iconContainer).toBeInTheDocument();
    });

    test('返回按钮显示正确', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText('返回列表')).toBeInTheDocument();
    });
  });

  // ============================================
  // 企业信息展示测试
  // ============================================
  
  describe('企业信息展示', () => {
    test('显示完整企业信息', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 验证所有信息字段
      expect(screen.getByText(mockCompany.name)).toBeInTheDocument();
      expect(screen.getByText(`法人: ${mockCompany.legal_person}`)).toBeInTheDocument();
      expect(screen.getByText(`注册资本: ${mockCompany.registered_capital}`)).toBeInTheDocument();
      expect(screen.getByText(`行业: ${mockCompany.industry}`)).toBeInTheDocument();
      expect(screen.getByText(mockCompany.credit_code!)).toBeInTheDocument();
    });

    test('显示数据来源', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText(/数据来源: 爱企查/)).toBeInTheDocument();
    });

    test('高相关度显示特殊标签', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText('高相关度匹配')).toBeInTheDocument();
    });

    test('显示相关度进度条', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText('匹配相关度')).toBeInTheDocument();
      expect(screen.getByText('95%')).toBeInTheDocument();
    });

    test('经营状态显示为绿色', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const statusElement = screen.getByText('存续');
      expect(statusElement).toHaveClass('text-green-600');
    });

    test('显示外部链接', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const link = screen.getByText(/查看.*详情/);
      expect(link).toBeInTheDocument();
      expect(link).toHaveAttribute('href', mockCompany.source_url);
      expect(link).toHaveAttribute('target', '_blank');
    });

    test('日期格式化显示', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 日期应该被格式化
      expect(screen.getByText(/成立日期/)).toBeInTheDocument();
    });
  });

  // ============================================
  // 调研维度预览测试
  // ============================================
  
  describe('调研维度预览', () => {
    test('显示调研内容预览标题', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText('调研内容预览')).toBeInTheDocument();
    });

    test('显示所有调研维度', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const dimensions = ['基本信息', '风险信息', '经营状况', '员工评价'];
      dimensions.forEach(dim => {
        expect(screen.getByText(dim)).toBeInTheDocument();
      });
    });

    test('每个维度有描述', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText('工商注册、股权结构、法人代表')).toBeInTheDocument();
      expect(screen.getByText('法律诉讼、经营异常、失信信息')).toBeInTheDocument();
    });

    test('每个维度有图标', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 应该有图标容器
      const dimensionCards = screen.getAllByText(/工商注册|法律诉讼|财务数据|工作体验/);
      expect(dimensionCards.length).toBeGreaterThan(0);
    });
  });

  // ============================================
  // 按钮功能测试
  // ============================================
  
  describe('按钮功能', () => {
    test('点击开始调研按钮触发确认', async () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const confirmButton = screen.getByText('开始深度调研');
      await userEvent.click(confirmButton);
      
      expect(mockOnConfirm).toHaveBeenCalled();
      expect(mockOnConfirm).toHaveBeenCalledTimes(1);
    });

    test('点击返回按钮触发返回', async () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const backButton = screen.getByText('返回列表');
      await userEvent.click(backButton);
      
      expect(mockOnBack).toHaveBeenCalled();
      expect(mockOnBack).toHaveBeenCalledTimes(1);
    });

    test('底部返回按钮也触发返回', async () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const backButtons = screen.getAllByText('重新选择');
      await userEvent.click(backButtons[0]);
      
      expect(mockOnBack).toHaveBeenCalled();
    });

    test('加载时禁用按钮', () => {
      render(<CompanyConfirmCard {...defaultProps} isLoading={true} />);
      
      const confirmButton = screen.getByText('正在启动...');
      expect(confirmButton).toBeDisabled();
    });

    test('加载时显示加载文本', () => {
      render(<CompanyConfirmCard {...defaultProps} isLoading={true} />);
      
      expect(screen.getByText('正在启动...')).toBeInTheDocument();
    });

    test('加载时返回按钮也禁用', () => {
      render(<CompanyConfirmCard {...defaultProps} isLoading={true} />);
      
      const backButtons = screen.getAllByText(/重新选择|返回/);
      backButtons.forEach(button => {
        expect(button.closest('button')).toBeDisabled();
      });
    });
  });

  // ============================================
  // 预计时间测试
  // ============================================
  
  describe('预计时间', () => {
    test('显示预计调研时长', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText(/预计调研时长:/)).toBeInTheDocument();
      expect(screen.getByText(/\d+-\d+ 秒/)).toBeInTheDocument();
    });

    test('根据数据完整度计算时间', () => {
      // 完整数据的企业
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 有信用代码、法人、注册资本，基础时间应该是 30 + 5*3 = 45
      expect(screen.getByText(/45-60 秒/)).toBeInTheDocument();
    });

    test('AI智能分析提示', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByText('AI 智能分析')).toBeInTheDocument();
    });

    test('时钟图标显示', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      // 应该有时钟图标
      expect(screen.getByText(/预计调研时长/)).toBeInTheDocument();
    });
  });

  // ============================================
  // 边界情况测试
  // ============================================
  
  describe('边界情况', () => {
    test('企业信息不完整时正常显示', () => {
      const incompleteCompany: CompanyBriefInfo = {
        name: '测试企业',
        source: '快速搜索',
        relevance_score: 60,
        // 缺少其他字段
      };
      
      render(
        <CompanyConfirmCard 
          {...defaultProps} 
          company={incompleteCompany}
        />
      );
      
      expect(screen.getByText('测试企业')).toBeInTheDocument();
    });

    test('低相关度不显示高相关度标签', () => {
      const lowRelevanceCompany = {
        ...mockCompany,
        relevance_score: 80,
      };
      
      render(
        <CompanyConfirmCard 
          {...defaultProps} 
          company={lowRelevanceCompany}
        />
      );
      
      expect(screen.queryByText('高相关度匹配')).not.toBeInTheDocument();
    });

    test('无外部链接时不显示链接', () => {
      const noLinkCompany = {
        ...mockCompany,
        source_url: '',
      };
      
      render(
        <CompanyConfirmCard 
          {...defaultProps} 
          company={noLinkCompany}
        />
      );
      
      expect(screen.queryByText(/查看.*详情/)).not.toBeInTheDocument();
    });

    test('自定义预计时间', () => {
      render(<CompanyConfirmCard {...defaultProps} estimatedTime={60} />);
      
      // 应该使用自定义时间
      expect(screen.getByText(/\d+-\d+ 秒/)).toBeInTheDocument();
    });
  });

  // ============================================
  // 样式测试
  // ============================================
  
  describe('样式', () => {
    test('使用正确的卡片样式', () => {
      const { container } = render(<CompanyConfirmCard {...defaultProps} />);
      
      // 企业信息卡片应该有边框
      const companyCard = screen.getByText(mockCompany.name).closest('.border-2');
      expect(companyCard).toHaveClass('border-blue-100');
    });

    test('数据来源标签有不同的样式', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const sourceTag = screen.getByText(/数据来源: 爱企查/);
      expect(sourceTag).toHaveClass('rounded-full');
    });

    test('维度卡片有悬停效果', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const dimensionCards = screen.getAllByText(/工商注册|法律诉讼/)[0].closest('.flex');
      expect(dimensionCards).toHaveClass('hover:border-gray-200');
    });

    test('使用渐变背景', () => {
      const { container } = render(<CompanyConfirmCard {...defaultProps} />);
      
      // 应该有渐变背景的元素
      const gradientElement = container.querySelector('.bg-gradient-to-r');
      expect(gradientElement).toBeInTheDocument();
    });
  });

  // ============================================
  // 无障碍测试
  // ============================================
  
  describe('无障碍', () => {
    test('按钮有明确的文本', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      expect(screen.getByRole('button', { name: /开始深度调研/ })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /返回列表/ })).toBeInTheDocument();
    });

    test('外部链接有正确的属性', () => {
      render(<CompanyConfirmCard {...defaultProps} />);
      
      const link = screen.getByText(/查看.*详情/);
      expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    });

    test('加载状态有正确的 aria 属性', () => {
      render(<CompanyConfirmCard {...defaultProps} isLoading={true} />);
      
      // 加载按钮应该禁用
      const button = screen.getByRole('button', { name: /正在启动/ });
      expect(button).toBeDisabled();
    });
  });
});
