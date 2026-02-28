/**
 * Jest 配置文件
 * 前端组件单元测试
 */

const nextJest = require('next/jest');

const createJestConfig = nextJest({
  // Next.js应用路径
  dir: './',
});

/** @type {import('jest').Config} */
const customJestConfig = {
  // 测试环境
  testEnvironment: 'jsdom',
  
  // 测试文件匹配
  testMatch: [
    '**/__tests__/**/*.test.ts',
    '**/__tests__/**/*.test.tsx',
  ],
  
  // 模块路径别名
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@/components/(.*)$': '<rootDir>/src/components/$1',
    '^@/lib/(.*)$': '<rootDir>/src/lib/$1',
    '^@/hooks/(.*)$': '<rootDir>/src/hooks/$1',
    '^@/types/(.*)$': '<rootDir>/src/types/$1',
  },
  
  // 设置文件
  setupFilesAfterEnv: ['<rootDir>/jest.setup.js'],
  
  // 覆盖率配置
  collectCoverageFrom: [
    'src/**/*.{ts,tsx}',
    '!src/**/*.d.ts',
    '!src/app/**/page.tsx', // 跳过页面组件
    '!src/app/**/layout.tsx',
  ],
  coverageDirectory: '<rootDir>/coverage',
  coverageReporters: ['text', 'text-summary', 'lcov', 'html'],
  
  // 转换配置
  transform: {
    '^.+\\.(js|jsx|ts|tsx)$': ['babel-jest', { presets: ['next/babel'] }],
  },
  
  // 忽略的模块
  transformIgnorePatterns: [
    'node_modules/(?!(lucide-react|@radix-ui|class-variance-authority|clsx|tailwind-merge)/)',
  ],
  
  // 模块文件扩展名
  moduleFileExtensions: ['ts', 'tsx', 'js', 'jsx', 'json', 'node'],
  
  // 测试超时
  testTimeout: 10000,
  
  // 详细输出
  verbose: true,
};

// createJestConfig自动处理Next.js配置
module.exports = createJestConfig(customJestConfig);
