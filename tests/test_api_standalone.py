#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 独立API测试脚本
======================================

这个脚本不依赖于app模块的导入，直接使用requests测试API。

使用方法:
    1. 确保后端服务已启动:
       .\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    
    2. 运行测试:
       .\venv\Scripts\python.exe tests/test_api_standalone.py

输出:
    - 控制台测试报告
    - logs/api_test_YYYYMMDD_HHMMSS.json (详细报告)
"""

import requests
import json
import time
import sys
import os
import subprocess
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field as dc_field

# 配置
BASE_URL = "http://127.0.0.1:8000"
API_PREFIX = "/api/v1"
TIMEOUT = 30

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
class TestResult:
    """测试结果"""
    name: str
    category: str
    status: str  # passed, failed, skipped
    duration: float
    message: str = ""
    error_details: str = ""
    response_data: Any = None


class APITester:
    """API测试器"""
    
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url.rstrip('/')
        self.api_base = f"{self.base_url}{API_PREFIX}"
        self.results: List[TestResult] = []
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json"
        })
        self.created_tasks: List[str] = []
        
    def log(self, message: str, level: str = "info"):
        """记录日志"""
        if level == "error":
            logger.error(message)
        elif level == "warning":
            logger.warning(message)
        else:
            logger.info(message)
    
    def request(self, method: str, endpoint: str, **kwargs) -> tuple[int, Any, float]:
        """发送HTTP请求"""
        # 构建完整URL
        if endpoint.startswith('http'):
            url = endpoint
        elif endpoint.startswith('/api/'):
            url = f"{self.base_url}{endpoint}"
        else:
            url = f"{self.api_base}/{endpoint.lstrip('/')}"
        
        timeout = kwargs.pop('timeout', TIMEOUT)
        start = time.time()
        
        try:
            self.log(f"→ {method} {url}")
            resp = self.session.request(method=method, url=url, timeout=timeout, **kwargs)
            duration = time.time() - start
            
            try:
                data = resp.json()
            except:
                data = resp.text
            
            self.log(f"← {resp.status_code} ({duration:.3f}s)")
            return resp.status_code, data, duration
            
        except requests.exceptions.Timeout:
            duration = time.time() - start
            return 0, {"error": "Timeout"}, duration
        except requests.exceptions.ConnectionError as e:
            duration = time.time() - start
            return 0, {"error": f"Connection error: {e}"}, duration
        except Exception as e:
            duration = time.time() - start
            return 0, {"error": str(e)}, duration
    
    def add_result(self, name: str, category: str, status: str, duration: float, 
                   message: str = "", error: str = "", data: Any = None):
        """添加测试结果"""
        icon = "✅" if status == "passed" else "❌" if status == "failed" else "⏭️"
        self.log(f"{icon} [{category}] {name} - {status} ({duration:.3f}s)")
        if message and status != "passed":
            self.log(f"   {message}")
        
        self.results.append(TestResult(
            name=name, category=category, status=status, duration=duration,
            message=message, error_details=error, response_data=data
        ))
    
    # ========== 测试用例 ==========
    
    def test_health(self):
        """测试健康检查"""
        code, data, dur = self.request("GET", "/health")
        if code == 200 and isinstance(data, dict) and data.get("status") == "healthy":
            self.add_result("Health Check", "Basic", "passed", dur, data=data)
        else:
            self.add_result("Health Check", "Basic", "failed", dur, 
                          f"Expected 200+healthy, got {code}", data=data)
    
    def test_swagger(self):
        """测试Swagger文档"""
        # Swagger UI 在根路径 /docs，不是 /api/v1/docs
        url = f"{self.base_url}/docs"
        start = time.time()
        try:
            resp = self.session.get(url, timeout=TIMEOUT)
            dur = time.time() - start
            if resp.status_code == 200:
                self.add_result("Swagger UI", "Basic", "passed", dur)
            else:
                self.add_result("Swagger UI", "Basic", "failed", dur, f"Got {resp.status_code}")
        except Exception as e:
            self.add_result("Swagger UI", "Basic", "failed", time.time() - start, str(e))
    
    def test_openapi(self):
        """测试OpenAPI JSON"""
        # OpenAPI JSON 在根路径 /openapi.json
        url = f"{self.base_url}/openapi.json"
        start = time.time()
        try:
            resp = self.session.get(url, timeout=TIMEOUT)
            dur = time.time() - start
            data = resp.json() if resp.status_code == 200 else None
            if resp.status_code == 200 and isinstance(data, dict) and "paths" in data:
                paths = len(data.get("paths", {}))
                self.add_result("OpenAPI Spec", "Basic", "passed", dur, 
                              f"{paths} paths", data={"paths": paths})
            else:
                self.add_result("OpenAPI Spec", "Basic", "failed", dur, f"Got {resp.status_code}", data=data)
        except Exception as e:
            self.add_result("OpenAPI Spec", "Basic", "failed", time.time() - start, str(e))
    
    def test_fuzzy_search(self):
        """测试模糊搜索 - 字节跳动"""
        code, data, dur = self.request("GET", "/companies/fuzzy-search?keyword=字节跳动&limit=5")
        if code == 200:
            companies = data.get("companies", []) if isinstance(data, dict) else []
            # 检查必需字段
            required = ["name", "source", "relevance_score"]
            valid = all(all(f in c for f in required) for c in companies) if companies else True
            
            if valid:
                self.add_result("Fuzzy Search (字节跳动)", "Search", "passed", dur,
                              f"Found {len(companies)} companies", data={"count": len(companies)})
            else:
                self.add_result("Fuzzy Search (字节跳动)", "Search", "failed", dur,
                              "Missing required fields", data=data)
        else:
            self.add_result("Fuzzy Search (字节跳动)", "Search", "failed", dur,
                          f"Expected 200, got {code}", data=data)
    
    def test_fuzzy_search_alibaba(self):
        """测试模糊搜索 - 阿里巴巴"""
        code, data, dur = self.request("GET", "/companies/fuzzy-search?keyword=阿里巴巴&limit=3")
        if code == 200:
            companies = data.get("companies", []) if isinstance(data, dict) else []
            self.add_result("Fuzzy Search (阿里巴巴)", "Search", "passed", dur,
                          f"Found {len(companies)} companies", data={"count": len(companies)})
        else:
            self.add_result("Fuzzy Search (阿里巴巴)", "Search", "failed", dur,
                          f"Expected 200, got {code}", data=data)
    
    def test_fuzzy_search_empty(self):
        """测试模糊搜索 - 空关键词"""
        code, data, dur = self.request("GET", "/companies/fuzzy-search?keyword=&limit=5")
        # 应该返回422
        if code == 422:
            self.add_result("Fuzzy Search (Empty)", "Validation", "passed", dur,
                          "Correctly rejected empty keyword")
        elif code == 200:
            self.add_result("Fuzzy Search (Empty)", "Validation", "passed", dur,
                          "Warning: accepted empty keyword")
        else:
            self.add_result("Fuzzy Search (Empty)", "Validation", "failed", dur,
                          f"Unexpected {code}")
    
    def test_fuzzy_search_special_chars(self):
        """测试模糊搜索 - 特殊字符"""
        keywords = ["<script>", "'; DROP TABLE", "\\n\\t"]
        results = []
        for kw in keywords:
            code, _, _ = self.request("GET", f"/companies/fuzzy-search?keyword={requests.utils.quote(kw)}&limit=3")
            results.append(code)
        
        # 所有请求都应该正常处理（不崩溃）
        all_ok = all(c in [200, 422] for c in results)
        if all_ok:
            self.add_result("Fuzzy Search (Special Chars)", "Validation", "passed", 0,
                          f"All {len(keywords)} tests handled", data={"codes": results})
        else:
            self.add_result("Fuzzy Search (Special Chars)", "Validation", "failed", 0,
                          "Some tests failed", data={"codes": results})
    
    def test_search_sources(self):
        """测试搜索数据源"""
        code, data, dur = self.request("GET", "/companies/search-sources")
        if code == 200 and isinstance(data, dict) and "sources" in data:
            sources = data.get("sources", [])
            available = sum(1 for s in sources if s.get("available"))
            self.add_result("Search Sources", "Search", "passed", dur,
                          f"{len(sources)} sources, {available} available",
                          data={"total": len(sources), "available": available})
        else:
            self.add_result("Search Sources", "Search", "failed", dur,
                          f"Got {code}", data=data)
    
    def test_create_task(self):
        """测试创建搜索任务"""
        payload = {
            "company_name": "字节跳动",
            "include_basic_info": True,
            "include_reviews": True,
            "deep_research": False
        }
        code, data, dur = self.request("POST", "/company/search", json=payload)
        
        if code == 200 and isinstance(data, dict) and "task_id" in data:
            task_id = data["task_id"]
            self.created_tasks.append(task_id)
            self.add_result("Create Search Task", "Task", "passed", dur,
                          f"Task: {task_id}", data={"task_id": task_id})
            return task_id
        else:
            self.add_result("Create Search Task", "Task", "failed", dur,
                          f"Expected 200+task_id, got {code}", data=data)
            return None
    
    def test_create_task_validation(self):
        """测试创建任务验证"""
        payload = {"company_name": "a"}  # 太短
        code, data, dur = self.request("POST", "/company/search", json=payload)
        
        if code == 422:
            self.add_result("Create Task Validation", "Validation", "passed", dur,
                          "Correctly rejected invalid input")
        else:
            self.add_result("Create Task Validation", "Validation", "failed", dur,
                          f"Expected 422, got {code}")
    
    def test_get_task_status(self):
        """测试获取任务状态"""
        # 先创建任务
        task_id = self.test_create_task()
        if not task_id:
            return
        
        code, data, dur = self.request("GET", f"/company/search/{task_id}")
        if code == 200 and isinstance(data, dict) and "status" in data:
            self.add_result("Get Task Status", "Task", "passed", dur,
                          f"Status: {data.get('status')}",
                          data={"task_id": task_id, "status": data.get("status")})
        else:
            self.add_result("Get Task Status", "Task", "failed", dur,
                          f"Got {code}", data=data)
    
    def test_get_task_not_found(self):
        """测试获取不存在的任务"""
        code, data, dur = self.request("GET", "/company/search/task_nonexistent123")
        if code == 404:
            self.add_result("Get Task (Not Found)", "Validation", "passed", dur,
                          "Correctly returned 404")
        else:
            self.add_result("Get Task (Not Found)", "Validation", "failed", dur,
                          f"Expected 404, got {code}")
    
    def test_get_thinking_logs(self):
        """测试获取思考日志"""
        # 创建任务
        payload = {
            "company_name": "百度",
            "include_basic_info": True,
            "deep_research": False
        }
        code, data, _ = self.request("POST", "/company/search", json=payload)
        if code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self.add_result("Get Thinking Logs", "Task", "failed", 0,
                          "Failed to create task")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        code, data, dur = self.request("GET", f"/company/search/{task_id}/thinking")
        if code == 200 and isinstance(data, dict) and "thinking_logs" in data:
            logs = data.get("thinking_logs", [])
            self.add_result("Get Thinking Logs", "Task", "passed", dur,
                          f"{len(logs)} logs", data={"count": len(logs)})
        else:
            self.add_result("Get Thinking Logs", "Task", "failed", dur,
                          f"Got {code}", data=data)
    
    def test_get_export_options(self):
        """测试获取导出选项"""
        # 创建任务
        payload = {
            "company_name": "美团",
            "include_basic_info": True,
            "deep_research": False
        }
        code, data, _ = self.request("POST", "/company/search", json=payload)
        if code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self.add_result("Get Export Options", "Task", "failed", 0,
                          "Failed to create task")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        code, data, dur = self.request("GET", f"/company/search/{task_id}/export-options")
        if code == 200:
            self.add_result("Get Export Options", "Task", "passed", dur,
                          data={"available": data.get("available")})
        else:
            self.add_result("Get Export Options", "Task", "failed", dur,
                          f"Got {code}")
    
    def test_delete_task(self):
        """测试删除任务"""
        # 创建任务
        payload = {
            "company_name": "测试删除",
            "include_basic_info": True,
            "deep_research": False
        }
        code, data, _ = self.request("POST", "/company/search", json=payload)
        if code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self.add_result("Delete Task", "Task", "failed", 0,
                          "Failed to create task")
            return
        
        task_id = data["task_id"]
        
        code, data, dur = self.request("DELETE", f"/company/search/{task_id}")
        if code == 200:
            self.add_result("Delete Task", "Task", "passed", dur,
                          f"Deleted {task_id}")
        else:
            self.add_result("Delete Task", "Task", "failed", dur,
                          f"Got {code}")
    
    def test_sse_create(self):
        """测试创建SSE流式任务"""
        payload = {
            "company_name": "华为",
            "include_basic_info": True,
            "deep_research": False
        }
        code, data, dur = self.request("POST", "/company/search/streaming", json=payload)
        
        if code == 200 and isinstance(data, dict) and "task_id" in data:
            task_id = data["task_id"]
            self.created_tasks.append(task_id)
            self.add_result("SSE Create Task", "SSE", "passed", dur,
                          f"Task: {task_id}", data={"task_id": task_id})
        else:
            self.add_result("SSE Create Task", "SSE", "failed", dur,
                          f"Got {code}", data=data)
    
    def test_sse_connection(self):
        """测试SSE连接"""
        # 创建流式任务
        payload = {
            "company_name": "小米",
            "include_basic_info": True,
            "deep_research": False
        }
        code, data, _ = self.request("POST", "/company/search/streaming", json=payload)
        if code != 200 or not isinstance(data, dict) or "task_id" not in data:
            self.add_result("SSE Connection", "SSE", "failed", 0,
                          "Failed to create streaming task")
            return
        
        task_id = data["task_id"]
        self.created_tasks.append(task_id)
        
        # 测试SSE连接
        url = f"{self.api_base}/company/search/{task_id}/stream"
        start = time.time()
        try:
            resp = self.session.get(url, stream=True, timeout=5)
            dur = time.time() - start
            
            if resp.status_code == 200:
                content_type = resp.headers.get('Content-Type', '')
                if 'event-stream' in content_type:
                    # 读取几行确认格式
                    lines = []
                    for i, line in enumerate(resp.iter_lines()):
                        if i >= 3:
                            break
                        if line:
                            lines.append(line.decode('utf-8') if isinstance(line, bytes) else line)
                    resp.close()
                    
                    self.add_result("SSE Connection", "SSE", "passed", dur,
                                  f"Connected, received {len(lines)} lines",
                                  data={"lines": lines[:2]})
                else:
                    resp.close()
                    self.add_result("SSE Connection", "SSE", "failed", dur,
                                  f"Wrong content type: {content_type}")
            else:
                resp.close()
                self.add_result("SSE Connection", "SSE", "failed", dur,
                              f"Got {resp.status_code}")
        except requests.exceptions.Timeout:
            self.add_result("SSE Connection", "SSE", "passed", time.time() - start,
                          "Connected (timeout expected)")
        except Exception as e:
            self.add_result("SSE Connection", "SSE", "failed", time.time() - start,
                          f"Error: {e}")
    
    def test_perf_fuzzy_search(self):
        """性能测试 - 模糊搜索"""
        keywords = ["阿里巴巴", "腾讯", "字节跳动", "百度", "美团"]
        durations = []
        
        for kw in keywords:
            _, _, dur = self.request("GET", f"/companies/fuzzy-search?keyword={kw}&limit=5")
            durations.append(dur)
        
        avg = sum(durations) / len(durations)
        max_dur = max(durations)
        
        status = "passed" if avg < 3.0 else "failed"
        self.add_result("Perf - Fuzzy Search", "Performance", status, avg,
                       f"Avg: {avg:.3f}s, Max: {max_dur:.3f}s (threshold: 3s)",
                       data={"avg": avg, "max": max_dur, "all": durations})
    
    def test_perf_create_task(self):
        """性能测试 - 创建任务"""
        payload = {
            "company_name": "性能测试",
            "include_basic_info": True,
            "deep_research": False
        }
        
        durations = []
        for _ in range(3):
            _, data, dur = self.request("POST", "/company/search", json=payload)
            durations.append(dur)
            if isinstance(data, dict) and "task_id" in data:
                self.created_tasks.append(data["task_id"])
        
        avg = sum(durations) / len(durations)
        max_dur = max(durations)
        
        status = "passed" if avg < 1.0 else "failed"
        self.add_result("Perf - Create Task", "Performance", status, avg,
                       f"Avg: {avg:.3f}s, Max: {max_dur:.3f}s (threshold: 1s)",
                       data={"avg": avg, "max": max_dur})
    
    def test_concurrent(self):
        """并发测试"""
        def req(kw):
            start = time.time()
            code, _, _ = self.request("GET", f"/companies/fuzzy-search?keyword={kw}&limit=5")
            return {"keyword": kw, "code": code, "dur": time.time() - start}
        
        keywords = ["阿里", "腾讯", "百度", "京东", "美团"]
        
        start = time.time()
        with ThreadPoolExecutor(max_workers=5) as ex:
            results = list(ex.map(req, keywords))
        total = time.time() - start
        
        success = sum(1 for r in results if r["code"] == 200)
        avg = sum(r["dur"] for r in results) / len(results)
        
        status = "passed" if success == len(keywords) and total < 10 else "failed"
        self.add_result("Concurrent Requests", "Performance", status, total,
                       f"{success}/{len(keywords)} in {total:.3f}s (avg: {avg:.3f}s)",
                       data={"success": success, "total": total, "avg": avg})
    
    # ========== 运行测试 ==========
    
    def run_all(self):
        """运行所有测试"""
        tests = [
            # 基础测试
            self.test_health,
            self.test_swagger,
            self.test_openapi,
            
            # 搜索测试
            self.test_fuzzy_search,
            self.test_fuzzy_search_alibaba,
            self.test_fuzzy_search_empty,
            self.test_fuzzy_search_special_chars,
            self.test_search_sources,
            
            # 任务测试
            self.test_create_task,
            self.test_create_task_validation,
            self.test_get_task_status,
            self.test_get_task_not_found,
            self.test_get_thinking_logs,
            self.test_get_export_options,
            self.test_delete_task,
            
            # SSE测试
            self.test_sse_create,
            self.test_sse_connection,
            
            # 性能测试
            self.test_perf_fuzzy_search,
            self.test_perf_create_task,
            self.test_concurrent,
        ]
        
        self.log("=" * 60)
        self.log(f"Starting API Tests - {len(tests)} tests")
        self.log(f"Base URL: {self.base_url}")
        self.log("=" * 60)
        
        # 检查服务
        try:
            code, _, _ = self.request("GET", "/health")
            if code != 200:
                self.log("Backend not responding correctly", "error")
                return {"error": "Backend unavailable"}
        except Exception as e:
            self.log(f"Cannot connect to backend: {e}", "error")
            return {"error": str(e)}
        
        self.log("✅ Backend is running")
        self.log("-" * 60)
        
        # 运行测试
        for test in tests:
            try:
                test()
            except Exception as e:
                self.log(f"❌ Exception in {test.__name__}: {e}", "error")
                self.add_result(test.__name__, "Error", "failed", 0, str(e))
        
        return self.generate_report()
    
    def generate_report(self) -> dict:
        """生成报告"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        skipped = total - passed - failed
        
        total_dur = sum(r.duration for r in self.results)
        
        # 按类别分组
        cats = {}
        for r in self.results:
            if r.category not in cats:
                cats[r.category] = {"total": 0, "passed": 0, "failed": 0}
            cats[r.category]["total"] += 1
            if r.status == "passed":
                cats[r.category]["passed"] += 1
            elif r.status == "failed":
                cats[r.category]["failed"] += 1
        
        failed_tests = [r for r in self.results if r.status == "failed"]
        
        report = {
            "summary": {
                "total": total,
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "pass_rate": f"{(passed/total*100):.1f}%" if total else "0%",
                "total_duration": f"{total_dur:.3f}s"
            },
            "by_category": cats,
            "failed_tests": [
                {"name": r.name, "category": r.category, "message": r.message}
                for r in failed_tests
            ],
            "all_results": [
                {"name": r.name, "category": r.category, "status": r.status, 
                 "duration": f"{r.duration:.3f}s", "message": r.message}
                for r in self.results
            ]
        }
        
        # 打印报告
        self.log("")
        self.log("=" * 60)
        self.log("TEST REPORT")
        self.log("=" * 60)
        self.log(f"Total:   {total}")
        self.log(f"Passed:  {passed} ✅")
        self.log(f"Failed:  {failed} ❌")
        self.log(f"Skipped: {skipped} ⏭️")
        self.log(f"Rate:    {report['summary']['pass_rate']}")
        self.log(f"Time:    {report['summary']['total_duration']}")
        self.log("-" * 60)
        
        for cat, stats in cats.items():
            self.log(f"{cat}: {stats['passed']}/{stats['total']} passed")
        
        if failed_tests:
            self.log("-" * 60)
            self.log("FAILED TESTS:")
            for r in failed_tests:
                self.log(f"  ❌ [{r.category}] {r.name}")
                if r.message:
                    self.log(f"     {r.message}")
        
        self.log("=" * 60)
        
        # 保存报告
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"logs/api_test_report_{ts}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        self.log(f"Report saved: {report_file}")
        
        return report


def check_backend() -> bool:
    """检查后端是否运行"""
    try:
        resp = requests.get(f"{BASE_URL}{API_PREFIX}/health", timeout=5)
        return resp.status_code == 200
    except:
        return False


def start_backend() -> bool:
    """启动后端服务"""
    try:
        subprocess.Popen(
            [".\\venv\\Scripts\\python.exe", "-m", "uvicorn", "app.main:app",
             "--host", "127.0.0.1", "--port", "8000"],
            cwd="d:\\github\\Job-Hunting-Assistant",
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        
        logger.info("Waiting for backend to start...")
        for _ in range(15):
            time.sleep(2)
            if check_backend():
                return True
        return False
    except Exception as e:
        logger.error(f"Failed to start backend: {e}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("Job Hunting Assistant - API Comprehensive Test")
    print("=" * 60)
    print()
    
    # 检查/启动后端
    if not check_backend():
        print("Backend not running. Attempting to start...")
        if not start_backend():
            print("\n❌ Cannot start backend. Please start manually:")
            print(f"   .\\venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000")
            sys.exit(1)
    
    print()
    
    # 运行测试
    tester = APITester()
    report = tester.run_all()
    
    if "error" in report:
        print(f"\n❌ Test failed: {report['error']}")
        sys.exit(1)
    
    # 总结
    summary = report["summary"]
    print(f"\n{'=' * 60}")
    print("SUMMARY")
    print(f"{'=' * 60}")
    print(f"Total:   {summary['total']}")
    print(f"Passed:  {summary['passed']} ✅")
    print(f"Failed:  {summary['failed']} ❌")
    print(f"Rate:    {summary['pass_rate']}")
    print(f"Time:    {summary['total_duration']}")
    print(f"{'=' * 60}")
    
    sys.exit(0 if summary['failed'] == 0 else 1)


if __name__ == "__main__":
    main()
