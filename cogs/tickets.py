import discord
from discord.ext import commands
import structlog
from datetime import datetime
from utils.transcript import TranscriptGenerator

logger = structlog.get_logger()

class CreateTicketModal(discord.ui.Modal, title="创建工单"):
    def __init__(self, ticket_type, bot):
        super().__init__()
        self.ticket_type = ticket_type
        self.bot = bot

    issue = discord.ui.TextInput(
        label="问题描述",
        style=discord.TextStyle.long,
        placeholder="请详细描述您遇到的问题...",
        required=True,
        max_length=400
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message("正在创建您的工单...", ephemeral=True)
        
        guild = interaction.guild
        user = interaction.user
        
        # 尝试获取"Tickets"分类，如果没有则创建
        category = discord.utils.get(guild.categories, name="Tickets")
        if not category:
            category = await guild.create_category("Tickets")
        
        # 创建专用的工单频道
        overwrites = {
            guild.me: discord.PermissionOverwrite(view_channel=True, manage_channels=True, send_messages=True),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        
        # 添加管理员权限
        admin_role = discord.utils.get(guild.roles, name="Admin") or discord.utils.get(guild.roles, name="管理员")
        if admin_role:
            overwrites[admin_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)
        
        # 创建工单频道名称
        ticket_number = len([c for c in guild.text_channels if c.category and c.category.name == "Tickets" and c.name.startswith("ticket-")]) + 1
        channel_name = f"ticket-{ticket_number}"
        
        try:
            ticket_channel = await guild.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                category=category
            )
            
            # 保存到数据库
            conn = self.bot.pool
            await conn.execute(
                "INSERT INTO tickets (user_id, channel_id, type) VALUES (?, ?, ?)",
                user.id, ticket_channel.id, self.ticket_type
            )
            # 获取刚插入的 ID
            cursor = await conn.execute("SELECT last_insert_rowid()")
            row = await cursor.fetchone()
            ticket_id = row[0]
            
            # 设置频道主题包含用户ID
            await ticket_channel.edit(topic=f"Ticket Owner: {user.id}")
            
            # 发送欢迎消息
            embed = discord.Embed(
                title=f"工单 #{ticket_id} - {self.ticket_type}",
                description=f"由 {user.mention} 创建\n\n**问题描述:**\n{self.issue.value}",
                color=0x00ff00,
                timestamp=datetime.utcnow()
            )
            
            view = discord.ui.View()
            view.add_item(CloseTicketButton(ticket_id, self.bot))
            
            await ticket_channel.send(embed=embed, view=view)
            await ticket_channel.send(f"{user.mention} 您的工单已创建，请在此处与管理员沟通。")
            
            # 告诉用户工单已创建
            await interaction.edit_original_response(content=f"✅ 您的工单已在 {ticket_channel.mention} 中创建。")
            
        except Exception as e:
            logger.error(f"创建工单时出错: {e}", exc_info=True)
            if 'ticket_channel' in locals():
                await ticket_channel.delete()
            await interaction.edit_original_response(content="❌ 创建工单时发生错误，请联系管理员。")


class CloseTicketButton(discord.ui.Button):
    def __init__(self, ticket_id, bot):
        super().__init__(label="关闭工单", style=discord.ButtonStyle.danger, emoji="🔒")
        self.ticket_id = ticket_id
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        # 检查用户权限
        is_admin = (interaction.user.guild_permissions.manage_channels or 
                   any(role.name.lower() in ["admin", "administrator", "moderator", "管理员"] for role in interaction.user.roles))
        is_creator = False
        if interaction.channel.topic and interaction.channel.topic.endswith(str(interaction.user.id)):
            is_creator = True
        
        if not (is_admin or is_creator):
            await interaction.response.send_message("只有管理员或工单创建者才能关闭工单！", ephemeral=True)
            return
        
        # 关闭工单逻辑
        await interaction.response.defer()
        
        try:
            # 生成转录文件
            await interaction.followup.send("📝 正在生成工单转录...")
            html_content = await TranscriptGenerator.generate_transcript(interaction.channel)
            filename = f"ticket_{self.ticket_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html"
            filepath = await TranscriptGenerator.save_transcript(html_content, filename)
            
            # 发送转录文件给管理员
            admin_role = discord.utils.get(interaction.guild.roles, name="Admin") or \
                        discord.utils.get(interaction.guild.roles, name="管理员")
            
            if admin_role:
                for member in admin_role.members:
                    try:
                        file = discord.File(filepath, filename=filename)
                        embed = discord.Embed(
                            title=f"🎫 工单 #{self.ticket_id} 已关闭",
                            description=f"工单由 {interaction.user.mention} 关闭",
                            color=0xff0000,
                            timestamp=datetime.utcnow()
                        )
                        await member.send(embed=embed, file=file)
                    except:
                        pass
            
            # 更新数据库中的工单状态
            conn = self.bot.pool
            if conn:
                update_query = """UPDATE tickets 
                                 SET status = 'closed', closed_at = ?, closed_by = ? 
                                 WHERE ticket_id = ?"""
                await conn.execute(update_query, datetime.utcnow().isoformat(), interaction.user.id, self.ticket_id)
            
            # 通知用户
            embed = discord.Embed(
                title="✅ 工单已关闭",
                description=f"工单 #{self.ticket_id} 已成功关闭。\n转录文件已发送给管理员。",
                color=0x00ff00
            )
            await interaction.followup.send(embed=embed)
            
            # 等待一下再删除频道
            await interaction.channel.delete()
            
        except Exception as e:
            logger.error(f"关闭工单时出错: {e}", exc_info=True)
            await interaction.followup.send("❌ 关闭工单时发生错误。")


class TicketSelect(discord.ui.Select):
    def __init__(self, bot):
        options = [
            discord.SelectOption(label="技术支持", description="遇到技术问题，需要帮助", emoji="🔧"),
            discord.SelectOption(label="举报违规", description="举报不当行为或内容", emoji="🚨"),
            discord.SelectOption(label="建议反馈", description="对服务器的建议或意见", emoji="💡"),
            discord.SelectOption(label="其他问题", description="其他未分类问题", emoji="❓")
        ]
        super().__init__(placeholder="选择工单类型...", options=options)
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        modal = CreateTicketModal(self.values[0], self.bot)
        await interaction.response.send_modal(modal)


class TicketView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=180)
        self.add_item(TicketSelect(bot))


class TicketsCog(commands.Cog, name="Tickets"):
    def __init__(self, bot):
        self.bot = bot
        self.logger = logger

    @discord.app_commands.command(name="createticket", description="创建一个新的工单")
    async def create_ticket(self, interaction: discord.Interaction):
        """创建一个带选项菜单的工单"""
        embed = discord.Embed(
            title="🎫 创建新工单",
            description="请选择工单类型，然后填写相关信息。",
            color=0x5865F2
        )
        embed.add_field(
            name="技术支持",
            value="遇到技术问题，需要帮助",
            inline=True
        )
        embed.add_field(
            name="举报违规", 
            value="举报不当行为或内容",
            inline=True
        )
        embed.add_field(
            name="建议反馈",
            value="对服务器的建议或意见",
            inline=True
        )
        embed.add_field(
            name="其他问题",
            value="其他未分类问题",
            inline=True
        )
        
        view = TicketView(self.bot)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.app_commands.command(name="closeticket", description="关闭当前工单频道")
    @discord.app_commands.describe(reason="关闭工单的原因")
    async def close_ticket(self, interaction: discord.Interaction, reason: str = "无理由"):
        """关闭当前工单频道"""
        # 检查是否在工单频道中
        if not ("ticket-" in interaction.channel.name):
            await interaction.response.send_message("此命令只能在工单频道中使用！", ephemeral=True)
            return
        
        # 检查权限
        is_admin = (interaction.user.guild_permissions.manage_channels or 
                   any(role.name.lower() in ["admin", "administrator", "moderator", "管理员"] for role in interaction.user.roles))
        is_creator = str(interaction.user.id) in interaction.channel.topic if interaction.channel.topic else False
        
        if not (is_admin or is_creator):
            await interaction.response.send_message("只有管理员或工单创建者才能关闭工单！", ephemeral=True)
            return
        
        # 查找数据库中的工单记录
        conn = self.bot.pool
        try:
            cursor = await conn.execute("SELECT * FROM tickets WHERE channel_id = ?", (interaction.channel.id,))
            ticket_record = await cursor.fetchone()
            if ticket_record and ticket_record['status'] != 'closed':
                # 更新状态
                await conn.execute("UPDATE tickets SET status = 'closed' WHERE channel_id = ?", (interaction.channel.id,))
                
                await interaction.response.send_message(f"工单已关闭。原因: {reason}")
                await interaction.channel.delete()
            else:
                await interaction.response.send_message("这个工单已经关闭了！", ephemeral=True)
        except Exception as e:
            self.logger.error(f"关闭工单时出错: {e}", exc_info=True)
            await interaction.response.send_message("关闭工单时发生错误。", ephemeral=True)

    @discord.app_commands.command(name="ticketstats", description="查看工单统计信息（仅管理员）")
    @commands.has_permissions(manage_guild=True)
    async def ticket_stats(self, interaction: discord.Interaction):
        """显示工单统计信息"""
        conn = self.bot.pool
        
        try:
            # 获取统计数据
            cursor = await conn.execute("SELECT COUNT(*) FROM tickets")
            row = await cursor.fetchone()
            total_tickets = row[0]
            
            cursor = await conn.execute("SELECT COUNT(*) FROM tickets WHERE status = 'open'")
            row = await cursor.fetchone()
            open_tickets = row[0]
            
            cursor = await conn.execute("SELECT COUNT(*) FROM tickets WHERE status = 'closed'")
            row = await cursor.fetchone()
            closed_tickets = row[0]
            
            # 按类型统计
            cursor = await conn.execute(
                """SELECT type, COUNT(*) as count 
                   FROM tickets 
                   GROUP BY type 
                   ORDER BY count DESC"""
            )
            type_stats = await cursor.fetchall()
            
            embed = discord.Embed(
                title="📊 工单统计",
                color=0x5865F2
            )
            
            embed.add_field(name="总工单数", value=str(total_tickets), inline=True)
            embed.add_field(name="进行中", value=str(open_tickets), inline=True)
            embed.add_field(name="已关闭", value=str(closed_tickets), inline=True)
            
            if type_stats:
                type_text = "\n".join([f"• {row['type']}: {row['count']}" for row in type_stats])
                embed.add_field(name="按类型分布", value=type_text, inline=False)
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            self.logger.error(f"获取工单统计时出错: {e}", exc_info=True)
            await interaction.response.send_message("❌ 获取统计信息时发生错误。", ephemeral=True)

    @discord.app_commands.command(name="listtickets", description="列出所有进行中的工单（仅管理员）")
    @commands.has_permissions(manage_guild=True)
    async def list_tickets(self, interaction: discord.Interaction):
        """列出所有进行中的工单"""
        conn = self.bot.pool
        
        try:
            cursor = await conn.execute(
                """SELECT t.* 
                   FROM tickets t
                   WHERE t.status = 'open'
                   ORDER BY t.created_at DESC
                   LIMIT 25"""
            )
            tickets = await cursor.fetchall()
            
            if not tickets:
                await interaction.response.send_message("✅ 目前没有进行中的工单。")
                return
            
            embed = discord.Embed(
                title="🎫 进行中的工单",
                description=f"共 {len(tickets)} 个进行中的工单",
                color=0x5865F2
            )
            
            for ticket in tickets:
                user_id = ticket['user_id']
                ticket_type = ticket['type']
                created_at = ticket['created_at'].strftime("%Y-%m-%d %H:%M")
                
                # 尝试获取用户
                try:
                    user = await self.bot.fetch_user(user_id)
                    user_mention = user.mention
                except:
                    user_mention = f"<@{user_id}>"
                
                embed.add_field(
                    name=f"工单 #{ticket['ticket_id']} - {ticket_type}",
                    value=f"创建者: {user_mention}\n创建时间: {created_at}",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            self.logger.error(f"列出工单时出错: {e}", exc_info=True)
            await interaction.response.send_message("❌ 获取工单列表时发生错误。", ephemeral=True)


async def setup(bot):
    await bot.add_cog(TicketsCog(bot))