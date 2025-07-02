"""
This module provides a simplified client for interacting with the Hebbian Data Agent.
"""
import asyncio
import json
import time
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple
import os

from dotenv import load_dotenv
from logzero import logger

from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from mcp.types import TextContent

load_dotenv()

_cache: Dict[str, Tuple[Any, float]] = {}
_cache_stats = {"hits": 0, "misses": 0, "sets": 0}

class AgentClientError(Exception):
    """Custom exception for the agent client."""
    pass

def _generate_cache_key(instruction: str, db_uri: str) -> str:
    normalized_instruction = " ".join(instruction.lower().strip().split())
    uri_hash = hashlib.md5(db_uri.encode()).hexdigest()[:8]
    full_string = f"{normalized_instruction}:{uri_hash}"
    return hashlib.md5(full_string.encode()).hexdigest()

def _get_from_cache(instruction: str, db_uri: str, ttl: int = 1800) -> Optional[Any]:
    key = _generate_cache_key(instruction, db_uri)
    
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

def _set_cache(instruction: str, db_uri: str, data: Any, ttl: int = 1800) -> None:
    key = _generate_cache_key(instruction, db_uri)
    expires_at = time.time() + ttl
    _cache[key] = (data, expires_at)
    _cache_stats["sets"] += 1
    logger.debug(f"Cache SET for instruction: {instruction[:50]}... (TTL: {ttl}s)")

async def fetch_db(
    instruction: str,
    db_uri: str,
    agent_server_url: str = os.getenv("MCP_SERVER_URL"),
) -> Dict | List:
    """
    Connects to the Hebbian Data Agent, sends a natural language instruction,
    and retrieves structured data from a database.
    
    Uses simple but effective instruction-based caching to improve performance 
    and reduce API costs while maintaining the same simple interface.
    
    Args:
        instruction: The natural language instruction for what data to fetch.
        db_uri: The connection URI for the PostgreSQL database.
        agent_server_url: The URL of the Hebbian Data Agent MCP/SSE server.

    Returns:
        The structured data as a Python dictionary or list.
        
    Raises:
        AgentClientError: If there's an issue with connecting to the agent,
                          calling the tool, or parsing the response.
    """
    cached_result = _get_from_cache(instruction, db_uri, ttl=1800)
    if cached_result is not None:
        logger.info("Returning cached result")
        return cached_result
    
    logger.info(f"Executing fresh query with agent at {agent_server_url}...")

    tool_args = {
        "instruction": instruction,
        "db_uri": db_uri,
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
                
                # --- Robust JSON Extraction ---
                # The agent might return conversational text around the JSON.
                # We use a regex to find the actual JSON block.
                json_match = re.search(r"\{.*\}|\[.*\]", response_text, re.DOTALL)
                
                if not json_match:
                    logger.error(f"Agent did not return a valid JSON object in its response: {response_text}")
                    raise AgentClientError(f"Could not find a JSON object in the agent's response.")

                json_string = json_match.group()
                
                try:
                    parsed_json = json.loads(json_string)
                    _set_cache(instruction, db_uri, parsed_json, ttl=1800)
                    return parsed_json
                except json.JSONDecodeError as e:
                    logger.error(f"Agent returned malformed JSON after extraction: {json_string}")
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
        keys_to_delete = [key for key in _cache.keys() if f":{uri_hash}" in key]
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