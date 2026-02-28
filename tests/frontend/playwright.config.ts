/**
 * Playwright 配置文件
 * 前端端到端测试配置
 */

import { defineConfig, devices } from '@playwright/test';

/**
 * 从环境变量读取配置
 */
const BASE_URL = process.env.FRONTEND_URL || 'http://localhost:3000';
const API_URL = process.env.API_URL || 'http://localhost:8000';

/**
 * Playwright 配置
 * @see https://playwright.dev/docs/test-configuration
 */
export default defineConfig({
  testDir: '.',
  testMatch: '**/*.spec.ts',
  
  /* 测试超时设置 */
  timeout: 60 * 1000, // 每个测试60秒超时
  expect: {
    timeout: 10000, // 断言10秒超时
  },
  
  /* 并发设置 */
  fullyParallel: true, // 并行运行测试
  forbidOnly: !!process.env.CI, // CI环境禁止.only
  retries: process.env.CI ? 2 : 1, // CI环境重试2次，本地重试1次
  workers: process.env.CI ? 1 : undefined, // CI环境使用1个worker
  
  /* 报告器配置 */
  reporter: [
    ['html', { outputFolder: './playwright-report' }],
    ['json', { outputFile: './test-results.json' }],
    ['list'],
    process.env.CI ? ['github'] : ['line'],
  ],
  
  /* 共享配置 */
  use: {
    /* 基础URL */
    baseURL: BASE_URL,
    
    /* 截图配置 */
    screenshot: 'only-on-failure',
    
    /* 视频配置 */
    video: 'on-first-retry',
    
    /* 追踪配置 */
    trace: 'on-first-retry',
    
    /* 视口配置 */
    viewport: { width: 1280, height: 720 },
    
    /* 动作超时 */
    actionTimeout: 15000,
    
    /* 导航超时 */
    navigationTimeout: 30000,
    
    /* 启动上下文时设置 */
    launchOptions: {
      slowMo: process.env.SLOW_MO ? parseInt(process.env.SLOW_MO) : 0,
    },
  },
  
  /* 项目配置 - 多浏览器测试 */
  projects: [
    {
      name: 'chromium',
      use: { 
        ...devices['Desktop Chrome'],
        launchOptions: {
          args: ['--disable-gpu', '--no-sandbox'],
        },
      },
    },
    
    {
      name: 'firefox',
      use: { 
        ...devices['Desktop Firefox'],
      },
    },
    
    {
      name: 'webkit',
      use: { 
        ...devices['Desktop Safari'],
      },
    },
    
    /* 移动端测试 */
    {
      name: 'Mobile Chrome',
      use: { 
        ...devices['Pixel 5'],
      },
    },
    
    {
      name: 'Mobile Safari',
      use: { 
        ...devices['iPhone 12'],
      },
    },
    
    /* 平板测试 */
    {
      name: 'Tablet Chrome',
      use: { 
        ...devices['iPad (gen 7)'],
      },
    },
  ],
  
  /* Web服务器配置 - 自动启动服务 */
  webServer: [
    {
      command: 'cd ../.. && python -m http.server 3000',
      url: BASE_URL,
      timeout: 120 * 1000,
      reuseExistingServer: !process.env.CI,
    },
  ],
  
  /* 全局设置 */
  globalSetup: require.resolve('./global-setup'),
  globalTeardown: require.resolve('./global-teardown'),
});
