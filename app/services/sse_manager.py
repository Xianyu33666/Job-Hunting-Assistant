"""
SSE (Server-Sent Events) 连接管理器
管理流式事件推送，支持实时展示AI推理过程
"""
import asyncio
import json
from datetime import datetime
from typing import Dict, Optional, Any, Callable
from asyncio import Queue

from app.core.logging import get_logger

logger = get_logger(__name__)


class SSEManager:
    """SSE连接管理器 - 管理客户端连接和事件推送"""
    
    def __init__(self):
        # task_id -> Queue 映射，存储每个任务的客户端连接
        self.connections: Dict[str, Queue] = {}
        # task_id -> 连接元数据（创建时间、最后活跃时间等）
        self.connection_meta: Dict[str, Dict[str, Any]] = {}
        # 清理超时连接的锁
        self._lock = asyncio.Lock()
        # 连接超时时间（秒）
        self.connection_timeout = 300  # 5分钟
        # 启动后台清理任务
        self._cleanup_task: Optional[asyncio.Task] = None
    
    async def start(self):
        """启动SSE管理器，开始后台清理任务"""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("SSE管理器已启动")
    
    async def stop(self):
        """停止SSE管理器，清理所有连接"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        
        async with self._lock:
            for task_id, queue in self.connections.items():
                try:
                    # 发送关闭事件
                    await queue.put({"type": "close", "message": "服务关闭"})
                except Exception:
                    pass
            self.connections.clear()
            self.connection_meta.clear()
        
        logger.info("SSE管理器已停止")
    
    async def connect(self, task_id: str) -> Queue:
        """
        客户端连接，返回消息队列
        
        Args:
            task_id: 任务ID
            
        Returns:
            消息队列，用于接收事件
        """
        async with self._lock:
            # 如果已存在连接，先断开旧连接
            if task_id in self.connections:
                old_queue = self.connections[task_id]
                try:
                    await old_queue.put({"type": "replaced", "message": "新连接已建立"})
                except Exception:
                    pass
            
            # 创建新队列
            queue: Queue = asyncio.Queue(maxsize=100)  # 限制队列大小防止内存溢出
            self.connections[task_id] = queue
            self.connection_meta[task_id] = {
                "created_at": datetime.now().isoformat(),
                "last_active": datetime.now().isoformat(),
                "event_count": 0
            }
            
            logger.info("sse_client_connected", task_id=task_id)
            return queue
    
    async def disconnect(self, task_id: str) -> bool:
        """
        断开客户端连接
        
        Args:
            task_id: 任务ID
            
        Returns:
            是否成功断开
        """
        async with self._lock:
            if task_id in self.connections:
                del self.connections[task_id]
                if task_id in self.connection_meta:
                    del self.connection_meta[task_id]
                logger.info("sse_client_disconnected", task_id=task_id)
                return True
            return False
    
    async def send_event(self, task_id: str, event: Dict[str, Any]) -> bool:
        """
        发送事件到指定任务
        
        Args:
            task_id: 任务ID
            event: 事件数据字典
            
        Returns:
            是否发送成功
        """
        async with self._lock:
            if task_id not in self.connections:
                logger.debug("sse_no_connection", task_id=task_id)
                return False
            
            queue = self.connections[task_id]
            
            # 更新时间戳
            if task_id in self.connection_meta:
                self.connection_meta[task_id]["last_active"] = datetime.now().isoformat()
                self.connection_meta[task_id]["event_count"] += 1
        
        try:
            # 添加时间戳到事件
            if "timestamp" not in event:
                event["timestamp"] = datetime.now().isoformat()
            
            # 使用put_nowait防止阻塞，如果队列满则丢弃最旧的消息
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                # 队列满，移除最旧的消息
                try:
                    queue.get_nowait()
                    queue.put_nowait(event)
                except asyncio.QueueEmpty:
                    queue.put_nowait(event)
            
            return True
        except Exception as e:
            logger.error("sse_send_event_failed", task_id=task_id, error=str(e))
            return False
    
    async def broadcast_thinking(
        self,
        task_id: str,
        step: str,
        message: str,
        progress: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        广播AI思考日志
        
        Args:
            task_id: 任务ID
            step: 当前步骤名称
            message: 思考消息
            progress: 进度百分比 (0-100)
            metadata: 额外的元数据
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "thinking",
            "step": step,
            "message": message,
            "progress": progress,
            "metadata": metadata or {}
        }
        return await self.send_event(task_id, event)
    
    async def broadcast_tool_call(
        self,
        task_id: str,
        tool: str,
        tool_input: Dict[str, Any],
        output_summary: str,
        duration_ms: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        广播工具调用事件
        
        Args:
            task_id: 任务ID
            tool: 工具名称
            tool_input: 工具输入参数
            output_summary: 输出摘要
            duration_ms: 执行耗时（毫秒）
            metadata: 额外的元数据
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "tool_call",
            "tool": tool,
            "input": tool_input,
            "output_summary": output_summary,
            "duration_ms": duration_ms,
            "metadata": metadata or {}
        }
        return await self.send_event(task_id, event)
    
    async def broadcast_progress(
        self,
        task_id: str,
        category: str,
        count: int,
        total: int,
        details: Optional[str] = None
    ) -> bool:
        """
        广播数据收集进度
        
        Args:
            task_id: 任务ID
            category: 数据类别（如：企业信息、员工评价等）
            count: 已收集数量
            total: 总数（或目标数量）
            details: 详细描述
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "progress",
            "category": category,
            "count": count,
            "total": total,
            "percentage": round(count / total * 100, 1) if total > 0 else 0,
            "details": details or f"已收集 {count}/{total} 条{category}数据"
        }
        return await self.send_event(task_id, event)
    
    async def broadcast_partial_result(
        self,
        task_id: str,
        category: str,
        data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        广播中间结果
        
        Args:
            task_id: 任务ID
            category: 结果类别
            data: 结果数据
            metadata: 额外的元数据
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "partial_result",
            "category": category,
            "data": data,
            "metadata": metadata or {}
        }
        return await self.send_event(task_id, event)
    
    async def broadcast_complete(
        self,
        task_id: str,
        result: Dict[str, Any],
        message: str = "调研完成"
    ) -> bool:
        """
        广播完成事件
        
        Args:
            task_id: 任务ID
            result: 最终结果
            message: 完成消息
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "complete",
            "message": message,
            "result": result
        }
        success = await self.send_event(task_id, event)
        
        # 完成事件发送后，延迟断开连接
        asyncio.create_task(self._delayed_disconnect(task_id, delay=5))
        return success
    
    async def broadcast_error(
        self,
        task_id: str,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        广播错误事件
        
        Args:
            task_id: 任务ID
            message: 错误消息
            error_code: 错误代码
            details: 错误详情
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "error",
            "message": message,
            "error_code": error_code,
            "details": details or {}
        }
        success = await self.send_event(task_id, event)
        
        # 错误事件发送后，延迟断开连接
        asyncio.create_task(self._delayed_disconnect(task_id, delay=5))
        return success
    
    async def broadcast_start(
        self,
        task_id: str,
        company: str,
        search_types: Optional[list] = None,
        message: str = "开始调研"
    ) -> bool:
        """
        广播开始事件
        
        Args:
            task_id: 任务ID
            company: 企业名称
            search_types: 搜索类型列表
            message: 开始消息
            
        Returns:
            是否发送成功
        """
        event = {
            "type": "start",
            "company": company,
            "search_types": search_types or ["basic"],
            "message": message
        }
        return await self.send_event(task_id, event)
    
    async def _delayed_disconnect(self, task_id: str, delay: int = 5):
        """延迟断开连接，给客户端足够时间接收最终事件"""
        await asyncio.sleep(delay)
        await self.disconnect(task_id)
    
    async def _cleanup_loop(self):
        """后台清理循环，定期清理超时连接"""
        while True:
            try:
                await asyncio.sleep(60)  # 每分钟检查一次
                await self._cleanup_expired_connections()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("sse_cleanup_error", error=str(e))
    
    async def _cleanup_expired_connections(self):
        """清理超时的连接"""
        now = datetime.now()
        expired_tasks = []
        
        async with self._lock:
            for task_id, meta in self.connection_meta.items():
                try:
                    last_active = datetime.fromisoformat(meta["last_active"])
                    if (now - last_active).total_seconds() > self.connection_timeout:
                        expired_tasks.append(task_id)
                except Exception:
                    pass
        
        # 断开超时连接
        for task_id in expired_tasks:
            await self.disconnect(task_id)
            logger.info("sse_connection_expired", task_id=task_id)
    
    def get_connection_info(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取连接信息"""
        return self.connection_meta.get(task_id)
    
    def get_active_connections_count(self) -> int:
        """获取活跃连接数"""
        return len(self.connections)


# 全局SSE管理器实例
sse_manager = SSEManager()


async def get_sse_manager() -> SSEManager:
    """获取SSE管理器实例（用于依赖注入）"""
    return sse_manager
