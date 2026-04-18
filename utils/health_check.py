from aiohttp import web
import structlog
import asyncio
from typing import Optional

logger = structlog.get_logger()


class HealthCheckServer:
    """健康检查 HTTP 服务器"""
    
    def __init__(self, bot, port: int = 8000):
        self.bot = bot
        self.port = port
        self.app = None
        self.runner = None
        self.site = None
    
    async def handle_health(self, request: web.Request) -> web.Response:
        """处理健康检查请求"""
        health_data = {
            "status": "healthy" if self.bot.is_ready() else "starting",
            "bot_connected": self.bot.is_ready(),
            "guilds": len(self.bot.guilds),
            "users": len(self.bot.users),
            "latency": round(self.bot.latency * 1000, 2) if self.bot.latency else None
        }
        
        status_code = 200 if health_data["status"] == "healthy" else 503
        
        return web.json_response(health_data, status=status_code)
    
    async def handle_ready(self, request: web.Request) -> web.Response:
        """处理就绪检查请求"""
        if self.bot.is_ready():
            return web.json_response({"ready": True}, status=200)
        else:
            return web.json_response({"ready": False}, status=503)
    
    async def handle_metrics(self, request: web.Request) -> web.Response:
        """处理指标查询请求"""
        metrics = {
            "bot_uptime": "N/A",  # 可以添加启动时间追踪
            "total_guilds": len(self.bot.guilds),
            "total_users": len(self.bot.users),
            "websocket_latency_ms": round(self.bot.latency * 1000, 2) if self.bot.latency else None,
            "commands_count": len(self.bot.tree.get_commands())
        }
        
        return web.json_response(metrics)
    
    async def start(self):
        """启动健康检查服务器"""
        try:
            self.app = web.Application()
            
            # 添加路由
            self.app.router.add_get('/health', self.handle_health)
            self.app.router.add_get('/ready', self.handle_ready)
            self.app.router.add_get('/metrics', self.handle_metrics)
            
            # 设置 runner 和 site
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            self.site = web.TCPSite(self.runner, '0.0.0.0', self.port)
            
            await self.site.start()
            
            logger.info(f"✅ 健康检查服务器已启动 - http://0.0.0.0:{self.port}")
            logger.info(f"   - 健康检查: http://0.0.0.0:{self.port}/health")
            logger.info(f"   - 就绪检查: http://0.0.0.0:{self.port}/ready")
            logger.info(f"   - 指标查询: http://0.0.0.0:{self.port}/metrics")
            
        except Exception as e:
            logger.error(f"启动健康检查服务器失败: {e}", exc_info=True)
            raise
    
    async def stop(self):
        """停止健康检查服务器"""
        try:
            if self.site:
                await self.site.stop()
            if self.runner:
                await self.runner.cleanup()
            logger.info("健康检查服务器已停止")
        except Exception as e:
            logger.error(f"停止健康检查服务器时出错: {e}", exc_info=True)


async def start_health_server(bot, port: int = 8000) -> Optional[HealthCheckServer]:
    """
    启动健康检查服务器的便捷函数
    
    Args:
        bot: Discord Bot 实例
        port: 服务器端口
        
    Returns:
        HealthCheckServer 实例
    """
    server = HealthCheckServer(bot, port)
    await server.start()
    return server
