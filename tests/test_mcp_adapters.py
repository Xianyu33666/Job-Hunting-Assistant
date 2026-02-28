"""
MCP 适配器测试
测试 MCP 与原生代码的适配和 fallback 机制
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.integrations.mcp_servers.adapters import (
    search_adapter,
    doc_gen_adapter,
    web_fetch_adapter,
    smart_search,
    smart_generate_pdf,
    smart_fetch,
)
from app.integrations.mcp_servers.tools_v2 import mcp_job_tools_v2


class TestSearchAdapter:
    """测试搜索适配器"""
    
    @pytest.mark.asyncio
    async def test_mcp_search_success(self):
        """测试 MCP 搜索成功"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = True
            mock_mcp.is_server_connected.return_value = True
            mock_mcp.call_tool.return_value = {
                "success": True,
                "result": {"data": "test_result"}
            }
            
            result = await search_adapter.search("test query")
            
            assert result["success"] is True
            assert result["source"] == "mcp"
    
    @pytest.mark.asyncio
    async def test_search_fallback_to_native(self):
        """测试搜索回退到原生"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = False
            
            # 模拟原生搜索函数
            async def native_search(query):
                return {"companies": ["Company A"]}
            
            result = await search_adapter.search(
                "test query",
                native_search_fn=native_search
            )
            
            assert result["success"] is True
            assert result["source"] == "fallback"
    
    @pytest.mark.asyncio
    async def test_search_no_backend_available(self):
        """测试没有可用后端时"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = False
            
            result = await search_adapter.search("test query")
            
            assert result["success"] is False
            assert "No search backend available" in result["error"]


class TestDocumentGenerationAdapter:
    """测试文档生成适配器"""
    
    @pytest.mark.asyncio
    async def test_mcp_pdf_generation_success(self):
        """测试 MCP PDF 生成成功"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = True
            mock_mcp.is_server_connected.return_value = True
            mock_mcp.call_tool.return_value = {
                "success": True,
                "result": {"file_path": "/tmp/test.pdf"}
            }
            
            result = await doc_gen_adapter.generate_pdf(
                "# Test",
                "/tmp/test.pdf"
            )
            
            assert result["success"] is True
            assert result["source"] == "mcp"
    
    @pytest.mark.asyncio
    async def test_pdf_fallback_to_native(self):
        """测试 PDF 生成回退到原生"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = False
            
            # 模拟原生生成函数
            def native_generate(content, path):
                return {"success": True, "file_path": path}
            
            result = await doc_gen_adapter.generate_pdf(
                "# Test",
                "/tmp/test.pdf",
                native_generate_fn=native_generate
            )
            
            assert result["success"] is True
            assert result["source"] == "fallback"


class TestWebFetchAdapter:
    """测试网页抓取适配器"""
    
    @pytest.mark.asyncio
    async def test_mcp_fetch_success(self):
        """测试 MCP fetch 成功"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = True
            mock_mcp.is_server_connected.return_value = True
            mock_mcp.call_tool.return_value = {
                "success": True,
                "result": {"content": "<html>Test</html>"}
            }
            
            result = await web_fetch_adapter.fetch_url("https://example.com")
            
            assert result["success"] is True
            assert result["source"] == "mcp"
    
    @pytest.mark.asyncio
    async def test_forced_native_fetch(self):
        """测试强制使用原生抓取"""
        async def native_fetch(url, **kwargs):
            return {"content": "native content"}
        
        result = await web_fetch_adapter.fetch_url(
            "https://example.com",
            use_native=True,
            native_fetch_fn=native_fetch
        )
        
        assert result["success"] is True
        assert result["source"] == "native"
        assert result["forced"] is True


class TestSmartFunctions:
    """测试智能函数"""
    
    @pytest.mark.asyncio
    async def test_smart_search_integration(self):
        """测试智能搜索集成"""
        with patch("app.integrations.mcp_servers.adapters.mcp_manager") as mock_mcp:
            mock_mcp.is_available = True
            mock_mcp.is_server_connected.return_value = False  # 未连接，触发 fallback
            
            with patch("app.services.company_search.search_companies") as mock_native:
                mock_native.return_value = {"companies": []}
                
                result = await smart_search("test query")
                
                assert "source" in result


class TestMCPJobHuntingToolsV2:
    """测试 MCP 工具 V2"""
    
    @pytest.mark.asyncio
    async def test_search_company(self):
        """测试企业搜索"""
        with patch.object(mcp_job_tools_v2, "adapters", {
            "search": MagicMock()
        }):
            mcp_job_tools_v2.adapters["search"].search = AsyncMock(return_value={
                "success": True,
                "data": {"companies": ["Test Corp"]},
                "source": "mcp"
            })
            
            result = await mcp_job_tools_v2.search_company("Test Corp")
            
            assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_get_adapter_status(self):
        """测试获取适配器状态"""
        status = mcp_job_tools_v2.get_adapter_status()
        
        assert "search" in status
        assert "document" in status
        assert "fetch" in status
        assert "mcp_available" in status


class TestBackwardCompatibility:
    """测试向后兼容性"""
    
    def test_old_imports_still_work(self):
        """测试旧导入仍然有效"""
        import warnings
        
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            from app.integrations.mcp_servers.tools import mcp_job_tools
            
            # 应该发出 DeprecationWarning
            assert len(w) == 1
            assert issubclass(w[0].category, DeprecationWarning)
    
    def test_new_imports_work(self):
        """测试新导入有效"""
        from app.integrations.mcp_servers import (
            mcp_job_tools_v2,
            smart_search,
            smart_fetch,
        )
        
        assert mcp_job_tools_v2 is not None
        assert smart_search is not None
        assert smart_fetch is not None
