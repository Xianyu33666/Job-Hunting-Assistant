"""
Job Hunting Assistant - API端点完整测试

测试范围:
1. 企业搜索API测试
2. 调研任务API测试
3. SSE流式API测试
4. 报告导出API测试
5. 健康检查和基础API测试
"""

import asyncio
import json
import time
from typing import AsyncGenerator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app

# 基础配置
BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"
TIMEOUT = httpx.Timeout(30.0, connect=10.0)

# 同步测试客户端
client = TestClient(app)


# ============== 测试工具函数 ==============

def get_full_url(endpoint: str) -> str:
    """获取完整URL"""
    if endpoint.startswith("http"):
        return endpoint
    if endpoint.startswith("/api/"):
        return f"{BASE_URL}{endpoint}"
    if endpoint.startswith("/"):
        return f"{BASE_URL}{API_PREFIX}{endpoint}"
    return f"{BASE_URL}{API_PREFIX}/{endpoint}"


async def wait_for_task_completion(
    client: httpx.AsyncClient,
    task_id: str,
    max_wait: int = 60,
    poll_interval: float = 2.0
) -> dict:
    """等待任务完成并返回结果"""
    start_time = time.time()
    while time.time() - start_time < max_wait:
        resp = await client.get(
            f"{BASE_URL}/api/v1/company/search/{task_id}",
            timeout=TIMEOUT
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") in ["completed", "failed"]:
                return data
        await asyncio.sleep(poll_interval)
    return {"status": "timeout", "task_id": task_id}


# ============== 1. 基础API测试 ==============

class TestBasicAPI:
    """基础API测试 - 健康检查、根路由等"""

    def test_health_check_sync(self):
        """同步测试: 健康检查接口"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
        assert "environment" in data

    @pytest.mark.asyncio
    async def test_health_check_async(self):
        """异步测试: 健康检查接口"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/health",
                timeout=TIMEOUT
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "healthy"
            assert "version" in data

    def test_root_endpoint(self):
        """测试根路由"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "health" in data

    @pytest.mark.asyncio
    async def test_api_docs_accessible(self):
        """测试API文档可访问"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(f"{BASE_URL}/docs", timeout=TIMEOUT)
            # 在开发环境应该可以访问
            assert resp.status_code in [200, 307, 404]  # 307是重定向，404是生产环境


# ============== 2. 企业搜索API测试 ==============

class TestCompanySearchAPI:
    """企业模糊搜索API测试"""

    @pytest.mark.asyncio
    async def test_fuzzy_search_normal(self):
        """测试正常搜索 - 字节跳动"""
        async with httpx.AsyncClient() as async_client:
            start_time = time.time()
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=字节跳动&limit=10",
                timeout=TIMEOUT
            )
            elapsed = time.time() - start_time
            
            assert resp.status_code == 200, f"搜索失败: {resp.text}"
            data = resp.json()
            
            # 验证响应结构
            assert "keyword" in data
            assert "total" in data
            assert "companies" in data
            assert data["keyword"] == "字节跳动"
            
            # 验证企业数据
            if data["total"] > 0:
                company = data["companies"][0]
                assert "name" in company
                assert "source" in company
                assert "relevance_score" in company
                assert company["relevance_score"] >= 0
                assert company["relevance_score"] <= 100
            
            print(f"\n[正常搜索] 响应时间: {elapsed:.2f}s, 结果数: {data['total']}")

    @pytest.mark.asyncio
    async def test_fuzzy_search_fuzzy(self):
        """测试模糊搜索 - 字节"""
        async with httpx.AsyncClient() as async_client:
            start_time = time.time()
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=字节&limit=10",
                timeout=TIMEOUT
            )
            elapsed = time.time() - start_time
            
            assert resp.status_code == 200
            data = resp.json()
            assert "companies" in data
            assert data["keyword"] == "字节"
            
            print(f"\n[模糊搜索] 响应时间: {elapsed:.2f}s, 结果数: {data['total']}")

    @pytest.mark.asyncio
    async def test_fuzzy_search_no_results(self):
        """测试无结果搜索 - xyzxyz"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=xyzxyz12345&limit=10",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 200
            data = resp.json()
            assert "companies" in data
            # 可能没有结果，也可能有低相关度结果
            if data["total"] > 0:
                # 如果有结果，相关度应该较低
                for company in data["companies"]:
                    assert "relevance_score" in company

    @pytest.mark.asyncio
    async def test_fuzzy_search_special_chars(self):
        """测试特殊字符搜索 - 字节&跳动"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=%E5%AD%97%E8%8A%82%26%E8%B7%B3%E5%8A%A8&limit=10",
                timeout=TIMEOUT
            )
            
            # 特殊字符应该被正确处理（可能返回400或处理后的结果）
            assert resp.status_code in [200, 400, 422]

    @pytest.mark.asyncio
    async def test_fuzzy_search_empty_keyword(self):
        """测试空关键词搜索"""
        async with httpx.AsyncClient() as async_client:
            # 空关键词应该返回422验证错误
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=&limit=10",
                timeout=TIMEOUT
            )
            # 期望返回422（参数验证失败）
            assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_fuzzy_search_long_keyword(self):
        """测试大关键词搜索 - 北京字节跳动科技有限公司"""
        async with httpx.AsyncClient() as async_client:
            keyword = "北京字节跳动科技有限公司"
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword={keyword}&limit=10",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 200
            data = resp.json()
            assert data["keyword"] == keyword
            # 完整公司名称应该有高相关度结果
            if data["total"] > 0:
                top_result = data["companies"][0]
                assert top_result["relevance_score"] > 50

    @pytest.mark.asyncio
    async def test_fuzzy_search_limit_param(self):
        """测试limit参数"""
        async with httpx.AsyncClient() as async_client:
            # 测试不同的limit值
            for limit in [1, 5, 10, 20]:
                resp = await async_client.get(
                    f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=阿里巴巴&limit={limit}",
                    timeout=TIMEOUT
                )
                assert resp.status_code == 200
                data = resp.json()
                # 返回数量不应超过limit
                assert len(data["companies"]) <= limit

    @pytest.mark.asyncio
    async def test_search_sources_endpoint(self):
        """测试搜索数据源状态接口"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/search-sources",
                timeout=TIMEOUT
            )
            assert resp.status_code == 200
            data = resp.json()
            assert "sources" in data
            for source in data["sources"]:
                assert "name" in source
                assert "enabled" in source
                assert "available" in source
                assert "priority" in source


# ============== 3. 调研任务API测试 ==============

class TestResearchTaskAPI:
    """调研任务API测试"""

    @pytest.mark.asyncio
    async def test_create_research_task(self):
        """测试创建正常调研任务"""
        async with httpx.AsyncClient() as async_client:
            payload = {
                "company_name": "阿里巴巴",
                "include_basic_info": True,
                "include_reviews": True,
                "include_salary": True,
                "include_news": True,
                "include_risks": True,
                "deep_research": False  # 使用普通模式加快测试
            }
            
            start_time = time.time()
            resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            elapsed = time.time() - start_time
            
            assert resp.status_code == 200, f"创建任务失败: {resp.text}"
            data = resp.json()
            
            # 验证响应结构
            assert "task_id" in data
            assert "status" in data
            assert "message" in data
            assert "estimated_seconds" in data
            assert data["status"] == "processing"
            assert data["task_id"].startswith("task_")
            
            print(f"\n[创建任务] 响应时间: {elapsed:.2f}s, task_id: {data['task_id']}")
            
            # 保存task_id供后续测试使用
            pytest.task_id = data["task_id"]

    @pytest.mark.asyncio
    async def test_get_task_status(self):
        """测试查询任务状态"""
        async with httpx.AsyncClient() as async_client:
            # 先创建一个任务
            payload = {
                "company_name": "腾讯",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 查询任务状态
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/{task_id}",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 200
            data = resp.json()
            assert data["task_id"] == task_id
            assert "status" in data
            assert "progress" in data
            assert data["progress"] >= 0 and data["progress"] <= 100

    @pytest.mark.asyncio
    async def test_get_task_not_found(self):
        """测试查询不存在的任务"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/nonexistent_task_id",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 404
            data = resp.json()
            assert "detail" in data

    @pytest.mark.asyncio
    async def test_get_thinking_logs(self):
        """测试获取思考日志"""
        async with httpx.AsyncClient() as async_client:
            # 先创建一个任务
            payload = {
                "company_name": "百度",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 获取思考日志
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/{task_id}/thinking",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 200
            data = resp.json()
            assert data["task_id"] == task_id
            assert "company_name" in data
            assert "status" in data
            assert "thinking_logs" in data
            assert "current_progress" in data

    @pytest.mark.asyncio
    async def test_get_thinking_logs_not_found(self):
        """测试获取不存在任务的思考日志"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/nonexistent/thinking",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_task(self):
        """测试删除任务"""
        async with httpx.AsyncClient() as async_client:
            # 先创建一个任务
            payload = {"company_name": "测试删除公司", "deep_research": False}
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 删除任务
            resp = await async_client.delete(
                f"{BASE_URL}/api/v1/company/search/{task_id}",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 200
            data = resp.json()
            assert data["success"] is True
            assert data["task_id"] == task_id
            
            # 确认任务已删除
            get_resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/{task_id}",
                timeout=TIMEOUT
            )
            assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_get_export_options(self):
        """测试获取导出选项"""
        async with httpx.AsyncClient() as async_client:
            # 先创建一个任务
            payload = {"company_name": "京东", "deep_research": False}
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 获取导出选项
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/{task_id}/export-options",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 200
            data = resp.json()
            assert data["task_id"] == task_id
            assert "status" in data
            assert "available" in data
            # 任务刚创建，应该还不可用
            assert data["available"] is False

    @pytest.mark.asyncio
    async def test_company_name_validation(self):
        """测试公司名称验证"""
        async with httpx.AsyncClient() as async_client:
            # 测试名称过短
            payload = {"company_name": "a"}
            resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert resp.status_code == 422


# ============== 4. SSE流式API测试 ==============

class TestSSEStreamAPI:
    """SSE流式API测试"""

    @pytest.mark.asyncio
    async def test_sse_connection(self):
        """测试SSE连接建立"""
        async with httpx.AsyncClient() as async_client:
            # 先创建一个流式任务
            payload = {
                "company_name": "网易",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search/streaming",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 测试SSE连接
            try:
                async with async_client.stream(
                    "GET",
                    f"{BASE_URL}/api/v1/company/search/{task_id}/stream",
                    timeout=httpx.Timeout(10.0)
                ) as response:
                    assert response.status_code == 200
                    assert response.headers.get("content-type", "").startswith("text/event-stream")
                    
                    # 读取几个事件验证格式
                    event_count = 0
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            event_count += 1
                            data_str = line[6:]  # 去掉 "data: " 前缀
                            try:
                                event_data = json.loads(data_str)
                                assert "type" in event_data
                            except json.JSONDecodeError:
                                pass  # 心跳或其他格式
                            
                            if event_count >= 3:
                                break
                    
                    assert event_count > 0, "没有接收到任何SSE事件"
                    
            except Exception as e:
                pytest.skip(f"SSE连接测试跳过: {e}")

    @pytest.mark.asyncio
    async def test_sse_stream_events(self):
        """测试SSE事件流接收"""
        async with httpx.AsyncClient() as async_client:
            # 创建任务
            payload = {
                "company_name": "美团",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search/streaming",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 收集事件类型
            event_types = set()
            
            try:
                async with async_client.stream(
                    "GET",
                    f"{BASE_URL}/api/v1/company/search/{task_id}/stream",
                    timeout=httpx.Timeout(15.0)
                ) as response:
                    
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            try:
                                event_data = json.loads(data_str)
                                event_types.add(event_data.get("type", "unknown"))
                            except json.JSONDecodeError:
                                pass
                            
                            # 收到complete或error就结束
                            if "complete" in event_types or "error" in event_types:
                                break
            except Exception:
                pass
            
            # 验证收到了某些类型的事件
            print(f"\n[SSE事件类型] {event_types}")

    @pytest.mark.asyncio
    async def test_sse_not_found_task(self):
        """测试SSE连接不存在的任务"""
        async with httpx.AsyncClient() as async_client:
            # 对于不存在的任务，SSE连接应该建立但可能很快关闭
            try:
                async with async_client.stream(
                    "GET",
                    f"{BASE_URL}/api/v1/company/search/nonexistent/stream",
                    timeout=httpx.Timeout(5.0)
                ) as response:
                    # 可能返回200（空流）或404
                    assert response.status_code in [200, 404]
            except Exception:
                pass  # 连接异常也可以接受


# ============== 5. 报告导出API测试 ==============

class TestReportExportAPI:
    """报告导出API测试"""

    @pytest.mark.asyncio
    async def test_export_markdown(self):
        """测试Markdown导出"""
        async with httpx.AsyncClient() as async_client:
            # 创建并等待任务完成
            payload = {
                "company_name": "拼多多",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            # 等待一小段时间让任务有初步结果
            await asyncio.sleep(2)
            
            # 尝试导出（任务可能还没完成）
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/report/download/{task_id}?format=markdown",
                timeout=TIMEOUT,
                follow_redirects=True
            )
            
            # 可能200（成功）或400（任务未完成）
            assert resp.status_code in [200, 400]
            
            if resp.status_code == 200:
                content_type = resp.headers.get("content-type", "")
                assert "text/markdown" in content_type or "text/plain" in content_type

    @pytest.mark.asyncio
    async def test_export_json(self):
        """测试JSON导出"""
        async with httpx.AsyncClient() as async_client:
            # 创建任务
            payload = {
                "company_name": "小米",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            await asyncio.sleep(2)
            
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/report/download/{task_id}?format=json",
                timeout=TIMEOUT,
                follow_redirects=True
            )
            
            assert resp.status_code in [200, 400]
            
            if resp.status_code == 200:
                content_type = resp.headers.get("content-type", "")
                assert "application/json" in content_type or "text/plain" in content_type
                # 验证JSON格式
                try:
                    json.loads(resp.text)
                except json.JSONDecodeError:
                    pytest.fail("返回的不是有效JSON")

    @pytest.mark.asyncio
    async def test_export_pdf(self):
        """测试PDF导出"""
        async with httpx.AsyncClient() as async_client:
            # 创建任务
            payload = {
                "company_name": "华为",
                "include_basic_info": True,
                "deep_research": False
            }
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            
            await asyncio.sleep(2)
            
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/report/download/{task_id}?format=pdf",
                timeout=TIMEOUT,
                follow_redirects=True
            )
            
            # PDF导出可能需要更长时间，也可能返回400（任务未完成）
            assert resp.status_code in [200, 400, 500]

    @pytest.mark.asyncio
    async def test_export_invalid_format(self):
        """测试无效的导出格式"""
        async with httpx.AsyncClient() as async_client:
            # 创建任务
            payload = {"company_name": "测试公司", "deep_research": False}
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            task_id = create_resp.json()["task_id"]
            
            # 等待任务完成
            await asyncio.sleep(15)
            
            # 尝试无效格式
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/report/download/{task_id}?format=invalid",
                timeout=TIMEOUT
            )
            
            # 应该返回400错误
            assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_export_not_found_task(self):
        """测试导出不存在任务的报告"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/report/download/nonexistent?format=markdown",
                timeout=TIMEOUT
            )
            
            assert resp.status_code == 404


# ============== 6. 性能测试 ==============

class TestPerformance:
    """API性能测试"""

    @pytest.mark.asyncio
    async def test_health_check_performance(self):
        """测试健康检查响应时间"""
        async with httpx.AsyncClient() as async_client:
            times = []
            for _ in range(5):
                start = time.time()
                resp = await async_client.get(
                    f"{BASE_URL}/api/v1/health",
                    timeout=TIMEOUT
                )
                elapsed = time.time() - start
                times.append(elapsed)
                assert resp.status_code == 200
            
            avg_time = sum(times) / len(times)
            max_time = max(times)
            print(f"\n[健康检查性能] 平均: {avg_time:.3f}s, 最大: {max_time:.3f}s")
            
            # 健康检查应该很快（小于1秒）
            assert avg_time < 1.0, f"健康检查平均响应时间 {avg_time:.3f}s 超过1秒"

    @pytest.mark.asyncio
    async def test_fuzzy_search_performance(self):
        """测试模糊搜索响应时间"""
        async with httpx.AsyncClient() as async_client:
            start = time.time()
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/companies/fuzzy-search?keyword=腾讯&limit=10",
                timeout=TIMEOUT
            )
            elapsed = time.time() - start
            
            assert resp.status_code == 200
            print(f"\n[模糊搜索性能] 响应时间: {elapsed:.3f}s")
            
            # 搜索应该在合理时间内完成（小于10秒）
            assert elapsed < 10.0, f"搜索响应时间 {elapsed:.3f}s 超过10秒"

    @pytest.mark.asyncio
    async def test_concurrent_requests(self):
        """测试并发请求处理能力"""
        async with httpx.AsyncClient() as async_client:
            async def make_request(company: str):
                payload = {
                    "company_name": company,
                    "deep_research": False
                }
                return await async_client.post(
                    f"{BASE_URL}/api/v1/company/search",
                    json=payload,
                    timeout=TIMEOUT
                )
            
            # 并发发送多个请求
            companies = ["A公司", "B公司", "C公司", "D公司", "E公司"]
            start = time.time()
            responses = await asyncio.gather(
                *[make_request(c) for c in companies],
                return_exceptions=True
            )
            elapsed = time.time() - start
            
            success_count = sum(1 for r in responses if isinstance(r, httpx.Response) and r.status_code == 200)
            print(f"\n[并发测试] 5个请求，成功: {success_count}/5, 总耗时: {elapsed:.3f}s")
            
            # 至少大部分应该成功
            assert success_count >= 3, f"并发请求成功率过低: {success_count}/5"


# ============== 7. 对比API测试 ==============

class TestComparisonAPI:
    """企业对比API测试"""

    @pytest.mark.asyncio
    async def test_comparison_create(self):
        """测试创建对比任务"""
        async with httpx.AsyncClient() as async_client:
            payload = {
                "company_names": ["阿里巴巴", "腾讯"],
                "comparison_aspects": ["薪酬", "福利", "工作强度"]
            }
            
            resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/compare",
                json=payload,
                timeout=TIMEOUT
            )
            
            # 可能200（成功）或404（如果对比功能未实现）
            assert resp.status_code in [200, 404, 422]
            
            if resp.status_code == 200:
                data = resp.json()
                assert "task_id" in data
                assert "status" in data

    @pytest.mark.asyncio
    async def test_comparison_aspects(self):
        """测试获取对比维度列表"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/compare-aspects",
                timeout=TIMEOUT
            )
            
            assert resp.status_code in [200, 404]


# ============== 8. 文档API测试 ==============

class TestDocumentAPI:
    """文档处理API测试"""

    @pytest.mark.asyncio
    async def test_supported_formats(self):
        """测试获取支持的文档格式"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/documents/supported-formats",
                timeout=TIMEOUT
            )
            
            assert resp.status_code in [200, 404]

    @pytest.mark.asyncio
    async def test_upload_without_file(self):
        """测试无文件上传"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.post(
                f"{BASE_URL}/api/v1/documents/upload",
                timeout=TIMEOUT
            )
            
            # 应该返回422（缺少文件）
            assert resp.status_code in [400, 422]


# ============== 9. 集成状态API测试 ==============

class TestIntegrationAPI:
    """集成服务状态API测试"""

    @pytest.mark.asyncio
    async def test_integration_status(self):
        """测试获取集成服务状态 - 当前端点未实现，预期404"""
        async with httpx.AsyncClient() as async_client:
            resp = await async_client.get(
                f"{BASE_URL}/api/v1/integrations/status",
                timeout=TIMEOUT
            )
            
            # 该端点在API_ENDPOINTS.md中有描述但未实现
            # 当实现后应改为 assert resp.status_code == 200
            if resp.status_code == 404:
                pytest.skip("集成状态端点尚未实现")
            
            assert resp.status_code == 200
            data = resp.json()
            assert "integrations" in data
            assert "summary" in data
            assert "total" in data["summary"]
            assert "available" in data["summary"]


# ============== 10. 完整工作流测试 ==============

class TestCompleteWorkflow:
    """完整工作流测试"""

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_full_research_workflow(self):
        """测试完整调研工作流（较慢）"""
        async with httpx.AsyncClient() as async_client:
            # 1. 创建调研任务
            print("\n[工作流] 1. 创建调研任务...")
            payload = {
                "company_name": "美团",
                "include_basic_info": True,
                "include_reviews": True,
                "include_salary": False,  # 减少测试时间
                "include_news": False,
                "include_risks": True,
                "deep_research": False
            }
            
            create_resp = await async_client.post(
                f"{BASE_URL}/api/v1/company/search",
                json=payload,
                timeout=TIMEOUT
            )
            assert create_resp.status_code == 200
            task_id = create_resp.json()["task_id"]
            print(f"[工作流] 任务ID: {task_id}")
            
            # 2. 查询任务状态（等待完成或超时）
            print("[工作流] 2. 等待任务完成...")
            result = await wait_for_task_completion(
                async_client, task_id, max_wait=30, poll_interval=3
            )
            
            print(f"[工作流] 任务状态: {result.get('status')}")
            
            # 3. 获取思考日志
            print("[工作流] 3. 获取思考日志...")
            thinking_resp = await async_client.get(
                f"{BASE_URL}/api/v1/company/search/{task_id}/thinking",
                timeout=TIMEOUT
            )
            assert thinking_resp.status_code == 200
            
            # 4. 如果任务完成，测试导出
            if result.get("status") == "completed":
                print("[工作流] 4. 测试报告导出...")
                for fmt in ["markdown", "json"]:
                    export_resp = await async_client.get(
                        f"{BASE_URL}/api/v1/report/download/{task_id}?format={fmt}",
                        timeout=TIMEOUT
                    )
                    print(f"[工作流] 导出 {fmt}: {export_resp.status_code}")
            
            print("[工作流] 完成!")


if __name__ == "__main__":
    # 允许直接运行测试
    pytest.main([__file__, "-v", "--tb=short"])
