import pandas as pd
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.models.user import User
from app.models.department import Department
from app.models.device import Device
from app.models.system_config import SystemConfig
from app.models.environment_data import EnvironmentData
from app.services.lstm_model import LSTMEnvironmentPredictor
from app import db


@api_bp.route('/admin/users', methods=['GET'])
@jwt_required()
def get_all_users():
    """获取所有用户（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    users = User.query.all()
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [user.to_dict() for user in users]
    })


@api_bp.route('/admin/users', methods=['POST'])
@jwt_required()
def create_user():
    """创建用户（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json
    account = data.get('account')
    password = data.get('password')
    nickname = data.get('nickname')
    department_id = data.get('department_id')
    role = data.get('role', 'user')

    if not account or not password or not nickname:
        return jsonify({'code': 400, 'message': '缺少必要参数'}), 400

    # 检查账号是否已存在
    existing_user = User.query.filter_by(account=account).first()
    if existing_user:
        return jsonify({'code': 400, 'message': '账号已存在'}), 400

    # 创建新用户
    new_user = User(
        account=account,
        nickname=nickname,
        department_id=department_id,
        role=role
    )
    new_user.password = password  # 使用 setter 方法设置密码

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '创建成功',
        'data': new_user.to_dict()
    })


@api_bp.route('/admin/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """更新用户信息（管理员权限）"""
    user_id_admin = get_jwt_identity()
    admin_user = User.query.get(user_id_admin)
    if admin_user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    user = User.query.get(user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404

    data = request.json
    nickname = data.get('nickname')
    department_id = data.get('department_id')
    role = data.get('role')

    if nickname:
        user.nickname = nickname
    if department_id:
        user.department_id = department_id
    if role and role in ['user', 'admin']:
        user.role = role

    db.session.commit()
    return jsonify({
        'code': 200,
        'message': '更新成功',
        'data': user.to_dict()
    })


@api_bp.route('/admin/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """删除用户（管理员权限）"""
    user_id_admin = get_jwt_identity()
    admin_user = User.query.get(user_id_admin)
    if admin_user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    user = User.query.get(user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404

    # 防止删除自己
    if user_id == user_id_admin:
        return jsonify({'code': 400, 'message': '不能删除自己的账号'}), 400

    db.session.delete(user)
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '删除成功'
    })


@api_bp.route('/admin/departments', methods=['POST'])
@jwt_required()
def create_department():
    """创建科室（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json
    name = data.get('name')
    type = data.get('type')

    if not name or not type:
        return jsonify({'code': 400, 'message': '缺少必要参数'}), 400

    if type not in ['ward', 'non_ward']:
        return jsonify({'code': 400, 'message': '科室类型无效'}), 400

    department = Department(name=name, type=type)
    db.session.add(department)
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '创建成功',
        'data': department.to_dict()
    })


@api_bp.route('/admin/departments', methods=['GET'])
@jwt_required()
def get_all_departments():
    """获取所有科室（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    departments = Department.query.all()
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [dept.to_dict() for dept in departments]
    })


@api_bp.route('/admin/departments/<int:department_id>', methods=['PUT'])
@jwt_required()
def update_department(department_id):
    """更新科室（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    department = Department.query.get(department_id)
    if not department:
        return jsonify({'code': 404, 'message': '科室不存在'}), 404

    data = request.json
    name = data.get('name')
    type = data.get('type')

    if name:
        department.name = name
    if type and type in ['ward', 'non_ward']:
        department.type = type

    db.session.commit()
    return jsonify({
        'code': 200,
        'message': '更新成功',
        'data': department.to_dict()
    })


@api_bp.route('/admin/departments/<int:department_id>', methods=['DELETE'])
@jwt_required()
def delete_department(department_id):
    """删除科室（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    department = Department.query.get(department_id)
    if not department:
        return jsonify({'code': 404, 'message': '科室不存在'}), 404

    db.session.delete(department)
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '删除成功'
    })


@api_bp.route('/admin/devices', methods=['POST'])
@jwt_required()
def create_device():
    """创建设备（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json
    device_id = data.get('device_id')
    department_id = data.get('department_id')
    name = data.get('name')

    if not device_id or not name:
        return jsonify({'code': 400, 'message': '缺少必要参数'}), 400

    # 检查设备编号是否已存在
    existing_device = Device.query.filter_by(device_id=device_id).first()
    if existing_device:
        return jsonify({'code': 400, 'message': '设备编号已存在'}), 400

    device = Device(
        device_id=device_id,
        department_id=department_id,
        name=name
    )
    db.session.add(device)
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '创建成功',
        'data': device.to_dict()
    })


@api_bp.route('/admin/configs', methods=['GET'])
@jwt_required()
def get_system_configs():
    """获取系统配置（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    configs = SystemConfig.query.all()
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [config.to_dict() for config in configs]
    })


@api_bp.route('/admin/configs/<int:config_id>', methods=['PUT'])
@jwt_required()
def update_system_config(config_id):
    """更新系统配置（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    config = SystemConfig.query.get(config_id)
    if not config:
        return jsonify({'code': 404, 'message': '配置不存在'}), 404

    data = request.json
    config_value = data.get('config_value')

    if config_value is not None:
        config.config_value = config_value

    db.session.commit()
    return jsonify({
        'code': 200,
        'message': '更新成功',
        'data': config.to_dict()
    })


@api_bp.route('/system/config', methods=['GET'])
@jwt_required()
def get_system_config():
    """获取系统配置（报警阈值等）"""
    configs = SystemConfig.query.all()
    result = {}
    for config in configs:
        result[config.config_key] = config.config_value
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': result
    })


@api_bp.route('/system/thresholds', methods=['GET'])
@jwt_required()
def get_thresholds():
    """获取温湿度阈值配置"""
    thresholds = {
        'temp_min': 5.0,
        'temp_max': 40.0,
        'humidity_min': 5.0,
        'humidity_max': 60.0
    }

    try:
        temp_min_config = SystemConfig.query.filter_by(config_key='temp_min').first()
        if temp_min_config:
            thresholds['temp_min'] = float(temp_min_config.config_value)

        temp_max_config = SystemConfig.query.filter_by(config_key='temp_max').first()
        if temp_max_config:
            thresholds['temp_max'] = float(temp_max_config.config_value)

        humidity_min_config = SystemConfig.query.filter_by(config_key='humidity_min').first()
        if humidity_min_config:
            thresholds['humidity_min'] = float(humidity_min_config.config_value)

        humidity_max_config = SystemConfig.query.filter_by(config_key='humidity_max').first()
        if humidity_max_config:
            thresholds['humidity_max'] = float(humidity_max_config.config_value)
    except Exception as e:
        print(f'获取阈值配置失败: {e}')

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': thresholds
    })


@api_bp.route('/system/config', methods=['POST'])
@jwt_required()
def update_system_configs():
    """更新系统配置（报警阈值等）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json

    config_keys = ['co_threshold', 'temp_min', 'temp_max', 'humidity_min', 'humidity_max', 'flame_enabled']

    for key in config_keys:
        if key in data:
            config = SystemConfig.query.filter_by(config_key=key).first()
            value = data[key]
            # 处理布尔值，转换为小写字符串
            if isinstance(value, bool):
                value_str = 'true' if value else 'false'
            else:
                value_str = str(value)
            if config:
                config.config_value = value_str
            else:
                config = SystemConfig(
                    config_key=key,
                    config_value=value_str,
                    description=f'{key} configuration'
                )
                db.session.add(config)

    db.session.commit()

    # 从数据库获取最新的阈值配置
    temp_min = 8.0
    temp_max = 38.0
    humidity_min = 5.0
    humidity_max = 60.0
    co_threshold = 20.0

    temp_min_config = SystemConfig.query.filter_by(config_key='temp_min').first()
    if temp_min_config:
        temp_min = float(temp_min_config.config_value)

    temp_max_config = SystemConfig.query.filter_by(config_key='temp_max').first()
    if temp_max_config:
        temp_max = float(temp_max_config.config_value)

    humidity_min_config = SystemConfig.query.filter_by(config_key='humidity_min').first()
    if humidity_min_config:
        humidity_min = float(humidity_min_config.config_value)

    humidity_max_config = SystemConfig.query.filter_by(config_key='humidity_max').first()
    if humidity_max_config:
        humidity_max = float(humidity_max_config.config_value)

    co_threshold_config = SystemConfig.query.filter_by(config_key='co_threshold').first()
    if co_threshold_config:
        co_threshold = float(co_threshold_config.config_value)

    # 向所有在线设备推送阈值更新
    try:
        from app.services.tcp_server import broadcast_set_threshold
        broadcast_set_threshold(temp_min, temp_max, humidity_min, humidity_max, co_threshold)
    except Exception as e:
        print(f'推送阈值更新失败: {e}')

    return jsonify({
        'code': 200,
        'message': '保存成功'
    })


@api_bp.route('/system/auto-window-rules', methods=['GET'])
@jwt_required()
def get_auto_window_rules():
    """获取自动开窗规则"""
    configs = SystemConfig.query.filter(SystemConfig.config_key.like('auto_window_%')).all()
    result = {
        'co_enabled': True,
        'co_angle': 90,
        'temp_humi_enabled': True,
        'temp_humi_angle': 45,
        'flame_enabled': True,
        'flame_angle': 90,
        'prediction_enabled': False,
        'prediction_angle': 45,
        'prediction_hours': 24
    }

    for config in configs:
        key = config.config_key.replace('auto_window_', '')
        if key in result:
            if key.endswith('_enabled'):
                result[key] = config.config_value == 'true'
            elif key.endswith('_angle') or key.endswith('_hours'):
                result[key] = int(config.config_value)

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': result
    })


@api_bp.route('/system/auto-window-rules', methods=['POST'])
@jwt_required()
def update_auto_window_rules():
    """更新自动开窗规则"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json

    rule_map = {
        'co_enabled': 'auto_window_co_enabled',
        'co_angle': 'auto_window_co_angle',
        'temp_humi_enabled': 'auto_window_temp_humi_enabled',
        'temp_humi_angle': 'auto_window_temp_humi_angle',
        'flame_enabled': 'auto_window_flame_enabled',
        'flame_angle': 'auto_window_flame_angle',
        'prediction_enabled': 'auto_window_prediction_enabled',
        'prediction_angle': 'auto_window_prediction_angle',
        'prediction_hours': 'auto_window_prediction_hours'
    }

    for key, config_key in rule_map.items():
        if key in data:
            config = SystemConfig.query.filter_by(config_key=config_key).first()
            if config:
                config.config_value = str(data[key])
            else:
                config = SystemConfig(
                    config_key=config_key,
                    config_value=str(data[key]),
                    description=f'{key} auto window rule'
                )
                db.session.add(config)

    db.session.commit()
    return jsonify({
        'code': 200,
        'message': '保存成功'
    })


@api_bp.route('/system/alarm-rules', methods=['GET'])
@jwt_required()
def get_alarm_rules():
    """获取报警规则列表"""
    rules = [
        {
            'id': 1,
            'type': 'co',
            'name': 'CO浓度报警',
            'description': '当CO浓度超过阈值时触发报警',
            'threshold': '> 15 ppm',
            'enabled': True
        },
        {
            'id': 2,
            'type': 'temperature',
            'name': '温度异常报警',
            'description': '当温度超出正常范围时触发报警',
            'threshold': '8°C ~ 38°C',
            'enabled': True
        },
        {
            'id': 3,
            'type': 'humidity',
            'name': '湿度异常报警',
            'description': '当湿度超出正常范围时触发报警',
            'threshold': '10% ~ 60%',
            'enabled': True
        },
        {
            'id': 4,
            'type': 'flame',
            'name': '火焰检测报警',
            'description': '当检测到火焰时触发报警',
            'threshold': '检测到火焰',
            'enabled': True
        }
    ]

    # 从数据库读取实际状态
    configs = SystemConfig.query.filter(SystemConfig.config_key.like('alarm_rule_%_enabled')).all()
    for config in configs:
        rule_type = config.config_key.replace('alarm_rule_', '').replace('_enabled', '')
        for rule in rules:
            if rule['type'] == rule_type:
                rule['enabled'] = config.config_value == 'true'

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': rules
    })


@api_bp.route('/system/alarm-rules/<int:rule_id>/toggle', methods=['POST'])
@jwt_required()
def toggle_alarm_rule(rule_id):
    """切换报警规则状态"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    type_map = {
        1: 'co',
        2: 'temperature',
        3: 'humidity',
        4: 'flame'
    }

    rule_type = type_map.get(rule_id)
    if not rule_type:
        return jsonify({'code': 404, 'message': '规则不存在'}), 404

    data = request.json
    enabled = data.get('enabled')

    config_key = f'alarm_rule_{rule_type}_enabled'
    config = SystemConfig.query.filter_by(config_key=config_key).first()

    if config:
        config.config_value = 'true' if enabled else 'false'
    else:
        config = SystemConfig(
            config_key=config_key,
            config_value='true' if enabled else 'false',
            description=f'{rule_type} alarm rule enabled'
        )
        db.session.add(config)

    db.session.commit()
    return jsonify({
        'code': 200,
        'message': '操作成功'
    })


import threading
import time

training_tasks = {}

from app import create_app, db


def train_model_async(task_id, device_id, epochs, units, batch_size, max_samples):
    app = None
    try:
        app = create_app()
        with app.app_context():
            try:
                query = EnvironmentData.query.order_by(EnvironmentData.timestamp)
                if device_id:
                    query = query.filter_by(device_id=device_id)

                env_data = query.all()

                if len(env_data) < 50:
                    training_tasks[task_id] = {
                        'status': 'failed',
                        'message': '数据不足，至少需要50条数据进行训练'
                    }
                    return

                if max_samples and len(env_data) > max_samples:
                    env_data = env_data[-max_samples:]

                temperature_data = [d.temperature for d in env_data if d.temperature is not None]
                humidity_data = [d.humidity for d in env_data if d.humidity is not None]

                if len(temperature_data) < 50 or len(humidity_data) < 50:
                    training_tasks[task_id] = {
                        'status': 'failed',
                        'message': '温度或湿度数据不足'
                    }
                    return

                print(
                    f"开始异步训练 - task_id: {task_id}, device_id: {device_id}, epochs: {epochs}, units: {units}, samples: {len(env_data)}")

                predictor = LSTMEnvironmentPredictor()
                result = predictor.train_model(temperature_data, humidity_data, epochs=epochs, units=units,
                                               batch_size=batch_size)

                training_tasks[task_id] = {
                    'status': 'completed',
                    'message': '模型训练成功',
                    'data': result
                }
                print(f"异步训练完成 - task_id: {task_id}")

            finally:
                db.session.remove()

    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"异步训练失败 - task_id: {task_id}, error: {error_trace}")
        training_tasks[task_id] = {
            'status': 'failed',
            'message': f'训练失败: {str(e)}'
        }
    finally:
        if app:
            pass


@api_bp.route('/admin/environment/train-model', methods=['POST'])
@jwt_required()
def train_environment_model():
    """训练环境预测模型（管理员权限）- 异步模式"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json
    device_id = data.get('device_id')
    epochs = data.get('epochs', 20)
    units = data.get('units', 50)
    batch_size = data.get('batch_size', 64)
    max_samples = data.get('max_samples', None)

    query = EnvironmentData.query.order_by(EnvironmentData.timestamp)
    if device_id:
        query = query.filter_by(device_id=device_id)

    env_data = query.all()

    if len(env_data) < 50:
        return jsonify({'code': 400, 'message': '数据不足，至少需要50条数据进行训练'}), 400

    if max_samples and len(env_data) > max_samples:
        env_data = env_data[-max_samples:]

    temperature_data = [d.temperature for d in env_data if d.temperature is not None]
    humidity_data = [d.humidity for d in env_data if d.humidity is not None]

    if len(temperature_data) < 50 or len(humidity_data) < 50:
        return jsonify({'code': 400, 'message': '温度或湿度数据不足'}), 400

    task_id = f"train_{int(time.time())}_{user_id}"

    training_tasks[task_id] = {
        'status': 'training',
        'message': '模型训练中...',
        'start_time': time.time()
    }

    thread = threading.Thread(target=train_model_async,
                              args=(task_id, device_id, epochs, units, batch_size, max_samples))
    thread.daemon = True
    thread.start()

    return jsonify({
        'code': 200,
        'message': '训练任务已提交，请稍后查询训练状态',
        'data': {
            'task_id': task_id,
            'status': 'training'
        }
    })


@api_bp.route('/admin/environment/train-status/<task_id>', methods=['GET'])
@jwt_required()
def get_train_status(task_id):
    """查询训练状态（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    task = training_tasks.get(task_id)

    if not task:
        return jsonify({'code': 404, 'message': '任务不存在或已过期'}), 404

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': task
    })


@api_bp.route('/admin/environment/predict', methods=['POST'])
@jwt_required()
def predict_environment():
    """预测环境温湿度（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    data = request.json
    device_id = data.get('device_id')
    steps = data.get('steps', 24)

    if steps < 1 or steps > 168:
        return jsonify({'code': 400, 'message': '预测步数应在1-168之间'}), 400

    predictor = LSTMEnvironmentPredictor()

    if not predictor.is_model_trained():
        return jsonify({'code': 400, 'message': '模型尚未训练，请先训练模型'}), 400

    query = EnvironmentData.query.order_by(EnvironmentData.timestamp.desc())
    if device_id:
        query = query.filter_by(device_id=device_id)

    recent_data = query.limit(24).all()

    if len(recent_data) < 24:
        return jsonify({'code': 400, 'message': '最近数据不足，无法进行预测'}), 400

    recent_data = sorted(recent_data, key=lambda x: x.timestamp)
    recent_temp = [d.temperature for d in recent_data if d.temperature is not None]
    recent_humi = [d.humidity for d in recent_data if d.humidity is not None]

    if len(recent_temp) < 24 or len(recent_humi) < 24:
        return jsonify({'code': 400, 'message': '最近温度或湿度数据不足'}), 400

    try:
        print(f"开始预测 - device_id: {device_id}, steps: {steps}")
        print(f"最近数据数量: {len(recent_data)}")
        print(f"温度数据数量: {len(recent_temp)}")
        print(f"湿度数据数量: {len(recent_humi)}")

        load_success = predictor.load_model()
        print(f"模型加载状态: {load_success}")

        predictions = predictor.predict(recent_temp, recent_humi, steps)
        print(f"预测结果 - 温度: {len(predictions['temperature'])}个, 湿度: {len(predictions['humidity'])}个")

        timestamps = []
        last_timestamp = recent_data[-1].timestamp
        for i in range(steps):
            next_time = last_timestamp + pd.Timedelta(hours=i + 1)
            timestamps.append(next_time.strftime('%Y-%m-%d %H:%M:%S'))

        return jsonify({
            'code': 200,
            'message': '预测成功',
            'data': {
                'timestamps': timestamps,
                'temperature': predictions['temperature'],
                'humidity': predictions['humidity']
            }
        })
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"预测错误: {error_trace}")
        return jsonify({'code': 500, 'message': f'预测失败: {str(e)}'}), 500


@api_bp.route('/admin/environment/model-status', methods=['GET'])
@jwt_required()
def get_model_status():
    """获取模型状态（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    predictor = LSTMEnvironmentPredictor()
    is_trained = predictor.is_model_trained()

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'model_trained': is_trained
        }
    })


@api_bp.route('/environment/model-status', methods=['GET'])
@jwt_required()
def get_model_status_user():
    """获取模型状态（普通用户）"""
    predictor = LSTMEnvironmentPredictor()
    is_trained = predictor.is_model_trained()

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'model_trained': is_trained
        }
    })


@api_bp.route('/admin/environment/predictive-control', methods=['POST'])
@jwt_required()
def execute_predictive_control():
    """执行预测驱动的自动开窗控制（管理员权限）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    from app.services.predictive_control import PredictiveWindowController

    controller = PredictiveWindowController()

    data = request.json
    device_id = data.get('device_id')

    try:
        results = controller.check_prediction_and_control(device_id)

        return jsonify({
            'code': 200,
            'message': '预测控制执行完成',
            'data': results
        })
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"预测控制错误: {error_trace}")
        return jsonify({
            'code': 500,
            'message': f'执行失败: {str(e)}'
        }), 500


@api_bp.route('/environment/predict', methods=['POST'])
@jwt_required()
def predict_environment_user():
    """预测环境温湿度（普通用户）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    data = request.json
    device_id = data.get('device_id')
    steps = data.get('steps', 24)

    if steps < 1 or steps > 168:
        return jsonify({'code': 400, 'message': '预测步数应在1-168之间'}), 400

    predictor = LSTMEnvironmentPredictor()

    if not predictor.is_model_trained():
        return jsonify({'code': 400, 'message': '模型尚未训练，请先训练模型'}), 400

    query = EnvironmentData.query.order_by(EnvironmentData.timestamp.desc())
    if device_id:
        query = query.filter_by(device_id=device_id)

    recent_data = query.limit(24).all()

    if len(recent_data) < 24:
        return jsonify({'code': 400, 'message': '最近数据不足，无法进行预测'}), 400

    recent_data = sorted(recent_data, key=lambda x: x.timestamp)
    recent_temp = [d.temperature for d in recent_data if d.temperature is not None]
    recent_humi = [d.humidity for d in recent_data if d.humidity is not None]

    if len(recent_temp) < 24 or len(recent_humi) < 24:
        return jsonify({'code': 400, 'message': '最近温度或湿度数据不足'}), 400

    try:
        print(f"开始预测 - device_id: {device_id}, steps: {steps}")

        load_success = predictor.load_model()
        print(f"模型加载状态: {load_success}")

        predictions = predictor.predict(recent_temp, recent_humi, steps)

        timestamps = []
        last_timestamp = recent_data[-1].timestamp
        for i in range(steps):
            next_time = last_timestamp + pd.Timedelta(hours=i + 1)
            timestamps.append(next_time.strftime('%Y-%m-%d %H:%M:%S'))

        thresholds = {
            'temp_min': 5.0,
            'temp_max': 40.0,
            'humidity_min': 5.0,
            'humidity_max': 60.0
        }
        try:
            temp_min_config = SystemConfig.query.filter_by(config_key='temp_min').first()
            if temp_min_config:
                thresholds['temp_min'] = float(temp_min_config.config_value)

            temp_max_config = SystemConfig.query.filter_by(config_key='temp_max').first()
            if temp_max_config:
                thresholds['temp_max'] = float(temp_max_config.config_value)

            humidity_min_config = SystemConfig.query.filter_by(config_key='humidity_min').first()
            if humidity_min_config:
                thresholds['humidity_min'] = float(humidity_min_config.config_value)

            humidity_max_config = SystemConfig.query.filter_by(config_key='humidity_max').first()
            if humidity_max_config:
                thresholds['humidity_max'] = float(humidity_max_config.config_value)
        except Exception as e:
            print(f'获取阈值配置失败: {e}')

        return jsonify({
            'code': 200,
            'message': '预测成功',
            'data': {
                'timestamps': timestamps,
                'temperature': predictions['temperature'],
                'humidity': predictions['humidity'],
                'thresholds': thresholds
            }
        })
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"预测错误: {error_trace}")
        return jsonify({'code': 500, 'message': f'预测失败: {str(e)}'}), 500


@api_bp.route('/environment/predictive-control', methods=['POST'])
@jwt_required()
def execute_predictive_control_user():
    """执行预测驱动的自动开窗控制（普通用户）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    from app.services.predictive_control import PredictiveWindowController

    controller = PredictiveWindowController()

    data = request.json
    device_id = data.get('device_id')

    try:
        results = controller.check_prediction_and_control(device_id)

        return jsonify({
            'code': 200,
            'message': '预测控制执行完成',
            'data': results
        })
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"预测控制错误: {error_trace}")
        return jsonify({
            'code': 500,
            'message': f'执行失败: {str(e)}'
        }), 500


@api_bp.route('/admin/environment/predictive-control/test', methods=['POST'])
@jwt_required()
def test_predictive_control():
    """测试预测驱动控制（管理员权限）- 仅预测不执行开窗"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user.role != 'admin':
        return jsonify({'code': 403, 'message': '无管理员权限'}), 403

    from app.services.predictive_control import PredictiveWindowController

    controller = PredictiveWindowController()
    thresholds = controller.get_thresholds()

    data = request.json
    device_id = data.get('device_id')

    try:
        if not controller.predictor.is_model_trained():
            return jsonify({
                'code': 400,
                'message': '模型尚未训练，请先训练模型',
                'data': {
                    'thresholds': thresholds,
                    'model_trained': False
                }
            }), 400

        from app.models.device import Device
        from app.models.environment_data import EnvironmentData

        if device_id:
            device = Device.query.get(device_id)
            if not device:
                return jsonify({'code': 404, 'message': '设备不存在'}), 404
            devices = [device]
        else:
            devices = Device.query.filter(Device.status == 'online').all()

        results = []
        for device in devices:
            recent_data = EnvironmentData.query.filter_by(
                device_id=device.id
            ).order_by(EnvironmentData.timestamp.desc()).limit(24).all()

            if len(recent_data) < 24:
                results.append({
                    'device_id': device.device_id,
                    'device_name': device.device_name,
                    'status': 'insufficient_data',
                    'reason': '历史数据不足24条'
                })
                continue

            temp_data = [d.temperature or 0 for d in recent_data]
            humi_data = [d.humidity or 0 for d in recent_data]

            prediction = controller.predictor.predict(temp_data, humi_data, steps=24)

            max_predicted_temp = max(prediction['temperature'])
            min_predicted_temp = min(prediction['temperature'])
            max_predicted_humi = max(prediction['humidity'])
            min_predicted_humi = min(prediction['humidity'])

            need_action = False
            action_reasons = []

            if max_predicted_temp > thresholds['temp_max']:
                need_action = True
                action_reasons.append(f'预测最高温度 {max_predicted_temp:.1f}°C > {thresholds["temp_max"]}°C')

            if min_predicted_temp < thresholds['temp_min']:
                need_action = True
                action_reasons.append(f'预测最低温度 {min_predicted_temp:.1f}°C < {thresholds["temp_min"]}°C')

            if max_predicted_humi > thresholds['humidity_max']:
                need_action = True
                action_reasons.append(f'预测最高湿度 {max_predicted_humi:.1f}% > {thresholds["humidity_max"]}%')

            if min_predicted_humi < thresholds['humidity_min']:
                need_action = True
                action_reasons.append(f'预测最低湿度 {min_predicted_humi:.1f}% < {thresholds["humidity_min"]}%')

            results.append({
                'device_id': device.device_id,
                'device_name': device.device_name,
                'status': 'needs_action' if need_action else 'normal',
                'reasons': action_reasons,
                'thresholds': thresholds,
                'prediction_summary': {
                    'max_temp': round(max_predicted_temp, 1),
                    'min_temp': round(min_predicted_temp, 1),
                    'max_humi': round(max_predicted_humi, 1),
                    'min_humi': round(min_predicted_humi, 1)
                },
                'would_open': need_action,
                'proposed_angle': 45 if need_action else 0
            })

        return jsonify({
            'code': 200,
            'message': '预测测试完成（未执行实际开窗操作）',
            'data': {
                'thresholds': thresholds,
                'results': results
            }
        })
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"预测测试错误: {error_trace}")
        return jsonify({
            'code': 500,
            'message': f'测试失败: {str(e)}'
        }), 500
