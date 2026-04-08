"""
M12 Performance Optimization
性能优化模块 - 缓存和异步处理
"""
import sys
import os
import json
import time
import hashlib
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from functools import lru_cache
import asyncio

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class QueryCache:
    """
    查询结果缓存
    缓存相似问题的 SQL 和执行结果
    """
    
    def __init__(self, max_size: int = 100, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self._hits = 0
        self._misses = 0
    
    def _generate_key(self, question: str, **kwargs) -> str:
        """生成缓存键"""
        content = f"{question}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def get(self, question: str, **kwargs) -> Optional[Dict[str, Any]]:
        """获取缓存结果"""
        key = self._generate_key(question, **kwargs)
        
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if datetime.now() < entry["expires_at"]:
                    self._hits += 1
                    entry["access_count"] += 1
                    return entry["data"]
                else:
                    del self._cache[key]
            
            self._misses += 1
            return None
    
    def set(self, question: str, data: Dict[str, Any], **kwargs) -> None:
        """设置缓存"""
        key = self._generate_key(question, **kwargs)
        
        with self._lock:
            if len(self._cache) >= self.max_size:
                self._evict_oldest()
            
            self._cache[key] = {
                "data": data,
                "created_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(seconds=self.ttl_seconds),
                "access_count": 0,
            }
    
    def _evict_oldest(self):
        """淘汰最旧的缓存条目"""
        if not self._cache:
            return
        
        oldest_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k]["access_count"]
        )
        del self._cache[oldest_key]
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
    
    def stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        with self._lock:
            total = self._hits + self._misses
            hit_rate = (self._hits / total * 100) if total > 0 else 0
            
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": hit_rate,
                "ttl_seconds": self.ttl_seconds,
            }


class SchemaCache:
    """
    Schema 缓存
    缓存数据库 Schema 信息
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._schema = None
                    cls._instance._loaded_at = None
        return cls._instance
    
    def get_schema(self) -> Optional[str]:
        """获取缓存的 Schema"""
        if self._schema is None:
            return None
        
        if self._loaded_at and (datetime.now() - self._loaded_at).total_seconds() > 300:
            return None
        
        return self._schema
    
    def set_schema(self, schema: str) -> None:
        """设置 Schema 缓存"""
        self._schema = schema
        self._loaded_at = datetime.now()
    
    def clear(self) -> None:
        """清空缓存"""
        self._schema = None
        self._loaded_at = None


class LLMResponseCache:
    """
    LLM 响应缓存
    缓存 LLM 对相似问题的响应
    """
    
    def __init__(self, max_size: int = 50, ttl_seconds: int = 1800):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
    
    def _normalize_question(self, question: str) -> str:
        """规范化问题以提高缓存命中率"""
        import re
        question = question.lower().strip()
        question = re.sub(r'\s+', ' ', question)
        return question
    
    def _generate_key(self, prompt: str) -> str:
        """生成缓存键"""
        normalized = self._normalize_question(prompt)
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def get(self, prompt: str) -> Optional[str]:
        """获取缓存的响应"""
        key = self._generate_key(prompt)
        
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if datetime.now() < entry["expires_at"]:
                    return entry["response"]
                else:
                    del self._cache[key]
            
            return None
    
    def set(self, prompt: str, response: str) -> None:
        """设置缓存"""
        key = self._generate_key(prompt)
        
        with self._lock:
            if len(self._cache) >= self.max_size:
                self._evict_oldest()
            
            self._cache[key] = {
                "response": response,
                "created_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(seconds=self.ttl_seconds),
            }
    
    def _evict_oldest(self):
        """淘汰最旧的条目"""
        if not self._cache:
            return
        
        oldest_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k]["created_at"]
        )
        del self._cache[oldest_key]
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self._cache.clear()


query_cache = QueryCache()
schema_cache = SchemaCache()
llm_cache = LLMResponseCache()


def get_query_cache() -> QueryCache:
    return query_cache


def get_schema_cache() -> SchemaCache:
    return schema_cache


def get_llm_cache() -> LLMResponseCache:
    return llm_cache


class PerformanceMonitor:
    """
    性能监控
    记录各节点的执行时间
    """
    
    def __init__(self):
        self._metrics: Dict[str, List[float]] = {}
        self._lock = threading.RLock()
    
    def record(self, node_name: str, execution_time: float) -> None:
        """记录执行时间"""
        with self._lock:
            if node_name not in self._metrics:
                self._metrics[node_name] = []
            self._metrics[node_name].append(execution_time)
    
    def get_stats(self, node_name: str) -> Dict[str, float]:
        """获取节点统计"""
        with self._lock:
            if node_name not in self._metrics:
                return {}
            
            times = self._metrics[node_name]
            if not times:
                return {}
            
            return {
                "count": len(times),
                "total": sum(times),
                "avg": sum(times) / len(times),
                "min": min(times),
                "max": max(times),
            }
    
    def get_all_stats(self) -> Dict[str, Dict[str, float]]:
        """获取所有统计"""
        with self._lock:
            return {
                node: self.get_stats(node)
                for node in self._metrics
            }


performance_monitor = PerformanceMonitor()


def timed_node(func):
    """节点执行时间装饰器"""
    import functools
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            elapsed = time.time() - start
            performance_monitor.record(func.__name__, elapsed)
    
    return wrapper
