import discord
from discord.ext import commands
import structlog
from datetime import datetime

logger = structlog.get_logger()


class EventsCog(commands.Cog, name="Events"):
    """处理 Discord 事件的 Cog"""
    
    def __init__(self, bot):
        self.bot = bot
        self.logger = logger

    @commands.Cog.listener()
    async def on_ready(self):
        """Bot 就绪事件"""
        self.logger.info(f'{self.bot.user} 已准备就绪!')
        self.logger.info(f'Bot ID: {self.bot.user.id}')
        self.logger.info(f'已连接到 {len(self.bot.guilds)} 个服务器')
        
        # 设置状态
        await self.bot.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="for /help"
            )
        )

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        """加入新服务器时触发"""
        self.logger.info(f'加入新服务器: {guild.name} (ID: {guild.id})')
        self.logger.info(f'服务器成员数: {guild.member_count}')
        
        # 发送欢迎消息到第一个可用的文本频道
        for channel in guild.text_channels:
            if channel.permissions_for(guild.me).send_messages:
                embed = discord.Embed(
                    title="👋 感谢添加我！",
                    description="我是一个多功能 Discord Bot，目前支持工单系统。",
                    color=0x5865F2
                )
                embed.add_field(
                    name="可用命令",
                    value="• `/createticket` - 创建工单\n• `/closeticket` - 关闭工单",
                    inline=False
                )
                embed.add_field(
                    name="需要帮助？",
                    value="使用 `/help` 查看完整命令列表",
                    inline=False
                )
                try:
                    await channel.send(embed=embed)
                    break
                except:
                    continue

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild):
        """离开服务器时触发"""
        self.logger.info(f'离开服务器: {guild.name} (ID: {guild.id})')

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """成员加入服务器时触发"""
        self.logger.info(f'新成员加入: {member.name}#{member.discriminator} ({member.id})')
        
        # 这里可以添加欢迎消息逻辑
        # 例如发送到指定的欢迎频道
        
    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        """成员离开服务器时触发"""
        self.logger.info(f'成员离开: {member.name}#{member.discriminator} ({member.id})')

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        """命令错误处理"""
        if isinstance(error, commands.CommandNotFound):
            return  # 忽略未知命令
        
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ 你没有权限执行此命令。")
            return
        
        if isinstance(error, commands.BotMissingPermissions):
            await ctx.send("❌ Bot 缺少必要的权限。")
            return
        
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"⏰ 此命令正在冷却中。请在 {error.retry_after:.1f} 秒后重试。")
            return
        
        # 记录其他错误
        self.logger.error(f'命令错误: {error}', exc_info=True)
        await ctx.send("❌ 执行命令时发生错误。")

    @commands.Cog.listener()
    async def on_app_command_error(self, interaction: discord.Interaction, error):
        """Slash command 错误处理"""
        if isinstance(error, discord.app_commands.CommandInvokeError):
            self.logger.error(f'Slash command 错误: {error.original}', exc_info=True)
            await interaction.response.send_message(
                "❌ 执行命令时发生错误。",
                ephemeral=True
            )
        else:
            self.logger.error(f'Slash command 错误: {error}', exc_info=True)


async def setup(bot):
    await bot.add_cog(EventsCog(bot))
