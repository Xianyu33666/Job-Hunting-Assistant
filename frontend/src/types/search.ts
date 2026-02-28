/**
 * 搜索模块类型定义
 */

/**
 * 企业简要信息
 */
export interface CompanyBriefInfo {
  name: string;
  credit_code?: string;
  legal_person?: string;
  registered_capital?: string;
  establishment_date?: string;
  status?: string;
  industry?: string;
  source: string;
  source_url?: string;
  relevance_score: number;
}

/**
 * 模糊搜索响应
 */
export interface FuzzySearchResponse {
  keyword: string;
  total: number;
  companies: CompanyBriefInfo[];
}

/**
 * 搜索步骤
 */
export type SearchStep = 'input' | 'listing' | 'confirm' | 'researching' | 'result';

/**
 * 搜索状态
 */
export interface SearchState {
  step: SearchStep;
  keyword: string;
  companies: CompanyBriefInfo[];
  selectedCompany: CompanyBriefInfo | null;
  taskId: string | null;
  result: SearchResult | null;
  isLoading: boolean;
  error: string | null;
}

/**
 * 搜索结果（从 API 导入）
 */
import type { SearchResult } from '@/lib/api';
export type { SearchResult };
