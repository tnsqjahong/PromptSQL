import asyncio
import json
import logging
import os
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode

import mcp.types as types
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class OptimizedAgentClient:
    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self._postgres_session = None
        self._server_params = None
        self._session_lock = asyncio.Lock()
    
    async def _get_postgres_session(self, db_uri: str):
        """postgres-mcp 세션을 재사용 가능하도록 관리"""
        async with self._session_lock:
            # URI가 변경되었거나 세션이 없으면 새로 생성
            current_uri = self._get_safe_database_uri(db_uri)
            if self._postgres_session is None or self._current_uri != current_uri:
                if self._postgres_session:
                    # 기존 세션 정리
                    await self._cleanup_session()
                
                self._current_uri = current_uri
                self._server_params = StdioServerParameters(
                    command="uv",
                    args=[
                        "run",
                        "postgres-mcp",
                        "--access-mode=unrestricted",
                        current_uri,
                    ],
                    cwd="postgres-mcp",
                )
                
                # 새 세션 생성 (이것은 실제로는 컨텍스트 매니저로 관리되어야 함)
                logger.info("Creating new postgres-mcp session...")
                
            return self._postgres_session
    
    def _get_safe_database_uri(self, db_uri: str) -> str:
        """데이터베이스 URI에 search_path=public 추가"""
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
    
    async def _cleanup_session(self):
        """세션 정리"""
        if self._postgres_session:
            try:
                # 세션 정리 로직
                pass
            except Exception as e:
                logger.error(f"Error cleaning up session: {e}")
            finally:
                self._postgres_session = None
    
    async def _smart_query_selection(self, instruction: str) -> Dict[str, Any]:
        """instruction을 분석해서 필요한 도구들만 선택적으로 사용"""
        
        # 간단한 패턴 매칭으로 최적화된 쿼리 생성
        instruction_lower = instruction.lower()
        
        # 데이터 조회 쿼리들
        if any(keyword in instruction_lower for keyword in ['count', 'how many', 'number of']):
            query_type = "count"
        elif any(keyword in instruction_lower for keyword in ['list', 'show', 'get', 'find']):
            query_type = "select"
        elif any(keyword in instruction_lower for keyword in ['recent', 'latest', 'last']):
            query_type = "recent"
        elif any(keyword in instruction_lower for keyword in ['top', 'best', 'highest', 'most']):
            query_type = "top"
        else:
            query_type = "general"
        
        return {
            "query_type": query_type,
            "optimized": True,
            "instruction": instruction
        }
    
    async def _execute_optimized_query(self, db_uri: str, query_info: Dict[str, Any], 
                                     output_schema: Optional[Dict[str, Any]] = None) -> str:
        """최적화된 쿼리 실행"""
        
        # 직접 SQL 생성 시도
        optimized_sql = await self._generate_optimized_sql(query_info, output_schema)
        
        if optimized_sql:
            logger.info(f"Using optimized SQL: {optimized_sql}")
            try:
                # postgres-mcp를 통해 직접 SQL 실행
                return await self._execute_direct_sql(db_uri, optimized_sql, output_schema)
            except Exception as e:
                logger.warning(f"Optimized query failed, falling back to full agent: {e}")
        
        # 폴백: 기존 방식 사용
        return await self._execute_full_agent(db_uri, query_info["instruction"], output_schema)
    
    async def _generate_optimized_sql(self, query_info: Dict[str, Any], 
                                    output_schema: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """간단한 쿼리들은 직접 SQL로 변환"""
        
        instruction = query_info["instruction"].lower()
        query_type = query_info["query_type"]
        
        # 일반적인 CRM 패턴들
        if "deals" in instruction and "stage" in instruction and query_type == "count":
            return """
            SELECT stage as stage, COUNT(*) as count 
            FROM deals 
            GROUP BY stage 
            ORDER BY count DESC
            """
        
        elif "deals" in instruction and "recent" in instruction:
            return """
            SELECT deal_id, customer_name, stage 
            FROM deals 
            ORDER BY created_at DESC 
            LIMIT 5
            """
        
        elif "sales" in instruction and ("representative" in instruction or "rep" in instruction):
            return """
            SELECT owner_name as name, COUNT(*) as deals_count, SUM(deal_value) as total_value
            FROM deals 
            WHERE stage = 'closed_won'
            GROUP BY owner_name 
            ORDER BY deals_count DESC 
            LIMIT 5
            """
        
        # 스키마 정보가 필요한 경우들은 여전히 agent 사용
        return None
    
    async def _execute_direct_sql(self, db_uri: str, sql: str, 
                                output_schema: Optional[Dict[str, Any]] = None) -> str:
        """SQL을 직접 실행하고 결과를 포맷팅"""
        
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
                
                # postgres-mcp의 execute_sql 도구 사용
                result = await session.call_tool("execute_sql", {"query": sql})
                
                if output_schema:
                    # 결과를 스키마에 맞게 포맷팅
                    return await self._format_sql_result(result.content[0].text, output_schema)
                else:
                    return result.content[0].text
    
    async def _format_sql_result(self, sql_result: str, output_schema: Dict[str, Any]) -> str:
        """SQL 결과를 출력 스키마에 맞게 포맷팅"""
        
        try:
            # OpenAI를 사용해 결과 포맷팅 (하지만 더 간단한 프롬프트로)
            response = await self.openai_client.chat.completions.create(
                model="gpt-4o-mini",  # 더 저렴한 모델 사용
                messages=[
                    {
                        "role": "system",
                        "content": f"""Convert the SQL result to JSON format matching this schema: {json.dumps(output_schema)}
                        
Only return valid JSON, no explanations."""
                    },
                    {
                        "role": "user", 
                        "content": f"SQL Result:\n{sql_result}"
                    }
                ],
                temperature=0,
                max_tokens=1000  # 토큰 제한
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Failed to format SQL result: {e}")
            return sql_result
    
    async def _execute_full_agent(self, db_uri: str, instruction: str, 
                                output_schema: Optional[Dict[str, Any]] = None) -> str:
        """기존의 full agent 방식 (폴백용)"""
        # 여기에 기존 agent 로직을 넣거나 agent/client.py의 fetch_db 호출
        from promptsql.client import fetch_db
        return await fetch_db(instruction, db_uri, output_schema)
    
    async def fetch_optimized(self, instruction: str, db_uri: str, 
                            output_schema: Optional[Dict[str, Any]] = None) -> str:
        """최적화된 데이터 페치 메인 메서드"""
        
        logger.info(f"Optimized fetch for: {instruction}")
        
        # 1. 쿼리 분석
        query_info = await self._smart_query_selection(instruction)
        
        # 2. 최적화된 실행
        result = await self._execute_optimized_query(db_uri, query_info, output_schema)
        
        return result

# 글로벌 인스턴스
_optimized_client = None

async def get_optimized_client() -> OptimizedAgentClient:
    """싱글톤 패턴으로 최적화된 클라이언트 반환"""
    global _optimized_client
    if _optimized_client is None:
        _optimized_client = OptimizedAgentClient()
    return _optimized_client 