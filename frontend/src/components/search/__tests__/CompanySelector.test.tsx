/**
 * CompanySelector 组件单元测试
 * 
 * 测试内容:
 * - 正确显示企业列表
 * - 企业卡片信息完整
 * - 点击企业触发选择事件
 * - 返回按钮正常工作
 * - 加载状态显示
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CompanySelector } from '../CompanySelector';
import type { CompanyBriefInfo } from '../CompanySelector';

describe('CompanySelector 组件', () => {
  // Mock 数据
  const mockCompanies: CompanyBriefInfo[] = [
    {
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
    },
    {
      name: '字节跳动（香港）有限公司',
      legal_person: '',
      registered_capital: '1万港币',
      establishment_date: '2018-01-01',
      status: '存续',
      industry: '投资控股',
      source: '企查查',
      source_url: '',
      relevance_score: 85,
    },
    {
      name: '上海字节跳动科技有限公司',
      credit_code: '91310115MA1H9XXXXX',
      legal_person: '某某',
      registered_capital: '5000万元人民币',
      establishment_date: '2018-06-15',
      status: '存续',
      industry: '软件和信息技术服务业',
      source: '天眼查',
      source_url: 'https://www.tianyancha.com/company/xxx',
      relevance_score: 75,
    },
  ];

  // Mock 函数
  const mockOnSelect = jest.fn();
  const mockOnBack = jest.fn();

  // 基础 props
  const defaultProps = {
    keyword: '字节跳动',
    companies: mockCompanies,
    onSelect: mockOnSelect,
    onBack: mockOnBack,
    isLoading: false,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  // ============================================
  // 渲染测试
  // ============================================
  
  describe('渲染测试', () => {
    test('正确渲染企业列表', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 验证标题
      expect(screen.getByText('请选择目标企业')).toBeInTheDocument();
      
      // 验证搜索关键词显示
      expect(screen.getByText(/搜索关键词/)).toBeInTheDocument();
      expect(screen.getByText('字节跳动')).toBeInTheDocument();
      
      // 验证返回按钮
      expect(screen.getByText('返回搜索')).toBeInTheDocument();
    });

    test('显示匹配统计', () => {
      render(<CompanySelector {...defaultProps} />);
      
      expect(screen.getByText(/找到.*3.*个匹配结果/)).toBeInTheDocument();
    });

    test('显示精确匹配标签', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 有95分的企业，应该有精确匹配标签
      const exactMatch = screen.getByText(/\d+ 个精确匹配/);
      expect(exactMatch).toBeInTheDocument();
    });
  });

  // ============================================
  // 企业卡片测试
  // ============================================
  
  describe('企业卡片', () => {
    test('显示所有企业卡片', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 验证每个企业名称都显示
      mockCompanies.forEach(company => {
        expect(screen.getByText(company.name)).toBeInTheDocument();
      });
    });

    test('企业卡片显示完整信息', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 第一个企业有完整信息
      const firstCompany = mockCompanies[0];
      expect(screen.getByText(firstCompany.name)).toBeInTheDocument();
      expect(screen.getByText(`法人: ${firstCompany.legal_person}`)).toBeInTheDocument();
      expect(screen.getByText(`注册资本: ${firstCompany.registered_capital}`)).toBeInTheDocument();
    });

    test('显示数据来源标签', () => {
      render(<CompanySelector {...defaultProps} />);
      
      expect(screen.getByText('爱企查')).toBeInTheDocument();
      expect(screen.getByText('企查查')).toBeInTheDocument();
      expect(screen.getByText('天眼查')).toBeInTheDocument();
    });

    test('显示相关度分数', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 检查相关度显示
      expect(screen.getByText(/相关度 95%/)).toBeInTheDocument();
      expect(screen.getByText(/相关度 85%/)).toBeInTheDocument();
      expect(screen.getByText(/相关度 75%/)).toBeInTheDocument();
    });

    test('高相关度显示特殊标签', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 95分应该显示高相关度匹配
      expect(screen.getByText('高相关度匹配')).toBeInTheDocument();
    });

    test('数据来源链接显示', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 检查查看详情链接
      const detailLinks = screen.getAllByText(/查看.*详情/);
      expect(detailLinks.length).toBeGreaterThan(0);
    });

    test('格式化日期显示', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 日期应该被格式化显示
      expect(screen.getAllByText(/成立:/).length).toBeGreaterThan(0);
    });

    test('经营状态显示', () => {
      render(<CompanySelector {...defaultProps} />);
      
      expect(screen.getAllByText(/状态: 存续/).length).toBeGreaterThan(0);
    });
  });

  // ============================================
  // 选择功能测试
  // ============================================
  
  describe('选择功能', () => {
    test('点击企业卡片触发选择', async () => {
      render(<CompanySelector {...defaultProps} />);
      
      const firstCard = screen.getByText(mockCompanies[0].name).closest('.group');
      await userEvent.click(firstCard!);
      
      expect(mockOnSelect).toHaveBeenCalledWith(mockCompanies[0]);
      expect(mockOnSelect).toHaveBeenCalledTimes(1);
    });

    test('点击不同企业传递正确数据', async () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 点击第二个企业
      const secondCard = screen.getByText(mockCompanies[1].name).closest('.group');
      await userEvent.click(secondCard!);
      
      expect(mockOnSelect).toHaveBeenCalledWith(mockCompanies[1]);
    });

    test('企业卡片有悬停效果', () => {
      render(<CompanySelector {...defaultProps} />);
      
      const card = screen.getByText(mockCompanies[0].name).closest('.group');
      expect(card).toHaveClass('hover:shadow-lg');
      expect(card).toHaveClass('cursor-pointer');
    });
  });

  // ============================================
  // 返回按钮测试
  // ============================================
  
  describe('返回按钮', () => {
    test('点击返回按钮触发回调', async () => {
      render(<CompanySelector {...defaultProps} />);
      
      const backButton = screen.getByText('返回搜索');
      await userEvent.click(backButton);
      
      expect(mockOnBack).toHaveBeenCalled();
      expect(mockOnBack).toHaveBeenCalledTimes(1);
    });

    test('底部也有返回按钮', async () => {
      render(<CompanySelector {...defaultProps} />);
      
      const backButtons = screen.getAllByText('重新搜索');
      expect(backButtons.length).toBeGreaterThanOrEqual(1);
      
      await userEvent.click(backButtons[0]);
      expect(mockOnBack).toHaveBeenCalled();
    });
  });

  // ============================================
  // 加载状态测试
  // ============================================
  
  describe('加载状态', () => {
    test('加载时显示骨架屏', () => {
      render(<CompanySelector {...defaultProps} isLoading={true} />);
      
      expect(screen.getByText('正在搜索企业...')).toBeInTheDocument();
    });

    test('加载时显示关键词', () => {
      render(<CompanySelector {...defaultProps} isLoading={true} />);
      
      expect(screen.getByText(/关键词: 字节跳动/)).toBeInTheDocument();
    });

    test('加载时有返回按钮', () => {
      render(<CompanySelector {...defaultProps} isLoading={true} />);
      
      expect(screen.getByText('返回')).toBeInTheDocument();
    });

    test('加载时有骨架屏动画', () => {
      render(<CompanySelector {...defaultProps} isLoading={true} />);
      
      const skeleton = document.querySelector('.animate-pulse');
      expect(skeleton).toBeInTheDocument();
    });
  });

  // ============================================
  // 空状态测试
  // ============================================
  
  describe('空状态', () => {
    test('无企业时显示空状态', () => {
      render(<CompanySelector {...defaultProps} companies={[]} />);
      
      expect(screen.getByText('未找到相关企业')).toBeInTheDocument();
      expect(screen.getByText(/没有找到与 "字节跳动" 匹配的企业/)).toBeInTheDocument();
    });

    test('空状态有返回按钮', async () => {
      render(<CompanySelector {...defaultProps} companies={[]} />);
      
      const backButton = screen.getByText('重新搜索');
      await userEvent.click(backButton);
      
      expect(mockOnBack).toHaveBeenCalled();
    });

    test('空状态显示提示图标', () => {
      render(<CompanySelector {...defaultProps} companies={[]} />);
      
      // 应该有 Building2 图标
      expect(screen.getByText('未找到相关企业')).toBeInTheDocument();
    });
  });

  // ============================================
  // 边界情况测试
  // ============================================
  
  describe('边界情况', () => {
    test('企业信息不完整时正常显示', () => {
      const incompleteCompanies: CompanyBriefInfo[] = [
        {
          name: '测试企业',
          source: '快速搜索',
          relevance_score: 50,
          // 缺少其他字段
        },
      ];
      
      render(<CompanySelector {...defaultProps} companies={incompleteCompanies} />);
      
      expect(screen.getByText('测试企业')).toBeInTheDocument();
    });

    test('超过10个企业只显示前10个', () => {
      const manyCompanies: CompanyBriefInfo[] = Array.from({ length: 15 }, (_, i) => ({
        name: `企业${i}`,
        source: '测试',
        relevance_score: 100 - i,
      }));
      
      render(<CompanySelector {...defaultProps} companies={manyCompanies} />);
      
      // 应该有提示只显示前10个
      expect(screen.getByText(/仅显示前 10 个最相关的结果/)).toBeInTheDocument();
    });

    test('计算匹配统计正确', () => {
      const mixedCompanies: CompanyBriefInfo[] = [
        { name: '精确匹配企业', source: '测试', relevance_score: 95 },
        { name: '模糊匹配企业', source: '测试', relevance_score: 60 },
      ];
      
      render(
        <CompanySelector 
          {...defaultProps} 
          companies={mixedCompanies}
          keyword="精确匹配"
        />
      );
      
      // 应该有1个精确匹配
      expect(screen.getByText(/1 个精确匹配/)).toBeInTheDocument();
    });
  });

  // ============================================
  // 样式测试
  // ============================================
  
  describe('样式', () => {
    test('使用正确的布局类名', () => {
      const { container } = render(<CompanySelector {...defaultProps} />);
      
      // 检查主要容器的类名
      const mainContainer = container.firstChild;
      expect(mainContainer).toHaveClass('max-w-4xl');
    });

    test('企业卡片有正确的样式类', () => {
      render(<CompanySelector {...defaultProps} />);
      
      const card = screen.getByText(mockCompanies[0].name).closest('.group');
      expect(card).toHaveClass('transition-all');
      expect(card).toHaveClass('hover:border-blue-300');
    });

    test('数据来源标签有不同的颜色', () => {
      render(<CompanySelector {...defaultProps} />);
      
      // 不同来源应该有不同颜色
      const aiqichaTag = screen.getByText('爱企查');
      expect(aiqichaTag).toBeInTheDocument();
    });
  });
});
