"""
数据库初始化脚本
"""

import asyncio
from app.db.database import init_db, AsyncSessionLocal
from app.models.models import User, Mission
from app.core.security import get_password_hash
from datetime import datetime


async def create_test_data():
    """创建测试数据"""
    async with AsyncSessionLocal() as db:
        # 创建测试用户
        test_user = User(
            username="admin",
            email="admin@example.com",
            full_name="管理员",
            hashed_password=get_password_hash("admin123"),
            role="admin"
        )
        db.add(test_user)
        await db.flush()  # 获取 user id

        # 创建测试任务（绑定到admin用户）
        test_missions = [
            Mission(
                mission_id="mission_001",
                mission_name="东区小麦田监测",
                location="山东省济南市",
                crop_type="小麦",
                area_hectares=25.5,
                flight_date=datetime(2024, 3, 15, 8, 30),
                status="completed",
                user_id=test_user.id
            ),
            Mission(
                mission_id="mission_002",
                mission_name="西区玉米田监测",
                location="山东省济南市",
                crop_type="玉米",
                area_hectares=32.8,
                flight_date=datetime(2024, 3, 16, 9, 0),
                status="completed",
                user_id=test_user.id
            ),
            Mission(
                mission_id="mission_003",
                mission_name="南区水稻田监测",
                location="江苏省南京市",
                crop_type="水稻",
                area_hectares=18.3,
                flight_date=datetime(2024, 3, 17, 7, 45),
                status="processing",
                user_id=test_user.id
            )
        ]

        for mission in test_missions:
            db.add(mission)

        await db.commit()
        print("测试数据创建成功")


async def main():
    """主函数"""
    print("开始初始化数据库...")

    # 创建表
    await init_db()
    print("数据库表创建成功")

    # 创建测试数据
    await create_test_data()

    print("\n数据库初始化完成！")
    print("测试账号: admin / admin123")


if __name__ == "__main__":
    asyncio.run(main())
