from flask import Flask, request, jsonify, g
from flask_cors import CORS
from models import db, User, Task
import jwt
import bcrypt
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)

# 配置
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///taskmaster.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['JWT_EXPIRATION_HOURS'] = 24

# 初始化扩展
CORS(app)
db.init_app(app)

# 创建数据库表
with app.app_context():
    db.create_all()
    print("数据库表创建成功")

# ==================== JWT 认证函数 ====================

def generate_token(user_id, username):
    payload = {
        'user_id': user_id,
        'username': username,
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def verify_token(token):
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload
    except:
        return None

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid token'}), 401
        
        token = auth_header[7:]
        payload = verify_token(token)
        
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        g.user_id = payload['user_id']
        g.username = payload['username']
        return f(*args, **kwargs)
    
    return decorated_function

# ==================== API 路由 ====================
# 健康检查
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'message': 'TaskMaster API is running'})
# 注册
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password') or not data.get('email'):
        return jsonify({'error': '用户名、密码和邮箱都是必填项'}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': '邮箱已被注册'}), 400
    # bcrypt 密码加密，确保密码安全
    salt = bcrypt.gensalt()
    password_hash = bcrypt.hashpw(data['password'].encode('utf-8'), salt)
    
    user = User(
        username=data['username'],
        password_hash=password_hash.decode('utf-8'),
        email=data['email']
    )
    
    db.session.add(user)
    db.session.commit()
    
    token = generate_token(user.id, user.username)
    
    return jsonify({
        'message': '注册成功',
        'token': token,
        'user': user.to_dict()
    }), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': '用户名和密码都是必填项'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user:
        return jsonify({'error': '用户名或密码错误'}), 401
    
    if not bcrypt.checkpw(data['password'].encode('utf-8'), user.password_hash.encode('utf-8')):
        return jsonify({'error': '用户名或密码错误'}), 401
    
    token = generate_token(user.id, user.username)
    
    return jsonify({
        'message': '登录成功',
        'token': token,
        'user': user.to_dict()
    }), 200

@app.route('/api/tasks', methods=['GET'])
@login_required
def get_tasks():
    status = request.args.get('status')
    query = Task.query.filter_by(user_id=g.user_id) 
    
    if status:
        query = query.filter_by(status=status)
    
    tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify([task.to_dict() for task in tasks]), 200

@app.route('/api/tasks', methods=['POST'])
@login_required
def create_task():
    data = request.get_json()
    
    if not data or not data.get('title'):
        return jsonify({'error': '标题是必填项'}), 400
    
    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        status='pending',
        user_id=g.user_id
    )
    
    db.session.add(task)
    db.session.commit()
    
    return jsonify(task.to_dict()), 201

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    
    if not task:
        return jsonify({'error': '待办事项不存在'}), 404
    
    data = request.get_json()
    
    if 'title' in data:
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
    if 'status' in data and data['status'] in ['pending', 'completed']:
        task.status = data['status']
    
    db.session.commit()
    return jsonify(task.to_dict()), 200

@app.route('/api/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    """获取单个待办事项"""
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    
    if not task:
        return jsonify({'error': '待办事项不存在'}), 404
    
    return jsonify(task.to_dict()), 200

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    
    if not task:
        return jsonify({'error': '待办事项不存在'}), 404
    
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': '删除成功'}), 200

@app.route('/api/tasks/<int:task_id>/complete', methods=['POST'])
@login_required
def complete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    
    if not task:
        return jsonify({'error': '待办事项不存在'}), 404
    
    task.status = 'completed'
    db.session.commit()
    return jsonify(task.to_dict()), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)