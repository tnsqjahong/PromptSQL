"""
Hebbian Data Agent - Natural language to database queries
"""

from .client import fetch_db, AgentClientError
 
__version__ = "0.1.0"
__all__ = ["fetch_db", "AgentClientError"] 