import discord
from discord.ext import commands
import structlog
from datetime import datetime, timedelta
import math

logger = structlog.get_logger()


class LevelingCog(commands.Cog, name="Leveling"):
    """等级和经验系统"""
    
    def __init__(self, bot):
        self.bot = bot
        self.logger = logger
        self.cooldowns = {}  # 用户ID -> 最后发消息时间
    
    def calculate_level(self, experience: int) -> int:
        """根据经验值计算等级"""
        # 等级公式: level = sqrt(experience / 100)
        return int(math.sqrt(experience / 100))
    
    def calculate_xp_for_level(self, level: int) -> int:
        """计算达到指定等级所需的经验值"""
        return level * level * 100
    
    def calculate_xp_gain(self) -> int:
        """随机计算获得的经验值 (15-25)"""
        import random
        return random.randint(15, 25)
    
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """监听消息以增加经验值"""
        # 忽略 Bot 消息和 DM
        if message.author.bot or not message.guild:
            return
        
        user_id = message.author.id
        now = datetime.utcnow()
        
        # 检查冷却时间（60秒）
        if user_id in self.cooldowns:
            last_message = self.cooldowns[user_id]
            if (now - last_message).total_seconds() < 60:
                return
        
        # 更新冷却时间
        self.cooldowns[user_id] = now
        
        conn = self.bot.pool
        
        try:
            # 获取或创建用户记录
            cursor = await conn.execute(
                "SELECT * FROM user_levels WHERE user_id = ?",
                (user_id,)
            )
            record = await cursor.fetchone()
            
            if not record:
                # 创建新记录
                xp_gain = self.calculate_xp_gain()
                await conn.execute(
                    """INSERT INTO user_levels (user_id, level, experience, messages_sent, last_message_time) 
                       VALUES (?, 1, ?, 1, ?)""",
                    user_id, xp_gain, now.isoformat()
                )
            else:
                # 更新记录
                xp_gain = self.calculate_xp_gain()
                new_experience = record['experience'] + xp_gain
                new_messages = record['messages_sent'] + 1
                new_level = self.calculate_level(new_experience)
                
                await conn.execute(
                    """UPDATE user_levels 
                       SET experience = ?, messages_sent = ?, level = ?, last_message_time = ? 
                       WHERE user_id = ?""",
                    new_experience, new_messages, new_level, now.isoformat(), user_id
                )
                
                # 检查是否升级
                old_level = record['level']
                if new_level > old_level:
                    await self.handle_level_up(message.author, old_level, new_level)
        
        except Exception as e:
            self.logger.error(f"处理经验值时出错: {e}", exc_info=True)
    
    async def handle_level_up(self, user: discord.Member, old_level: int, new_level: int):
        """处理升级事件"""
        self.logger.info(f'用户 {user.name} 从等级 {old_level} 升级到 {new_level}')
        
        # 发送升级通知
        embed = discord.Embed(
            title="🎉 升级了！",
            description=f"{user.mention} 恭喜你升级到了 **等级 {new_level}**！",
            color=0xFFD700
        )
        embed.add_field(name="当前等级", value=str(new_level), inline=True)
        embed.add_field(name="总消息数", value="查看 /rank", inline=True)
        embed.set_thumbnail(url=user.display_avatar.url)
        
        # 尝试发送到当前频道
        try:
            channel = user.guild.system_channel or user.guild.text_channels[0]
            await channel.send(embed=embed)
        except:
            pass
    
    @discord.app_commands.command(name="rank", description="查看你的等级信息")
    @discord.app_commands.describe(member="查看其他用户的等级（可选）")
    async def rank(self, interaction: discord.Interaction, member: discord.Member = None):
        """查看等级信息"""
        target = member or interaction.user
        
        conn = self.bot.pool
        
        cursor = await conn.execute(
            "SELECT * FROM user_levels WHERE user_id = ?",
            (target.id,)
        )
        record = await cursor.fetchone()
        
        if not record:
            embed = discord.Embed(
                title="📊 等级信息",
                description=f"{target.mention} 还没有任何等级数据。开始发言来获取经验吧！",
                color=0x5865F2
            )
            await interaction.response.send_message(embed=embed)
            return
        
        level = record['level']
        experience = record['experience']
        messages = record['messages_sent']
        
        # 计算下一级所需经验
        next_level_xp = self.calculate_xp_for_level(level + 1)
        current_level_xp = self.calculate_xp_for_level(level)
        progress = experience - current_level_xp
        needed = next_level_xp - current_level_xp
        progress_percent = min(100, int((progress / needed) * 100)) if needed > 0 else 100
        
        # 创建进度条
        bar_length = 10
        filled = int(bar_length * progress_percent / 100)
        bar = "█" * filled + "░" * (bar_length - filled)
        
        embed = discord.Embed(
            title=f"📊 {target.name} 的等级信息",
            color=0x5865F2
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="等级", value=f"**{level}**", inline=True)
        embed.add_field(name="经验值", value=f"**{experience}** XP", inline=True)
        embed.add_field(name="消息数", value=f"**{messages}**", inline=True)
        embed.add_field(
            name="进度",
            value=f"{bar} `{progress}/{needed}` ({progress_percent}%)",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
    
    @discord.app_commands.command(name="leaderboard", description="查看等级排行榜")
    async def leaderboard(self, interaction: discord.Interaction):
        """显示等级排行榜"""
        conn = self.bot.pool
        
        # 获取前10名用户
        records = await conn.fetch(
            """SELECT user_id, level, experience, messages_sent 
               FROM user_levels 
               ORDER BY level DESC, experience DESC 
               LIMIT 10"""
        )
        
        if not records:
            await interaction.response.send_message("📊 暂无排行榜数据。")
            return
        
        embed = discord.Embed(
            title="🏆 等级排行榜",
            description="服务器中最活跃的前10名用户",
            color=0xFFD700
        )
        
        for i, record in enumerate(records, 1):
            user_id = record['user_id']
            level = record['level']
            experience = record['experience']
            messages = record['messages_sent']
            
            # 尝试获取用户对象
            try:
                user = await self.bot.fetch_user(user_id)
                username = user.name
            except:
                username = f"User#{user_id}"
            
            medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i}."
            
            embed.add_field(
                name=f"{medal} {username}",
                value=f"等级: **{level}** | 经验: **{experience}** XP | 消息: **{messages}**",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)
    
    @discord.app_commands.command(name="resetxp", description="重置用户的经验值（仅管理员）")
    @discord.app_commands.describe(member="要重置的用户", reason="重置原因")
    @commands.has_permissions(manage_guild=True)
    async def reset_xp(self, interaction: discord.Interaction, member: discord.Member, reason: str = "无理由"):
        """重置用户经验值"""
        conn = self.bot.pool
        
        await conn.execute(
            """UPDATE user_levels 
               SET level = 1, experience = 0, messages_sent = 0 
               WHERE user_id = ?""",
            member.id
        )
        
        self.logger.info(f'管理员 {interaction.user.name} 重置了 {member.name} 的经验值. 原因: {reason}')
        
        embed = discord.Embed(
            title="✅ 经验值已重置",
            description=f"{member.mention} 的经验值已被重置。\n原因: {reason}",
            color=0x00ff00
        )
        
        await interaction.response.send_message(embed=embed)
    
    @reset_xp.error
    async def reset_xp_error(self, interaction: discord.Interaction, error):
        """处理重置命令的错误"""
        if isinstance(error, discord.app_commands.MissingPermissions):
            await interaction.response.send_message(
                "❌ 你没有权限执行此命令。",
                ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(LevelingCog(bot))
