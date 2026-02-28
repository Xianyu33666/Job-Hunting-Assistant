"""
Browser-Use 集成模块
用于AI驱动的浏览器自动化和网页抓取
增强反爬绕过能力
"""
import random
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.llm.factory import llm_factory

logger = get_logger(__name__)


class BrowserUseIntegration:
    """Browser-Use集成类 - 增强版"""

    # 常用 User-Agent 列表
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    ]

    def __init__(self):
        self._available = False
        self._init_error = None
        self._browser = None
        self._initialized = False

    def _create_browser_config(self) -> Any:
        """创建增强的反爬绕过浏览器配置"""
        from browser_use import BrowserConfig, BrowserContextConfig

        # 随机选择 User-Agent
        user_agent = random.choice(self.USER_AGENTS)

        # 创建浏览器上下文配置
        context_config = BrowserContextConfig(
            # 等待时间配置 - 模拟人类行为
            minimum_wait_page_load_time=0.8,
            wait_for_network_idle_page_load_time=2.0,
            maximum_wait_page_load_time=8.0,
            wait_between_actions=random.uniform(0.5, 1.5),

            # 浏览器窗口大小
            browser_window_size={
                "width": random.randint(1280, 1920),
                "height": random.randint(900, 1080),
            },

            # 设置 User-Agent
            user_agent=user_agent,

            # 不加载图片以提高速度（可选）
            # save_downloads=False,
        )

        # 创建浏览器配置
        browser_config = BrowserConfig(
            headless=True,  # 无头模式
            disable_security=False,  # 保持安全以避免被检测
            extra_chromium_args=[
                "--disable-blink-features=AutomationControlled",  # 隐藏自动化特征
                "--disable-dev-shm-usage",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-web-security",  # 允许跨域
                "--disable-extensions",
                "--disable-plugins",
                "--disable-popup-blocking",
                "--ignore-certificate-errors",
                "--allow-running-insecure-content",
            ],
            new_context_config=context_config,
        )

        # 添加代理支持
        from app.tools.proxy_pool import proxy_pool
        if proxy_pool.is_enabled:
            proxy = proxy_pool.get_random_proxy()
            if proxy:
                browser_config.proxy = {
                    "server": f"{proxy.protocol}://{proxy.host}:{proxy.port}",
                }
                if proxy.username and proxy.password:
                    browser_config.proxy["username"] = proxy.username
                    browser_config.proxy["password"] = proxy.password
                logger.info("browser_use_using_proxy", host=proxy.host, port=proxy.port)

        return browser_config

    async def initialize(self) -> bool:
        """初始化Browser-Use"""
        if self._initialized and self._available:
            return True

        try:
            from browser_use import Browser

            # 使用增强配置
            config = self._create_browser_config()
            self._browser = Browser(config=config)
            self._available = True
            self._initialized = True
            logger.info("browser_use_initialized", config={
                "user_agent": config.new_context_config.user_agent,
                "window_size": config.new_context_config.browser_window_size,
            })
            return True

        except ImportError as e:
            self._init_error = f"Browser-Use not installed: {e}"
            logger.warning("browser_use_not_installed", error=str(e))
            return False
        except Exception as e:
            self._init_error = str(e)
            logger.error("browser_use_init_failed", error=str(e))
            return False

    @property
    def is_available(self) -> bool:
        """检查是否可用"""
        return self._available
    
    async def scrape_job_platform(
        self,
        company_name: str,
        platform: str = "boss",
        task: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        抓取招聘平台信息
        
        Args:
            company_name: 企业名称
            platform: 平台类型 (boss/lagou/maimai)
            task: 自定义任务描述
            
        Returns:
            抓取结果
        """
        if not self._available:
            return {
                "success": False,
                "error": self._init_error or "Browser-Use not available",
                "data": None
            }
        
        try:
            from browser_use import Agent
            
            # 平台URL映射
            platform_urls = {
                "boss": "https://www.zhipin.com",
                "lagou": "https://www.lagou.com",
                "maimai": "https://maimai.cn",
                "glassdoor": "https://www.glassdoor.com"
            }
            
            base_url = platform_urls.get(platform, platform_urls["boss"])
            
            # 构建任务
            if task is None:
                task = f"""
                Go to {base_url} and search for company "{company_name}".
                Extract the following information:
                1. Company introduction and overview
                2. Employee reviews and ratings
                3. Salary information for different positions
                4. Interview experiences
                5. Company benefits and culture
                
                Return the information in a structured format.
                """
            
            # 获取LLM
            llm = llm_factory.get_provider()
            
            # 创建Agent
            agent = Agent(
                task=task,
                llm=llm,
                browser=self._browser
            )
            
            logger.info(
                "browser_use_scraping",
                company=company_name,
                platform=platform
            )
            
            # 执行抓取
            history = await agent.run()
            
            # 提取结果
            result_data = {
                "company_name": company_name,
                "platform": platform,
                "url": base_url,
                "history": history,
                "extracted_data": self._extract_data_from_history(history)
            }
            
            logger.info(
                "browser_use_scraping_completed",
                company=company_name,
                platform=platform
            )
            
            return {
                "success": True,
                "error": None,
                "data": result_data
            }
            
        except Exception as e:
            logger.error(
                "browser_use_scraping_failed",
                company=company_name,
                platform=platform,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "data": None
            }
    
    async def scrape_company_website(
        self,
        website_url: str,
        extract_info: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        抓取企业官网信息
        
        Args:
            website_url: 官网URL
            extract_info: 要提取的信息类型
            
        Returns:
            抓取结果
        """
        if not self._available:
            return {
                "success": False,
                "error": "Browser-Use not available",
                "data": None
            }
        
        try:
            from browser_use import Agent
            
            if extract_info is None:
                extract_info = [
                    "company_introduction",
                    "products_services",
                    "company_culture",
                    "career_opportunities",
                    "news_and_updates"
                ]
            
            task = f"""
            Go to {website_url} and explore the website.
            Extract the following information:
            {', '.join(extract_info)}
            
            Navigate through multiple pages if needed.
            Return structured information about the company.
            """
            
            llm = llm_factory.get_provider()
            
            agent = Agent(
                task=task,
                llm=llm,
                browser=self._browser
            )
            
            history = await agent.run()
            
            return {
                "success": True,
                "error": None,
                "data": {
                    "website": website_url,
                    "history": history,
                    "extracted_info": self._extract_data_from_history(history)
                }
            }
            
        except Exception as e:
            logger.error(
                "browser_use_website_failed",
                url=website_url,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "data": None
            }
    
    async def execute_custom_task(
        self,
        task: str,
        max_steps: int = 10
    ) -> Dict[str, Any]:
        """
        执行自定义浏览器任务
        
        Args:
            task: 任务描述
            max_steps: 最大步骤数
            
        Returns:
            执行结果
        """
        if not self._available:
            return {
                "success": False,
                "error": "Browser-Use not available",
                "data": None
            }
        
        try:
            from browser_use import Agent
            
            llm = llm_factory.get_provider()
            
            agent = Agent(
                task=task,
                llm=llm,
                browser=self._browser
            )
            
            history = await agent.run()
            
            return {
                "success": True,
                "error": None,
                "data": {
                    "task": task,
                    "history": history,
                    "steps_taken": len(history) if history else 0
                }
            }
            
        except Exception as e:
            logger.error(
                "browser_use_task_failed",
                task=task,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "data": None
            }
    
    def _extract_data_from_history(self, history: Any) -> Dict[str, Any]:
        """从历史记录中提取数据"""
        # 这里可以根据实际需求解析历史记录
        # Browser-Use的history对象包含详细的执行记录
        return {
            "raw_history": str(history) if history else None,
            "actions_performed": len(history) if history else 0
        }
    
    async def close(self):
        """关闭浏览器"""
        if self._browser:
            try:
                await self._browser.close()
                logger.info("browser_use_closed")
            except Exception as e:
                logger.error("browser_use_close_error", error=str(e))
    
    def get_supported_platforms(self) -> List[Dict[str, str]]:
        """获取支持的平台列表"""
        return [
            {"id": "boss", "name": "BOSS直聘", "url": "https://www.zhipin.com"},
            {"id": "lagou", "name": "拉勾网", "url": "https://www.lagou.com"},
            {"id": "maimai", "name": "脉脉", "url": "https://maimai.cn"},
            {"id": "glassdoor", "name": "Glassdoor", "url": "https://www.glassdoor.com"}
        ]

    async def scrape_company_registration_info(
        self,
        company_name: str,
        sources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        抓取企业工商注册信息
        
        Args:
            company_name: 企业名称
            sources: 数据源列表，可选 ['aiqicha', 'tianyancha', 'qichacha', 'baike']
            
        Returns:
            企业工商信息
        """
        if not self._available:
            return {
                "success": False,
                "error": self._init_error or "Browser-Use not available",
                "data": None
            }
        
        try:
            from browser_use import Agent
            
            if sources is None:
                sources = ['aiqicha']
            
            source_urls = {
                "aiqicha": f"https://aiqicha.baidu.com/s?q={company_name}",
                "tianyancha": f"https://www.tianyancha.com/search?key={company_name}",
                "qichacha": f"https://www.qcc.com/web/search?key={company_name}",
                "baike": f"https://baike.baidu.com/search?word={company_name}"
            }
            
            task = f"""
            你是一个专业的企业信息采集助手。请完成以下任务：
            
            1. 访问 {source_urls.get(sources[0], source_urls['aiqicha'])}
            2. 在搜索结果中找到与"{company_name}"最匹配的企业
            3. 点击进入该企业的详情页面
            4. 从页面中提取以下工商登记信息：
               - 企业全称（完整的工商注册名称）
               - 统一社会信用代码（18位代码）
               - 法定代表人姓名
               - 注册资本金额
               - 成立日期
               - 经营状态（存续/在业/注销等）
               - 所属行业
               - 注册地址
               - 经营范围（简要描述）
            
            5. 请以JSON格式返回提取的信息：
            {{
                "name": "企业全称",
                "credit_code": "统一社会信用代码",
                "legal_person": "法定代表人",
                "registered_capital": "注册资本",
                "establishment_date": "成立日期",
                "status": "经营状态",
                "industry": "所属行业",
                "address": "注册地址",
                "business_scope": "经营范围"
            }}
            
            如果某项信息无法找到，请填写null。
            """
            
            llm = llm_factory.get_provider()
            
            agent = Agent(
                task=task,
                llm=llm,
                browser=self._browser
            )
            
            logger.info(
                "browser_use_scraping_registration",
                company=company_name,
                sources=sources
            )
            
            history = await agent.run()
            
            extracted_data = self._parse_company_info_from_history(history, company_name)
            
            logger.info(
                "browser_use_registration_completed",
                company=company_name,
                found=bool(extracted_data.get("name"))
            )
            
            return {
                "success": True,
                "error": None,
                "data": extracted_data
            }
            
        except Exception as e:
            logger.error(
                "browser_use_registration_failed",
                company=company_name,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "data": None
            }
    
    def _parse_company_info_from_history(
        self,
        history: Any,
        company_name: str
    ) -> Dict[str, Any]:
        """从浏览器历史记录中解析企业信息"""
        import json
        import re
        
        result = {
            "name": company_name,
            "credit_code": None,
            "legal_person": None,
            "registered_capital": None,
            "establishment_date": None,
            "status": None,
            "industry": None,
            "address": None,
            "business_scope": None,
            "source": "browser_use"
        }
        
        if not history:
            return result
        
        history_str = str(history)
        
        json_match = re.search(r'\{[^{}]*"name"[^{}]*\}', history_str)
        if json_match:
            try:
                parsed = json.loads(json_match.group())
                result.update({
                    k: v for k, v in parsed.items() 
                    if k in result and v is not None
                })
            except json.JSONDecodeError:
                pass
        
        credit_code_match = re.search(r'[0-9A-Z]{18}', history_str)
        if credit_code_match and not result.get("credit_code"):
            result["credit_code"] = credit_code_match.group()
        
        return result


# 全局实例
browser_use_integration = BrowserUseIntegration()
