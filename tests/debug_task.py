#!/usr/bin/env python3
"""
调试脚本 - 检查调研任务执行状态
"""
import asyncio
import httpx

BASE_URL = "http://localhost:8000"

async def debug_task(task_id: str):
    """调试任务状态"""
    async with httpx.AsyncClient() as client:
        # 获取任务状态
        response = await client.get(f"{BASE_URL}/api/v1/company/search/{task_id}")
        print("=== 任务状态 ===")
        print(response.json())
        
        # 获取思考日志
        response = await client.get(f"{BASE_URL}/api/v1/company/search/{task_id}/thinking")
        data = response.json()
        print("\n=== 思考日志 ===")
        print(f"状态: {data.get('status')}")
        print(f"进度: {data.get('current_progress')}%")
        print(f"思考日志数量: {len(data.get('thinking_logs', []))}")
        
        if data.get('thinking_logs'):
            print("\n日志内容:")
            for i, log in enumerate(data['thinking_logs'][-5:], 1):  # 只显示最后5条
                print(f"{i}. [{log.get('status')}] {log.get('step')}: {log.get('details')[:50]}...")
        else:
            print("\n⚠️ 没有思考日志!")

if __name__ == "__main__":
    import sys
    task_id = sys.argv[1] if len(sys.argv) > 1 else "task_1"
    asyncio.run(debug_task(task_id))
