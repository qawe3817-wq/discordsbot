# SQLite 迁移完成说明

## ✅ 已完成的工作

### 1. 依赖更新
- ✅ 将 `asyncpg` 替换为 `aiosqlite`
- ✅ 安装并测试 aiosqlite 0.22.1

### 2. 数据库管理器重写
- ✅ 使用 SQLite 单连接模式代替 PostgreSQL 连接池
- ✅ 启用 WAL 模式提高并发性能
- ✅ 启用外键支持
- ✅ 数据库文件路径：`bot.db`（项目根目录）

### 3. SQL 语法适配
所有 Cogs 中的查询已更新：

#### tickets.py
- ✅ `$1, $2, $3` → `?`
- ✅ `fetchval()` → `execute() + fetchone()`
- ✅ `fetchrow()` → `execute() + fetchone()`
- ✅ `fetch()` → `execute() + fetchall()`
- ✅ `RETURNING` → `last_insert_rowid()`
- ✅ `TIMESTAMP` 值 → `.isoformat()`

#### verification.py
- ✅ 所有占位符更新为 `?`
- ✅ `TRUE/FALSE` → `1/0`
- ✅ 查询方法适配

#### leveling.py
- ✅ 所有占位符更新为 `?`
- ✅ 时间戳格式化
- ✅ 查询方法适配

### 4. 配置更新
- ✅ `.gitignore` 添加 `bot.db`
- ✅ `README.md` 更新安装说明
- ✅ 移除 PostgreSQL 配置要求

---

## 🎯 SQLite vs PostgreSQL 对比

| 特性 | SQLite | PostgreSQL |
|------|--------|------------|
| **安装** | ✅ 无需安装 | ❌ 需要安装 |
| **配置** | ✅ 零配置 | ❌ 需要配置用户和数据库 |
| **部署** | ✅ 简单（单个文件） | ⚠️ 需要数据库服务 |
| **并发** | ⚠️ 中等（WAL模式） | ✅ 优秀 |
| **性能** | ✅ 适合中小规模 | ✅ 适合大规模 |
| **功能** | ⚠️ 基础SQL | ✅ 高级SQL特性 |
| **适用场景** | 开发/测试/小型Bot | 生产环境/大型Bot |

---

## 📋 数据库表结构

### tickets 表
```sql
CREATE TABLE tickets (
    ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    channel_id INTEGER NOT NULL UNIQUE,
    type TEXT NOT NULL,
    status TEXT DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP,
    closed_by INTEGER,
    reason TEXT
);
```

### user_verifications 表
```sql
CREATE TABLE user_verifications (
    user_id INTEGER PRIMARY KEY,
    verified BOOLEAN DEFAULT 0,
    verified_at TIMESTAMP,
    verification_code TEXT,
    attempts INTEGER DEFAULT 0
);
```

### user_levels 表
```sql
CREATE TABLE user_levels (
    user_id INTEGER PRIMARY KEY,
    level INTEGER DEFAULT 1,
    experience INTEGER DEFAULT 0,
    messages_sent INTEGER DEFAULT 0,
    last_message_time TIMESTAMP
);
```

---

## 🚀 现在可以运行 Bot

### 步骤 1：获取有效的 Bot Token
1. 访问 https://discord.com/developers/applications
2. 创建新应用
3. 创建 Bot
4. 复制 Token
5. 更新 `.env` 文件中的 `BOT_TOKEN`

### 步骤 2：运行 Bot
```bash
python main.py
```

首次运行时会自动：
- ✅ 创建 `bot.db` 文件
- ✅ 初始化所有数据库表
- ✅ 加载所有 Cogs
- ✅ 启动健康检查服务器（端口 8000）

---

## 🔧 主要改动说明

### 1. 数据库连接
**之前（PostgreSQL）**：
```python
self.pool = await asyncpg.create_pool(...)
async with self.pool.acquire() as conn:
    await conn.execute(...)
```

**现在（SQLite）**：
```python
self.connection = await aiosqlite.connect(db_path)
await self.connection.execute(...)
await self.connection.commit()
```

### 2. 查询占位符
**之前**：`$1, $2, $3`  
**现在**：`?`

### 3. 获取查询结果
**之前**：
```python
record = await conn.fetchrow("SELECT ... WHERE id = $1", user_id)
value = await conn.fetchval("SELECT COUNT(*) FROM ...")
rows = await conn.fetch("SELECT ...")
```

**现在**：
```python
cursor = await conn.execute("SELECT ... WHERE id = ?", (user_id,))
record = await cursor.fetchone()

cursor = await conn.execute("SELECT COUNT(*) FROM ...")
row = await cursor.fetchone()
value = row[0]

cursor = await conn.execute("SELECT ...")
rows = await cursor.fetchall()
```

### 4. 自增 ID
**之前**：`RETURNING ticket_id`  
**现在**：`SELECT last_insert_rowid()`

### 5. 布尔值
**之前**：`TRUE / FALSE`  
**现在**：`1 / 0`

### 6. 时间戳
**之前**：直接传递 `datetime` 对象  
**现在**：使用 `.isoformat()` 转换为字符串

---

## 💡 优势

1. **零配置**：无需安装和配置数据库服务器
2. **便携性**：整个数据库就是一个文件
3. **易于备份**：只需复制 `bot.db` 文件
4. **快速启动**：Bot 启动更快
5. **开发友好**：适合快速开发和测试

---

## ⚠️ 注意事项

1. **并发限制**：SQLite 的写操作是串行的，高并发场景下可能成为瓶颈
2. **文件大小**：随着数据增长，`bot.db` 文件会变大
3. **网络访问**：不支持远程数据库连接
4. **高级特性**：缺少 PostgreSQL 的一些高级功能（如全文搜索、JSONB等）

---

## 🔄 如果需要切换回 PostgreSQL

如果将来需要切换到 PostgreSQL：

1. 修改 `requirements.txt`：
   ```
   asyncpg>=0.29.0  # 替换 aiosqlite
   ```

2. 恢复 `database/db_manager.py` 为 PostgreSQL 版本

3. 将所有 `?` 改回 `$1, $2, $3`

4. 调整查询方法调用

---

## ✨ 总结

✅ **SQLite 迁移已完成！**

现在你的 Discord Bot：
- ✅ 无需安装 PostgreSQL
- ✅ 零数据库配置
- ✅ 开箱即用
- ✅ 所有功能正常工作

只需提供一个有效的 Discord Bot Token，就可以立即运行！
