import structlog
import traceback
from functools import wraps
from typing import Callable, Any

logger = structlog.get_logger()


class ErrorHandler:
    """统一的错误处理器"""
    
    @staticmethod
    def handle_error(error: Exception, context: str = "") -> None:
        """
        统一处理错误并记录日志
        
        Args:
            error: 异常对象
            context: 错误发生的上下文描述
        """
        error_msg = f"错误发生在 {context}: {str(error)}"
        logger.error(error_msg, exc_info=True, stack_trace=traceback.format_exc())
    
    @staticmethod
    def async_error_handler(func: Callable) -> Callable:
        """
        异步函数的错误处理装饰器
        
        Usage:
            @ErrorHandler.async_error_handler
            async def my_function():
                ...
        """
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                ErrorHandler.handle_error(e, context=f"{func.__module__}.{func.__name__}")
                raise
        return wrapper
    
    @staticmethod
    def sync_error_handler(func: Callable) -> Callable:
        """
        同步函数的错误处理装饰器
        
        Usage:
            @ErrorHandler.sync_error_handler
            def my_function():
                ...
        """
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                ErrorHandler.handle_error(e, context=f"{func.__module__}.{func.__name__}")
                raise
        return wrapper


class DatabaseErrorHandler:
    """数据库特定的错误处理"""
    
    @staticmethod
    async def handle_db_error(error: Exception, operation: str) -> None:
        """
        处理数据库错误
        
        Args:
            error: 异常对象
            operation: 数据库操作描述
        """
        error_types = {
            'ConnectionError': '数据库连接失败',
            'TimeoutError': '数据库操作超时',
            'UniqueViolationError': '唯一性约束违反',
            'ForeignKeyViolationError': '外键约束违反',
        }
        
        error_type = type(error).__name__
        user_friendly_msg = error_types.get(error_type, '数据库操作失败')
        
        logger.error(
            f"数据库错误 - {operation}: {user_friendly_msg}",
            error_type=error_type,
            original_error=str(error),
            exc_info=True
        )


class DiscordErrorHandler:
    """Discord API 特定的错误处理"""
    
    @staticmethod
    async def handle_discord_error(error: Exception, action: str) -> str:
        """
        处理 Discord API 错误并返回用户友好的消息
        
        Args:
            error: 异常对象
            action: 执行的操作描述
            
        Returns:
            用户友好的错误消息
        """
        import discord
        
        if isinstance(error, discord.Forbidden):
            msg = "❌ Bot 缺少必要的权限。"
            logger.warning(f"权限错误 - {action}: {error}")
            return msg
        
        elif isinstance(error, discord.NotFound):
            msg = "❌ 找不到指定的资源。"
            logger.warning(f"资源未找到 - {action}: {error}")
            return msg
        
        elif isinstance(error, discord.HTTPException):
            msg = "❌ Discord API 请求失败。"
            logger.error(f"HTTP 错误 - {action}: {error}", exc_info=True)
            return msg
        
        else:
            msg = "❌ 发生未知错误。"
            logger.error(f"未知 Discord 错误 - {action}: {error}", exc_info=True)
            return msg
