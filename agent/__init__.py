"""
PromptSQL - Natural language to database queries
"""

from .client import fetch_db, AgentClientError
from .promptsql_agent import PromptSQLAgent
 
__version__ = "0.1.0"
__all__ = ["fetch_db", "AgentClientError", "PromptSQLAgent"]