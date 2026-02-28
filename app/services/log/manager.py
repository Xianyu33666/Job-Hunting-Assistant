"""
Agent 专用日志管理器
参考: AutoGPT + LangChain Callbacks 设计模式
"""
import json
import logging
import os
import traceback
from datetime import datetime, timedelta
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Dict, List, Optional, Any
from collections import defaultdict
import asyncio

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LogManager:
    """
    Agent 日志管理器
    - 结构化 JSON 日志
    - 按天创建日志文件
    - 自动轮转和清理
    - 内存缓存用于快速查询
    """
    
    def __init__(self):
        self.logs_dir = Path(settings.AGENT_LOG_DIR)
        self.logs_dir.mkdir(exist_ok=True)
        
        # 创建子目录
        self.agent_dir = self.logs_dir / "agent"
        self.api_dir = self.logs_dir / "api"
        self.system_dir = self.logs_dir / "system"
        
        self.agent_dir.mkdir(exist_ok=True)
        self.api_dir.mkdir(exist_ok=True)
        self.system_dir.mkdir(exist_ok=True)
        
        # 内存缓存：task_id -> list of logs
        self._step_cache: Dict[str, List[Dict]] = defaultdict(list)
        self._cache_lock = asyncio.Lock()
        
        # 初始化日志器
        self._setup_loggers()
        
        logger.info(
            "log_manager_initialized",
            logs_dir=str(self.logs_dir),
            retention_days=settings.AGENT_LOG_RETENTION_DAYS,
            max_bytes=settings.AGENT_LOG_MAX_BYTES
        )
    
    def _setup_loggers(self):
        """配置结构化日志器"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 1. Agent 调研日志 (JSON Lines 格式)
        self.research_logger = self._create_json_logger(
            "agent.research",
            self.agent_dir / f"research_{today}.jsonl",
            max_bytes=settings.AGENT_LOG_MAX_BYTES,
            backup_count=settings.AGENT_LOG_BACKUP_COUNT
        )
        
        # 2. 错误日志 (单独文件，便于排查)
        self.error_logger = self._create_json_logger(
            "agent.errors",
            self.agent_dir / f"errors_{today}.jsonl",
            level=logging.ERROR,
            max_bytes=settings.AGENT_LOG_MAX_BYTES // 2,  # 错误日志较小
            backup_count=5
        )
        
        # 3. 工具调用日志
        self.tool_logger = self._create_json_logger(
            "agent.tools",
            self.agent_dir / f"tool_calls_{today}.jsonl",
            max_bytes=settings.AGENT_LOG_MAX_BYTES,
            backup_count=settings.AGENT_LOG_BACKUP_COUNT
        )
        
        # 4. API 请求日志
        self.api_logger = self._create_json_logger(
            "api.requests",
            self.api_dir / f"requests_{today}.jsonl",
            max_bytes=settings.AGENT_LOG_MAX_BYTES // 2,
            backup_count=5
        )
        
        # 5. 系统日志
        self.system_logger = self._create_json_logger(
            "system",
            self.system_dir / f"app_{today}.log",
            max_bytes=settings.AGENT_LOG_MAX_BYTES,
            backup_count=settings.AGENT_LOG_BACKUP_COUNT
        )
    
    def _create_json_logger(
        self, 
        name: str, 
        filepath: Path,
        level=logging.DEBUG,
        max_bytes: int = 50*1024*1024,
        backup_count: int = 10
    ) -> logging.Logger:
        """创建 JSON 格式的轮转日志器"""
        # 确保目录存在
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # 清除现有的处理器，避免重复
        logger.handlers = []
        
        # 文件处理器（轮转）
        handler = RotatingFileHandler(
            filepath,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        
        # JSON 格式化
        class JsonFormatter(logging.Formatter):
            def format(self, record):
                log_data = {
                    "timestamp": datetime.now().isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "message": record.getMessage(),
                }
                
                # 添加额外字段
                if hasattr(record, 'task_id'):
                    log_data['task_id'] = record.task_id
                if hasattr(record, 'event'):
                    log_data['event'] = record.event
                if hasattr(record, 'extra_data') and record.extra_data:
                    log_data.update(record.extra_data)
                
                # 添加异常信息
                if record.exc_info:
                    log_data['exception'] = self.formatException(record.exc_info)
                
                return json.dumps(log_data, ensure_ascii=False)
        
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        
        return logger
    
    async def write_research_log(self, task_id: str, event: str, data: Dict[str, Any]):
        """写入调研日志"""
        log_entry = {
            "task_id": task_id,
            "event": event,
            "timestamp": datetime.now().isoformat(),
            **data
        }
        
        # 写入文件
        extra = {
            'task_id': task_id,
            'event': event,
            'extra_data': data
        }
        self.research_logger.info("research_event", extra=extra)
        
        # 更新内存缓存
        async with self._cache_lock:
            self._step_cache[task_id].append(log_entry)
    
    async def write_step_log(
        self, 
        task_id: str, 
        step: str, 
        status: str, 
        details: str,
        metadata: Optional[Dict] = None
    ):
        """写入步骤执行日志（实时）"""
        log_entry = {
            "task_id": task_id,
            "event": "step_execution",
            "step": step,
            "status": status,
            "details": details,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }
        
        # 写入文件
        extra = {
            'task_id': task_id,
            'event': 'step_execution',
            'extra_data': {
                'step': step,
                'status': status,
                'details': details,
                'metadata': metadata
            }
        }
        self.research_logger.info(f"step_{step}_{status}", extra=extra)
        
        # 更新内存缓存
        async with self._cache_lock:
            self._step_cache[task_id].append(log_entry)
        
        logger.debug(
            "step_log_written",
            task_id=task_id,
            step=step,
            status=status
        )
    
    async def write_tool_log(
        self,
        task_id: str,
        tool_name: str,
        tool_input: Any,
        tool_output: Any = None,
        error: Optional[str] = None,
        duration_ms: Optional[int] = None
    ):
        """写入工具调用日志"""
        log_entry = {
            "task_id": task_id,
            "tool": tool_name,
            "input": tool_input,
            "output": tool_output,
            "error": error,
            "duration_ms": duration_ms,
            "timestamp": datetime.now().isoformat()
        }
        
        # 写入文件
        extra = {
            'task_id': task_id,
            'event': 'tool_call',
            'extra_data': log_entry
        }
        
        if error:
            self.tool_logger.error(f"tool_{tool_name}_error", extra=extra)
        else:
            self.tool_logger.info(f"tool_{tool_name}_success", extra=extra)
    
    async def write_error_log(
        self, 
        task_id: str, 
        error: Exception, 
        context: Optional[Dict] = None,
        step: Optional[str] = None
    ):
        """写入错误日志"""
        error_data = {
            "task_id": task_id,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            "step": step,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        
        # 写入错误日志文件
        extra = {
            'task_id': task_id,
            'event': 'error',
            'extra_data': error_data
        }
        self.error_logger.error(f"error_{type(error).__name__}", extra=extra)
        
        # 同时写入调研日志
        await self.write_step_log(
            task_id=task_id,
            step=step or "unknown",
            status="error",
            details=str(error),
            metadata={"error_type": type(error).__name__}
        )
    
    async def get_task_logs(
        self, 
        task_id: str, 
        last_index: int = 0
    ) -> List[Dict]:
        """
        获取指定任务的日志
        
        Args:
            task_id: 任务ID
            last_index: 从第几条开始获取（用于增量查询）
        
        Returns:
            日志列表
        """
        async with self._cache_lock:
            logs = self._step_cache.get(task_id, [])
            return logs[last_index:]
    
    async def get_task_log_count(self, task_id: str) -> int:
        """获取任务日志总数"""
        async with self._cache_lock:
            return len(self._step_cache.get(task_id, []))
    
    async def clear_task_cache(self, task_id: str):
        """清理任务的内存缓存"""
        async with self._cache_lock:
            if task_id in self._step_cache:
                del self._step_cache[task_id]
    
    def cleanup_old_logs(self):
        """清理过期日志文件"""
        retention_days = settings.AGENT_LOG_RETENTION_DAYS
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        cleaned_count = 0
        
        for log_dir in [self.agent_dir, self.api_dir, self.system_dir]:
            if not log_dir.exists():
                continue
                
            for log_file in log_dir.glob("*.jsonl*"):
                try:
                    # 从文件名提取日期 (格式: research_2024-02-10.jsonl)
                    date_str = log_file.stem.split('_')[-1]
                    file_date = datetime.strptime(date_str, "%Y-%m-%d")
                    
                    if file_date < cutoff_date:
                        log_file.unlink()
                        cleaned_count += 1
                        logger.info("cleaned_old_log", file=str(log_file))
                except (ValueError, OSError) as e:
                    logger.warning("cleanup_log_failed", file=str(log_file), error=str(e))
        
        if cleaned_count > 0:
            logger.info("log_cleanup_completed", cleaned_count=cleaned_count)
        
        return cleaned_count
    
    async def subscribe_task_logs(self, task_id: str):
        """
        订阅任务日志（生成器，用于 SSE）
        
        Yields:
            日志条目
        """
        last_index = 0
        
        while True:
            logs = await self.get_task_logs(task_id, last_index)
            
            for log in logs:
                yield log
                last_index += 1
            
            # 检查任务是否完成
            async with self._cache_lock:
                task_complete = any(
                    log.get("status") == "completed" 
                    for log in self._step_cache.get(task_id, [])
                )
            
            if task_complete and last_index >= await self.get_task_log_count(task_id):
                break
            
            # 等待新日志
            await asyncio.sleep(0.5)


# 全局日志管理器实例
log_manager = LogManager()
