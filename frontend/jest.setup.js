/**
 * Jest 测试设置文件
 * 在每个测试文件执行前运行
 */

import '@testing-library/jest-dom';

// ============================================
// Mock 配置
// ============================================

// Mock Next.js router
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
    refresh: jest.fn(),
    back: jest.fn(),
    forward: jest.fn(),
    prefetch: jest.fn(),
    pathname: '/search',
    query: {},
  }),
  useSearchParams: () => ({
    get: jest.fn((key) => {
      const params = { q: '字节跳动', step: 'input' };
      return params[key] || null;
    }),
    has: jest.fn(),
    getAll: jest.fn(),
    forEach: jest.fn(),
    entries: jest.fn(),
    keys: jest.fn(),
    values: jest.fn(),
    toString: jest.fn(),
  }),
  usePathname: () => '/search',
  useParams: () => ({}),
}));

// Mock next/head
jest.mock('next/head', () => {
  return function MockHead({ children }) {
    return children;
  };
});

// ============================================
// 全局 Mock 数据
// ============================================

global.mockCompanies = [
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
    credit_code: '',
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

global.mockSearchResult = {
  task_id: 'task-123456',
  status: 'completed',
  progress: 100,
  company_info: '北京字节跳动科技有限公司',
  report: {
    company_name: '北京字节跳动科技有限公司',
    overall_score: 85,
    industry: '软件和信息技术服务业',
    status: '存续',
  },
};

// ============================================
// 辅助函数
// ============================================

// 等待函数
global.wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// 模拟事件
global.createMockEvent = (type, props = {}) => ({
  type,
  target: { value: '' },
  currentTarget: { value: '' },
  preventDefault: jest.fn(),
  stopPropagation: jest.fn(),
  persist: jest.fn(),
  ...props,
});

// ============================================
// 控制台错误处理
// ============================================

// 抑制特定的控制台警告
const originalWarn = console.warn;
console.warn = (...args) => {
  // 忽略 React 18 act() 警告
  if (args[0]?.includes?.('act')) return;
  // 忽略 Next.js 图片警告
  if (args[0]?.includes?.('Image')) return;
  originalWarn.apply(console, args);
};

// 记录控制台错误
const originalError = console.error;
console.error = (...args) => {
  // 忽略特定的 React 错误
  if (args[0]?.includes?.('Warning:')) return;
  if (args[0]?.includes?.('ReactDOM.render')) return;
  originalError.apply(console, args);
};

// ============================================
// 测试生命周期
// ============================================

beforeAll(() => {
  // 全局测试前设置
});

afterAll(() => {
  // 全局测试后清理
});

beforeEach(() => {
  // 每个测试前清理
  jest.clearAllMocks();
});

afterEach(() => {
  // 每个测试后清理
});
