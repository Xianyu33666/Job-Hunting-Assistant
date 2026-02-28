"""
网页抓取工具 - 用于抓取企业官网、招聘平台等页面内容
"""
import asyncio
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseScraper:
    """网页抓取器基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    async def scrape(self, url: str, **kwargs) -> Dict[str, Any]:
        """抓取网页内容"""
        raise NotImplementedError


class StaticScraper(BaseScraper):
    """静态页面抓取器 - 使用HTTP请求"""
    
    def __init__(self):
        super().__init__("static")
        self.client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()
    
    async def scrape(
        self,
        url: str,
        extract_text: bool = True,
        extract_links: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        抓取静态页面
        
        Args:
            url: 页面URL
            extract_text: 是否提取文本内容
            extract_links: 是否提取链接
        """
        try:
            if not self.client:
                async with self:
                    return await self._do_scrape(url, extract_text, extract_links)
            return await self._do_scrape(url, extract_text, extract_links)
            
        except Exception as e:
            logger.error("static_scrape_failed", url=url, error=str(e))
            return {"success": False, "error": str(e), "url": url}
    
    async def _do_scrape(
        self,
        url: str,
        extract_text: bool,
        extract_links: bool
    ) -> Dict[str, Any]:
        """执行抓取"""
        response = await self.client.get(url)
        response.raise_for_status()
        
        html = response.text
        soup = BeautifulSoup(html, 'html.parser')
        
        result = {
            "success": True,
            "url": url,
            "title": soup.title.string if soup.title else "",
            "html": html[:100000] if len(html) <= 100000 else html[:100000] + "...",
        }
        
        if extract_text:
            # 移除script和style标签
            for script in soup(["script", "style"]):
                script.decompose()
            
            text = soup.get_text(separator='\n', strip=True)
            # 清理空白行
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            result["text"] = '\n'.join(lines[:500])  # 限制文本长度
        
        if extract_links:
            links = []
            for a in soup.find_all('a', href=True):
                href = a['href']
                full_url = urljoin(url, href)
                links.append({
                    "text": a.get_text(strip=True),
                    "url": full_url
                })
            result["links"] = links[:100]  # 限制链接数量
        
        logger.info("static_scrape_success", url=url, title=result["title"])
        return result


class DynamicScraper(BaseScraper):
    """动态页面抓取器 - 使用Playwright渲染JS页面"""
    
    def __init__(self):
        super().__init__("dynamic")
        self._playwright = None
        self._browser = None
    
    async def _init_browser(self):
        """初始化浏览器"""
        try:
            from playwright.async_api import async_playwright
            
            if not self._playwright:
                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(
                    headless=True,
                    args=['--no-sandbox', '--disable-dev-shm-usage']
                )
        except ImportError:
            logger.error("Playwright not installed. Run: pip install playwright && playwright install")
            raise
    
    async def close(self):
        """关闭浏览器"""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
    
    async def scrape(
        self,
        url: str,
        wait_for: Optional[str] = None,
        scroll: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        抓取动态页面
        
        Args:
            url: 页面URL
            wait_for: 等待的选择器
            scroll: 是否滚动页面加载更多内容
        """
        try:
            await self._init_browser()
            
            context = await self._browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()
            
            # 访问页面
            await page.goto(url, wait_until="networkidle", timeout=30000)
            
            # 等待特定元素
            if wait_for:
                await page.wait_for_selector(wait_for, timeout=10000)
            
            # 滚动页面
            if scroll:
                await self._scroll_page(page)
            
            # 获取内容
            title = await page.title()
            html = await page.content()
            
            # 提取文本
            text = await page.evaluate("""() => {
                const scripts = document.querySelectorAll('script, style');
                scripts.forEach(s => s.remove());
                return document.body.innerText;
            }""")
            
            await context.close()
            
            # 清理文本
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            
            result = {
                "success": True,
                "url": url,
                "title": title,
                "html": html[:100000],
                "text": '\n'.join(lines[:500]),
            }
            
            logger.info("dynamic_scrape_success", url=url, title=title)
            return result
            
        except Exception as e:
            logger.error("dynamic_scrape_failed", url=url, error=str(e))
            return {"success": False, "error": str(e), "url": url}
    
    async def _scroll_page(self, page):
        """滚动页面加载更多内容"""
        await page.evaluate("""async () => {
            await new Promise((resolve) => {
                let totalHeight = 0;
                const distance = 300;
                const timer = setInterval(() => {
                    const scrollHeight = document.body.scrollHeight;
                    window.scrollBy(0, distance);
                    totalHeight += distance;
                    
                    if (totalHeight >= scrollHeight) {
                        clearInterval(timer);
                        resolve();
                    }
                }, 100);
            });
        }""")


class ContentExtractor:
    """内容提取器 - 从HTML中提取结构化信息"""
    
    @staticmethod
    def extract_company_info(html: str) -> Dict[str, Any]:
        """从HTML中提取企业信息"""
        soup = BeautifulSoup(html, 'html.parser')
        
        info = {
            "name": "",
            "description": "",
            "industry": "",
            "size": "",
            "location": "",
        }
        
        # 提取标题
        if soup.title:
            info["name"] = soup.title.string
        
        # 提取meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            info["description"] = meta_desc.get('content', '')
        
        # 尝试提取其他信息（根据常见页面结构）
        # 这里可以扩展更多提取规则
        
        return info
    
    @staticmethod
    def extract_job_info(html: str) -> List[Dict[str, Any]]:
        """从招聘页面提取职位信息"""
        soup = BeautifulSoup(html, 'html.parser')
        jobs = []
        
        # 常见招聘列表选择器
        job_selectors = [
            '.job-item',
            '.position-item',
            '[data-job-id]',
            '.recruitment-item',
        ]
        
        for selector in job_selectors:
            items = soup.select(selector)
            if items:
                for item in items[:20]:  # 限制数量
                    job = {
                        "title": item.get_text(strip=True)[:100],
                        "url": "",
                    }
                    # 尝试提取URL
                    link = item.find('a', href=True)
                    if link:
                        job["url"] = link['href']
                    jobs.append(job)
                break
        
        return jobs


class ScraperOrchestrator:
    """抓取编排器 - 协调多种抓取方式"""
    
    def __init__(self):
        self.static_scraper = StaticScraper()
        self.dynamic_scraper = DynamicScraper()
    
    async def scrape_company_website(
        self,
        url: str,
        use_dynamic: bool = False
    ) -> Dict[str, Any]:
        """
        抓取企业官网
        
        Args:
            url: 官网URL
            use_dynamic: 是否使用动态抓取（适用于SPA应用）
        """
        if use_dynamic:
            result = await self.dynamic_scraper.scrape(url, scroll=True)
        else:
            result = await self.static_scraper.scrape(url, extract_text=True)
        
        if result.get("success"):
            # 提取结构化信息
            info = ContentExtractor.extract_company_info(result.get("html", ""))
            result["company_info"] = info
        
        return result
    
    async def scrape_multiple(
        self,
        urls: List[str],
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        并行抓取多个页面
        
        Args:
            urls: URL列表
            max_concurrent: 最大并发数
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scrape_with_limit(url):
            async with semaphore:
                return await self.static_scraper.scrape(url)
        
        tasks = [scrape_with_limit(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error("scrape_exception", url=urls[i], error=str(result))
                processed_results.append({
                    "success": False,
                    "error": str(result),
                    "url": urls[i]
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def close(self):
        """清理资源"""
        await self.dynamic_scraper.close()


# 全局抓取编排器实例
scraper_orchestrator = ScraperOrchestrator()
