import os
import logging
import structlog
import discord
from discord.ext import commands
from config import settings
from utils.logger import setup_logging

# 初始化日志系统
setup_logging(settings.LOG_LEVEL)

# 配置structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# 定义必需的intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.guild_messages = True
intents.guild_reactions = True

# 初始化bot
bot = commands.Bot(
    command_prefix='!',  # 保持向后兼容
    intents=intents,
    help_command=None  # 我们将使用slash commands
)

@bot.event
async def on_ready():
    logger.info(f'{bot.user} 已连接到 Discord!')
    logger.info(f'Bot ID: {bot.user.id}')
    logger.info(f'已连接到 {len(bot.guilds)} 个服务器')
    logger.info(f'服务 {len(bot.users)} 个用户')
    
    # 同步slash commands到所有服务器
    try:
        synced = await bot.tree.sync()
        logger.info(f'同步了 {len(synced)} 个slash commands')
    except Exception as e:
        logger.error(f'同步slash commands时出错: {e}')


@bot.command(name="sync")
@commands.is_owner()
async def sync(ctx):
    """同步slash commands"""
    try:
        await bot.tree.sync()
        await ctx.send("Commands synchronized!")
        logger.info("Slash commands同步完成")
    except Exception as e:
        logger.error(f'同步slash commands时出错: {e}')


async def load_extensions():
    """加载所有cogs"""
    from database.db_manager import db_manager
    
    # 初始化数据库
    try:
        bot.pool = await db_manager.create_pool()
        await db_manager.init_tables()
        logger.info("数据库连接成功")
    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        logger.warning("Bot 将在无数据库模式下运行（部分功能不可用）")
        bot.pool = None
    
    # 加载cogs
    cogs_to_load = [
        "core.events",
        "cogs.verification", 
        "cogs.leveling",
        "cogs.tickets"
    ]
    
    for cog in cogs_to_load:
        try:
            await bot.load_extension(cog)
            logger.info(f'成功加载扩展: {cog}')
        except Exception as e:
            logger.error(f'加载扩展 {cog} 时出错: {e}')


if __name__ == "__main__":
    # 运行bot
    import asyncio
    
    async def main():
        health_server = None
        try:
            async with bot:
                await load_extensions()
                
                # 启动健康检查服务器
                from utils.health_check import start_health_server
                health_server = await start_health_server(bot, port=8000)
                
                await bot.start(settings.BOT_TOKEN)
        except KeyboardInterrupt:
            logger.info("Bot正在关闭...")
        finally:
            # 关闭健康检查服务器
            if health_server:
                await health_server.stop()
            
            # 关闭数据库连接
            from database.db_manager import db_manager
            await db_manager.close()
            logger.info("Bot已关闭")
    
    asyncio.run(main())