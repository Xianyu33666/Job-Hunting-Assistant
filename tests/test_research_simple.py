#!/usr/bin/env python3
"""
简单测试脚本 - 验证调研任务执行
"""
import asyncio
import httpx
import time

BASE_URL = "http://localhost:8000"

async def test_research():
    """测试调研流程"""
    async with httpx.AsyncClient(timeout=300.0) as client:
        print("=== 创建调研任务 ===")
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
        
        if response.status_code != 200:
            print(f"❌ 创建任务失败: {response.text}")
            return
        
        data = response.json()
        task_id = data.get("task_id")
        print(f"✅ 任务已创建: {task_id}")
        print(f"状态: {data.get('status')}")
        print(f"预计时间: {data.get('estimated_seconds')}秒\n")
        
        # 等待并轮询
        print("=== 等待任务完成 ===")
        max_wait = 300  # 5分钟
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            # 获取任务状态
            response = await client.get(f"{BASE_URL}/api/v1/company/search/{task_id}")
            if response.status_code == 200:
                task_data = response.json()
                status = task_data.get("status")
                progress = task_data.get("progress", 0)
                
                print(f"\r进度: {progress}% | 状态: {status}", end="", flush=True)
                
                if status == "completed":
                    print("\n\n✅ 任务完成!")
                    print(f"GPT Researcher 使用: {task_data.get('gpt_researcher_used', False)}")
                    break
                elif status == "failed":
                    print(f"\n\n❌ 任务失败: {task_data.get('error_message', '未知错误')}")
                    break
            
            # 获取思考日志
            response = await client.get(f"{BASE_URL}/api/v1/company/search/{task_id}/thinking")
            if response.status_code == 200:
                thinking_data = response.json()
                logs = thinking_data.get("thinking_logs", [])
                if logs:
                    print(f" | 日志数: {len(logs)}", end="", flush=True)
            
            await asyncio.sleep(2)
        
        print("\n\n=== 最终结果 ===")
        response = await client.get(f"{BASE_URL}/api/v1/company/search/{task_id}")
        if response.status_code == 200:
            result = response.json()
            report = result.get("report", {})
            
            if report:
                print(f"企业: {report.get('company_name')}")
                print(f"评分: {report.get('overall_score')}/100")
                print(f"数据摘要: {report.get('data_summary', {})}")
                
                thinking_logs = report.get("thinking_logs", [])
                print(f"\n思考日志数量: {len(thinking_logs)}")
                if thinking_logs:
                    print("\n最后5条日志:")
                    for log in thinking_logs[-5:]:
                        print(f"  - [{log.get('status')}] {log.get('step')}: {log.get('details', '')[:60]}...")
            else:
                print("❌ 报告为空")
                print(f"错误: {result.get('error_message', '无错误信息')}")

if __name__ == "__main__":
    asyncio.run(test_research())
