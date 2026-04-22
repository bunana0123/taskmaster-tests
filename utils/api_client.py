import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaskMasterClient:
    """TaskMaster API客户端封装"""

    def __init__(self, base_url="http://localhost:5000/api"):
        self.base_url = base_url
        self.session = requests.Session()
        self.token = None

    def login(self, username, password):
        """登录并保存token"""
        response = self.session.post(
            f"{self.base_url}/login",
            json={"username": username, "password": password}
        )
        if response.status_code == 200:
            self.token = response.json().get("token")
            self.session.headers.update({
                "Authorization": f"Bearer {self.token}"
            })
            logger.info(f"登录成功，token已保存")
        return response

    def register(self, username, password, email):
        """用户注册"""
        response = self.session.post(
            f"{self.base_url}/register",
            json={"username": username, "password": password, "email": email}
        )
        logger.info(f"注册: {username}, 状态码: {response.status_code}")
        return response

    def create_task(self, title, description=""):
        """创建待办事项"""
        response = self.session.post(
            f"{self.base_url}/tasks",
            json={"title": title, "description": description}
        )
        logger.info(f"创建待办: {title}, 状态码: {response.status_code}")
        return response

    def get_tasks(self, status=None):
        """获取待办列表"""
        params = {}
        if status:
            params["status"] = status
        response = self.session.get(f"{self.base_url}/tasks", params=params)
        logger.info(f"获取待办列表, 状态码: {response.status_code}")
        return response

    def get_task(self, task_id):
        """获取单个待办"""
        response = self.session.get(f"{self.base_url}/tasks/{task_id}")
        logger.info(f"获取待办 {task_id}, 状态码: {response.status_code}")
        return response

    def update_task(self, task_id, **kwargs):
        """更新待办"""
        response = self.session.put(
            f"{self.base_url}/tasks/{task_id}",
            json=kwargs
        )
        logger.info(f"更新待办 {task_id}, 状态码: {response.status_code}")
        return response

    def delete_task(self, task_id):
        """删除待办"""
        response = self.session.delete(f"{self.base_url}/tasks/{task_id}")
        logger.info(f"删除待办 {task_id}, 状态码: {response.status_code}")
        return response

    def complete_task(self, task_id):
        """标记任务完成"""
        response = self.session.post(f"{self.base_url}/tasks/{task_id}/complete")
        logger.info(f"完成任务 {task_id}, 状态码: {response.status_code}")
        return response