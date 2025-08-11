"""
PromptSQL - Intelligent Database Query Library

사용법:
from promptsql import PromptSQLAgent

agent = PromptSQLAgent()
result = await agent.query("Show me all deals by stage", db_uri="postgresql://...")
"""

import asyncio
import json
import logging
import os
import time
import hashlib
from typing import Any, Dict, List, Optional, Union

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class PromptSQLCache:
    """내장 캐싱 시스템"""
    
    def __init__(self, default_ttl: int = 300):
        self.cache: Dict[str, tuple] = {}
        self.default_ttl = default_ttl
        self.stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "clears": 0
        }
    
    def _generate_key(self, instruction: str, db_uri: str, schema: Optional[Dict] = None) -> str:
        uri_hash = hashlib.md5(db_uri.encode()).hexdigest()[:8]
        schema_str = json.dumps(schema, sort_keys=True) if schema else ""
        full_string = f"{instruction}:{uri_hash}:{schema_str}"
        return hashlib.md5(full_string.encode()).hexdigest()
    
    def get(self, instruction: str, db_uri: str, schema: Optional[Dict] = None) -> Optional[Any]:
        key = self._generate_key(instruction, db_uri, schema)
        
        if key in self.cache:
            data, expires_at = self.cache[key]
            if time.time() < expires_at:
                self.stats["hits"] += 1
                logger.debug(f"Cache HIT for key: {key[:8]}...")
                return data
            else:
                del self.cache[key]
        
        self.stats["misses"] += 1
        logger.debug(f"Cache MISS for key: {key[:8]}...")
        return None
    
    def set(self, instruction: str, db_uri: str, data: Any, schema: Optional[Dict] = None, ttl: Optional[int] = None) -> None:
        """캐시에 데이터 저장"""
        key = self._generate_key(instruction, db_uri, schema)
        expires_at = time.time() + (ttl or self.default_ttl)
        self.cache[key] = (data, expires_at)
        self.stats["sets"] += 1
        logger.debug(f"Cache SET for key: {key[:8]}... (TTL: {ttl or self.default_ttl}s)")
    
    def clear(self) -> None:
        """캐시 초기화"""
        self.cache.clear()
        self.stats["clears"] += 1
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """캐시 통계"""
        current_time = time.time()
        active_entries = sum(1 for _, expires_at in self.cache.values() if current_time < expires_at)
        
        hit_rate = self.stats["hits"] / (self.stats["hits"] + self.stats["misses"]) * 100 if (self.stats["hits"] + self.stats["misses"]) > 0 else 0
        
        return {
            "total_entries": len(self.cache),
            "active_entries": active_entries,
            "hit_rate": round(hit_rate, 2),
            **self.stats
        }

 


class PromptSQLAgent:
    """메인 PromptSQL 에이전트 클래스 (고정 SQL 최적화 제거, 캐싱만 유지)"""
    
    def __init__(self, cache_ttl: int = 300):
        """
        Args:
            cache_ttl: 캐시 TTL (초, 기본 5분)
            enable_optimization: 쿼리 최적화 활성화 여부
        """
        self.cache = PromptSQLCache(cache_ttl)
        
        # 통계
        self.stats = {
            "total_queries": 0,
            "optimized_queries": 0,
            "cache_hits": 0,
            "avg_response_time": 0
        }
    
    # 데이터베이스 URI 가공 및 직접 SQL 실행 같은 고정 경로는 제거 (AI 주도 원칙)
    
    # 고정 SQL 실행 경로 제거
    
    async def _execute_full_agent(self, instruction: str, db_uri: str, output_schema: Optional[Dict] = None) -> Any:
        """항상 풀 에이전트 경로 사용 (AI 주도)"""
        from promptsql.client import fetch_db
        result = await fetch_db(instruction, db_uri, output_schema)
        return result
    
    async def query(self, instruction: str, db_uri: str, output_schema: Optional[Dict] = None, 
                   use_cache: bool = True, force_refresh: bool = False) -> Any:
        """
        메인 쿼리 메서드
        
        Args:
            instruction: 자연어 쿼리
            db_uri: 데이터베이스 URI
            output_schema: 출력 스키마 (선택사항)
            use_cache: 캐시 사용 여부
            force_refresh: 캐시 무시하고 새로 실행
        
        Returns:
            쿼리 결과 (dict 또는 string)
        """
        start_time = time.time()
        self.stats["total_queries"] += 1
        
        # 1. 캐시 확인
        if use_cache and not force_refresh:
            cached_result = self.cache.get(instruction, db_uri, output_schema)
            if cached_result is not None:
                self.stats["cache_hits"] += 1
                return cached_result
        
        try:
            # 2. 항상 풀 에이전트 경로 사용
            result = await self._execute_full_agent(instruction, db_uri, output_schema)
            
            # 3. 결과 파싱
            if isinstance(result, str):
                try:
                    result = json.loads(result)
                except:
                    pass  # JSON이 아닌 경우 원본 유지
            
            # 4. 캐시에 저장
            if use_cache:
                self.cache.set(instruction, db_uri, result, output_schema)
            
            # 5. 통계 업데이트
            response_time = time.time() - start_time
            self.stats["avg_response_time"] = (
                self.stats["avg_response_time"] * (self.stats["total_queries"] - 1) + response_time
            ) / self.stats["total_queries"]
            
            return result
            
        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """에이전트 통계 조회"""
        cache_stats = self.cache.get_stats()
        
        return {
            "agent": self.stats,
            "cache": cache_stats,
            "optimization_rate": (self.stats["optimized_queries"] / max(self.stats["total_queries"], 1)) * 100
        }
    
    def clear_cache(self) -> None:
        """캐시 초기화"""
        self.cache.clear()
    
    def configure_cache(self, ttl: int) -> None:
        """캐시 TTL 설정"""
        self.cache.default_ttl = ttl


# 편의 함수들
async def query(instruction: str, db_uri: str, output_schema: Optional[Dict] = None) -> Any:
    """간단한 쿼리를 위한 편의 함수"""
    agent = PromptSQLAgent()
    return await agent.query(instruction, db_uri, output_schema)


# 전역 에이전트 인스턴스 (선택사항)
_global_agent = None

def get_global_agent() -> PromptSQLAgent:
    """글로벌 에이전트 인스턴스 반환"""
    global _global_agent
    if _global_agent is None:
        _global_agent = PromptSQLAgent()
    return _global_agent

# Backward compatibility: keep Hebbian names as aliases
HebbianCache = PromptSQLCache
HebbianAgent = PromptSQLAgent