"""
Graph nodes for NL2SQL system.
"""
from .generate_sql import generate_sql_node
from .execute_sql import execute_sql_node

__all__ = ["generate_sql_node", "execute_sql_node"]
