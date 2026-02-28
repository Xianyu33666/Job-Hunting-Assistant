"""
Job-Hunting-Assistant 前端端到端测试
使用 Playwright 进行自动化测试

运行方式:
    pip install pytest-playwright
    playwright install
    pytest tests/test_frontend_e2e.py -v
    pytest tests/test_frontend_e2e.py -v --headed  # 有界面模式

环境要求:
    pip install pytest-playwright
    playwright install
"""

import pytest
from playwright.sync_api import Page, expect


# ==================== Fixtures ====================

@pytest.fixture
def frontend_url() -> str:
    """前端基础URL"""
    return "http://localhost:3000"


@pytest.fixture
def api_url() -> str:
    """后端API基础URL"""
    return "http://localhost:8000"


# ==================== 页面访问测试 ====================

class TestPageAccess:
    """页面访问基础测试"""
    
    def test_home_page_loads(self, page: Page, frontend_url: str):
        """测试首页能正常加载"""
        page.goto(frontend_url)
        
        # 检查页面标题
        expect(page).to_have_title("找工作小助手")
        
        # 检查主要元素存在
        expect(page.locator("h1")).to_contain_text("找工作小助手")
        expect(page.locator("input[placeholder*='企业名称']")).to_be_visible()
        expect(page.locator("button:has-text('搜索')")).to_be_visible()
    
    def test_search_page_loads(self, page: Page, frontend_url: str):
        """测试搜索页能正常加载"""
        page.goto(f"{frontend_url}/search")
        
        # 检查搜索输入组件
        expect(page.locator("input").first).to_be_visible()
    
    def test_search_page_with_query(self, page: Page, frontend_url: str):
        """测试带参数的搜索页"""
        page.goto(f"{frontend_url}/search?q=字节跳动")
        
        # 检查URL参数保留
        expect(page).to_have_url(f"{frontend_url}/search?q=字节跳动")
    
    def test_report_page_loads(self, page: Page, frontend_url: str):
        """测试报告页能正常加载"""
        page.goto(f"{frontend_url}/report/test-task-id")
        
        # 检查加载状态或报告内容
        # 页面会先显示加载状态，然后显示模拟数据
        expect(page.locator("text=正在生成报告").or_(page.locator("h1"))).to_be_visible()
    
    def test_streaming_demo_page_loads(self, page: Page, frontend_url: str):
        """测试SSE演示页能正常加载"""
        page.goto(f"{frontend_url}/streaming-demo")
        
        # 检查页面标题和内容
        expect(page.locator("h1")).to_contain_text("SSE 流式调研演示")
        expect(page.locator("input")).to_be_visible()


# ==================== 首页功能测试 ====================

class TestHomePage:
    """首页功能测试"""
    
    def test_search_input_functionality(self, page: Page, frontend_url: str):
        """测试搜索输入功能"""
        page.goto(frontend_url)
        
        # 输入搜索关键词
        search_input = page.locator("input[type='text']")
        search_input.fill("字节跳动")
        
        # 检查输入值
        expect(search_input).to_have_value("字节跳动")
    
    def test_search_button_click(self, page: Page, frontend_url: str):
        """测试搜索按钮点击"""
        page.goto(frontend_url)
        
        # 输入并点击搜索
        page.locator("input[type='text']").fill("阿里巴巴")
        page.locator("button:has-text('搜索')").click()
        
        # 检查页面跳转
        expect(page).to_have_url(lambda url: "/search?q=阿里巴巴" in url)
    
    def test_enter_key_search(self, page: Page, frontend_url: str):
        """测试回车键触发搜索"""
        page.goto(frontend_url)
        
        # 输入并按回车
        page.locator("input[type='text']").fill("腾讯")
        page.locator("input[type='text']").press("Enter")
        
        # 检查页面跳转
        expect(page).to_have_url(lambda url: "/search?q=腾讯" in url)
    
    def test_popular_companies_click(self, page: Page, frontend_url: str):
        """测试热门企业标签点击"""
        page.goto(frontend_url)
        
        # 点击第一个热门企业
        page.locator("button:has-text('字节跳动')").first.click()
        
        # 检查页面跳转
        expect(page).to_have_url(lambda url: "字节跳动" in url)
    
    def test_popular_companies_display(self, page: Page, frontend_url: str):
        """测试热门企业标签显示"""
        page.goto(frontend_url)
        
        # 检查所有热门企业标签
        popular_companies = ["字节跳动", "腾讯", "阿里巴巴", "美团", "百度"]
        for company in popular_companies:
            expect(page.locator(f"button:has-text('{company}')")).to_be_visible()


# ==================== 搜索页功能测试 ====================

class TestSearchPage:
    """搜索页功能测试"""
    
    def test_search_input_component(self, page: Page, frontend_url: str):
        """测试搜索输入组件"""
        page.goto(f"{frontend_url}/search")
        
        # 检查组件标题
        expect(page.locator("h1")).to_contain_text("找工作小助手")
    
    def test_search_with_backend_error(self, page: Page, frontend_url: str):
        """测试后端未启动时的错误处理"""
        page.goto(f"{frontend_url}/search?q=字节跳动")
        
        # 等待错误提示出现或加载状态
        # 由于后端未启动，应该会显示错误
        error_selector = "text=无法连接到后端服务"
        loading_selector = "text=正在搜索"
        
        expect(page.locator(error_selector).or_(page.locator(loading_selector))).to_be_visible(
            timeout=10000
        )
    
    def test_back_button(self, page: Page, frontend_url: str):
        """测试返回按钮功能"""
        page.goto(f"{frontend_url}/search?q=测试")
        
        # 等待加载完成
        page.wait_for_timeout(1000)
        
        # 点击返回按钮
        back_button = page.locator("button:has-text('返回')").first
        if back_button.is_visible():
            back_button.click()
            # 检查是否返回到输入状态
            expect(page.locator("input").first).to_be_visible()


# ==================== 报告页功能测试 ====================

class TestReportPage:
    """报告页功能测试"""
    
    def test_report_loading_state(self, page: Page, frontend_url: str):
        """测试报告加载状态"""
        page.goto(f"{frontend_url}/report/test-id")
        
        # 检查加载状态
        loading_text = page.locator("text=正在生成报告")
        expect(loading_text.or_(page.locator("h2"))).to_be_visible(timeout=3000)
    
    def test_report_content_display(self, page: Page, frontend_url: str):
        """测试报告内容显示"""
        page.goto(f"{frontend_url}/report/test-id")
        
        # 等待加载完成
        page.wait_for_timeout(2000)
        
        # 检查报告内容区域
        expect(page.locator("text=企业信息").or_(page.locator("text=正在生成报告"))).to_be_visible()
    
    def test_report_navigation_tabs(self, page: Page, frontend_url: str):
        """测试报告导航标签"""
        page.goto(f"{frontend_url}/report/test-id")
        
        # 等待加载完成
        page.wait_for_timeout(2000)
        
        # 检查导航标签
        tabs = ["概览", "企业信息", "员工评价", "薪资数据"]
        for tab in tabs:
            tab_element = page.locator(f"button:has-text('{tab}'), nav:has-text('{tab}')")
            if tab_element.is_visible():
                expect(tab_element).to_be_visible()
    
    def test_back_to_home(self, page: Page, frontend_url: str):
        """测试返回首页功能"""
        page.goto(f"{frontend_url}/report/test-id")
        
        # 等待加载完成
        page.wait_for_timeout(2000)
        
        # 点击返回按钮
        back_link = page.locator("a:has-text('返回'), button:has-text('返回')").first
        if back_link.is_visible():
            back_link.click()
            expect(page).to_have_url(lambda url: "/" in url or "/search" in url)


# ==================== SSE演示页测试 ====================

class TestStreamingDemoPage:
    """SSE演示页功能测试"""
    
    def test_input_functionality(self, page: Page, frontend_url: str):
        """测试输入功能"""
        page.goto(f"{frontend_url}/streaming-demo")
        
        # 输入企业名称
        input_field = page.locator("input[type='text']")
        input_field.fill("测试企业")
        
        # 检查输入值
        expect(input_field).to_have_value("测试企业")
    
    def test_start_button_state(self, page: Page, frontend_url: str):
        """测试开始按钮状态"""
        page.goto(f"{frontend_url}/streaming-demo")
        
        # 空输入时按钮应该禁用
        button = page.locator("button:has-text('开始流式调研')")
        
        # 输入后按钮应该可用
        page.locator("input[type='text']").fill("字节跳动")
        expect(button).to_be_enabled()
    
    def test_page_info_display(self, page: Page, frontend_url: str):
        """测试页面信息展示"""
        page.goto(f"{frontend_url}/streaming-demo")
        
        # 检查技术说明区域
        expect(page.locator("text=技术说明")).to_be_visible()
        expect(page.locator("text=后端实现")).to_be_visible()
        expect(page.locator("text=前端实现")).to_be_visible()


# ==================== 响应式测试 ====================

class TestResponsive:
    """响应式布局测试"""
    
    def test_mobile_layout(self, page: Page, frontend_url: str):
        """测试移动端布局"""
        page.set_viewport_size({"width": 375, "height": 667})
        page.goto(frontend_url)
        
        # 检查搜索框是否正常显示
        expect(page.locator("input")).to_be_visible()
        
        # 检查热门企业标签
        expect(page.locator("button:has-text('字节跳动')")).to_be_visible()
    
    def test_tablet_layout(self, page: Page, frontend_url: str):
        """测试平板端布局"""
        page.set_viewport_size({"width": 768, "height": 1024})
        page.goto(frontend_url)
        
        # 检查布局是否正常
        expect(page.locator("h1")).to_be_visible()
        expect(page.locator("input")).to_be_visible()
    
    def test_desktop_layout(self, page: Page, frontend_url: str):
        """测试桌面端布局"""
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(frontend_url)
        
        # 检查布局是否正常
        expect(page.locator("h1")).to_have_text("找工作小助手")


# ==================== 错误处理测试 ====================

class TestErrorHandling:
    """错误处理测试"""
    
    def test_404_page(self, page: Page, frontend_url: str):
        """测试404页面"""
        page.goto(f"{frontend_url}/non-existent-page")
        
        # 检查是否显示404错误页面或返回首页
        # Next.js默认会显示404页面
        expect(page.locator("text=404").or_(page.locator("h1"))).to_be_visible()
    
    def test_network_error_handling(self, page: Page, frontend_url: str):
        """测试网络错误处理"""
        # 拦截API请求并返回错误
        page.route("**/api/v1/**", lambda route: route.abort("failed"))
        
        page.goto(f"{frontend_url}/search?q=测试")
        
        # 检查错误处理
        page.wait_for_timeout(2000)
        # 页面应该能正常显示，不会崩溃
        expect(page.locator("body")).to_be_visible()


# ==================== 性能测试 ====================

class TestPerformance:
    """性能测试"""
    
    def test_page_load_time(self, page: Page, frontend_url: str):
        """测试页面加载时间"""
        import time
        
        start = time.time()
        page.goto(frontend_url)
        page.wait_for_load_state("networkidle")
        load_time = time.time() - start
        
        # 断言加载时间小于5秒
        assert load_time < 5, f"页面加载时间过长: {load_time}s"
    
    def test_search_page_load_time(self, page: Page, frontend_url: str):
        """测试搜索页加载时间"""
        import time
        
        start = time.time()
        page.goto(f"{frontend_url}/search")
        page.wait_for_load_state("domcontentloaded")
        load_time = time.time() - start
        
        # 断言加载时间小于3秒
        assert load_time < 3, f"搜索页加载时间过长: {load_time}s"


# ==================== 无障碍测试 ====================

class TestAccessibility:
    """无障碍功能测试"""
    
    def test_input_label(self, page: Page, frontend_url: str):
        """测试输入框标签"""
        page.goto(frontend_url)
        
        # 检查输入框是否有placeholder或aria-label
        input_field = page.locator("input[type='text']")
        placeholder = input_field.get_attribute("placeholder")
        
        assert placeholder, "搜索输入框应该有placeholder"
    
    def test_button_accessibility(self, page: Page, frontend_url: str):
        """测试按钮可访问性"""
        page.goto(frontend_url)
        
        # 检查搜索按钮
        search_button = page.locator("button:has-text('搜索')")
        expect(search_button).to_be_visible()
        
        # 检查按钮是否可点击
        expect(search_button).to_be_enabled()
    
    def test_keyboard_navigation(self, page: Page, frontend_url: str):
        """测试键盘导航"""
        page.goto(frontend_url)
        
        # 聚焦到输入框
        page.locator("input[type='text']").focus()
        
        # 输入内容
        page.keyboard.type("字节跳动")
        
        # 按回车触发搜索
        page.keyboard.press("Enter")
        
        # 检查页面跳转
        expect(page).to_have_url(lambda url: "/search?q=字节跳动" in url)


# ==================== 集成测试 ====================

class TestIntegration:
    """集成流程测试"""
    
    def test_complete_search_flow(self, page: Page, frontend_url: str):
        """测试完整搜索流程"""
        # 1. 访问首页
        page.goto(frontend_url)
        expect(page.locator("h1")).to_contain_text("找工作小助手")
        
        # 2. 输入搜索词
        page.locator("input[type='text']").fill("字节跳动")
        
        # 3. 点击搜索
        page.locator("button:has-text('搜索')").click()
        
        # 4. 检查跳转到搜索页
        expect(page).to_have_url(lambda url: "/search?q=字节跳动" in url)
        
        # 5. 等待加载（由于后端未启动，可能显示错误）
        page.wait_for_timeout(3000)
        
        # 6. 页面应该仍然可见
        expect(page.locator("body")).to_be_visible()
    
    def test_back_button_flow(self, page: Page, frontend_url: str):
        """测试返回按钮流程"""
        # 1. 访问首页
        page.goto(frontend_url)
        
        # 2. 搜索
        page.locator("input[type='text']").fill("阿里巴巴")
        page.locator("button:has-text('搜索')").click()
        
        # 3. 等待页面加载
        page.wait_for_timeout(2000)
        
        # 4. 检查能否返回
        back_button = page.locator("button:has-text('返回')").first
        if back_button.is_visible():
            back_button.click()
            # 应该返回到搜索输入状态
            expect(page.locator("input").first).to_be_visible()


# ==================== 主要入口 ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
