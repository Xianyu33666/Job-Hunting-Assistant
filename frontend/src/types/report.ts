/**
 * 企业调研报告类型定义
 */

// 薪资范围
export interface SalaryRange {
  min: number;
  max: number;
}

// 岗位薪资
export interface PositionSalary {
  position: string;
  average_monthly: number;
  sample_count: number;
}

// 月度数据点
export interface MonthlyDataPoint {
  month: string;
  value: number;
}

// 图表数据点
export interface ChartDataPoint {
  date: string;
  value: number;
  volume?: number;
}

// 评价项
export interface ReviewItem {
  id: string;
  source: string;
  rating: number;
  position?: string;
  content: string;
  date: string;
  helpful_count?: number;
}

// 岗位分类
export interface JobCategory {
  name: string;
  count: number;
}

// 岗位信息
export interface JobPosition {
  id: string;
  title: string;
  salary_range: SalaryRange;
  location: string;
  experience_requirement: string;
  education_requirement: string;
  source: string;
  source_url: string;
  publish_date?: string;
}

// 新闻项
export interface NewsItem {
  id: string;
  title: string;
  source: string;
  date: string;
  sentiment: 'positive' | 'neutral' | 'negative';
  url?: string;
  summary?: string;
}

// 法律案件
export interface LegalCase {
  id: string;
  case_type: string;
  case_no?: string;
  role: 'plaintiff' | 'defendant';
  date?: string;
  description?: string;
}

// 风险项
export interface RiskItem {
  type: string;
  description: string;
  date?: string;
  severity: 'low' | 'medium' | 'high';
}

// 企业基本信息
export interface BasicInfo {
  name: string;
  credit_code?: string;
  legal_person?: string;
  registered_capital?: string;
  establishment_date?: string;
  status: string;
  company_type?: string;
  industry?: string;
  address?: string;
  business_scope?: string;
  website?: string;
  logo_url?: string;
  scale?: string;
  listing_status?: '未上市' | '上市' | '新三板';
}

// 维度评分
export interface DimensionScores {
  company_stability: number;  // 企业稳定性
  salary_competitiveness: number;  // 薪资竞争力
  work_environment: number;  // 工作环境
  career_growth: number;  // 职业发展
  work_life_balance: number;  // 工作生活平衡
}

// 员工评价汇总
export interface ReviewsData {
  overall_rating: number;
  total_count: number;
  pros: string[];
  cons: string[];
  dimension_ratings: Record<string, number>;
  sample_reviews: ReviewItem[];
}

// 薪资数据
export interface SalaryData {
  average_monthly: number;
  median_monthly: number;
  range: SalaryRange;
  sample_count: number;
  by_position: PositionSalary[];
  trend: MonthlyDataPoint[];
}

// 在招岗位
export interface JobOpeningsData {
  total_count: number;
  categories: JobCategory[];
  positions: JobPosition[];
}

// 新闻舆论
export interface NewsSentiment {
  positive: number;
  neutral: number;
  negative: number;
}

// 风险评估
export interface RiskAssessment {
  level: 'low' | 'medium' | 'high';
  legal_cases?: LegalCase[];
  operational_risks?: RiskItem[];
  negative_news?: NewsItem[];
}

// 股价信息
export interface StockInfo {
  symbol: string;
  current_price: number;
  change_percent: number;
  market_cap?: number;
  chart_data?: ChartDataPoint[];
  pe_ratio?: number;
  pb_ratio?: number;
}

// 下载链接
export interface DownloadUrls {
  pdf?: string;
  markdown?: string;
  json?: string;
}

// 企业报告完整数据结构
export interface CompanyReport {
  task_id: string;
  company_name: string;
  generated_at: string;
  
  // 基本信息
  basic_info: BasicInfo;
  
  // 评分
  overall_score: number;
  dimension_scores: DimensionScores;
  
  // 员工评价
  reviews: ReviewsData;
  
  // 薪资数据
  salary_data: SalaryData;
  
  // 在招岗位
  job_openings: JobOpeningsData;
  
  // 新闻舆论
  news_sentiment: NewsSentiment;
  recent_news: NewsItem[];
  
  // 风险提示
  risk_assessment: RiskAssessment;
  
  // 股价信息(上市公司)
  stock_info?: StockInfo;
  
  // AI总结
  ai_summary: string;
  
  // 下载链接
  download_urls?: DownloadUrls;
}

// 报告加载状态
export type ReportLoadingState = 'loading' | 'success' | 'error' | 'not_found';

// 导航标签类型
export type ReportTab = 
  | 'overview' 
  | 'basic-info' 
  | 'reviews' 
  | 'salary' 
  | 'jobs' 
  | 'news' 
  | 'risks' 
  | 'stock';

// 导出格式
export type ExportFormat = 'pdf' | 'markdown' | 'json';

// API响应类型
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

// ============================================
// 预览页面专用类型
// ============================================

// 评分等级
export type ScoreLevel = 'excellent' | 'good' | 'medium' | 'poor';

// 薪资等级
export type SalaryLevel = 'high' | 'medium' | 'low';

// 舆情等级
export type SentimentLevel = 'positive' | 'neutral' | 'negative';

// 报告预览 - 核心摘要
export interface ReportSummary {
  score: number;
  scoreLevel: ScoreLevel;
  salary: {
    average: number;
    range: string;
    level: SalaryLevel;
  };
  jobs: number;
  reviews: number;
  sentiment: SentimentLevel;
}

// 报告预览 - 企业概览
export interface ReportCompany {
  name: string;
  industry: string;
  scale: string;
  status: string;
  founded: string;
  location: string;
}

// 报告预览 - 维度评分
export interface ReportDimensions {
  stability: number;
  salary: number;
  environment: number;
  growth: number;
  balance: number;
}

// 报告预览 - 详情数据
export interface ReportDetails {
  basicInfo?: BasicInfo;
  salaryData?: SalaryData;
  reviews?: ReviewsData;
  jobs?: JobOpeningsData;
  risks?: RiskAssessment;
  news?: NewsItem[];
  stockInfo?: StockInfo;
}

// 报告预览 - 完整类型（用于前端展示）
export interface ReportPreview {
  // 核心指标摘要
  summary: ReportSummary;

  // 企业概览
  company: ReportCompany;

  // AI 智能总结
  aiInsight: string;

  // 优缺点
  pros: string[];
  cons: string[];

  // 维度评分
  dimensions: ReportDimensions;

  // 详情数据（按需加载）
  details: ReportDetails;

  // 原始 Markdown 内容（用于完整报告）
  rawContent?: string;

  // 任务ID
  taskId: string;

  // 生成时间
  generatedAt: string;
}
