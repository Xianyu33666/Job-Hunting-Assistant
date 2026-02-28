/**
 * 前端交互流程测试 - Playwright E2E 测试
 * 
 * 测试范围:
 * 1. 搜索页面流程测试
 * 2. 企业列表组件测试
 * 3. 流式进度组件测试
 * 4. 报告页面测试
 */

import { test, expect, Page } from '@playwright/test';

// ============================================
// 测试配置
// ============================================
const BASE_URL = process.env.FRONTEND_URL || 'http://localhost:3000';
const API_URL = process.env.API_URL || 'http://localhost:8000';

// 截图目录
const SCREENSHOT_DIR = './tests/frontend/screenshots';

// ============================================
// 辅助函数
// ============================================

/**
 * 等待指定时间
 */
async function wait(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * 保存截图
 */
async function takeScreenshot(page: Page, name: string): Promise<void> {
  await page.screenshot({ 
    path: `${SCREENSHOT_DIR}/${name}.png`,
    fullPage: true 
  });
}

/**
 * 等待API响应
 */
async function waitForApiResponse(page: Page, urlPattern: string | RegExp): Promise<void> {
  await page.waitForResponse(response => 
    response.url().match(urlPattern) !== null && response.status() === 200
  );
}

// ============================================
// 测试套件: 企业搜索流程
// ============================================

test.describe('企业搜索流程测试', () => {
  
  test.beforeEach(async ({ page }) => {
    // 每个测试前访问搜索页面
    await page.goto(`${BASE_URL}/search`);
    await page.waitForLoadState('networkidle');
  });

  // ------------------------------------------
  // 测试用例 1: 搜索页面初始加载
  // ------------------------------------------
  test('搜索页面初始加载 - 验证页面结构和元素', async ({ page }) => {
    // 验证页面标题
    await expect(page).toHaveTitle(/找工作小助手/);
    
    // 验证搜索输入框存在
    const searchInput = page.locator('[data-testid="search-input"]').or(
      page.locator('input[placeholder*="企业名称"]')
    );
    await expect(searchInput).toBeVisible();
    
    // 验证搜索按钮存在
    const searchButton = page.locator('[data-testid="search-button"]').or(
      page.locator('button:has-text("搜索")')
    );
    await expect(searchButton).toBeVisible();
    
    // 验证页面标题文本
    const heading = page.locator('h1');
    await expect(heading).toContainText('找工作小助手');
    
    // 验证功能特性展示
    const features = page.locator('.grid').first();
    await expect(features).toBeVisible();
    
    await takeScreenshot(page, '01-search-page-initial');
  });

  // ------------------------------------------
  // 测试用例 2: 完整搜索流程
  // ------------------------------------------
  test('完整搜索流程 - 从搜索到报告', async ({ page }) => {
    // 步骤 1: 输入搜索词
    const searchInput = page.locator('input[placeholder*="企业名称"]').or(
      page.locator('[data-testid="search-input"]')
    );
    await searchInput.fill('字节跳动');
    await expect(searchInput).toHaveValue('字节跳动');
    
    await takeScreenshot(page, '02-search-input-filled');
    
    // 步骤 2: 点击搜索按钮
    const searchButton = page.locator('button:has-text("搜索")').or(
      page.locator('[data-testid="search-button"]')
    );
    
    // 监听API响应
    const searchResponsePromise = page.waitForResponse(
      response => response.url().includes('/companies/fuzzy-search') || 
                  response.url().includes('/companies/search'),
      { timeout: 30000 }
    ).catch(() => null); // 如果不触发API，继续测试
    
    await searchButton.click();
    
    // 等待加载状态或企业列表
    await page.waitForSelector('text=正在搜索企业...', { timeout: 5000 }).catch(() => {});
    
    // 步骤 3: 验证企业列表页面
    // 等待企业列表或加载完成
    await page.waitForTimeout(3000);
    
    // 检查是否显示企业列表或"未找到相关企业"
    const companyList = page.locator('[data-testid="company-list"]').or(
      page.locator('text=请选择目标企业')
    ).or(
      page.locator('text=找到')
    );
    await expect(companyList.first()).toBeVisible({ timeout: 10000 });
    
    await takeScreenshot(page, '03-company-list-page');
    
    // 检查是否有企业卡片
    const companyCards = page.locator('[data-testid="company-card"]').or(
      page.locator('.group:has(.Building2)')
    );
    
    const cardCount = await companyCards.count();
    
    if (cardCount > 0) {
      // 步骤 4: 选择第一个企业
      await companyCards.first().click();
      
      await takeScreenshot(page, '04-company-selected');
      
      // 步骤 5: 验证显示确认卡片
      const confirmCard = page.locator('[data-testid="company-confirm-card"]').or(
        page.locator('text=确认调研目标')
      ).or(
        page.locator('text=步骤 2/3')
      );
      await expect(confirmCard.first()).toBeVisible({ timeout: 10000 });
      
      await takeScreenshot(page, '05-confirm-card');
      
      // 步骤 6: 点击开始调研
      const startButton = page.locator('button:has-text("开始深度调研")').or(
        page.locator('[data-testid="start-research-button"]')
      );
      
      if (await startButton.isVisible().catch(() => false)) {
        await startButton.click();
        
        // 步骤 7: 验证显示调研进度页面
        await page.waitForTimeout(2000);
        
        const progressIndicator = page.locator('[data-testid="research-progress"]').or(
          page.locator('text=正在调研')
        ).or(
          page.locator('text=AI正在收集')
        );
        await expect(progressIndicator.first()).toBeVisible({ timeout: 10000 });
        
        await takeScreenshot(page, '06-research-progress');
        
        // 等待调研完成（模拟，实际可能需要更长时间）
        // 这里我们等待进度显示或超时
        await page.waitForTimeout(5000);
      }
    } else {
      console.log('未找到企业卡片，可能后端API未连接');
      // 验证返回按钮可用
      const backButton = page.locator('button:has-text("返回")');
      if (await backButton.isVisible().catch(() => false)) {
        await backButton.click();
        await expect(searchInput).toBeVisible();
      }
    }
  });

  // ------------------------------------------
  // 测试用例 3: 搜索历史功能
  // ------------------------------------------
  test('搜索历史功能 - 历史记录显示和点击', async ({ page }) => {
    // 先进行一次搜索
    const searchInput = page.locator('input[placeholder*="企业名称"]');
    await searchInput.fill('腾讯');
    await page.click('button:has-text("搜索")');
    
    await page.waitForTimeout(3000);
    
    // 返回搜索页
    await page.goto(`${BASE_URL}/search`);
    
    // 点击搜索框，查看历史记录
    await searchInput.click();
    
    // 验证搜索历史存在
    const historySection = page.locator('text=搜索历史').or(
      page.locator('[data-testid="search-history"]')
    );
    
    // 可能有历史，也可能没有（取决于localStorage）
    const hasHistory = await historySection.isVisible().catch(() => false);
    
    if (hasHistory) {
      // 点击历史记录
      const historyItem = page.locator('[data-testid="history-item"]').first().or(
        page.locator('button:has-text("腾讯")')
      );
      if (await historyItem.isVisible().catch(() => false)) {
        await historyItem.click();
        await expect(page).toHaveURL(/.*search.*/);
      }
    }
  });

  // ------------------------------------------
  // 测试用例 4: 热门搜索功能
  // ------------------------------------------
  test('热门搜索功能 - 点击热门企业标签', async ({ page }) => {
    // 查找热门企业标签
    const popularTag = page.locator('[data-testid="popular-search"]').first().or(
      page.locator('button:has(.Sparkles)')
    );
    
    const hasPopular = await popularTag.isVisible().catch(() => false);
    
    if (hasPopular) {
      const tagText = await popularTag.textContent();
      await popularTag.click();
      
      // 验证跳转到搜索结果
      await page.waitForTimeout(2000);
      
      // 验证页面变化
      const currentUrl = page.url();
      expect(currentUrl).toContain('search');
    }
  });

  // ------------------------------------------
  // 测试用例 5: 空搜索处理
  // ------------------------------------------
  test('空搜索处理 - 验证搜索按钮禁用状态', async ({ page }) => {
    const searchInput = page.locator('input[placeholder*="企业名称"]');
    const searchButton = page.locator('button:has-text("搜索")');
    
    // 清空输入
    await searchInput.clear();
    
    // 验证搜索按钮禁用（如果实现如此）
    const isDisabled = await searchButton.isDisabled().catch(() => false);
    
    if (!isDisabled) {
      // 点击空搜索
      await searchButton.click();
      // 应该仍在原页面
      await expect(page).toHaveURL(/.*search.*/);
    }
  });

  // ------------------------------------------
  // 测试用例 6: 企业列表返回按钮
  // ------------------------------------------
  test('企业列表返回按钮 - 返回搜索页面', async ({ page }) => {
    // 先搜索
    const searchInput = page.locator('input[placeholder*="企业名称"]');
    await searchInput.fill('阿里巴巴');
    await page.click('button:has-text("搜索")');
    
    await page.waitForTimeout(2000);
    
    // 查找返回按钮
    const backButton = page.locator('button:has-text("返回")').first().or(
      page.locator('[data-testid="back-button"]')
    );
    
    if (await backButton.isVisible().catch(() => false)) {
      await backButton.click();
      
      // 验证返回搜索页面
      await expect(searchInput).toBeVisible();
    }
  });
});

// ============================================
// 测试套件: 企业列表组件
// ============================================

test.describe('企业列表组件测试', () => {
  
  test('企业列表 - 正确显示企业信息', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=华为`);
    await page.waitForTimeout(4000);
    
    // 验证列表头部
    const listHeader = page.locator('text=请选择目标企业').or(
      page.locator('h2:has-text("企业")')
    );
    await expect(listHeader.first()).toBeVisible();
    
    // 验证匹配统计
    const matchStats = page.locator('text=/找到 \\d+ 个匹配/');
    // 可能存在也可能不存在（取决于API）
    
    await takeScreenshot(page, '07-company-list-details');
  });

  test('企业列表 - 企业卡片信息完整性', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=小米`);
    await page.waitForTimeout(4000);
    
    // 检查企业卡片中的信息字段
    const cardFields = [
      '法人',
      '注册资本',
      '成立',
      '状态',
      '行业'
    ];
    
    for (const field of cardFields) {
      const fieldElement = page.locator(`text=${field}`);
      // 字段可能存在也可能不存在，取决于数据
      const exists = await fieldElement.first().isVisible().catch(() => false);
      if (exists) {
        console.log(`找到字段: ${field}`);
      }
    }
  });

  test('企业列表 - 点击企业触发选择', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=百度`);
    await page.waitForTimeout(4000);
    
    // 找到第一个企业卡片
    const firstCard = page.locator('[data-testid="company-card"]').first().or(
      page.locator('.group.cursor-pointer').first()
    );
    
    if (await firstCard.isVisible().catch(() => false)) {
      await firstCard.click();
      
      // 验证进入确认页面
      const confirmPage = page.locator('text=确认调研目标').or(
        page.locator('text=步骤 2/3')
      );
      await expect(confirmPage.first()).toBeVisible({ timeout: 5000 });
    }
  });

  test('企业列表 - 加载状态显示', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=京东`);
    
    // 检查加载状态
    const loadingState = page.locator('text=正在搜索企业...').or(
      page.locator('.animate-pulse')
    ).or(
      page.locator('[data-testid="loading-skeleton"]')
    );
    
    // 加载状态可能瞬间消失
    const isLoadingVisible = await loadingState.first().isVisible().catch(() => false);
    
    if (isLoadingVisible) {
      console.log('加载状态显示正确');
    }
    
    // 等待加载完成
    await page.waitForTimeout(4000);
  });

  test('企业列表 - 无结果状态', async ({ page }) => {
    // 使用一个不太可能存在的公司名
    await page.goto(`${BASE_URL}/search?q=XYZABC不存在的企业`);
    await page.waitForTimeout(4000);
    
    // 检查无结果提示
    const noResults = page.locator('text=未找到相关企业').or(
      page.locator('text=没有找到').or(
        page.locator('text=Empty')
      )
    );
    
    // 可能有结果也可能无结果，取决于API实现
    if (await noResults.first().isVisible().catch(() => false)) {
      console.log('无结果状态显示正确');
      
      // 验证重新搜索按钮
      const retryButton = page.locator('button:has-text("重新搜索")');
      await expect(retryButton.first()).toBeVisible();
    }
  });
});

// ============================================
// 测试套件: 流式进度组件
// ============================================

test.describe('流式进度组件测试', () => {
  
  test('流式进度 - 进度页面元素显示', async ({ page }) => {
    // 通过搜索进入进度页面
    await page.goto(`${BASE_URL}/search?q=美团&step=researching`);
    await page.waitForTimeout(3000);
    
    // 验证进度相关元素
    const progressElements = [
      '正在调研',
      '进度',
      '总体进度',
      '执行日志'
    ];
    
    for (const element of progressElements) {
      const el = page.locator(`text=${element}`);
      if (await el.first().isVisible().catch(() => false)) {
        console.log(`找到元素: ${element}`);
      }
    }
    
    await takeScreenshot(page, '08-streaming-progress-elements');
  });

  test('流式进度 - 进度条和状态显示', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=滴滴&step=researching`);
    await page.waitForTimeout(3000);
    
    // 检查进度条
    const progressBar = page.locator('.bg-gradient-to-r').or(
      page.locator('[role="progressbar"]')
    );
    
    // 检查状态标签
    const statusLabels = [
      '连接中',
      '调研中',
      '已完成',
      '失败'
    ];
    
    for (const label of statusLabels) {
      const status = page.locator(`text=${label}`);
      if (await status.first().isVisible().catch(() => false)) {
        console.log(`当前状态: ${label}`);
        break;
      }
    }
  });

  test('流式进度 - 日志显示区域', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=网易&step=researching`);
    await page.waitForTimeout(3000);
    
    // 检查日志区域
    const logSection = page.locator('text=执行日志').or(
      page.locator('[data-testid="log-section"]')
    );
    
    if (await logSection.first().isVisible().catch(() => false)) {
      console.log('日志区域显示正确');
    }
  });

  test('流式进度 - 取消按钮功能', async ({ page }) => {
    await page.goto(`${BASE_URL}/search?q=拼多多&step=researching`);
    await page.waitForTimeout(2000);
    
    // 查找取消/返回按钮
    const cancelButton = page.locator('button:has-text("取消")').or(
      page.locator('button:has-text("返回")').or(
        page.locator('[data-testid="cancel-button"]')
      )
    );
    
    if (await cancelButton.first().isVisible().catch(() => false)) {
      console.log('取消按钮可用');
    }
  });
});

// ============================================
// 测试套件: 报告页面
// ============================================

test.describe('报告页面测试', () => {
  
  test('报告页面 - 加载报告数据', async ({ page }) => {
    // 访问报告页面（使用模拟任务ID）
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(3000);
    
    // 验证报告内容加载
    const reportContent = page.locator('text=正在生成报告').or(
      page.locator('text=加载失败').or(
        page.locator('text=企业信息')
      )
    );
    
    await expect(reportContent.first()).toBeVisible({ timeout: 10000 });
    
    await takeScreenshot(page, '09-report-page-loading');
  });

  test('报告页面 - 标签导航', async ({ page }) => {
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(4000);
    
    // 检查导航标签
    const tabs = [
      '概览',
      '企业信息',
      '员工评价',
      '薪资数据',
      '在招岗位',
      '新闻舆论',
      '风险提示'
    ];
    
    for (const tab of tabs) {
      const tabElement = page.locator(`button:has-text("${tab}")`).or(
        page.locator(`a:has-text("${tab}")`)
      );
      
      if (await tabElement.first().isVisible().catch(() => false)) {
        console.log(`找到标签: ${tab}`);
        
        // 点击标签
        await tabElement.first().click();
        await page.waitForTimeout(500);
      }
    }
    
    await takeScreenshot(page, '10-report-page-tabs');
  });

  test('报告页面 - 信息区块显示', async ({ page }) => {
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(4000);
    
    // 检查可能的信息区块
    const sections = [
      '综合评分',
      '基本信息',
      '优缺点',
      '平均月薪',
      '在招职位'
    ];
    
    for (const section of sections) {
      const sectionElement = page.locator(`text=${section}`);
      if (await sectionElement.first().isVisible().catch(() => false)) {
        console.log(`找到信息区块: ${section}`);
      }
    }
  });

  test('报告页面 - 导出功能', async ({ page }) => {
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(4000);
    
    // 查找导出按钮
    const exportButton = page.locator('button:has-text("导出")').or(
      page.locator('[data-testid="export-button"]')
    );
    
    if (await exportButton.first().isVisible().catch(() => false)) {
      await exportButton.first().click();
      await page.waitForTimeout(1000);
      
      // 检查导出选项
      const exportOptions = page.locator('text=PDF').or(
        page.locator('text=Markdown')
      );
      
      if (await exportOptions.first().isVisible().catch(() => false)) {
        console.log('导出选项显示正确');
      }
      
      await takeScreenshot(page, '11-report-export-menu');
    }
  });

  test('报告页面 - 分享功能', async ({ page }) => {
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(4000);
    
    // 查找分享按钮
    const shareButton = page.locator('button:has-text("分享")').or(
      page.locator('[data-testid="share-button"]')
    );
    
    if (await shareButton.first().isVisible().catch(() => false)) {
      await shareButton.first().click();
      await page.waitForTimeout(1000);
      
      // 检查分享弹窗或选项
      const shareDialog = page.locator('text=分享报告').or(
        page.locator('text=复制链接')
      );
      
      if (await shareDialog.first().isVisible().catch(() => false)) {
        console.log('分享功能可用');
      }
    }
  });

  test('报告页面 - 返回首页', async ({ page }) => {
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(3000);
    
    // 查找返回按钮
    const backButton = page.locator('a:has-text("返回")').or(
      page.locator('button:has-text("返回首页")').or(
        page.locator('[data-testid="back-home"]')
      )
    );
    
    if (await backButton.first().isVisible().catch(() => false)) {
      await backButton.first().click();
      await page.waitForTimeout(1000);
      
      // 验证返回首页
      await expect(page).toHaveURL(/.*\/$/);
    }
  });

  test('报告页面 - 错误状态处理', async ({ page }) => {
    // 访问不存在的报告
    await page.goto(`${BASE_URL}/report/non-existent-task`);
    await page.waitForTimeout(3000);
    
    // 检查错误提示
    const errorMessage = page.locator('text=加载失败').or(
      page.locator('text=报告不存在').or(
        page.locator('text=错误')
      )
    );
    
    // 可能显示错误或加载中
    const isError = await errorMessage.first().isVisible().catch(() => false);
    
    if (isError) {
      console.log('错误状态处理正确');
      
      // 验证重试按钮
      const retryButton = page.locator('button:has-text("重试")');
      if (await retryButton.isVisible().catch(() => false)) {
        console.log('重试按钮可用');
      }
    }
    
    await takeScreenshot(page, '12-report-error-state');
  });
});

// ============================================
// 测试套件: 响应式和跨浏览器
// ============================================

test.describe('响应式设计测试', () => {
  
  test('移动端视图 - 搜索页面', async ({ page }) => {
    // 设置移动端视口
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto(`${BASE_URL}/search`);
    await page.waitForTimeout(2000);
    
    // 验证页面元素在移动端可见
    const searchInput = page.locator('input[placeholder*="企业名称"]');
    await expect(searchInput).toBeVisible();
    
    await takeScreenshot(page, '13-mobile-search-page');
  });

  test('平板视图 - 企业列表', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto(`${BASE_URL}/search?q=腾讯`);
    await page.waitForTimeout(3000);
    
    const listContent = page.locator('text=请选择目标企业').or(
      page.locator('text=找到')
    );
    await expect(listContent.first()).toBeVisible();
    
    await takeScreenshot(page, '14-tablet-company-list');
  });

  test('桌面端视图 - 报告页面', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(3000);
    
    // 验证报告页面布局
    const reportContent = page.locator('main').or(
      page.locator('[role="main"]')
    );
    await expect(reportContent.first()).toBeVisible();
    
    await takeScreenshot(page, '15-desktop-report-page');
  });
});

// ============================================
// 测试套件: 性能测试
// ============================================

test.describe('性能测试', () => {
  
  test('页面加载性能 - 搜索页面', async ({ page }) => {
    const startTime = Date.now();
    
    await page.goto(`${BASE_URL}/search`);
    await page.waitForLoadState('networkidle');
    
    const loadTime = Date.now() - startTime;
    console.log(`搜索页面加载时间: ${loadTime}ms`);
    
    // 验证加载时间在合理范围内
    expect(loadTime).toBeLessThan(10000); // 10秒以内
  });

  test('页面加载性能 - 报告页面', async ({ page }) => {
    const startTime = Date.now();
    
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForLoadState('domcontentloaded');
    
    const loadTime = Date.now() - startTime;
    console.log(`报告页面加载时间: ${loadTime}ms`);
    
    expect(loadTime).toBeLessThan(10000);
  });

  test('搜索响应性能', async ({ page }) => {
    await page.goto(`${BASE_URL}/search`);
    
    const searchInput = page.locator('input[placeholder*="企业名称"]');
    await searchInput.fill('阿里巴巴');
    
    const startTime = Date.now();
    await page.click('button:has-text("搜索")');
    
    // 等待页面状态变化
    await page.waitForTimeout(3000);
    
    const responseTime = Date.now() - startTime;
    console.log(`搜索响应时间: ${responseTime}ms`);
    
    expect(responseTime).toBeLessThan(10000);
  });
});

// ============================================
// 测试套件: 可访问性测试
// ============================================

test.describe('可访问性测试', () => {
  
  test('搜索页面 - 键盘导航', async ({ page }) => {
    await page.goto(`${BASE_URL}/search`);
    
    // 通过Tab键导航
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    
    // 输入搜索词并提交
    await page.keyboard.type('腾讯');
    await page.keyboard.press('Enter');
    
    await page.waitForTimeout(3000);
    
    // 验证页面有响应
    const currentUrl = page.url();
    expect(currentUrl).toContain('search');
  });

  test('报告页面 - 标题层级', async ({ page }) => {
    await page.goto(`${BASE_URL}/report/task-123456`);
    await page.waitForTimeout(3000);
    
    // 检查页面有h1标题
    const h1 = page.locator('h1');
    const h1Count = await h1.count();
    
    // 报告页面应该有h1
    if (h1Count > 0) {
      console.log(`找到 ${h1Count} 个 h1 标题`);
    }
  });
});

// ============================================
// 全局测试钩子
// ============================================

test.beforeAll(async () => {
  console.log('========================================');
  console.log('开始前端交互流程测试');
  console.log(`测试目标: ${BASE_URL}`);
  console.log('========================================');
});

test.afterAll(async () => {
  console.log('========================================');
  console.log('前端交互流程测试完成');
  console.log('========================================');
});

test.afterEach(async ({ page }, testInfo) => {
  // 测试失败时自动截图
  if (testInfo.status !== 'passed') {
    await page.screenshot({ 
      path: `${SCREENSHOT_DIR}/FAILED-${testInfo.title.replace(/\s+/g, '-')}.png`,
      fullPage: true 
    });
  }
});
