import pytest
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.api_client import TaskMasterClient


@pytest.fixture
def api_client():
    """提供API客户端"""
    return TaskMasterClient()


@pytest.fixture
def auth_client():
    """提供已认证的API客户端（自动注册+登录）"""
    import time
    client = TaskMasterClient()
    timestamp = int(time.time())
    username = f"autotest_{timestamp}"
    email = f"{username}@test.com"
    
    # 注册
    client.register(username, "123456", email)
    # 登录
    client.login(username, "123456")
    
    return client