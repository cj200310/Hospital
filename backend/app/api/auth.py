from flask import request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app.api import api_bp
from app.models.user import User
from app.models.department import Department
from app import db

@api_bp.route('/login', methods=['POST'])
def login():
    """账号密码登录"""
    data = request.json
    account = data.get('account')
    password = data.get('password')
    department_id = data.get('department_id')
    
    # 处理账号密码登录
    if account and password:
        user = User.query.filter_by(account=account).first()
        if not user:
            # 检查数据库中是否有用户
            all_users = User.query.all()
            print(f"数据库中的用户: {[u.account for u in all_users]}")
            return jsonify({'code': 401, 'message': '账号不存在'}), 401
        if not user.verify_password(password):
            # 调试密码验证
            import hashlib
            print(f"输入的密码: {password}")
            print(f"数据库中的密码哈希: {user.password_hash}")
            print(f"计算的密码哈希: {hashlib.md5(password.encode()).hexdigest()}")
            return jsonify({'code': 401, 'message': '密码错误'}), 401
        
        # 更新用户科室信息
        if department_id:
            user.department_id = department_id
            db.session.commit()
        
        # 创建token
        access_token = create_access_token(identity=user.id)
        
        return jsonify({
            'code': 200,
            'message': '登录成功',
            'data': {
                'token': access_token,
                'user': user.to_dict()
            }
        })
    
    # 参数错误
    else:
        return jsonify({'code': 400, 'message': '缺少账号或密码'}), 400

@api_bp.route('/user/info', methods=['GET'])
@jwt_required()
def get_user_info():
    """获取用户信息"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': user.to_dict()
    })

@api_bp.route('/departments', methods=['GET'])
def get_departments():
    """获取所有科室"""
    departments = Department.query.all()
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [dept.to_dict() for dept in departments]
    })
