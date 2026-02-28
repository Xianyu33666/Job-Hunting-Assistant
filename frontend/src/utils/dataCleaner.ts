// utils/dataCleaner.ts - 数据清理和格式化工具

export interface FuzzyMatchCandidate {
  name: string;
  source: string;
  snippet: string;
  url: string;
  relevance_score: number;
}

/**
 * 清理企业名称，移除特殊字符和多余空格
 */
export function cleanCompanyName(name: string): string {
  return name
    .trim()
    .replace(/[\s]+/g, ' ')  // 合并多个空格
    .replace(/[<>"']/g, ''); // 移除危险字符
}

/**
 * 格式化企业规模显示
 */
export function formatCompanySize(employees?: string): string {
  if (!employees) return '规模未知';
  
  if (employees.includes('10000')) return '大型企业（10000+人）';
  if (employees.includes('1000')) return '中型企业（1000-9999人）';
  if (employees.includes('500')) return '中小企业（500-999人）';
  if (employees.includes('100')) return '小型企业（100-499人）';
  
  return employees;
}

/**
 * 格式化薪资范围
 */
export function formatSalaryRange(salary?: string): string {
  if (!salary) return '薪资面议';
  
  // 提取数字并格式化
  const match = salary.match(/(\d+)[Kk千]?\s*[-~]\s*(\d+)[Kk千]?/);
  if (match) {
    const min = parseInt(match[1]);
    const max = parseInt(match[2]);
    return `${min}K-${max}K`;
  }
  
  return salary;
}

/**
 * 计算并返回评分颜色
 */
export function getScoreColor(score: number): string {
  if (score >= 80) return 'text-green-600';
  if (score >= 60) return 'text-yellow-600';
  return 'text-red-600';
}

/**
 * 计算并返回评分背景色
 */
export function getScoreBgColor(score: number): string {
  if (score >= 80) return 'bg-green-100';
  if (score >= 60) return 'bg-yellow-100';
  return 'bg-red-100';
}

/**
 * 格式化日期显示
 */
export function formatDate(dateString?: string): string {
  if (!dateString) return '未知时间';
  
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  } catch {
    return dateString;
  }
}

/**
 * 截断文本
 */
export function truncateText(text: string, maxLength: number): string {
  if (!text || text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
}

/**
 * 清理搜索结果，移除重复项
 */
export function cleanFuzzyMatchResults(results: FuzzyMatchCandidate[]): FuzzyMatchCandidate[] {
  const seen = new Set<string>();
  return results.filter(item => {
    const normalized = item.name.trim().toLowerCase();
    if (seen.has(normalized)) return false;
    seen.add(normalized);
    return true;
  });
}

/**
 * 验证企业名称是否有效
 */
export function isValidCompanyName(name: string): boolean {
  if (!name || name.trim().length < 2) return false;
  if (/^[\d\s]+$/.test(name)) return false; // 不能全是数字
  return true;
}

/**
 * 格式化风险等级
 */
export function formatRiskLevel(level?: string): { text: string; color: string } {
  switch (level?.toLowerCase()) {
    case 'high':
    case 'critical':
      return { text: '高风险', color: 'text-red-600' };
    case 'medium':
      return { text: '中风险', color: 'text-yellow-600' };
    case 'low':
      return { text: '低风险', color: 'text-blue-600' };
    default:
      return { text: '未知', color: 'text-gray-600' };
  }
}

/**
 * 格式化数字（K/M）
 */
export function formatNumber(num: number): string {
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
  return num.toString();
}
