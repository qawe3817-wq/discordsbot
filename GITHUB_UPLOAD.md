# GitHub 上传指南

## 📋 上传前检查清单

### ✅ 确保以下文件**会被上传**

```bash
# 核心代码
cogs/
core/
database/
utils/
config.py
main.py

# 配置文件
requirements.txt
Dockerfile
docker-compose.yml
.env.example          # ⚠️ 只上传示例，不上传真实的 .env
.gitignore
.dockerignore

# 文档
README.md
FEATURES.md
SUMMARY.md
CHECKLIST.md
SQLITE_MIGRATION.md
GITHUB_UPLOAD.md      # 本文件

# 脚本
start.bat
start.sh
```

### ❌ 确保以下文件**不会被上传**

```bash
.env                   # 包含 Bot Token（已在 .gitignore 中）
bot.db                 # 数据库文件（已在 .gitignore 中）
__pycache__/           # Python 缓存（已在 .gitignore 中）
logs/                  # 日志文件（已在 .gitignore 中）
transcripts/           # 工单转录（应在 .gitignore 中）
venv/                  # 虚拟环境（已在 .gitignore 中）
```

---

## 🚀 上传步骤

### 方法一：使用 Git 命令行

#### 1. 初始化 Git 仓库（如果还没有）
```bash
cd e:\Qwen\Lingma\Discordbot
git init
```

#### 2. 添加所有文件
```bash
git add .
```

#### 3. 检查哪些文件会被提交
```bash
git status
```

**确认输出中不包含**：
- `.env`
- `bot.db`
- `__pycache__/`
- `logs/`
- `transcripts/`

#### 4. 提交更改
```bash
git commit -m "Initial commit: Discord Bot with SQLite"
```

#### 5. 创建 GitHub 仓库
- 访问 https://github.com/new
- 创建一个新的仓库（建议设为 **Private** 以保护 Bot Token）
- 不要初始化 README（因为我们已经有了）

#### 6. 关联远程仓库
```bash
git remote add origin https://github.com/你的用户名/仓库名.git
```

#### 7. 推送到 GitHub
```bash
git branch -M main
git push -u origin main
```

---

### 方法二：使用 GitHub Desktop

1. 打开 GitHub Desktop
2. File → Add Local Repository → 选择 `E:\Qwen\Lingma\Discordbot`
3. 填写摘要和描述
4. 点击 "Commit to main"
5. 点击 "Publish repository"
6. 设置仓库名称和描述
7. 建议勾选 "Keep this code private"（私有仓库）
8. 点击 "Publish Repository"

---

### 方法三：直接上传到 GitHub Web

1. 访问 https://github.com/new 创建新仓库
2. 在本地压缩项目文件夹（排除不需要上传的文件）
3. 在 GitHub 仓库页面点击 "uploading an existing file"
4. 拖拽文件上传
5. 点击 "Commit changes"

---

## 🔒 安全注意事项

### 1. 永远不要上传 `.env` 文件
`.env` 文件包含：
- ❌ Discord Bot Token
- ❌ 数据库密码
- ❌ 其他敏感信息

**已配置在 `.gitignore` 中，但请再次确认！**

### 2. 使用 `.env.example` 作为模板
`.env.example` 应该包含：
- ✅ 所有必需的变量名
- ✅ 示例值或占位符
- ❌ 不包含真实密钥

示例：
```env
BOT_TOKEN=your_discord_bot_token_here
DB_PASS=change_me_strong_password
```

### 3. 考虑使用私有仓库
如果你的 Bot Token 不小心泄露：
1. 立即在 Discord Developer Portal 重置 Token
2. 更新 `.env` 文件
3. 不要将新 Token 提交到 Git

### 4. 检查提交历史
即使你后来删除了敏感文件，它仍然在 Git 历史中。如果发现泄露：
```bash
# 查看是否有敏感文件被提交过
git log --all --full-history -- ".env"
```

---

## 📝 推荐的 README 补充

在你的 [README.md](file:///e:/Qwen/Lingma/Discordbot/README.md) 顶部添加：

```markdown
# Discord Bot

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![SQLite](https://img.shields.io/badge/Database-SQLite-orange.svg)](https://www.sqlite.org/)

一个功能完整的 Discord Bot，支持工单系统、身份验证、等级系统等功能。

## ⚠️ 重要提示

**不要将 `.env` 文件提交到版本控制系统！**

使用前请：
1. 复制 `.env.example` 为 `.env`
2. 填入你的 Discord Bot Token
3. 保持 `.env` 文件私密
```

---

## 🎯 快速命令参考

```bash
# 初始化仓库
git init

# 添加所有文件
git add .

# 查看状态（确认没有敏感文件）
git status

# 提交
git commit -m "描述你的更改"

# 添加远程仓库
git remote add origin https://github.com/用户名/仓库名.git

# 推送
git push -u origin main

# 后续更新
git add .
git commit -m "更新说明"
git push
```

---

## ✨ 上传后的下一步

1. **创建 Release**
   - 在 GitHub 上创建第一个 Release
   - 添加版本号和更新说明

2. **设置 Issues 模板**
   - Bug Report 模板
   - Feature Request 模板

3. **添加 LICENSE**
   - 选择合适的开源许可证（如 MIT）

4. **配置 GitHub Actions（可选）**
   - 自动化测试
   - 自动部署

5. **编写贡献指南**
   - 创建 `CONTRIBUTING.md`
   - 说明如何贡献代码

---

## 🔍 验证上传

上传后，访问你的 GitHub 仓库，确认：

- ✅ 可以看到所有源代码文件
- ✅ **看不到** `.env` 文件
- ✅ **看不到** `bot.db` 文件
- ✅ **看不到** `__pycache__/` 目录
- ✅ README.md 正确显示
- ✅ 文件结构完整

---

## 💡 提示

1. **首次提交前**：运行 `git status` 仔细检查
2. **定期备份**：虽然 Git 有历史，但也要定期备份重要数据
3. **分支管理**：开发新功能时使用分支
4. **提交信息**：写清晰的提交信息，方便追踪更改

---

**🎉 准备好上传了吗？记得先检查 `.env` 没有被包含在内！**
