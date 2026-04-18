"""
测试 PostgreSQL 数据库连接
"""
import asyncio
import asyncpg
from config import settings


async def test_connection():
    """测试数据库连接"""
    print("=" * 50)
    print("PostgreSQL 连接测试")
    print("=" * 50)
    print()
    
    try:
        # 尝试连接
        print(f"正在连接到数据库...")
        print(f"  主机: {settings.DB_HOST}")
        print(f"  端口: {settings.DB_PORT}")
        print(f"  用户: {settings.DB_USER}")
        print(f"  数据库: {settings.DB_NAME}")
        print()
        
        conn = await asyncpg.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            user=settings.DB_USER,
            password=settings.DB_PASS,
            database=settings.DB_NAME
        )
        
        print("✅ 连接成功！")
        print()
        
        # 获取数据库版本
        version = await conn.fetchval("SELECT version()")
        print(f"数据库版本: {version.split(',')[0]}")
        print()
        
        # 测试创建表
        print("测试创建表...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS test_table (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100)
            )
        """)
        print("✅ 表创建成功")
        
        # 测试插入数据
        print("测试插入数据...")
        await conn.execute("INSERT INTO test_table (name) VALUES ($1)", "test_user")
        print("✅ 数据插入成功")
        
        # 测试查询数据
        print("测试查询数据...")
        result = await conn.fetchval("SELECT name FROM test_table LIMIT 1")
        print(f"✅ 查询成功: {result}")
        
        # 清理测试数据
        await conn.execute("DROP TABLE IF EXISTS test_table")
        print("✅ 测试数据已清理")
        print()
        
        # 关闭连接
        await conn.close()
        
        print("=" * 50)
        print("🎉 所有测试通过！数据库配置正确！")
        print("=" * 50)
        return True
        
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print()
        print("可能的原因:")
        print("  1. PostgreSQL 服务未启动")
        print("  2. 用户名或密码错误")
        print("  3. 数据库不存在")
        print("  4. 防火墙阻止连接")
        print()
        print("请检查:")
        print("  - .env 文件中的数据库配置是否正确")
        print("  - PostgreSQL 服务是否正在运行")
        print("  - 是否已创建 discord_bot 用户和 fan_bot 数据库")
        return False


if __name__ == "__main__":
    result = asyncio.run(test_connection())
    input("\n按回车键退出...")
