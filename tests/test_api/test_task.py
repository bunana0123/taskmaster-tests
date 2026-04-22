
import pytest
import allure
from utils.api_client import TaskMasterClient  # 添加这一行

@allure.feature("待办事项管理")
class TestTaskCRUD:
    """待办事项CRUD测试"""

    @allure.story("创建待办")
    @allure.title("测试创建待办成功")
    def test_create_task(self, auth_client):
        """测试创建待办"""
        response = auth_client.create_task("学习接口自动化", "用Pytest+Requests写测试")
        
        assert response.status_code == 201
        task = response.json()
        assert task["title"] == "学习接口自动化"
        assert task["description"] == "用Pytest+Requests写测试"
        assert task["status"] == "pending"
        assert "id" in task

    def test_create_task_without_description(self, auth_client):
        """测试创建待办（无描述）"""
        response = auth_client.create_task("无描述的待办")
        
        assert response.status_code == 201
        assert response.json()["title"] == "无描述的待办"
        assert response.json()["description"] == ""

    def test_create_task_empty_title(self, auth_client):
        """测试标题为空创建失败"""
        response = auth_client.create_task("")
        
        assert response.status_code == 400
        assert "标题是必填项" in response.json()["error"]

    def test_get_empty_tasks(self, auth_client):
        """测试新用户待办列表为空"""
        response = auth_client.get_tasks()
        
        assert response.status_code == 200
        tasks = response.json()
        assert isinstance(tasks, list)
        # 新用户应该没有待办
        assert len(tasks) == 0

    
    @allure.story("查询待办")
    @allure.title("测试获取待办列表")
    def test_get_tasks_after_create(self, auth_client):
        """测试创建后能查询到"""
        # 创建待办
        auth_client.create_task("第一个待办")
        auth_client.create_task("第二个待办")
        
        # 获取列表
        response = auth_client.get_tasks()
        tasks = response.json()
        
        assert len(tasks) >= 2
        titles = [t["title"] for t in tasks]
        assert "第一个待办" in titles
        assert "第二个待办" in titles

    def test_get_single_task(self, auth_client):
        """测试获取单个待办"""
        # 创建待办
        create_resp = auth_client.create_task("单独查询的待办")
        task_id = create_resp.json()["id"]
        
        # 查询单个
        response = auth_client.get_task(task_id)
        
        assert response.status_code == 200
        assert response.json()["id"] == task_id
        assert response.json()["title"] == "单独查询的待办"

    def test_get_nonexistent_task(self, auth_client):
        """测试获取不存在的待办"""
        response = auth_client.get_task(99999)
        assert response.status_code == 404

    @allure.story("更新待办")
    @allure.title("测试更新待办")
    def test_update_task(self, auth_client):
        """测试更新待办"""
        # 创建待办
        create_resp = auth_client.create_task("原始标题")
        task_id = create_resp.json()["id"]
        
        # 更新
        response = auth_client.update_task(task_id, title="更新后的标题", description="新描述")
        
        assert response.status_code == 200
        assert response.json()["title"] == "更新后的标题"
        assert response.json()["description"] == "新描述"

    def test_complete_task(self, auth_client):
        """测试标记任务完成"""
        # 创建待办
        create_resp = auth_client.create_task("待完成的任务")
        task_id = create_resp.json()["id"]
        
        # 标记完成
        response = auth_client.complete_task(task_id)
        
        assert response.status_code == 200
        assert response.json()["status"] == "completed"
        
        # 验证状态已更新
        get_resp = auth_client.get_task(task_id)
        assert get_resp.json()["status"] == "completed"

    @allure.story("删除待办")
    @allure.title("测试删除待办")
    def test_delete_task(self, auth_client):
        """测试删除待办""" 
        # 创建待办
        create_resp = auth_client.create_task("待删除的任务")
        task_id = create_resp.json()["id"]
        
        # 删除
        response = auth_client.delete_task(task_id)
        assert response.status_code == 200
        
        # 验证已删除
        get_resp = auth_client.get_task(task_id)
        assert get_resp.status_code == 404

    def test_delete_nonexistent_task(self, auth_client):
        """测试删除不存在的待办"""
        response = auth_client.delete_task(99999)
        assert response.status_code == 404

    def test_user_cannot_access_others_task(self, auth_client):
        """测试用户不能访问他人的待办（隔离性测试）"""
        import time
        
        # 用户A创建待办
        timestamp = int(time.time())
        client_a = auth_client  # 使用fixture的已认证客户端
        
        # 用户B注册登录
        client_b = TaskMasterClient()
        username_b = f"user_b_{timestamp}"
        client_b.register(username_b, "123456", f"{username_b}@example.com")
        client_b.login(username_b, "123456")
        
        # 用户A创建待办
        create_resp = client_a.create_task("用户A的私有待办")
        task_id = create_resp.json()["id"]
        
        # 用户B尝试获取用户A的待办
        response = client_b.get_task(task_id)
        assert response.status_code == 404
        
        # 用户B尝试更新用户A的待办
        response = client_b.update_task(task_id, title="用户B尝试修改")
        assert response.status_code == 404
        
        # 用户B尝试删除用户A的待办
        response = client_b.delete_task(task_id)
        assert response.status_code == 404

    @pytest.mark.parametrize("title,description", [
        ("买菜", "买西红柿和鸡蛋"),
        ("写报告", "完成季度测试报告"),
        ("健身", "跑步30分钟"),
    ])
    def test_create_multiple_tasks_parametrize(self, auth_client, title, description):
        """参数化测试：批量创建待办"""
        response = auth_client.create_task(title, description)
        assert response.status_code == 201
        assert response.json()["title"] == title