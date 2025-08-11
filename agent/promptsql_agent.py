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
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
from datetime import datetime, timedelta

import mcp.types as types
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from openai import AsyncOpenAI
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


class QueryOptimizer:
    """쿼리 최적화 엔진"""
    
    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # 일반적인 CRM/비즈니스 쿼리 패턴들
        self.optimized_patterns = {
            "deals_by_stage": {
                "keywords": ["deals", "stage", "count"],
                "sql": "SELECT stage as stage, COUNT(*) as count FROM deals GROUP BY stage ORDER BY count DESC"
            },
            "recent_deals": {
                "keywords": ["deals", "recent", "latest", "last"],
                "sql": "SELECT deal_id, customer_name, stage FROM deals ORDER BY created_at DESC LIMIT 5"
            },
            "top_sales_reps": {
                "keywords": ["sales", "representative", "rep", "top"],
                "sql": """SELECT owner_name as name, COUNT(*) as deals_count, SUM(deal_value) as total_value
                         FROM deals WHERE stage = 'closed_won' GROUP BY owner_name 
                         ORDER BY deals_count DESC LIMIT 5"""
            },
            "monthly_sales": {
                "keywords": ["monthly", "sales", "month"],
                "sql": """SELECT DATE_TRUNC('month', created_at) as month, SUM(deal_value) as sales
                         FROM deals WHERE stage = 'closed_won' 
                         GROUP BY DATE_TRUNC('month', created_at) 
                         ORDER BY month DESC LIMIT 6"""
            }
        }
    
    def analyze_query(self, instruction: str) -> Dict[str, Any]:
        """쿼리 분석 및 최적화 여부 결정"""
        instruction_lower = instruction.lower()
        
        # 패턴 매칭으로 최적화 가능한 쿼리 찾기
        for pattern_name, pattern_info in self.optimized_patterns.items():
            if all(keyword in instruction_lower for keyword in pattern_info["keywords"]):
                return {
                    "optimizable": True,
                    "pattern": pattern_name,
                    "sql": pattern_info["sql"],
                    "confidence": 0.9
                }
        
        # 기타 간단한 SELECT 쿼리들
        if any(keyword in instruction_lower for keyword in ["count", "list", "show", "get", "find"]):
            return {
                "optimizable": False,
                "reason": "requires_agent",
                "confidence": 0.7
            }
        
        return {
            "optimizable": False,
            "reason": "complex_query",
            "confidence": 0.5
        }
    
    async def format_sql_result(self, sql_result: str, output_schema: Optional[Dict] = None) -> Union[str, Dict]:
        if not output_schema:
            return sql_result
        
        try:
            response = await self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": f"Convert SQL result to JSON matching this schema: {json.dumps(output_schema)}. Return only valid JSON, no explanations."
                    },
                    {
                        "role": "user",
                        "content": f"SQL Result:\n{sql_result}"
                    }
                ],
                temperature=0,
                max_tokens=1000
            )
            
            result_text = response.choices[0].message.content
            return json.loads(result_text)
            
        except Exception as e:
            logger.error(f"Failed to format SQL result: {e}")
            return sql_result


class PromptSQLAgent:
    """메인 PromptSQL 에이전트 클래스"""
    
    def __init__(self, cache_ttl: int = 300, enable_optimization: bool = True):
        """
        Args:
            cache_ttl: 캐시 TTL (초, 기본 5분)
            enable_optimization: 쿼리 최적화 활성화 여부
        """
        self.cache = PromptSQLCache(cache_ttl)
        self.optimizer = QueryOptimizer() if enable_optimization else None
        self.openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # 통계
        self.stats = {
            "total_queries": 0,
            "optimized_queries": 0,
            "cache_hits": 0,
            "avg_response_time": 0
        }
    
    def _get_safe_database_uri(self, db_uri: str) -> str:
        """데이터베이스 URI 최적화"""
        try:
            parsed_uri = urlparse(db_uri)
            query_params = parse_qs(parsed_uri.query)
            query_params['options'] = query_params.get('options', []) + ['-c search_path=public']
            new_query = urlencode(query_params, doseq=True)
            
            return urlunparse(
                (parsed_uri.scheme, parsed_uri.netloc, parsed_uri.path, 
                 parsed_uri.params, new_query, parsed_uri.fragment)
            )
        except Exception as e:
            logger.error(f"Failed to modify db_uri: {e}")
            return db_uri
    
    async def _execute_optimized_sql(self, db_uri: str, sql: str, output_schema: Optional[Dict] = None) -> Any:
        """최적화된 SQL 직접 실행"""
        server_params = StdioServerParameters(
            command="uv",
            args=[
                "run",
                "postgres-mcp",
                "--access-mode=unrestricted",
                self._get_safe_database_uri(db_uri),
            ],
            cwd="postgres-mcp",
        )
        
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool("execute_sql", {"query": sql})
                raw_result = result.content[0].text
                
                if self.optimizer and output_schema:
                    return await self.optimizer.format_sql_result(raw_result, output_schema)
                
                return raw_result
    
    async def _execute_full_agent(self, instruction: str, db_uri: str, output_schema: Optional[Dict] = None) -> Any:
        """풀 에이전트 실행 (기존 방식)"""
        # 기존 agent/client.py의 fetch_db 로직을 여기에 통합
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
            # 2. 쿼리 최적화 분석
            if self.optimizer:
                analysis = self.optimizer.analyze_query(instruction)
                
                if analysis["optimizable"]:
                    logger.info(f"Using optimized query for pattern: {analysis['pattern']}")
                    result = await self._execute_optimized_sql(db_uri, analysis["sql"], output_schema)
                    self.stats["optimized_queries"] += 1
                else:
                    logger.info(f"Using full agent: {analysis['reason']}")
                    result = await self._execute_full_agent(instruction, db_uri, output_schema)
            else:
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