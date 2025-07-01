"""
This module provides a simplified client for interacting with the Hebbian Data Agent.
"""
import asyncio
import json
import logging
import time
import hashlib
from typing import Any, Dict, List, Optional, Tuple

from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from mcp.types import TextContent

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# 간단한 instruction → result 캐싱 (30분 TTL)
_cache: Dict[str, Tuple[Any, float]] = {}
_cache_stats = {"hits": 0, "misses": 0, "sets": 0}

class AgentClientError(Exception):
    """Custom exception for the agent client."""
    pass

def _generate_cache_key(instruction: str, db_uri: str, output_schema: Dict[str, Any]) -> str:
    """캐시 키 생성 (instruction + DB + schema 조합)"""
    # instruction 정규화 (공백, 대소문자 통일)
    normalized_instruction = " ".join(instruction.lower().strip().split())
    uri_hash = hashlib.md5(db_uri.encode()).hexdigest()[:8]
    schema_str = json.dumps(output_schema, sort_keys=True) if output_schema else "none"
    full_string = f"{normalized_instruction}:{uri_hash}:{schema_str}"
    return hashlib.md5(full_string.encode()).hexdigest()

def _get_from_cache(instruction: str, db_uri: str, output_schema: Dict[str, Any], ttl: int = 1800) -> Optional[Any]:
    """캐시에서 데이터 조회"""
    key = _generate_cache_key(instruction, db_uri, output_schema)
    
    if key in _cache:
        data, expires_at = _cache[key]
        if time.time() < expires_at:
            _cache_stats["hits"] += 1
            logger.info(f"Cache HIT for instruction: {instruction[:50]}...")
            return data
        else:
            del _cache[key]
    
    _cache_stats["misses"] += 1
    logger.debug(f"Cache MISS for instruction: {instruction[:50]}...")
    return None

def _set_cache(instruction: str, db_uri: str, output_schema: Dict[str, Any], data: Any, ttl: int = 1800) -> None:
    """캐시에 데이터 저장 (기본 30분 TTL)"""
    key = _generate_cache_key(instruction, db_uri, output_schema)
    expires_at = time.time() + ttl
    _cache[key] = (data, expires_at)
    _cache_stats["sets"] += 1
    logger.debug(f"Cache SET for instruction: {instruction[:50]}... (TTL: {ttl}s)")

async def fetch_db(
    instruction: str,
    db_uri: str,
    output_schema: Dict[str, Any],
    agent_server_url: str = "http://127.0.0.1:8002/sse",
) -> Dict | List:
    """
    Connects to the Hebbian Data Agent, sends a natural language instruction,
    and retrieves structured data from a database.
    
    Uses simple but effective instruction-based caching to improve performance 
    and reduce API costs while maintaining the same simple interface.
    
    Args:
        instruction: The natural language instruction for what data to fetch.
        db_uri: The connection URI for the PostgreSQL database.
        output_schema: A JSON Schema that defines the desired output format.
        agent_server_url: The URL of the Hebbian Data Agent MCP/SSE server.

    Returns:
        The structured data as a Python dictionary or list.
        
    Raises:
        AgentClientError: If there's an issue with connecting to the agent,
                          calling the tool, or parsing the response.
    """
    cached_result = _get_from_cache(instruction, db_uri, output_schema, ttl=1800)
    if cached_result is not None:
        logger.info("Returning cached result")
        return cached_result
    
    logger.info(f"Executing fresh query with agent at {agent_server_url}...")

    tool_args = {
        "instruction": instruction,
        "db_uri": db_uri,
        "output_schema": output_schema,
    }

    try:
        async with sse_client(agent_server_url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                logger.info("Successfully connected to agent. Calling 'fetch_db' tool...")

                result = await session.call_tool("fetch_db", tool_args)

                logger.info("Successfully received response from the agent.")

                if not result.content or not isinstance(result.content[0], TextContent):
                    raise AgentClientError("Received a response, but it contains no text content.")

                response_text = result.content[0].text
                
                # The response should be a JSON string, try to parse it
                try:
                    parsed_json = json.loads(response_text)
                    
                    # 성공한 결과를 캐시에 저장 (30분 TTL)
                    _set_cache(instruction, db_uri, output_schema, parsed_json, ttl=1800)
                    
                    return parsed_json
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON response from agent: {response_text}")
                    raise AgentClientError(f"Agent returned invalid JSON: {e}") from e

    except asyncio.TimeoutError as e:
        logger.error(f"Connection to the agent at {agent_server_url} timed out.")
        raise AgentClientError(f"Connection timed out: {e}") from e
    except Exception as e:
        logger.error(f"An unexpected error occurred while communicating with the agent: {e}", exc_info=True)
        raise AgentClientError(f"An unexpected error occurred: {e}") from e


def get_cache_stats() -> Dict[str, Any]:
    """캐시 통계 조회 - 디버깅용"""
    current_time = time.time()
    active_entries = sum(1 for _, expires_at in _cache.values() if current_time < expires_at)
    hit_rate = _cache_stats["hits"] / (_cache_stats["hits"] + _cache_stats["misses"]) * 100 if (_cache_stats["hits"] + _cache_stats["misses"]) > 0 else 0
    
    return {
        "total_entries": len(_cache),
        "active_entries": active_entries,
        "hit_rate": round(hit_rate, 2),
        **_cache_stats
    }


def clear_cache(db_uri: Optional[str] = None) -> None:
    global _cache
    
    if db_uri:
        uri_hash = hashlib.md5(db_uri.encode()).hexdigest()[:8]
        keys_to_delete = [key for key in _cache.keys() if f":{uri_hash}:" in _generate_cache_key("", db_uri, {})]
        for key in keys_to_delete:
            if key in _cache:
                del _cache[key]
        logger.info(f"Cache cleared for database: {db_uri[:20]}...")
    else:
        # 전체 캐시 삭제
        _cache.clear()
        _cache_stats["hits"] = 0
        _cache_stats["misses"] = 0
        _cache_stats["sets"] = 0
        logger.info("All caches cleared")

def get_cached_instructions(db_uri: Optional[str] = None) -> List[str]:
    stats = get_cache_stats()
    return [f"Total cached entries: {stats['active_entries']} (hit rate: {stats['hit_rate']}%)"] 