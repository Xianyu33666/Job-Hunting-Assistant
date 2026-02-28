"""
LLM服务模块 - 多模型支持
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMProvider(ABC):
    """LLM提供商抽象基类"""
    
    def __init__(self, name: str, priority: int = 99):
        self.name = name
        self.priority = priority
        self._client: Optional[BaseChatModel] = None
    
    @abstractmethod
    def initialize(self) -> bool:
        """初始化LLM客户端，返回是否成功"""
        pass
    
    @abstractmethod
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """发送聊天请求"""
        pass
    
    @property
    def is_available(self) -> bool:
        """是否可用"""
        return self._client is not None


class OpenAIProvider(LLMProvider):
    """OpenAI提供商"""
    
    def __init__(self):
        super().__init__("openai", priority=1)
    
    def initialize(self) -> bool:
        if not settings.OPENAI_API_KEY:
            logger.warning("OpenAI API key not configured")
            return False
        
        try:
            self._client = ChatOpenAI(
                model=settings.OPENAI_MODEL,
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
                temperature=0.3,
                max_tokens=2000,
            )
            logger.info("OpenAI provider initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI provider: {e}")
            return False
    
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("OpenAI provider not initialized")
        
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))
        
        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class AnthropicProvider(LLMProvider):
    """Anthropic Claude提供商"""
    
    def __init__(self):
        super().__init__("anthropic", priority=2)
    
    def initialize(self) -> bool:
        if not settings.ANTHROPIC_API_KEY:
            logger.warning("Anthropic API key not configured")
            return False
        
        try:
            self._client = ChatAnthropic(
                model=settings.ANTHROPIC_MODEL,
                api_key=settings.ANTHROPIC_API_KEY,
                temperature=0.3,
                max_tokens=2000,
            )
            logger.info("Anthropic provider initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Anthropic provider: {e}")
            return False
    
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("Anthropic provider not initialized")
        
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))
        
        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class DeepSeekProvider(LLMProvider):
    """DeepSeek提供商"""
    
    def __init__(self):
        super().__init__("deepseek", priority=3)
    
    def initialize(self) -> bool:
        if not settings.DEEPSEEK_API_KEY:
            logger.warning("DeepSeek API key not configured")
            return False
        
        try:
            # DeepSeek使用OpenAI兼容接口
            self._client = ChatOpenAI(
                model=settings.DEEPSEEK_MODEL,
                api_key=settings.DEEPSEEK_API_KEY,
                base_url=settings.DEEPSEEK_BASE_URL,
                temperature=0.3,
                max_tokens=2000,
            )
            logger.info("DeepSeek provider initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize DeepSeek provider: {e}")
            return False
    
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("DeepSeek provider not initialized")
        
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))
        
        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class QwenProvider(LLMProvider):
    """阿里千问(Qwen)提供商 - 国内首选"""
    
    def __init__(self):
        # 千问优先级设为2.5，介于Anthropic和DeepSeek之间
        super().__init__("qwen", priority=2)
    
    def initialize(self) -> bool:
        if not settings.DASHSCOPE_API_KEY:
            logger.warning("DashScope API key not configured")
            return False
        
        try:
            # 千问使用OpenAI兼容接口
            self._client = ChatOpenAI(
                model=settings.QWEN_MODEL,
                api_key=settings.DASHSCOPE_API_KEY,
                base_url=settings.QWEN_BASE_URL,
                temperature=0.3,
                max_tokens=2000,
            )
            logger.info(f"Qwen provider initialized successfully with model: {settings.QWEN_MODEL}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Qwen provider: {e}")
            return False
    
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("Qwen provider not initialized")
        
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))
        
        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class MockProvider(LLMProvider):
    """模拟LLM提供商 - 用于测试或无API密钥时"""

    def __init__(self):
        super().__init__("mock", priority=99)

    def initialize(self) -> bool:
        """初始化模拟提供商"""
        self._client = True  # 模拟已初始化
        logger.info("Mock provider initialized")
        return True

    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """返回模拟响应"""
        return "[模拟响应] 这是一个测试回复。请配置真实的LLM API密钥以获得实际结果。"

    @property
    def is_available(self) -> bool:
        return True


class OllamaProvider(LLMProvider):
    """Ollama本地开源LLM提供商"""

    def __init__(self):
        super().__init__("ollama", priority=1)

    def initialize(self) -> bool:
        if not settings.OLLAMA_ENABLED:
            logger.warning("Ollama provider is disabled")
            return False

        try:
            from langchain_community.chat_models import ChatOllama
            self._client = ChatOllama(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.OLLAMA_MODEL,
                temperature=0.3,
            )
            logger.info(f"Ollama provider initialized with model: {settings.OLLAMA_MODEL}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Ollama provider: {e}")
            return False

    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("Ollama provider not initialized")

        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))

        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class MoonshotProvider(LLMProvider):
    """Moonshot (月之暗面/Kimi) 提供商"""

    def __init__(self):
        super().__init__("moonshot", priority=2)

    def initialize(self) -> bool:
        if not settings.MOONSHOT_API_KEY:
            logger.warning("Moonshot API key not configured")
            return False

        try:
            self._client = ChatOpenAI(
                model=settings.MOONSHOT_MODEL,
                api_key=settings.MOONSHOT_API_KEY,
                base_url=settings.MOONSHOT_BASE_URL,
                temperature=0.3,
                max_tokens=2000,
            )
            logger.info(f"Moonshot provider initialized with model: {settings.MOONSHOT_MODEL}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Moonshot provider: {e}")
            return False

    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("Moonshot provider not initialized")

        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))

        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class ZhipuProvider(LLMProvider):
    """智谱AI (GLM) 提供商"""

    def __init__(self):
        super().__init__("zhipu", priority=2)

    def initialize(self) -> bool:
        if not settings.ZHIPU_API_KEY:
            logger.warning("Zhipu API key not configured")
            return False

        try:
            self._client = ChatOpenAI(
                model=settings.ZHIPU_MODEL,
                api_key=settings.ZHIPU_API_KEY,
                base_url=settings.ZHIPU_BASE_URL,
                temperature=0.3,
                max_tokens=2000,
            )
            logger.info(f"Zhipu provider initialized with model: {settings.ZHIPU_MODEL}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Zhipu provider: {e}")
            return False

    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        if not self._client:
            raise RuntimeError("Zhipu provider not initialized")

        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            else:
                langchain_messages.append(HumanMessage(content=msg["content"]))

        response = await self._client.ainvoke(langchain_messages, **kwargs)
        return response.content


class LLMFactory:
    """LLM工厂类 - 管理多个LLM提供商"""
    
    _instance: Optional["LLMFactory"] = None
    _providers: Dict[str, LLMProvider] = {}
    _initialized: bool = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def initialize(self):
        """初始化所有LLM提供商"""
        if self._initialized:
            return
        
        providers = [
            OpenAIProvider(),
            AnthropicProvider(),
            QwenProvider(),
            DeepSeekProvider(),
            OllamaProvider(),  # 本地开源LLM
            MoonshotProvider(),  # 月之暗面/Kimi
            ZhipuProvider(),  # 智谱AI/GLM
        ]
        
        for provider in providers:
            if provider.initialize():
                self._providers[provider.name] = provider
        
        if not self._providers:
            logger.warning("No LLM provider available. Please configure at least one API key.")
            # 创建一个模拟的提供商用于测试
            self._providers['mock'] = MockProvider()
        
        self._initialized = True
        logger.info(f"LLM Factory initialized with {len(self._providers)} providers")
    
    def get_provider(self, name: Optional[str] = None) -> LLMProvider:
        """
        获取LLM提供商
        
        Args:
            name: 指定提供商名称，None则按优先级自动选择
            
        Returns:
            LLMProvider实例
        """
        if not self._initialized:
            self.initialize()
        
        if name:
            if name not in self._providers:
                raise ValueError(f"Provider '{name}' not found or not available")
            return self._providers[name]
        
        # 按优先级排序，返回第一个可用的
        sorted_providers = sorted(
            self._providers.values(),
            key=lambda p: p.priority
        )
        return sorted_providers[0]
    
    def get_available_providers(self) -> List[str]:
        """获取所有可用的提供商名称"""
        if not self._initialized:
            self.initialize()
        return list(self._providers.keys())
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        provider: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        发送聊天请求（带自动重试和供应商回退）

        Args:
            messages: 消息列表
            provider: 指定提供商，None则自动选择
            **kwargs: 额外参数

        Returns:
            LLM响应文本
        """
        # 如果指定了提供商，直接使用
        if provider:
            llm = self.get_provider(provider)
            return await llm.chat(messages, **kwargs)

        # 否则按优先级尝试多个提供商
        sorted_providers = sorted(
            self._providers.values(),
            key=lambda p: p.priority
        )

        last_error = None
        for llm in sorted_providers:
            try:
                return await llm.chat(messages, **kwargs)
            except Exception as e:
                logger.warning(
                    "llm_provider_failed",
                    provider=llm.name,
                    error=str(e)
                )
                last_error = e
                continue

        # 所有提供商都失败
        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")


# 全局LLM工厂实例
llm_factory = LLMFactory()
