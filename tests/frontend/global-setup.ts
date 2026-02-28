/**
 * Playwright 全局设置
 * 在测试开始前执行
 */

import { FullConfig } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

async function globalSetup(config: FullConfig) {
  console.log('==============================================');
  console.log('Playwright E2E 测试全局设置');
  console.log('==============================================');
  
  // 创建截图目录
  const screenshotDir = path.join(__dirname, 'screenshots');
  if (!fs.existsSync(screenshotDir)) {
    fs.mkdirSync(screenshotDir, { recursive: true });
    console.log(`✅ 创建截图目录: ${screenshotDir}`);
  }
  
  // 创建报告目录
  const reportDir = path.join(__dirname, 'playwright-report');
  if (!fs.existsSync(reportDir)) {
    fs.mkdirSync(reportDir, { recursive: true });
    console.log(`✅ 创建报告目录: ${reportDir}`);
  }
  
  // 清理旧的截图
  const files = fs.readdirSync(screenshotDir);
  for (const file of files) {
    if (file.endsWith('.png')) {
      fs.unlinkSync(path.join(screenshotDir, file));
    }
  }
  console.log('✅ 清理旧截图');
  
  // 检查环境变量
  const baseUrl = process.env.FRONTEND_URL || 'http://localhost:3000';
  const apiUrl = process.env.API_URL || 'http://localhost:8000';
  
  console.log(`\n📍 前端地址: ${baseUrl}`);
  console.log(`📍 API地址: ${apiUrl}`);
  
  // 测试连接
  try {
    const response = await fetch(baseUrl, { 
      method: 'HEAD',
      signal: AbortSignal.timeout(5000)
    });
    if (response.ok) {
      console.log('✅ 前端服务已连接');
    }
  } catch (error) {
    console.warn('⚠️  前端服务可能未启动，测试可能会失败');
  }
  
  console.log('\n==============================================\n');
}

export default globalSetup;
