import pytest
from utils.api_client import TaskMasterClient
import allure

@allure.feature("用户认证")
class TestUserAuth:
    """用户认证测试"""
    @allure.story("健康检查")
    @allure.title("测试健康检查接口")
    def test_health_check(self, api_client):
        """测试健康检查接口"""
        response = api_client.session.get(f"{api_client.base_url}/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    @allure.story("用户注册")
    @allure.title("测试注册成功")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_register_success(self, api_client):
        """测试注册成功"""
        import time
        timestamp = int(time.time())
        username = f"testuser_{timestamp}"
        
        response = api_client.register(username, "123456", f"{username}@example.com")
        
        assert response.status_code == 201
        assert response.json()["message"] == "注册成功"
        assert "token" in response.json()
        assert response.json()["user"]["username"] == username

    @allure.story("用户注册")
    @allure.title("测试重复用户名注册失败")
    def test_register_duplicate_username(self, api_client):
        """测试重复用户名注册失败"""
        # 第一次注册
        api_client.register("duplicate_user", "123456", "dup1@example.com")
        
        # 第二次用相同用户名注册
        response = api_client.register("duplicate_user", "654321", "dup2@example.com")
        
        assert response.status_code == 400
        assert "用户名已存在" in response.json()["error"]

    def test_register_duplicate_email(self, api_client):
        """测试重复邮箱注册失败"""
        import time
        timestamp = int(time.time())
        username1 = f"user_{timestamp}"
        username2 = f"user2_{timestamp}"
        
        # 第一次注册
        api_client.register(username1, "123456", "same@example.com")
        
        # 第二次用相同邮箱注册
        response = api_client.register(username2, "123456", "same@example.com")
        
        assert response.status_code == 400
        assert "邮箱已被注册" in response.json()["error"]

    def test_register_missing_fields(self, api_client):
        """测试缺少必填字段"""
        # 缺少密码
        response = api_client.session.post(
            f"{api_client.base_url}/register",
            json={"username": "test", "email": "test@example.com"}
        )
        assert response.status_code == 400
        assert "必填项" in response.json()["error"]

    def test_login_success(self, api_client):
        """测试登录成功"""
        import time
        timestamp = int(time.time())
        username = f"loginuser_{timestamp}"
        
        # 先注册
        api_client.register(username, "123456", f"{username}@example.com")
        
        # 再登录
        response = api_client.login(username, "123456")
        
        assert response.status_code == 200
        assert "token" in response.json()
        assert response.json()["user"]["username"] == username

    def test_login_wrong_password(self, api_client):
        """测试密码错误登录失败"""
        import time
        timestamp = int(time.time())
        username = f"wrongpass_{timestamp}"
        
        # 先注册
        api_client.register(username, "correct123", f"{username}@example.com")
        
        # 用错误密码登录
        response = api_client.login(username, "wrong456")
        
        assert response.status_code == 401
        assert "用户名或密码错误" in response.json()["error"]

    def test_login_nonexistent_user(self, api_client):
        """测试不存在的用户登录失败"""
        response = api_client.login("nonexistent_user", "123456")
        assert response.status_code == 401