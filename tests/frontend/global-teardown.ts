/**
 * Playwright 全局清理
 * 在测试结束后执行
 */

import { FullConfig } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

async function globalTeardown(config: FullConfig) {
  console.log('\n==============================================');
  console.log('Playwright E2E 测试全局清理');
  console.log('==============================================');
  
  // 生成测试摘要
  const reportDir = path.join(__dirname, 'playwright-report');
  const summaryPath = path.join(reportDir, 'test-summary.txt');
  
  const timestamp = new Date().toISOString();
  const summary = `
==============================================
前端交互流程测试摘要
==============================================
测试时间: ${timestamp}
测试文件: test_frontend_flow.spec.ts

测试覆盖:
1. 搜索页面流程测试
2. 企业列表组件测试
3. 流式进度组件测试
4. 报告页面测试
5. 响应式设计测试
6. 性能测试
7. 可访问性测试

查看完整报告:
- HTML报告: tests/frontend/playwright-report/index.html
- JSON结果: tests/frontend/test-results.json
- 截图: tests/frontend/screenshots/
==============================================
`;

  fs.writeFileSync(summaryPath, summary);
  console.log(summary);
  
  // 统计截图数量
  const screenshotDir = path.join(__dirname, 'screenshots');
  if (fs.existsSync(screenshotDir)) {
    const screenshots = fs.readdirSync(screenshotDir).filter(f => f.endsWith('.png'));
    console.log(`📸 生成截图数量: ${screenshots.length}`);
  }
  
  console.log('\n✅ 测试完成！');
  console.log('==============================================\n');
}

export default globalTeardown;
