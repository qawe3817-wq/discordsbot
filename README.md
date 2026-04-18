# Discord Bot 设置指南

## 前置要求

1. Python 3.8+
2. Discord Bot Token

> **注意**：本项目使用 SQLite 数据库，无需安装额外的数据库软件。

## 安装步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写你的配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，至少需要设置：
- `BOT_TOKEN`: 从 [Discord Developer Portal](https://discord.com/developers/applications) 获取
- 数据库配置（如果使用本地 PostgreSQL）

### 3. 运行 Bot

```bash
python main.py
```

首次运行时会自动创建 `bot.db` 文件并初始化数据库表。

## 当前功能

### ✅ 工单系统 (`/createticket`, `/closeticket`)
- 支持多种工单类型（技术支持、举报违规、建议反馈、其他问题）
- 自动创建专用频道
- 权限控制（仅管理员和创建者可关闭）
- 数据库记录追踪
- **工单转录**：关闭时自动生成 HTML 转录文件并发送给管理员
- **管理命令**：
  - `/ticketstats` - 查看工单统计信息
  - `/listtickets` - 列出所有进行中的工单

### ✅ 身份验证系统 (`/verify`)
- 验证码验证流程
- 自动分配已验证角色
- 防刷机制（尝试次数限制）
- 管理员设置命令 `/verifysetup`

### ✅ 等级和经验系统
- 自动跟踪用户消息和经验值
- 升级通知
- **命令**：
  - `/rank` - 查看个人或他人的等级信息
  - `/leaderboard` - 查看等级排行榜
  - `/resetxp` - 重置用户经验值（管理员）

### ✅ 事件处理
- Bot 就绪状态管理
- 服务器加入/离开日志
- 成员加入/离开日志
- 统一的错误处理

### ✅ 健康检查
- HTTP 健康检查端点（端口 8000）
  - `/health` - 健康状态
  - `/ready` - 就绪状态
  - `/metrics` - Bot 指标

## 待开发功能

所有核心功能已实现！你可以根据需要添加：
- 自定义欢迎消息
- 自动化 moderation 工具
- 音乐播放功能
- 游戏集成
- 更多统计分析

## 项目结构

```
Discordbot/
├── cogs/                  # Discord cogs (功能模块)
│   ├── tickets.py         # 工单系统
│   ├── verification.py    # 身份验证系统
│   └── leveling.py        # 等级和经验系统
├── core/                  # 核心模块
│   └── events.py          # 事件处理器
├── database/              # 数据库管理
│   └── db_manager.py      # 数据库连接和表初始化
├── utils/                 # 工具函数
│   ├── transcript.py      # 工单转录生成器
│   ├── error_handler.py   # 错误处理工具
│   ├── logger.py          # 日志配置
│   └── health_check.py    # 健康检查服务器
├── templates/             # 模板文件
├── transcripts/           # 工单转录文件（自动生成）
├── logs/                  # 日志文件（自动生成）
├── config.py              # 配置管理
├── main.py                # 主程序入口
├── requirements.txt       # Python 依赖
├── Dockerfile             # Docker 配置
├── docker-compose.yml     # Docker Compose 配置
├── .env.example           # 环境变量示例
└── .gitignore             # Git 忽略文件
```

## 部署方式

### 方式一：直接运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 3. 确保 PostgreSQL 正在运行

# 4. 运行 Bot
python main.py
```

### 方式二：Docker 部署（推荐）

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 2. 启动所有服务（Bot + PostgreSQL + Redis）
docker-compose up -d

# 3. 查看日志
docker-compose logs -f bot

# 4. 停止服务
docker-compose down
```

## 健康检查

Bot 启动后会在端口 8000 提供健康检查端点：

- **健康状态**: http://localhost:8000/health
- **就绪检查**: http://localhost:8000/ready
- **指标查询**: http://localhost:8000/metrics

## 日志

日志文件保存在 `logs/` 目录：
- `bot.log` - 主日志文件（10MB 轮转，保留 5 个备份）
- `error.log` - 错误日志文件（10MB 轮转，保留 10 个备份）
