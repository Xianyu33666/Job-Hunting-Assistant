# 测试示例
import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check():
    """测试健康检查接口"""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_root():
    """测试根路由"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data


def test_search_company():
    """测试企业搜索接口"""
    response = client.post(
        "/api/v1/company/search",
        json={
            "company_name": "测试公司",
            "include_basic_info": True,
            "include_reviews": True,
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "processing"


def test_get_search_result_not_found():
    """测试获取不存在的任务"""
    response = client.get("/api/v1/company/search/nonexistent")
    assert response.status_code == 404


def test_search_company_validation():
    """测试企业名称验证"""
    # 测试名称过短
    response = client.post(
        "/api/v1/company/search",
        json={"company_name": "a", "include_basic_info": True}
    )
    assert response.status_code == 422


def test_thinking_logs():
    """测试获取思考日志接口"""
    # 先创建任务
    response = client.post(
        "/api/v1/company/search",
        json={"company_name": "测试公司", "include_reviews": True}
    )
    assert response.status_code == 200
    data = response.json()
    task_id = data["task_id"]
    
    # 获取思考日志
    response = client.get(f"/api/v1/company/search/{task_id}/thinking")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == task_id


def test_export_options():
    """测试获取导出选项接口"""
    # 先创建任务
    response = client.post(
        "/api/v1/company/search",
        json={"company_name": "测试公司", "include_reviews": True}
    )
    assert response.status_code == 200
    data = response.json()
    task_id = data["task_id"]
    
    # 获取导出选项
    response = client.get(f"/api/v1/company/search/{task_id}/export-options")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == task_id
