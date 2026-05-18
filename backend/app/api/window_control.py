from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.models.device import Device
from app.models.user import User
from app.models.window_operation import WindowOperation
from app.models.manual_window_count import ManualWindowCount
from app import db
from app.services.tcp_server import send_command_to_device
from datetime import datetime


@api_bp.route('/window/open/<int:device_id>', methods=['POST'])
@jwt_required()
def open_window(device_id):
    """远程开窗"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    device = Device.query.get(device_id)

    if not device:
        return jsonify({'code': 404, 'message': '设备不存在'}), 404

    if user.role != 'admin' and device.department_id != user.department_id:
        return jsonify({'code': 403, 'message': '无权限控制此设备'}), 403

    # 获取角度参数
    data = request.json
    angle = data.get('angle', device.auto_window_angle)

    if angle < 0 or angle > 180:
        return jsonify({'code': 400, 'message': '角度值无效（0-180°）'}), 400

    # 记录开窗操作
    operation = WindowOperation(
        device_id=device_id,
        operation_type='manual',
        trigger_condition=f'远程控制开窗（用户：{user.nickname}）',
        angle=angle,
        timestamp=datetime.utcnow()
    )
    db.session.add(operation)

    # 更新手动开窗计数（远程控制也计入手动开窗）
    manual_count = ManualWindowCount.query.filter_by(device_id=device_id).first()
    if not manual_count:
        manual_count = ManualWindowCount(
            device_id=device_id,
            count=1
        )
        db.session.add(manual_count)
    else:
        manual_count.count += 1

    db.session.commit()

    # 发送指令到设备端执行开窗操作
    success, command_id = send_command_to_device(device.device_id, {
        'type': 'set_angle',
        'angle': angle
    })

    return jsonify({
        'code': 200,
        'message': '开窗指令已下发' if success else '设备离线，指令已记录',
        'data': {
            'device_id': device_id,
            'angle': angle,
            'command_id': command_id,
            'timestamp': operation.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'manual_count': manual_count.count
        }
    })


@api_bp.route('/window/close/<int:device_id>', methods=['POST'])
@jwt_required()
def close_window(device_id):
    """远程关窗"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    device = Device.query.get(device_id)

    if not device:
        return jsonify({'code': 404, 'message': '设备不存在'}), 404

    if user.role != 'admin' and device.department_id != user.department_id:
        return jsonify({'code': 403, 'message': '无权限控制此设备'}), 403

    # 记录关窗操作
    operation = WindowOperation(
        device_id=device_id,
        operation_type='manual',
        trigger_condition=f'远程控制关窗（用户：{user.nickname}）',
        angle=0,
        timestamp=datetime.utcnow()
    )
    db.session.add(operation)
    db.session.commit()

    # 发送指令到设备端执行关窗操作
    success, command_id = send_command_to_device(device.device_id, {
        'type': 'set_angle',
        'angle': 0
    })

    return jsonify({
        'code': 200,
        'message': '关窗指令已下发' if success else '设备离线，指令已记录',
        'data': {
            'device_id': device_id,
            'angle': 0,
            'command_id': command_id,
            'timestamp': operation.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }
    })


@api_bp.route('/window/operations/<int:device_id>', methods=['GET'])
@jwt_required()
def get_window_operations(device_id):
    """获取开窗操作记录"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    device = Device.query.get(device_id)

    if not device:
        return jsonify({'code': 404, 'message': '设备不存在'}), 404

    if user.role != 'admin' and device.department_id != user.department_id:
        return jsonify({'code': 403, 'message': '无权限查看此设备操作记录'}), 403

    # 获取查询参数
    limit = int(request.args.get('limit', 20))

    # 获取操作记录
    operations = WindowOperation.query.filter_by(device_id=device_id).order_by(WindowOperation.timestamp.desc()).limit(
        limit).all()

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [operation.to_dict() for operation in operations]
    })


@api_bp.route('/window/manual_count/<int:device_id>', methods=['GET'])
@jwt_required()
def get_manual_count(device_id):
    """获取手动开窗次数"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    device = Device.query.get(device_id)

    if not device:
        return jsonify({'code': 404, 'message': '设备不存在'}), 404

    if user.role != 'admin' and device.department_id != user.department_id:
        return jsonify({'code': 403, 'message': '无权限查看'}), 403

    # 获取手动开窗计数
    manual_count = ManualWindowCount.query.filter_by(device_id=device_id).first()

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'device_id': device_id,
            'count': manual_count.count if manual_count else 0
        }
    })


@api_bp.route('/window/auto-history/<int:device_id>', methods=['GET'])
@jwt_required()
def get_auto_window_history(device_id):
    """获取自动开窗记录"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    device = Device.query.get(device_id)

    if not device:
        return jsonify({'code': 404, 'message': '设备不存在'}), 404

    if user.role != 'admin' and device.department_id != user.department_id:
        return jsonify({'code': 403, 'message': '无权限查看'}), 403

    # 获取查询参数
    limit = int(request.args.get('limit', 20))

    # 获取自动开窗记录
    operations = WindowOperation.query.filter_by(device_id=device_id, operation_type='auto').order_by(WindowOperation.timestamp.desc()).limit(
        limit).all()

    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [operation.to_dict() for operation in operations]
    })
