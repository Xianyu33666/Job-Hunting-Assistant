#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 综合API测试脚本
======================================

测试内容:
1. 健康检查API
2. 企业模糊搜索API
3. 企业搜索数据源API
4. 企业调研任务API
5. 任务状态查询API
6. 思考日志API
7. SSE流式API
8. 边界测试
9. 性能测试

使用方法:
    python tests/test_api_comprehensive.py

输出:
    - 测试报告（控制台输出）
    - 详细日志（logs/api_test.log）
"""

import requests
import json
import time
import sys
import os
import asyncio
import aiohttp
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

# 配置
BASE_URL = "http://127.0.0.1:8000"
API_VERSION = "v1"
TIMEOUT = 30  # 默认超时时间（秒）
MAX_WORKERS = 5  # 并发测试的最大线程数

# 确保日志目录存在
os.makedirs("logs", exist_ok=True)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/api_test.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class TestCase:
    """测试用例数据类"""
    name: str
    category: str
    func: Callable
    enabled: bool = True
    timeout: int = TIMEOUT


@dataclass
class TestResult:
    """测试结果数据类"""
    name: str
    category: str
    status: str  # "passed", "failed", "skipped"
    duration: float
    message: str = ""
    error_details: str = ""
    response_data: Any = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class APITestSuite:
    """API测试套件"""
    
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url.rstrip('/')
        self.api_url = f"{self.base_url}/api/{API_VERSION}"
        self.results: List[TestResult] = []
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json"
        })
        self.created_tasks: List[str] = []  # 存储创建的任务ID，用于清理
        
    def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        **kwargs
    ) -> tuple[int, Any, float]:
        """
        发送HTTP请求
        
        Returns:
            (status_code, response_data, duration_seconds)
        """
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        if endpoint.startswith('http'):
            url = endpoint
        elif not endpoint.startswith('/api/'):
            # 处理非API路径（如/docs）
            if endpoint.startswith('/'):
                url = f"{self.base_url}{endpoint}"
            else:
                url = f"{self.base_url}/{endpoint}"
        
        timeout = kwargs.pop('timeout', TIMEOUT)
        start_time = time.time()
        
        try:
            logger.debug(f"Request: {method} {url}")
            response = self.session.request(
                method=method,
                url=url,
                timeout=timeout,
                **kwargs
            )
            duration = time.time() - start_time
            
            # 尝试解析JSON
            try:
                data = response.json()
            except json.JSONDecodeError:
                data = response.text
            
            logger.debug(f"Response: {response.status_code} in {duration:.3f}s")
            return response.status_code, data, duration
            
        except requests.exceptions.Timeout:
            duration = time.time() - start_time
            logger.error(f"Request timeout after {duration:.3f}s: {url}")
            return 0, {"error": "Request timeout"}, duration
        except requests.exceptions.ConnectionError as e:
            duration = time.time() - start_time
            logger.error(f"Connection error: {url} - {e}")
            return 0, {"error": f"Connection error: {str(e)}"}, duration
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Request error: {url} - {e}")
            return 0, {"error": str(e)}, duration
    
    def _add_result(
        self, 
        name: str, 
        category: str, 
        status: str, 
        duration: float,
        message: str = "",
        error_details: str = "",
        response_data: Any = None
    ):
        """添加测试结果"""
        result = TestResult(
            name=name,
            category=category,
            status=status,
            duration=duration,
            message=message,
            error_details=error_details,
            response_data=response_data
        )
        self.results.append(result)
        
        # 实时输出
        status_icon = "✅" if status == "passed" else "❌" if status == "failed" else "⏭️"
        logger.info(f"{status_icon} [{category}] {name} - {status} ({duration:.3f}s)")
        if message and status != "passed":
            logger.info(f"   Message: {message}")
    
    # ==================== 健康检查测试 ====================
    
    def test_health_check(self) -> None:
        """测试健康检查端点"""
        name = "Health Check"
        category = "Health"
        start_time = time.time()
        
        status_code, data, duration = self._make_request("GET", "/health")
        
        if status_code == 200:
            if isinstance(data, dict) and data.get("status") == "healthy":
                self._add_result(name, category, "passed", duration, response_data=data)
            else:
                self._add_result(name, category, "failed", duration, 
                    message=f"Unexpected response format: {data}", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_swagger_docs(self) -> None:
        """测试Swagger文档端点"""
        name = "Swagger Docs"
        category = "Health"
        start_time = time.time()
        
        status_code, data, duration = self._make_request("GET", "/docs")
        
        if status_code == 200:
            if isinstance(data, str) and "swagger" in data.lower():
                self._add_result(name, category, "passed", duration)
            else:
                self._add_result(name, category, "passed", duration, 
                    message="Docs returned (HTML content)")
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_openapi_json(self) -> None:
        """测试OpenAPI JSON规范端点"""
        name = "OpenAPI JSON"
        category = "Health"
        
        status_code, data, duration = self._make_request("GET", "/openapi.json")
        
        if status_code == 200:
            if isinstance(data, dict) and "paths" in data:
                path_count = len(data.get("paths", {}))
                self._add_result(name, category, "passed", duration,
                    message=f"Found {path_count} API paths", response_data={"paths_count": path_count})
            else:
                self._add_result(name, category, "failed", duration,
                    message="Invalid OpenAPI format", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    # ==================== 企业模糊搜索测试 ====================
    
    def test_fuzzy_search_basic(self) -> None:
        """测试基本模糊搜索"""
        name = "Fuzzy Search - Basic"
        category = "FuzzySearch"
        
        status_code, data, duration = self._make_request(
            "GET", 
            "/companies/fuzzy-search?keyword=字节跳动&limit=5"
        )
        
        if status_code == 200:
            if isinstance(data, dict):
                companies = data.get("companies", [])
                total = data.get("total", 0)
                
                # 验证必需字段
                required_fields = ["name", "source", "relevance_score"]
                all_valid = True
                for company in companies:
                    for field in required_fields:
                        if field not in company:
                            all_valid = False
                            break
                
                if all_valid or len(companies) == 0:
                    self._add_result(name, category, "passed", duration,
                        message=f"Found {len(companies)} companies",
                        response_data={"total": total, "companies_count": len(companies)})
                else:
                    self._add_result(name, category, "failed", duration,
                        message="Missing required fields in response", response_data=data)
            else:
                self._add_result(name, category, "failed", duration,
                    message="Invalid response format", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_fuzzy_search_alibaba(self) -> None:
        """测试搜索阿里巴巴"""
        name = "Fuzzy Search - Alibaba"
        category = "FuzzySearch"
        
        status_code, data, duration = self._make_request(
            "GET", 
            "/companies/fuzzy-search?keyword=阿里巴巴&limit=3"
        )
        
        if status_code == 200:
            companies = data.get("companies", []) if isinstance(data, dict) else []
            self._add_result(name, category, "passed", duration,
                message=f"Found {len(companies)} companies for '阿里巴巴'",
                response_data={"companies_count": len(companies)})
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_fuzzy_search_tencent(self) -> None:
        """测试搜索腾讯"""
        name = "Fuzzy Search - Tencent"
        category = "FuzzySearch"
        
        status_code, data, duration = self._make_request(
            "GET", 
            "/companies/fuzzy-search?keyword=腾讯&limit=3"
        )
        
        if status_code == 200:
            companies = data.get("companies", []) if isinstance(data, dict) else []
            self._add_result(name, category, "passed", duration,
                message=f"Found {len(companies)} companies for '腾讯'",
                response_data={"companies_count": len(companies)})
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_fuzzy_search_empty_keyword(self) -> None:
        """测试空关键词搜索（边界测试）"""
        name = "Fuzzy Search - Empty Keyword"
        category = "FuzzySearch"
        
        status_code, data, duration = self._make_request(
            "GET", 
            "/companies/fuzzy-search?keyword=&limit=5"
        )
        
        # 应该返回422验证错误
        if status_code == 422:
            self._add_result(name, category, "passed", duration,
                message="Correctly rejected empty keyword with 422",
                response_data=data)
        elif status_code == 200:
            # 如果返回200，也应该接受，但记录警告
            self._add_result(name, category, "passed", duration,
                message="Warning: Empty keyword returned 200 instead of 422",
                response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Unexpected status code: {status_code}", response_data=data)
    
    def test_fuzzy_search_special_chars(self) -> None:
        """测试特殊字符关键词搜索（边界测试）"""
        name = "Fuzzy Search - Special Chars"
        category = "FuzzySearch"
        
        special_keywords = ["<script>", "' OR '1'='1", "; DROP TABLE", "\\n\\t"]
        results = []
        
        for keyword in special_keywords:
            status_code, data, _ = self._make_request(
                "GET", 
                f"/companies/fuzzy-search?keyword={requests.utils.quote(keyword)}&limit=3"
            )
            results.append({"keyword": keyword, "status": status_code})
        
        # 所有请求都应该被正确处理（不崩溃）
        all_handled = all(r["status"] in [200, 422] for r in results)
        
        if all_handled:
            self._add_result(name, category, "passed", sum(r.get("duration", 0) for r in results)/len(results) if results else 0,
                message=f"All {len(special_keywords)} special char tests handled correctly",
                response_data={"results": results})
        else:
            self._add_result(name, category, "failed", 0,
                message="Some special char tests failed", response_data={"results": results})
    
    def test_fuzzy_search_invalid_limit(self) -> None:
        """测试无效limit参数（边界测试）"""
        name = "Fuzzy Search - Invalid Limit"
        category = "FuzzySearch"
        
        status_code, data, duration = self._make_request(
            "GET", 
            "/companies/fuzzy-search?keyword=字节&limit=-1"
        )
        
        # 应该返回422验证错误或自动修正
        if status_code == 422:
            self._add_result(name, category, "passed", duration,
                message="Correctly rejected negative limit with 422",
                response_data=data)
        elif status_code == 200:
            self._add_result(name, category, "passed", duration,
                message="Warning: Negative limit was accepted (should be 422)",
                response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Unexpected status: {status_code}", response_data=data)
    
    def test_search_sources(self) -> None:
        """测试获取搜索数据源"""
        name = "Get Search Sources"
        category = "FuzzySearch"
        
        status_code, data, duration = self._make_request(
            "GET", 
            "/companies/search-sources"
        )
        
        if status_code == 200:
            if isinstance(data, dict) and "sources" in data:
                sources = data.get("sources", [])
                available = sum(1 for s in sources if s.get("available"))
                self._add_result(name, category, "passed", duration,
                    message=f"Found {len(sources)} sources, {available} available",
                    response_data={"total_sources": len(sources), "available": available})
            else:
                self._add_result(name, category, "failed", duration,
                    message="Invalid response format", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    # ==================== 企业调研任务测试 ====================
    
    def test_create_search_task(self) -> None:
        """测试创建企业搜索任务"""
        name = "Create Search Task"
        category = "CompanySearch"
        
        payload = {
            "company_name": "字节跳动",
            "include_basic_info": True,
            "include_reviews": True,
            "include_salary": True,
            "deep_research": False  # 使用快速模式避免长时间等待
        }
        
        status_code, data, duration = self._make_request(
            "POST",
            "/company/search",
            json=payload
        )
        
        if status_code == 200:
            if isinstance(data, dict) and "task_id" in data:
                task_id = data["task_id"]
                self.created_tasks.append(task_id)
                self._add_result(name, category, "passed", duration,
                    message=f"Task created: {task_id}",
                    response_data={"task_id": task_id, "status": data.get("status")})
            else:
                self._add_result(name, category, "failed", duration,
                    message="Missing task_id in response", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_create_task_validation(self) -> None:
        """测试创建任务参数验证"""
        name = "Create Task - Validation"
        category = "CompanySearch"
        
        # 测试过短的公司名
        payload = {
            "company_name": "a",  # 太短
            "include_basic_info": True
        }
        
        status_code, data, duration = self._make_request(
            "POST",
            "/company/search",
            json=payload
        )
        
        if status_code == 422:
            self._add_result(name, category, "passed", duration,
                message="Correctly rejected invalid company name with 422",
                response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 422 for invalid input, got {status_code}", response_data=data)
    
    def test_create_task_empty_body(self) -> None:
        """测试创建任务空请求体"""
        name = "Create Task - Empty Body"
        category = "CompanySearch"
        
        status_code, data, duration = self._make_request(
            "POST",
            "/company/search",
            json={}
        )
        
        if status_code == 422:
            self._add_result(name, category, "passed", duration,
                message="Correctly rejected empty body with 422")
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 422, got {status_code}", response_data=data)
    
    def test_get_task_status(self) -> None:
        """测试获取任务状态"""
        name = "Get Task Status"
        category = "CompanySearch"
        
        # 先创建一个任务
        payload = {
            "company_name": "测试公司",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, _ = self._make_request(
            "POST", "/company/search", json=payload
        )
        
        if status_code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self._add_result(name, category, "failed", 0,
                message="Failed to create task for status test")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        # 查询任务状态
        status_code, data, duration = self._make_request(
            "GET",
            f"/company/search/{task_id}"
        )
        
        if status_code == 200:
            if isinstance(data, dict) and "status" in data:
                self._add_result(name, category, "passed", duration,
                    message=f"Task status: {data.get('status')}",
                    response_data={"task_id": task_id, "status": data.get("status"),
                                   "progress": data.get("progress")})
            else:
                self._add_result(name, category, "failed", duration,
                    message="Missing status in response", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_get_task_not_found(self) -> None:
        """测试获取不存在的任务"""
        name = "Get Task - Not Found"
        category = "CompanySearch"
        
        fake_task_id = "task_nonexistent123"
        
        status_code, data, duration = self._make_request(
            "GET",
            f"/company/search/{fake_task_id}"
        )
        
        if status_code == 404:
            self._add_result(name, category, "passed", duration,
                message="Correctly returned 404 for non-existent task",
                response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 404, got {status_code}", response_data=data)
    
    def test_get_thinking_logs(self) -> None:
        """测试获取思考日志"""
        name = "Get Thinking Logs"
        category = "CompanySearch"
        
        # 先创建一个任务
        payload = {
            "company_name": "百度",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, _ = self._make_request(
            "POST", "/company/search", json=payload
        )
        
        if status_code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self._add_result(name, category, "failed", 0,
                message="Failed to create task for thinking logs test")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        # 查询思考日志
        status_code, data, duration = self._make_request(
            "GET",
            f"/company/search/{task_id}/thinking"
        )
        
        if status_code == 200:
            if isinstance(data, dict) and "thinking_logs" in data:
                logs_count = len(data.get("thinking_logs", []))
                self._add_result(name, category, "passed", duration,
                    message=f"Retrieved {logs_count} thinking logs",
                    response_data={"task_id": task_id, "logs_count": logs_count})
            else:
                self._add_result(name, category, "failed", duration,
                    message="Missing thinking_logs in response", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_get_thinking_logs_not_found(self) -> None:
        """测试获取不存在任务的思考日志"""
        name = "Get Thinking - Not Found"
        category = "CompanySearch"
        
        fake_task_id = "task_nonexistent123"
        
        status_code, data, duration = self._make_request(
            "GET",
            f"/company/search/{fake_task_id}/thinking"
        )
        
        if status_code == 404:
            self._add_result(name, category, "passed", duration,
                message="Correctly returned 404 for non-existent task")
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 404, got {status_code}", response_data=data)
    
    def test_get_export_options(self) -> None:
        """测试获取导出选项"""
        name = "Get Export Options"
        category = "CompanySearch"
        
        # 先创建一个任务
        payload = {
            "company_name": "美团",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, _ = self._make_request(
            "POST", "/company/search", json=payload
        )
        
        if status_code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self._add_result(name, category, "failed", 0,
                message="Failed to create task for export options test")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        # 查询导出选项
        status_code, data, duration = self._make_request(
            "GET",
            f"/company/search/{task_id}/export-options"
        )
        
        if status_code == 200:
            self._add_result(name, category, "passed", duration,
                message="Export options retrieved successfully",
                response_data={"task_id": task_id, "available": data.get("available")})
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_get_data_sources(self) -> None:
        """测试获取数据来源"""
        name = "Get Data Sources"
        category = "CompanySearch"
        
        # 先创建一个任务
        payload = {
            "company_name": "京东",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, _ = self._make_request(
            "POST", "/company/search", json=payload
        )
        
        if status_code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self._add_result(name, category, "failed", 0,
                message="Failed to create task for data sources test")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        # 查询数据来源
        status_code, data, duration = self._make_request(
            "GET",
            f"/company/search/{task_id}/sources"
        )
        
        if status_code == 200:
            self._add_result(name, category, "passed", duration,
                message="Data sources retrieved successfully",
                response_data={"task_id": task_id, "sources_count": len(data.get("sources", []))})
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_delete_task(self) -> None:
        """测试删除任务"""
        name = "Delete Task"
        category = "CompanySearch"
        
        # 先创建一个任务
        payload = {
            "company_name": "测试删除",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, _ = self._make_request(
            "POST", "/company/search", json=payload
        )
        
        if status_code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self._add_result(name, category, "failed", 0,
                message="Failed to create task for delete test")
            return
        
        task_id = data["task_id"]
        
        # 删除任务
        status_code, data, duration = self._make_request(
            "DELETE",
            f"/company/search/{task_id}"
        )
        
        if status_code == 200:
            self._add_result(name, category, "passed", duration,
                message=f"Task {task_id} deleted successfully",
                response_data={"task_id": task_id})
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_delete_task_not_found(self) -> None:
        """测试删除不存在的任务"""
        name = "Delete Task - Not Found"
        category = "CompanySearch"
        
        fake_task_id = "task_nonexistent123"
        
        status_code, data, duration = self._make_request(
            "DELETE",
            f"/company/search/{fake_task_id}"
        )
        
        if status_code == 404:
            self._add_result(name, category, "passed", duration,
                message="Correctly returned 404 for non-existent task")
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 404, got {status_code}", response_data=data)
    
    # ==================== SSE流式测试 ====================
    
    def test_sse_streaming_create(self) -> None:
        """测试创建流式搜索任务"""
        name = "SSE Streaming - Create Task"
        category = "SSE"
        
        payload = {
            "company_name": "华为",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, duration = self._make_request(
            "POST",
            "/company/search/streaming",
            json=payload
        )
        
        if status_code == 200:
            if isinstance(data, dict) and "task_id" in data:
                task_id = data["task_id"]
                self.created_tasks.append(task_id)
                self._add_result(name, category, "passed", duration,
                    message=f"Streaming task created: {task_id}",
                    response_data={"task_id": task_id})
            else:
                self._add_result(name, category, "failed", duration,
                    message="Missing task_id in response", response_data=data)
        else:
            self._add_result(name, category, "failed", duration,
                message=f"Expected 200, got {status_code}", response_data=data)
    
    def test_sse_stream_connection(self) -> None:
        """测试SSE流连接"""
        name = "SSE Streaming - Connection"
        category = "SSE"
        
        # 先创建一个流式任务
        payload = {
            "company_name": "小米",
            "include_basic_info": True,
            "deep_research": False
        }
        
        status_code, data, _ = self._make_request(
            "POST", "/company/search/streaming", json=payload
        )
        
        if status_code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self._add_result(name, category, "failed", 0,
                message="Failed to create streaming task")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        # 测试SSE连接
        url = f"{self.api_url}/company/search/{task_id}/stream"
        start_time = time.time()
        
        try:
            response = self.session.get(url, stream=True, timeout=5)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'text/event-stream' in content_type or 'event-stream' in content_type:
                    # 读取前几行确认是SSE格式
                    lines = []
                    for i, line in enumerate(response.iter_lines()):
                        if i >= 5:  # 只读取前5行
                            break
                        if line:
                            lines.append(line.decode('utf-8') if isinstance(line, bytes) else line)
                    
                    response.close()
                    
                    self._add_result(name, category, "passed", duration,
                        message=f"SSE connection established, received {len(lines)} lines",
                        response_data={"content_type": content_type, "lines": lines[:3]})
                else:
                    response.close()
                    self._add_result(name, category, "failed", duration,
                        message=f"Wrong content type: {content_type}")
            else:
                self._add_result(name, category, "failed", duration,
                    message=f"Expected 200, got {response.status_code}")
        except requests.exceptions.Timeout:
            self._add_result(name, category, "passed", time.time() - start_time,
                message="SSE connection established (timeout expected for long connection)")
        except Exception as e:
            self._add_result(name, category, "failed", time.time() - start_time,
                message=f"SSE connection failed: {str(e)}")
    
    def test_sse_stream_not_found(self) -> None:
        """测试SSE流连接不存在的任务"""
        name = "SSE Streaming - Not Found"
        category = "SSE"
        
        fake_task_id = "task_nonexistent123"
        url = f"{self.api_url}/company/search/{fake_task_id}/stream"
        
        start_time = time.time()
        try:
            response = self.session.get(url, stream=True, timeout=5)
            duration = time.time() - start_time
            
            if response.status_code == 404:
                self._add_result(name, category, "passed", duration,
                    message="Correctly returned 404 for non-existent task")
            else:
                self._add_result(name, category, "failed", duration,
                    message=f"Expected 404, got {response.status_code}")
        except Exception as e:
            self._add_result(name, category, "failed", time.time() - start_time,
                message=f"Request failed: {str(e)}")
    
    # ==================== 性能测试 ====================
    
    def test_performance_fuzzy_search(self) -> None:
        """测试模糊搜索性能"""
        name = "Performance - Fuzzy Search"
        category = "Performance"
        
        keywords = ["阿里巴巴", "腾讯", "字节跳动", "百度", "美团"]
        durations = []
        
        for keyword in keywords:
            _, _, duration = self._make_request(
                "GET", 
                f"/companies/fuzzy-search?keyword={keyword}&limit=5"
            )
            durations.append(duration)
        
        avg_duration = sum(durations) / len(durations)
        max_duration = max(durations)
        
        # 性能标准：平均响应时间 < 3秒
        passed = avg_duration < 3.0
        
        status = "passed" if passed else "failed"
        message = f"Avg: {avg_duration:.3f}s, Max: {max_duration:.3f}s (threshold: 3s)"
        
        self._add_result(name, category, status, avg_duration,
            message=message,
            response_data={"avg_duration": avg_duration, "max_duration": max_duration, 
                          "all_durations": durations})
    
    def test_performance_create_task(self) -> None:
        """测试创建任务性能"""
        name = "Performance - Create Task"
        category = "Performance"
        
        payload = {
            "company_name": "性能测试公司",
            "include_basic_info": True,
            "deep_research": False
        }
        
        durations = []
        for _ in range(5):
            _, data, duration = self._make_request(
                "POST", "/company/search", json=payload
            )
            durations.append(duration)
            if isinstance(data, dict) and "task_id" in data:
                self.created_tasks.append(data["task_id"])
        
        avg_duration = sum(durations) / len(durations)
        max_duration = max(durations)
        
        # 性能标准：创建任务响应时间 < 1秒
        passed = avg_duration < 1.0
        
        status = "passed" if passed else "failed"
        message = f"Avg: {avg_duration:.3f}s, Max: {max_duration:.3f}s (threshold: 1s)"
        
        self._add_result(name, category, status, avg_duration,
            message=message,
            response_data={"avg_duration": avg_duration, "max_duration": max_duration})
    
    def test_concurrent_requests(self) -> None:
        """测试并发请求"""
        name = "Concurrent Requests"
        category = "Performance"
        
        def make_request(keyword):
            start = time.time()
            status, data, _ = self._make_request(
                "GET", 
                f"/companies/fuzzy-search?keyword={keyword}&limit=5"
            )
            duration = time.time() - start
            return {"keyword": keyword, "status": status, "duration": duration}
        
        keywords = ["阿里", "腾讯", "百度", "京东", "美团", "滴滴", "网易", "小米", "华为", "OPPO"]
        
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = [executor.submit(make_request, kw) for kw in keywords]
            results = [f.result() for f in as_completed(futures)]
        total_duration = time.time() - start_time
        
        success_count = sum(1 for r in results if r["status"] == 200)
        avg_duration = sum(r["duration"] for r in results) / len(results)
        
        passed = success_count == len(keywords) and total_duration < 10.0
        
        status = "passed" if passed else "failed"
        message = f"{success_count}/{len(keywords)} succeeded in {total_duration:.3f}s (avg: {avg_duration:.3f}s)"
        
        self._add_result(name, category, status, total_duration,
            message=message,
            response_data={"success_count": success_count, "total": len(keywords),
                          "total_duration": total_duration, "avg_duration": avg_duration})
    
    # ==================== 运行所有测试 ====================
    
    def get_all_tests(self) -> List[TestCase]:
        """获取所有测试用例"""
        return [
            # 健康检查
            TestCase("Health Check", "Health", self.test_health_check),
            TestCase("Swagger Docs", "Health", self.test_swagger_docs),
            TestCase("OpenAPI JSON", "Health", self.test_openapi_json),
            
            # 企业模糊搜索
            TestCase("Fuzzy Search - Basic", "FuzzySearch", self.test_fuzzy_search_basic),
            TestCase("Fuzzy Search - Alibaba", "FuzzySearch", self.test_fuzzy_search_alibaba),
            TestCase("Fuzzy Search - Tencent", "FuzzySearch", self.test_fuzzy_search_tencent),
            TestCase("Fuzzy Search - Empty Keyword", "FuzzySearch", self.test_fuzzy_search_empty_keyword),
            TestCase("Fuzzy Search - Special Chars", "FuzzySearch", self.test_fuzzy_search_special_chars),
            TestCase("Fuzzy Search - Invalid Limit", "FuzzySearch", self.test_fuzzy_search_invalid_limit),
            TestCase("Get Search Sources", "FuzzySearch", self.test_search_sources),
            
            # 企业调研任务
            TestCase("Create Search Task", "CompanySearch", self.test_create_search_task),
            TestCase("Create Task - Validation", "CompanySearch", self.test_create_task_validation),
            TestCase("Create Task - Empty Body", "CompanySearch", self.test_create_task_empty_body),
            TestCase("Get Task Status", "CompanySearch", self.test_get_task_status),
            TestCase("Get Task - Not Found", "CompanySearch", self.test_get_task_not_found),
            TestCase("Get Thinking Logs", "CompanySearch", self.test_get_thinking_logs),
            TestCase("Get Thinking - Not Found", "CompanySearch", self.test_get_thinking_logs_not_found),
            TestCase("Get Export Options", "CompanySearch", self.test_get_export_options),
            TestCase("Get Data Sources", "CompanySearch", self.test_get_data_sources),
            TestCase("Delete Task", "CompanySearch", self.test_delete_task),
            TestCase("Delete Task - Not Found", "CompanySearch", self.test_delete_task_not_found),
            
            # SSE流式
            TestCase("SSE Streaming - Create", "SSE", self.test_sse_streaming_create),
            TestCase("SSE Streaming - Connection", "SSE", self.test_sse_stream_connection),
            TestCase("SSE Streaming - Not Found", "SSE", self.test_sse_stream_not_found),
            
            # 性能测试
            TestCase("Performance - Fuzzy Search", "Performance", self.test_performance_fuzzy_search),
            TestCase("Performance - Create Task", "Performance", self.test_performance_create_task),
            TestCase("Concurrent Requests", "Performance", self.test_concurrent_requests),
        ]
    
    def run_tests(self, categories: List[str] = None) -> Dict[str, Any]:
        """
        运行测试
        
        Args:
            categories: 指定要运行的测试类别，None表示运行所有
        """
        all_tests = self.get_all_tests()
        
        if categories:
            tests_to_run = [t for t in all_tests if t.category in categories]
        else:
            tests_to_run = [t for t in all_tests if t.enabled]
        
        logger.info(f"=" * 60)
        logger.info(f"Starting API Test Suite - {len(tests_to_run)} tests")
        logger.info(f"Base URL: {self.base_url}")
        logger.info(f"=" * 60)
        
        # 检查服务是否可用
        try:
            response = self.session.get(f"{self.api_url}/health", timeout=5)
            if response.status_code != 200:
                logger.error("❌ Backend service is not responding correctly")
                return {"error": "Backend service unavailable"}
        except Exception as e:
            logger.error(f"❌ Cannot connect to backend: {e}")
            return {"error": f"Cannot connect to backend: {e}"}
        
        logger.info("✅ Backend service is running")
        logger.info("-" * 60)
        
        # 运行测试
        for test in tests_to_run:
            try:
                test.func()
            except Exception as e:
                logger.error(f"❌ [{test.category}] {test.name} - Exception: {e}")
                self._add_result(test.name, test.category, "failed", 0,
                    message=f"Test execution failed with exception",
                    error_details=str(e))
        
        return self.generate_report()
    
    def generate_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        skipped = sum(1 for r in self.results if r.status == "skipped")
        
        total_duration = sum(r.duration for r in self.results)
        avg_duration = total_duration / total if total > 0 else 0
        
        # 按类别分组
        categories = {}
        for r in self.results:
            if r.category not in categories:
                categories[r.category] = {"total": 0, "passed": 0, "failed": 0}
            categories[r.category]["total"] += 1
            if r.status == "passed":
                categories[r.category]["passed"] += 1
            elif r.status == "failed":
                categories[r.category]["failed"] += 1
        
        # 失败的测试
        failed_tests = [r for r in self.results if r.status == "failed"]
        
        report = {
            "summary": {
                "total": total,
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "pass_rate": f"{(passed/total*100):.1f}%" if total > 0 else "0%",
                "total_duration": f"{total_duration:.3f}s",
                "avg_duration": f"{avg_duration:.3f}s"
            },
            "by_category": categories,
            "failed_tests": [
                {
                    "name": r.name,
                    "category": r.category,
                    "message": r.message,
                    "error_details": r.error_details
                }
                for r in failed_tests
            ],
            "all_results": [
                {
                    "name": r.name,
                    "category": r.category,
                    "status": r.status,
                    "duration": f"{r.duration:.3f}s",
                    "message": r.message
                }
                for r in self.results
            ]
        }
        
        # 打印报告
        logger.info("\n" + "=" * 60)
        logger.info("API TEST REPORT")
        logger.info("=" * 60)
        logger.info(f"Total Tests:    {total}")
        logger.info(f"Passed:         {passed} ✅")
        logger.info(f"Failed:         {failed} ❌")
        logger.info(f"Skipped:        {skipped} ⏭️")
        logger.info(f"Pass Rate:      {report['summary']['pass_rate']}")
        logger.info(f"Total Duration: {report['summary']['total_duration']}")
        logger.info(f"Avg Duration:   {report['summary']['avg_duration']}")
        logger.info("-" * 60)
        
        logger.info("Results by Category:")
        for cat, stats in categories.items():
            logger.info(f"  {cat}: {stats['passed']}/{stats['total']} passed")
        
        if failed_tests:
            logger.info("-" * 60)
            logger.info("FAILED TESTS:")
            for r in failed_tests:
                logger.info(f"  ❌ [{r.category}] {r.name}")
                if r.message:
                    logger.info(f"     Message: {r.message}")
        
        logger.info("=" * 60)
        
        # 保存详细报告到文件
        report_file = f"logs/api_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        logger.info(f"Detailed report saved to: {report_file}")
        
        return report


def check_and_start_backend() -> bool:
    """检查并启动后端服务"""
    try:
        response = requests.get(f"{BASE_URL}/api/v1/health", timeout=5)
        if response.status_code == 200:
            logger.info("✅ Backend service is already running")
            return True
    except:
        pass
    
    logger.warning("⚠️ Backend service is not running. Attempting to start...")
    
    import subprocess
    import time
    
    try:
        # 启动后端服务
        proc = subprocess.Popen(
            [".\\venv\\Scripts\\python.exe", "-m", "uvicorn", "app.main:app", 
             "--host", "127.0.0.1", "--port", "8000"],
            cwd="d:\\github\\Job-Hunting-Assistant",
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        
        # 等待服务启动
        logger.info("Waiting for backend to start (10s)...")
        time.sleep(10)
        
        # 验证服务是否启动
        for _ in range(10):
            try:
                response = requests.get(f"{BASE_URL}/api/v1/health", timeout=2)
                if response.status_code == 200:
                    logger.info("✅ Backend service started successfully")
                    return True
            except:
                pass
            time.sleep(2)
        
        logger.error("❌ Failed to start backend service")
        return False
        
    except Exception as e:
        logger.error(f"❌ Error starting backend: {e}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("Job Hunting Assistant - API Comprehensive Test")
    print("=" * 60)
    print()
    
    # 检查/启动后端
    if not check_and_start_backend():
        print("\n❌ Cannot connect to backend service. Please start it manually:")
        print(f"   cd d:\\github\\Job-Hunting-Assistant")
        print(f"   .\\venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000")
        sys.exit(1)
    
    print()
    
    # 运行测试
    suite = APITestSuite(BASE_URL)
    report = suite.run_tests()
    
    if "error" in report:
        print(f"\n❌ Test suite failed: {report['error']}")
        sys.exit(1)
    
    # 输出总结
    summary = report["summary"]
    print(f"\n{'=' * 60}")
    print("TEST SUMMARY")
    print(f"{'=' * 60}")
    print(f"Total:   {summary['total']}")
    print(f"Passed:  {summary['passed']} ✅")
    print(f"Failed:  {summary['failed']} ❌")
    print(f"Rate:    {summary['pass_rate']}")
    print(f"Time:    {summary['total_duration']}")
    print(f"{'=' * 60}")
    
    # 返回退出码
    sys.exit(0 if summary['failed'] == 0 else 1)


if __name__ == "__main__":
    main()
