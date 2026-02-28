#!/usr/bin/env python3
"""
完整功能测试脚本 - 验证修复后的所有功能
"""
import asyncio
import httpx
import time
from pathlib import Path

BASE_URL = "http://localhost:8000"

async def test_complete_flow():
    """测试完整流程"""
    print("=" * 60)
    print("🧪 完整功能测试")
    print("=" * 60)
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        # 1. 测试健康检查
        print("\n1️⃣ 测试健康检查...")
        response = await client.get(f"{BASE_URL}/api/v1/health")
        assert response.status_code == 200, f"健康检查失败: {response.status_code}"
        print("✅ 健康检查通过")
        
        # 2. 创建调研任务
        print("\n2️⃣ 创建调研任务...")
        response = await client.post(
            f"{BASE_URL}/api/v1/company/search",
            json={
                "company_name": "小红书",
                "search_types": ["general", "reviews"],
                "include_reviews": True,
                "include_salary": False,
                "deep_research_enabled": False
            }
        )
        assert response.status_code == 200, f"创建任务失败: {response.status_code}"
        
        data = response.json()
        task_id = data.get("task_id")
        print(f"✅ 任务已创建: {task_id}")
        
        # 3. 查询思考日志
        print("\n3️⃣ 查询思考日志...")
        print("-" * 60)
        
        log_count = 0
        error_count = 0
        
        try:
            response = await client.get(
                f"{BASE_URL}/api/v1/company/search/{task_id}/thinking"
            )
            
            if response.status_code == 200:
                data = response.json()
                logs = data.get("thinking_logs", [])
                
                for log in logs:
                    log_count += 1
                    step = log.get("step", "")
                    status = log.get("status", "")
                    details = log.get("details", "")[:60]
                    
                    icon = "✅" if status == "completed" else "🔄" if status == "processing" else "❌"
                    print(f"{icon} [{step}] {details}...")
                    
                    if status == "error":
                        error_count += 1
                
                print("✅ 日志查询成功!")
            else:
                print(f"⚠️ 查询日志失败: {response.status_code}")
        
        except Exception as e:
            print(f"❌ 日志查询失败: {e}")
            return False
        
        print("-" * 60)
        print(f"📊 接收到 {log_count} 条日志, {error_count} 个错误")
        
        # 4. 等待任务完成并获取结果
        print("\n4️⃣ 等待任务完成...")
        
        max_wait = 180  # 最多等待3分钟
        start_time = time.time()
        result = None
        
        while time.time() - start_time < max_wait:
            response = await client.get(f"{BASE_URL}/api/v1/company/search/{task_id}")
            if response.status_code == 200:
                result = response.json()
                status = result.get("status")
                progress = result.get("progress", 0)
                
                print(f"\r   进度: {progress}% | 状态: {status}", end="", flush=True)
                
                if status == "completed":
                    print("\n   ✅ 任务完成!")
                    break
                elif status == "failed":
                    print(f"\n   ❌ 任务失败: {result.get('error_message', '未知错误')}")
                    break
            
            await asyncio.sleep(2)
        
        if not result:
            print("\n   ❌ 等待超时")
            return False
        
        status = result.get("status")
        report = result.get("report", {})
        
        if status == "completed" and report:
            print(f"✅ 报告生成成功!")
            print(f"   企业: {report.get('company_name')}")
            print(f"   评分: {report.get('overall_score')}/100")
            print(f"   格式: {report.get('format')}")
            
            # 5. 检查日志文件
            print("\n5️⃣ 检查日志文件...")
            logs_dir = Path("logs/agent")
            if logs_dir.exists():
                log_files = list(logs_dir.glob("*.jsonl"))
                print(f"✅ 日志文件已创建: {len(log_files)} 个文件")
                for f in log_files[:3]:
                    size = f.stat().st_size / 1024
                    print(f"   - {f.name} ({size:.1f} KB)")
            else:
                print("⚠️ 日志目录不存在")
            
            return True
        else:
            error_msg = result.get('error_message') or result.get('error', '未知错误')
            print(f"❌ 任务未完成或报告为空")
            print(f"错误: {error_msg}")
            return False

if __name__ == "__main__":
    try:
        success = asyncio.run(test_complete_flow())
        
        print("\n" + "=" * 60)
        if success:
            print("🎉 所有测试通过!")
        else:
            print("❌ 测试失败")
        print("=" * 60)
        
        exit(0 if success else 1)
        
    except Exception as e:
        print(f"\n❌ 测试过程出错: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
