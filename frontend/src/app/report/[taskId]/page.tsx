'use client';

import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { 
  ArrowLeft, 
  Building2, 
  Users, 
  TrendingUp,
  FileText,
  MessageSquare,
  DollarSign,
  Briefcase,
  Newspaper,
  AlertTriangle,
  BarChart3,
  Download,
  Share2,
  Printer,
  Loader2,
  AlertCircle,
  RefreshCw
} from 'lucide-react';

// 导入类型
import { 
  type CompanyReport, 
  type ReportTab, 
  ReportLoadingState 
} from '@/types/report';

// 导入工具函数
import { getScoreColor, formatDate, printToPdf } from '@/lib/utils';

// 导入组件
import ScoreRing from '@/components/report/ScoreRing';
import CompanyOverview from '@/components/report/CompanyOverview';
import CompanyBasicInfo from '@/components/report/CompanyBasicInfo';
import CompanyReviews from '@/components/report/CompanyReviews';
import SalaryData from '@/components/report/SalaryData';
import JobOpenings from '@/components/report/JobOpenings';
import CompanyNews from '@/components/report/CompanyNews';
import RiskAlerts from '@/components/report/RiskAlerts';
import StockInfo from '@/components/report/StockInfo';
import ReportExport from '@/components/report/ReportExport';
import ReportShare from '@/components/report/ReportShare';

// 模拟数据 - 实际项目中应该从API获取
const mockReport: CompanyReport = {
  task_id: 'task-123456',
  company_name: '字节跳动',
  generated_at: new Date().toISOString(),
  
  basic_info: {
    name: '北京字节跳动科技有限公司',
    credit_code: '91110108MA003KXXXX',
    legal_person: '张利东',
    registered_capital: '1000万元人民币',
    establishment_date: '2012-03-09',
    status: '存续',
    company_type: '有限责任公司',
    industry: '软件和信息技术服务业',
    address: '北京市海淀区知春路甲48号',
    business_scope: '技术开发、技术推广、技术转让、技术咨询、技术服务；销售自行开发后的产品；计算机系统服务；基础软件服务；应用软件服务；软件开发；软件咨询；产品设计；模型设计；包装装潢设计；教育咨询（中介服务除外）；经济贸易咨询；文化咨询；体育咨询；公共关系服务；会议服务；工艺美术设计；电脑动画设计；企业策划、设计；设计、制作、代理、发布广告；市场调查；企业管理咨询；组织文化艺术交流活动（不含营业性演出）；文艺创作；承办展览展示活动；会议服务；影视策划；翻译服务；自然科学研究与试验发展；工程和技术研究与试验发展；农业科学研究与试验发展；医学研究与试验发展；数据处理（数据处理中的银行卡中心、PUE值在1.5以上的云计算数据中心除外）。',
    website: 'www.bytedance.com',
    scale: '10000+人',
    listing_status: '未上市',
  },
  
  overall_score: 85,
  dimension_scores: {
    company_stability: 88,
    salary_competitiveness: 90,
    work_environment: 82,
    career_growth: 85,
    work_life_balance: 70,
  },
  
  reviews: {
    overall_rating: 4.2,
    total_count: 3456,
    pros: ['薪资福利好', '技术氛围强', '成长空间大', '三餐免费', '有健身房', '期权激励'],
    cons: ['加班较多', '工作压力大', '竞争激烈', '大小周'],
    dimension_ratings: {
      work_environment: 4.0,
      salary_benefits: 4.5,
      career_growth: 4.3,
      work_life_balance: 3.5,
      management: 3.8,
      culture: 4.1,
    },
    sample_reviews: [
      {
        id: '1',
        source: '看准网',
        rating: 4.5,
        position: '后端开发',
        content: '技术氛围很好，能接触到很多前沿技术。薪资在行业内比较有竞争力，但是工作压力确实比较大，需要适应快节奏。',
        date: '2024-01-15',
        helpful_count: 128,
      },
      {
        id: '2',
        source: '脉脉',
        rating: 4.0,
        position: '产品经理',
        content: '公司发展很快，产品迭代速度快。同事都很优秀，能学到很多东西。缺点是加班比较多，工作生活平衡需要改善。',
        date: '2024-01-10',
        helpful_count: 86,
      },
      {
        id: '3',
        source: 'Boss直聘',
        rating: 4.8,
        position: '算法工程师',
        content: 'AI方向的技术积累很深厚，数据资源丰富。期权激励体系完善，适合长期发展。',
        date: '2024-01-05',
        helpful_count: 65,
      },
    ],
  },
  
  salary_data: {
    average_monthly: 35000,
    median_monthly: 32000,
    range: { min: 15000, max: 80000 },
    sample_count: 1234,
    by_position: [
      { position: '后端开发', average_monthly: 45000, sample_count: 234 },
      { position: '前端开发', average_monthly: 38000, sample_count: 189 },
      { position: '产品经理', average_monthly: 42000, sample_count: 156 },
      { position: '测试工程师', average_monthly: 28000, sample_count: 123 },
      { position: '算法工程师', average_monthly: 55000, sample_count: 98 },
      { position: '数据分析', average_monthly: 35000, sample_count: 87 },
      { position: '运营', average_monthly: 22000, sample_count: 76 },
      { position: '销售', average_monthly: 25000, sample_count: 65 },
    ],
    trend: [
      { month: '2023-02', value: 32000 },
      { month: '2023-03', value: 32500 },
      { month: '2023-04', value: 33000 },
      { month: '2023-05', value: 32800 },
      { month: '2023-06', value: 33500 },
      { month: '2023-07', value: 34000 },
      { month: '2023-08', value: 34500 },
      { month: '2023-09', value: 34200 },
      { month: '2023-10', value: 35000 },
      { month: '2023-11', value: 35500 },
      { month: '2023-12', value: 36000 },
      { month: '2024-01', value: 35000 },
    ],
  },
  
  job_openings: {
    total_count: 2458,
    categories: [
      { name: '研发', count: 1200 },
      { name: '产品', count: 350 },
      { name: '运营', count: 280 },
      { name: '设计', count: 150 },
      { name: '销售', count: 200 },
      { name: '职能', count: 150 },
    ],
    positions: [
      {
        id: '1',
        title: '高级后端开发工程师',
        salary_range: { min: 40000, max: 70000 },
        location: '北京',
        experience_requirement: '3-5年',
        education_requirement: '本科及以上',
        source: 'Boss直聘',
        source_url: 'https://www.zhipin.com/job_detail/xxx',
        publish_date: '2024-01-20',
      },
      {
        id: '2',
        title: '产品经理',
        salary_range: { min: 35000, max: 60000 },
        location: '北京/上海',
        experience_requirement: '3-5年',
        education_requirement: '本科及以上',
        source: '拉勾',
        source_url: 'https://www.lagou.com/jobs/xxx',
        publish_date: '2024-01-19',
      },
      {
        id: '3',
        title: '算法工程师',
        salary_range: { min: 50000, max: 90000 },
        location: '北京',
        experience_requirement: '3-5年',
        education_requirement: '硕士及以上',
        source: 'Boss直聘',
        source_url: 'https://www.zhipin.com/job_detail/xxx',
        publish_date: '2024-01-18',
      },
      {
        id: '4',
        title: '前端开发工程师',
        salary_range: { min: 30000, max: 55000 },
        location: '上海',
        experience_requirement: '2-4年',
        education_requirement: '本科及以上',
        source: '拉勾',
        source_url: 'https://www.lagou.com/jobs/xxx',
        publish_date: '2024-01-17',
      },
      {
        id: '5',
        title: '测试开发工程师',
        salary_range: { min: 25000, max: 45000 },
        location: '北京',
        experience_requirement: '2-4年',
        education_requirement: '本科及以上',
        source: 'Boss直聘',
        source_url: 'https://www.zhipin.com/job_detail/xxx',
        publish_date: '2024-01-16',
      },
    ],
  },
  
  news_sentiment: {
    positive: 45,
    neutral: 38,
    negative: 17,
  },
  recent_news: [
    {
      id: '1',
      title: '字节跳动发布2023年业绩报告，营收实现稳步增长',
      source: '新浪财经',
      date: '2024-01-20',
      sentiment: 'positive',
      summary: '字节跳动公布2023年全年业绩，营收达到xxx亿元，同比增长xx%，主要业务板块表现良好。',
    },
    {
      id: '2',
      title: '字节跳动AI大模型最新进展：性能提升显著',
      source: '36氪',
      date: '2024-01-18',
      sentiment: 'positive',
      summary: '字节跳动在AI领域持续投入，大模型能力不断提升，已在多个业务场景落地应用。',
    },
    {
      id: '3',
      title: '字节跳动调整组织架构，优化业务线配置',
      source: 'TechWeb',
      date: '2024-01-15',
      sentiment: 'neutral',
      summary: '公司宣布进行新一轮组织架构调整，旨在提升运营效率，优化资源配置。',
    },
    {
      id: '4',
      title: '网传字节跳动裁员，公司回应称正常业务调整',
      source: '凤凰网科技',
      date: '2024-01-12',
      sentiment: 'negative',
      summary: '有媒体报道字节跳动进行裁员，公司回应称属于正常业务调整，比例在合理范围内。',
    },
  ],
  
  risk_assessment: {
    level: 'medium',
    legal_cases: [
      {
        id: '1',
        case_type: '劳动争议',
        role: 'defendant',
        date: '2023-08-15',
        description: '员工劳动合同纠纷，涉及加班费用支付问题',
      },
      {
        id: '2',
        case_type: '知识产权',
        role: 'plaintiff',
        date: '2023-06-20',
        description: '起诉竞争对手侵犯商业秘密',
      },
    ],
    operational_risks: [
      {
        type: '法人变更记录',
        description: '2023年8月发生法定代表人变更',
        date: '2023-08-10',
        severity: 'medium',
      },
      {
        type: '股东变更记录',
        description: '2023年5月发生股权结构调整',
        date: '2023-05-15',
        severity: 'low',
      },
    ],
    negative_news: [
      {
        id: '1',
        title: '关于裁员传闻的讨论',
        source: '社交媒体',
        date: '2024-01-12',
        sentiment: 'negative',
        summary: '网络上有关于公司裁员的讨论，引发关注',
      },
      {
        id: '2',
        title: '关于加班文化的讨论',
        source: '脉脉',
        date: '2023-11-20',
        sentiment: 'negative',
        summary: '员工在社交平台讨论工作强度和加班情况',
      },
    ],
  },
  
  ai_summary: '字节跳动是一家技术驱动的互联网公司，在短视频、信息流等领域具有领先地位。公司薪资待遇在行业内具有较强竞争力，技术氛围良好，成长空间大。但需要注意工作强度较大，加班文化相对普遍。整体而言，适合追求技术成长和薪资回报的求职者，建议关注具体团队的工作节奏和文化匹配度。',
};

// 导航标签配置
const tabs: { id: ReportTab; label: string; icon: React.ElementType }[] = [
  { id: 'overview', label: '概览', icon: FileText },
  { id: 'basic-info', label: '企业信息', icon: Building2 },
  { id: 'reviews', label: '员工评价', icon: MessageSquare },
  { id: 'salary', label: '薪资数据', icon: DollarSign },
  { id: 'jobs', label: '在招岗位', icon: Briefcase },
  { id: 'news', label: '新闻舆论', icon: Newspaper },
  { id: 'risks', label: '风险提示', icon: AlertTriangle },
];

export default function ReportPage() {
  const params = useParams();
  const taskId = params.taskId as string;
  
  const [report, setReport] = useState<CompanyReport | null>(null);
  const [loadingState, setLoadingState] = useState<ReportLoadingState>('loading');
  const [activeTab, setActiveTab] = useState<ReportTab>('overview');
  const [showExportMenu, setShowExportMenu] = useState(false);
  
  const contentRef = useRef<HTMLDivElement>(null);
  const tabRefs = useRef<Record<string, HTMLElement | null>>({});
  
  // 模拟加载报告数据
  useEffect(() => {
    const loadReport = async () => {
      try {
        // 模拟API请求延迟
        await new Promise(resolve => setTimeout(resolve, 1500));
        
        // 实际项目中这里应该是真实API调用
        // const response = await fetch(`/api/v1/company/search/${taskId}`);
        // const data = await response.json();
        
        setReport(mockReport);
        setLoadingState('success');
      } catch (error) {
        console.error('加载报告失败:', error);
        setLoadingState('error');
      }
    };
    
    loadReport();
  }, [taskId]);
  
  // 处理标签切换
  const handleTabClick = (tabId: ReportTab) => {
    setActiveTab(tabId);
    
    // 滚动到对应内容区域
    const element = tabRefs.current[tabId];
    if (element) {
      const offsetTop = element.offsetTop - 120; // 考虑头部高度
      window.scrollTo({
        top: offsetTop,
        behavior: 'smooth',
      });
    }
  };
  
  // 监听滚动，更新当前标签
  useEffect(() => {
    const handleScroll = () => {
      const scrollPosition = window.scrollY + 150;
      
      for (const tab of tabs) {
        const element = tabRefs.current[tab.id];
        if (element) {
          const { offsetTop, offsetHeight } = element;
          if (scrollPosition >= offsetTop && scrollPosition < offsetTop + offsetHeight) {
            setActiveTab(tab.id);
            break;
          }
        }
      }
    };
    
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);
  
  // 加载中状态
  if (loadingState === 'loading') {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-12 h-12 text-blue-500 animate-spin mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">正在生成报告...</h2>
          <p className="text-gray-500">AI正在分析企业数据，请稍候</p>
        </div>
      </div>
    );
  }
  
  // 错误状态
  if (loadingState === 'error' || !report) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center max-w-md mx-auto px-4">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">报告加载失败</h2>
          <p className="text-gray-500 mb-6">无法加载企业报告，请检查报告ID是否正确</p>
          <div className="flex gap-3 justify-center">
            <button 
              onClick={() => window.location.reload()}
              className="flex items-center gap-2 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              重试
            </button>
            <Link 
              href="/"
              className="px-4 py-2 text-gray-600 hover:text-gray-900 transition-colors"
            >
              返回首页
            </Link>
          </div>
        </div>
      </div>
    );
  }
  
  const { basic_info, overall_score } = report;
  
  return (
    <div className="min-h-screen bg-gray-50">
      {/* 头部区域 */}
      <header className="sticky top-0 z-40 bg-white shadow-sm safe-area-top">
        {/* 顶部导航 */}
        <div className="border-b border-gray-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <div className="flex items-center gap-4">
                <Link 
                  href="/"
                  className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition-colors"
                >
                  <ArrowLeft className="w-5 h-5" />
                  <span className="hidden sm:inline">返回</span>
                </Link>
                <div className="h-6 w-px bg-gray-200 hidden sm:block" />
                <h1 className="font-semibold text-gray-900 truncate max-w-[200px] sm:max-w-md">
                  {basic_info.name}
                </h1>
              </div>
              
              <div className="flex items-center gap-2">
                {/* 导出按钮 */}
                <div className="relative">
                  <button
                    onClick={() => setShowExportMenu(!showExportMenu)}
                    className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    <span className="hidden sm:inline text-sm">导出</span>
                  </button>
                  
                  {showExportMenu && (
                    <>
                      <div 
                        className="fixed inset-0 z-40"
                        onClick={() => setShowExportMenu(false)}
                      />
                      <div className="absolute right-0 mt-2 w-64 bg-white rounded-xl shadow-lg border border-gray-100 z-50 p-4">
                        <ReportExport report={report} />
                      </div>
                    </>
                  )}
                </div>
                
                {/* 分享按钮 */}
                <button
                  onClick={() => alert('分享功能开发中')}
                  className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <Share2 className="w-4 h-4" />
                  <span className="hidden sm:inline text-sm">分享</span>
                </button>
                
                {/* 打印按钮 */}
                <button
                  onClick={printToPdf}
                  className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <Printer className="w-4 h-4" />
                  <span className="hidden sm:inline text-sm">打印</span>
                </button>
              </div>
            </div>
          </div>
        </div>
        
        {/* 企业信息和评分 */}
        <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white">
          <div className="max-w-7xl mx-auto px-3 sm:px-4 lg:px-8 py-4 sm:py-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
              <div className="flex items-center gap-3 sm:gap-4">
                {/* Logo */}
                <div className="w-12 h-12 sm:w-16 sm:h-16 bg-white/20 rounded-lg sm:rounded-xl flex items-center justify-center text-xl sm:text-2xl font-bold backdrop-blur-sm flex-shrink-0">
                  {basic_info.name.charAt(0)}
                </div>
                
                {/* 企业信息 */}
                <div className="min-w-0 flex-1">
                  <h2 className="text-lg sm:text-2xl font-bold truncate">{basic_info.name}</h2>
                  <div className="flex flex-wrap items-center gap-1.5 sm:gap-3 mt-1 text-xs sm:text-sm text-blue-100">
                    {basic_info.industry && (
                      <span className="truncate max-w-[100px] sm:max-w-none">{basic_info.industry}</span>
                    )}
                    <span className="hidden sm:inline">•</span>
                    <span>{basic_info.status}</span>
                    {basic_info.scale && (
                      <>
                        <span className="hidden sm:inline">•</span>
                        <span className="hidden sm:inline">{basic_info.scale}</span>
                      </>
                    )}
                  </div>
                </div>
              </div>
              
              {/* 评分 */}
              <div className="flex items-center gap-3 sm:gap-4 bg-white/10 backdrop-blur-sm rounded-lg sm:rounded-xl p-3 sm:p-4 self-start sm:self-center">
                <div>
                  <div className="text-xs sm:text-sm text-blue-100 mb-0.5 sm:mb-1">综合评分</div>
                  <div className={`text-xl sm:text-3xl font-bold ${
                    overall_score >= 80 ? 'text-green-300' : 
                    overall_score >= 60 ? 'text-yellow-300' : 'text-red-300'
                  }`}>
                    {overall_score}分
                  </div>
                </div>
                <ScoreRing score={overall_score} size="sm" showLabel={false} className="sm:hidden" />
                <ScoreRing score={overall_score} size="md" showLabel={false} className="hidden sm:block" />
              </div>
            </div>
          </div>
        </div>
        
        {/* 导航标签 - 桌面端 */}
        <div className="hidden md:block bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <nav className="flex gap-1">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                return (
                  <button
                    key={tab.id}
                    onClick={() => handleTabClick(tab.id)}
                    className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                      activeTab === tab.id
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900 hover:border-gray-300'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    {tab.label}
                  </button>
                );
              })}
            </nav>
          </div>
        </div>
        
        {/* 导航标签 - 移动端 */}
        <div className="md:hidden bg-white border-b border-gray-200 overflow-x-auto sticky top-[60px] z-30">
          <div className="flex gap-1 px-3 py-2 min-w-max">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => handleTabClick(tab.id)}
                  className={`flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-lg transition-colors whitespace-nowrap ${
                    activeTab === tab.id
                      ? 'bg-blue-50 text-blue-600'
                      : 'text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>
      </header>
      
      {/* 主内容区域 */}
      <main className="max-w-7xl mx-auto px-3 sm:px-4 lg:px-8 py-4 sm:py-8">
        <div className="flex flex-col lg:flex-row gap-4 sm:gap-8">
          {/* 左侧内容 */}
          <div className="flex-1" ref={contentRef}>
            {/* 概览 */}
            <section 
              ref={(el) => { tabRefs.current['overview'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <CompanyOverview report={report} />
            </section>
            
            {/* 企业信息 */}
            <section 
              ref={(el) => { tabRefs.current['basic-info'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <div className="flex items-center gap-2 mb-4 sm:mb-6">
                <Building2 className="w-5 h-5 text-blue-500" />
                <h2 className="text-lg sm:text-xl font-bold text-gray-900">企业信息</h2>
              </div>
              <CompanyBasicInfo basicInfo={report.basic_info} />
            </section>
            
            {/* 员工评价 */}
            <section 
              ref={(el) => { tabRefs.current['reviews'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <div className="flex items-center gap-2 mb-4 sm:mb-6">
                <MessageSquare className="w-5 h-5 text-blue-500" />
                <h2 className="text-lg sm:text-xl font-bold text-gray-900">员工评价</h2>
              </div>
              <CompanyReviews reviews={report.reviews} />
            </section>
            
            {/* 薪资数据 */}
            <section 
              ref={(el) => { tabRefs.current['salary'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <div className="flex items-center gap-2 mb-4 sm:mb-6">
                <DollarSign className="w-5 h-5 text-blue-500" />
                <h2 className="text-lg sm:text-xl font-bold text-gray-900">薪资数据</h2>
              </div>
              <SalaryData salaryData={report.salary_data} />
            </section>
            
            {/* 在招岗位 */}
            <section 
              ref={(el) => { tabRefs.current['jobs'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <div className="flex items-center gap-2 mb-4 sm:mb-6">
                <Briefcase className="w-5 h-5 text-blue-500" />
                <h2 className="text-lg sm:text-xl font-bold text-gray-900">在招岗位</h2>
              </div>
              <JobOpenings jobData={report.job_openings} />
            </section>
            
            {/* 新闻舆论 */}
            <section 
              ref={(el) => { tabRefs.current['news'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <div className="flex items-center gap-2 mb-4 sm:mb-6">
                <Newspaper className="w-5 h-5 text-blue-500" />
                <h2 className="text-lg sm:text-xl font-bold text-gray-900">新闻舆论</h2>
              </div>
              <CompanyNews 
                sentiment={report.news_sentiment} 
                news={report.recent_news} 
              />
            </section>
            
            {/* 风险提示 */}
            <section 
              ref={(el) => { tabRefs.current['risks'] = el; }}
              className="mb-8 sm:mb-12"
            >
              <div className="flex items-center gap-2 mb-4 sm:mb-6">
                <AlertTriangle className="w-5 h-5 text-blue-500" />
                <h2 className="text-lg sm:text-xl font-bold text-gray-900">风险提示</h2>
              </div>
              <RiskAlerts riskData={report.risk_assessment} />
            </section>
            
            {/* 股价信息(仅上市公司) */}
            {report.stock_info && (
              <section 
                ref={(el) => { tabRefs.current['stock'] = el; }}
                className="mb-12"
              >
                <div className="flex items-center gap-2 mb-6">
                  <BarChart3 className="w-5 h-5 text-blue-500" />
                  <h2 className="text-xl font-bold text-gray-900">股价信息</h2>
                </div>
                <StockInfo stockData={report.stock_info} />
              </section>
            )}
          </div>
          
          {/* 右侧边栏 - 桌面端显示 */}
          <aside className="hidden lg:block w-80 flex-shrink-0">
            <div className="sticky top-40 space-y-6">
              {/* 导出和分享卡片 */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <ReportExport report={report} />
              </div>
              
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <ReportShare taskId={taskId} companyName={report.company_name} />
              </div>
              
              {/* 报告信息 */}
              <div className="bg-gray-50 rounded-xl p-4 text-sm text-gray-500">
                <div className="flex justify-between mb-2">
                  <span>报告ID</span>
                  <span className="font-mono">{taskId}</span>
                </div>
                <div className="flex justify-between">
                  <span>生成时间</span>
                  <span>{formatDate(report.generated_at)}</span>
                </div>
              </div>
            </div>
          </aside>
        </div>
      </main>
      
      {/* 底部 - 打印时显示 */}
      <footer className="hidden print:block py-8 border-t border-gray-200 mt-12">
        <div className="max-w-7xl mx-auto px-4 text-center text-sm text-gray-500">
          <p>本报告由 找工作小助手 自动生成</p>
          <p>报告ID: {taskId} | 生成时间: {formatDate(report.generated_at)}</p>
        </div>
      </footer>
    </div>
  );
}
