"""
Base classes and interfaces for agent tools
Provides consistent interfaces and error handling for all tools
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
import time


class BaseTool(ABC):
    """
    Base interface for all agent tools
    Provides common functionality for error handling, logging and monitoring
    """
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"{self.__class__.__module__}.{self.__class__.__name__}")
        self._call_count = 0

    @abstractmethod
    def run(self, *args, **kwargs) -> Any:
        """
        Execute the tool with the provided arguments
        """
        pass

    def _log_call(self, method_name: str, start_time: float, success: bool, 
                  error: Optional[str] = None) -> None:
        """Log tool execution with timing and success info"""
        duration = time.time() - start_time
        self._call_count += 1
        
        log_level = logging.INFO if success else logging.ERROR
        self.logger.log(
            log_level,
            f"Tool {self.name} call #{self._call_count} - "
            f"Method: {method_name}, Duration: {duration:.3f}s, "
            f"Success: {success}, Error: {error}"
        )

    def _safe_execute(self, method, *args, **kwargs) -> Any:
        """Safely execute a method with error handling"""
        start_time = time.time()
        try:
            result = method(*args, **kwargs)
            self._log_call(method.__name__, start_time, True)
            return result
        except Exception as e:
            self._log_call(method.__name__, start_time, False, str(e))
            raise


class ToolResult:
    """
    Standardized result container for tool operations
    """
    
    def __init__(self, success: bool, data: Optional[Any] = None, 
                 error: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None):
        self.success = success
        self.data = data
        self.error = error
        self.metadata = metadata or {}
        self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary for serialization"""
        return {
            'success': self.success,
            'data': self.data,
            'error': self.error,
            'metadata': self.metadata,
            'timestamp': self.timestamp.isoformat()
        }

    def __str__(self) -> str:
        return f"ToolResult(success={self.success}, error='{self.error}')"