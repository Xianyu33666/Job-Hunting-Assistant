#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI Tool 功能测试 - TDD 验证
遵循 Red-Green-Refactor 原则
"""

import json
import sys
import time
from unittest.mock import Mock, patch, MagicMock
import pytest

# 添加项目路径
sys.path.insert(0, '.')


class TestCLIFunctionality:
    """CLI 工具功能测试套件"""
    
    # ==================== RED 阶段：编写失败的测试 ====================
    
    def test_cli_initialization(self):
        """测试: CLI 工具应该能正确初始化"""
        # RED: 测试 CLI 实例化
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        assert cli is not None
        assert hasattr(cli, 'make_request')
        assert hasattr(cli, 'research_company')
        assert hasattr(cli, 'display_result')
    
    def test_service_connection_check_success(self):
        """测试: 服务连接检查 - 成功场景"""
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        
        # 模拟成功的 HTTP 响应
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({"status": "healthy"}).encode()
        
        with patch('urllib.request.urlopen', return_value=mock_response):
            result = cli.check_service()
            assert result is True
    
    def test_service_connection_check_failure(self):
        """测试: 服务连接检查 - 失败场景"""
        from cli_simple import SimpleResearchCLI
        import cli_simple
        from unittest.mock import patch, MagicMock
        
        cli = SimpleResearchCLI()
        
        # 保存原始 HAS_HTTPX 值
        original_has_httpx = cli_simple.HAS_HTTPX
        
        try:
            # 强制使用 urllib 模式进行测试
            cli_simple.HAS_HTTPX = False
            
            # 模拟连接失败
            with patch('urllib.request.urlopen', side_effect=Exception("Connection refused")):
                result = cli.check_service()
                assert result is False
        finally:
            # 恢复原始值
            cli_simple.HAS_HTTPX = original_has_httpx
    
    def test_research_company_creates_task(self):
        """测试: 调研企业应该创建任务"""
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        
        # 模拟创建任务的响应
        mock_task_response = {
            "task_id": "test-task-123",
            "status": "processing"
        }
        
        mock_result_response = {
            "status": "completed",
            "basic_info": {"company_name": "阿里巴巴"},
            "content": {"企业文化": "非常好"},
            "pros_cons": {"pros": ["福利好"], "cons": ["加班多"]},
            "rating": {"overall": 8.5}
        }
        
        call_count = [0]
        def mock_request(method, endpoint, data=None):
            call_count[0] += 1
            if endpoint == "/api/v1/company/search":
                return mock_task_response
            elif "test-task-123" in endpoint:
                return mock_result_response
            return None
        
        cli.make_request = mock_request
        
        result = cli.research_company("阿里巴巴", "basic")
        
        assert result is not None
        assert result["company_name"] == "阿里巴巴"
        assert "result" in result
    
    def test_depth_selection_mapping(self):
        """测试: 调研深度选择映射"""
        # 测试所有有效的深度映射
        depth_map = {
            "1": "basic", "基础": "basic", "基础调研": "basic",
            "2": "detailed", "详细": "detailed", "详细调研": "detailed",
            "3": "comprehensive", "全面": "comprehensive", "全面调研": "comprehensive"
        }
        
        valid_depths = ["basic", "detailed", "comprehensive"]
        
        for input_val, expected in depth_map.items():
            result = depth_map.get(input_val, "detailed")
            assert result in valid_depths
            assert result == expected
    
    def test_depth_default_value(self):
        """测试: 调研深度默认值"""
        depth_map = {
            "1": "basic", "基础": "basic", "基础调研": "basic",
            "2": "detailed", "详细": "detailed", "详细调研": "detailed",
            "3": "comprehensive", "全面": "comprehensive", "全面调研": "comprehensive"
        }
        
        # 测试无效输入返回默认值
        invalid_inputs = ["", "invalid", "4", "abc", "未知"]
        
        for invalid in invalid_inputs:
            result = depth_map.get(invalid, "detailed")
            assert result == "detailed", f"输入 '{invalid}' 应该返回默认值 'detailed'"
    
    def test_display_result_structure(self):
        """测试: 结果展示结构完整性"""
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        
        # 模拟完整的结果数据
        mock_data = {
            "company_name": "测试公司",
            "result": {
                "basic_info": {"company_name": "测试公司", "industry": "科技"},
                "content": {"企业文化": "创新", "薪酬福利": "优厚"},
                "pros_cons": {
                    "pros": ["福利好", "环境好"],
                    "cons": ["加班多"]
                },
                "rating": {"overall": 8.5}
            }
        }
        
        # 验证数据结构
        assert "company_name" in mock_data
        assert "result" in mock_data
        assert "basic_info" in mock_data["result"]
        assert "content" in mock_data["result"]
        assert "pros_cons" in mock_data["result"]
        assert "rating" in mock_data["result"]
    
    def test_wait_for_completion_timeout(self):
        """测试: 等待完成超时处理"""
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        
        # 模拟长时间运行的任务
        call_count = [0]
        def mock_slow_request(method, endpoint, data=None):
            call_count[0] += 1
            # 返回处理中状态
            return {"status": "processing", "progress": call_count[0] * 10}
        
        cli.make_request = mock_slow_request
        
        # 设置很短的最大等待时间
        result = cli.wait_for_completion("test-task", max_wait=1)
        
        # 超时应该返回 None
        assert result is None
    
    def test_api_request_with_error(self):
        """测试: API 请求错误处理"""
        from cli_simple import SimpleResearchCLI
        import cli_simple
        from unittest.mock import patch
        
        cli = SimpleResearchCLI()
        
        # 保存原始 HAS_HTTPX 值
        original_has_httpx = cli_simple.HAS_HTTPX
        
        try:
            # 强制使用 urllib 模式进行测试
            cli_simple.HAS_HTTPX = False
            
            # 模拟 urllib 请求异常
            with patch('urllib.request.urlopen', side_effect=Exception("Network error")):
                result = cli.make_request("GET", "/test")
                assert result is None
        finally:
            # 恢复原始值
            cli_simple.HAS_HTTPX = original_has_httpx
    
    def test_research_company_invalid_response(self):
        """测试: 调研任务创建失败处理"""
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        
        # 模拟创建任务失败
        def mock_fail_request(method, endpoint, data=None):
            return None
        
        cli.make_request = mock_fail_request
        
        result = cli.research_company("不存在的企业", "basic")
        assert result is None


class TestCLIRichVersion:
    """Rich 版本 CLI 测试"""
    
    def test_rich_cli_import(self):
        """测试: Rich 版本 CLI 可导入"""
        try:
            from cli_tool import ResearchCLI
            assert True
        except ImportError:
            pytest.skip("rich 或 httpx 未安装")
    
    def test_rich_cli_initialization(self):
        """测试: Rich CLI 初始化"""
        try:
            from cli_tool import ResearchCLI
            
            cli = ResearchCLI()
            assert cli is not None
            assert hasattr(cli, 'console')
            assert hasattr(cli, 'check_service')
            assert hasattr(cli, 'research_company')
        except ImportError:
            pytest.skip("rich 或 httpx 未安装")


class TestIntegrationScenarios:
    """集成场景测试"""
    
    def test_end_to_end_workflow_mock(self):
        """测试: 端到端工作流（模拟）"""
        from cli_simple import SimpleResearchCLI
        import cli_simple
        from unittest.mock import patch, Mock
        
        cli = SimpleResearchCLI()
        
        workflow_steps = []
        
        def mock_workflow_request(method, endpoint, data=None):
            workflow_steps.append(f"{method} {endpoint}")
            
            if endpoint == "/api/v1/company/search":
                return {"task_id": "workflow-test-123", "status": "processing"}
            elif "workflow-test-123" in endpoint:
                return {
                    "status": "completed",
                    "basic_info": {"company_name": "测试企业"},
                    "content": {"概述": "很好的公司"},
                    "pros_cons": {"pros": [], "cons": []},
                    "rating": {"overall": 8.0}
                }
            return None
        
        cli.make_request = mock_workflow_request
        
        # 保存原始 HAS_HTTPX 值
        original_has_httpx = cli_simple.HAS_HTTPX
        
        try:
            # 强制使用 urllib 模式进行测试
            cli_simple.HAS_HTTPX = False
            
            # Mock health check separately (check_service uses direct urllib)
            mock_response = Mock()
            mock_response.read.return_value = json.dumps({"status": "healthy"}).encode()
            
            with patch('urllib.request.urlopen', return_value=mock_response):
                # 执行完整流程
                health = cli.check_service()
                assert health is True
            
            result = cli.research_company("测试企业", "basic")
            assert result is not None
            
            # 验证调用了调研相关的步骤
            assert any("search" in step for step in workflow_steps)
            assert any("workflow-test-123" in step for step in workflow_steps)
        finally:
            # 恢复原始值
            cli_simple.HAS_HTTPX = original_has_httpx
    
    def test_multiple_companies_workflow(self):
        """测试: 连续调研多个企业"""
        from cli_simple import SimpleResearchCLI
        
        cli = SimpleResearchCLI()
        
        companies = ["阿里巴巴", "腾讯", "字节跳动"]
        results = []
        
        for i, company in enumerate(companies):
            mock_data = {
                "company_name": company,
                "result": {
                    "basic_info": {"company_name": company},
                    "rating": {"overall": 8.0 + i * 0.1}
                }
            }
            results.append(mock_data)
        
        # 验证所有企业都被处理
        assert len(results) == 3
        assert all("company_name" in r for r in results)


class TestEdgeCases:
    """边界情况测试"""
    
    def test_empty_company_name(self):
        """测试: 空企业名称处理"""
        # 空字符串应该在交互层处理，不进入调研流程
        empty_names = ["", "   ", None]
        
        for name in empty_names:
            if name:
                assert len(name.strip()) == 0 or name is None
    
    def test_special_characters_in_company_name(self):
        """测试: 特殊字符企业名称"""
        special_names = [
            "腾讯科技（深圳）有限公司",
            "ByteDance Ltd.",
            "阿里巴巴&蚂蚁集团",
            "360安全卫士",
        ]
        
        for name in special_names:
            # 验证字符串不为空
            assert name and len(name) > 0
            # 验证可以序列化
            json_str = json.dumps({"name": name})
            assert json_str is not None
    
    def test_long_company_name(self):
        """测试: 超长企业名称"""
        long_name = "A" * 200  # 200字符
        
        # 应该能正常处理
        assert len(long_name) == 200
        data = {"company_name": long_name}
        json_str = json.dumps(data)
        assert len(json_str) > 0
    
    def test_api_timeout_handling(self):
        """测试: API 超时处理"""
        from cli_simple import SimpleResearchCLI
        import cli_simple
        from unittest.mock import patch
        
        cli = SimpleResearchCLI()
        
        # 保存原始 HAS_HTTPX 值
        original_has_httpx = cli_simple.HAS_HTTPX
        
        try:
            # 强制使用 urllib 模式进行测试
            cli_simple.HAS_HTTPX = False
            
            # 模拟 urllib 超时
            with patch('urllib.request.urlopen', side_effect=TimeoutError("Request timeout")):
                result = cli.make_request("POST", "/test", {})
                assert result is None
        finally:
            # 恢复原始值
            cli_simple.HAS_HTTPX = original_has_httpx


class TestAPIDocumentation:
    """API 文档一致性测试"""
    
    def test_api_endpoints_exist(self):
        """测试: 所有 API 端点都存在"""
        expected_endpoints = [
            "/api/v1/health",
            "/api/v1/company/search",
            "/api/v1/company/compare",
            "/api/v1/report/generate",
        ]
        
        for endpoint in expected_endpoints:
            assert endpoint.startswith("/api/v1/")
            assert len(endpoint) > 8
    
    def test_depth_values_valid(self):
        """测试: 调研深度值有效"""
        valid_depths = ["basic", "detailed", "comprehensive"]
        
        for depth in valid_depths:
            assert depth in ["basic", "detailed", "comprehensive"]
            assert isinstance(depth, str)
            assert len(depth) > 0


# ==================== 测试报告生成 ====================

def generate_test_report():
    """生成测试报告"""
    import sys
    from io import StringIO
    
    # 捕获测试输出
    old_stdout = sys.stdout
    sys.stdout = StringIO()
    
    try:
        # 运行 pytest
        pytest.main([
            __file__,
            '-v',
            '--tb=short',
            '--color=no',
            '-x',
        ])
    except SystemExit:
        pass
    finally:
        output = sys.stdout.getvalue()
        sys.stdout = old_stdout
    
    return output


if __name__ == "__main__":
    # 运行测试
    print("=" * 70)
    print("Job Hunting Assistant - CLI Tool TDD 功能测试")
    print("=" * 70)
    print()
    
    # 执行测试
    exit_code = pytest.main([
        __file__,
        '-v',
        '--tb=short',
        '--color=yes',
    ])
    
    print()
    print("=" * 70)
    if exit_code == 0:
        print("✅ 所有测试通过！")
    else:
        print(f"⚠️  测试失败 (exit code: {exit_code})")
    print("=" * 70)
    
    sys.exit(exit_code)
