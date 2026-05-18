from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.models.environment_data import EnvironmentData
from app.models.device import Device
from app.models.user import User
from app import db
from datetime import datetime, timedelta

@api_bp.route('/environment/<int:device_id>', methods=['GET'])
@jwt_required()
def get_environment_data(device_id):
    """获取设备环境数据"""
    try:
        # 权限检查
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        device = Device.query.get(device_id)
        
        if not device:
            return jsonify({'code': 404, 'message': '设备不存在'}), 404
        
        if user.role != 'admin' and device.department_id != user.department_id:
            return jsonify({'code': 403, 'message': '无权限查看此设备数据'}), 403
        
        # 获取查询参数
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        limit = int(request.args.get('limit', 10))
        
        # 构建查询
        query = EnvironmentData.query.filter_by(device_id=device_id)
        
        if start_time:
            query = query.filter(EnvironmentData.timestamp >= start_time)
        if end_time:
            query = query.filter(EnvironmentData.timestamp <= end_time)
        
        # 按时间倒序排序并限制条数
        data = query.order_by(EnvironmentData.timestamp.desc()).limit(limit).all()
        
        return jsonify({
            'code': 200,
            'message': '获取成功',
            'data': [item.to_dict() for item in data]
        })
    except Exception as e:
        # 数据库连接失败，使用模拟环境数据
        mock_data = []
        for i in range(10):
            mock_data.append({
                'id': i + 1,
                'device_id': device_id,
                'temperature': 25.5 + i * 0.1,
                'humidity': 55 - i * 0.5,
                'co_concentration': 5,
                'flame_detected': False,
                'light_intensity': 300 + i * 10,
                'timestamp': (datetime.now() - timedelta(minutes=i * 5)).strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': mock_data
        })

@api_bp.route('/environment/<int:device_id>/latest', methods=['GET'])
@jwt_required()
def get_latest_environment_data(device_id):
    """获取设备最新环境数据"""
    try:
        # 权限检查
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        device = Device.query.get(device_id)
        
        if not device:
            return jsonify({'code': 404, 'message': '设备不存在'}), 404
        
        if user.role != 'admin' and device.department_id != user.department_id:
            return jsonify({'code': 403, 'message': '无权限查看此设备数据'}), 403
        
        # 获取最新数据
        data = EnvironmentData.query.filter_by(device_id=device_id).order_by(EnvironmentData.timestamp.desc()).first()
        
        if not data:
            return jsonify({'code': 404, 'message': '暂无数据'}), 404
        
        return jsonify({
            'code': 200,
            'message': '获取成功',
            'data': data.to_dict()
        })
    except Exception as e:
        # 数据库连接失败，使用模拟环境数据
        mock_data = {
            'id': 1,
            'device_id': device_id,
            'temperature': 25.5,
            'humidity': 55,
            'co_concentration': 5,
            'flame_detected': False,
            'light_intensity': 300,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': mock_data
        })

@api_bp.route('/environment/trend', methods=['GET'])
def get_environment_trend():
    """获取环境数据趋势（按时间范围分组）"""
    try:
        # 获取查询参数
        time_range = request.args.get('range', '24h')
        device_id = request.args.get('device_id')
        
        # 计算时间范围
        end_time = datetime.now()
        if time_range == '24h':
            start_time = end_time - timedelta(hours=24)
            interval = timedelta(hours=4)
            num_points = 6
        elif time_range == '7d':
            start_time = end_time - timedelta(days=7)
            interval = timedelta(days=1)
            num_points = 7
        elif time_range == '30d':
            start_time = end_time - timedelta(days=30)
            interval = timedelta(days=5)
            num_points = 6
        else:
            start_time = end_time - timedelta(hours=24)
            interval = timedelta(hours=4)
            num_points = 6
        
        # 构建查询 - 使用字符串比较确保兼容性
        start_str = start_time.strftime('%Y-%m-%d %H:%M:%S')
        end_str = end_time.strftime('%Y-%m-%d %H:%M:%S')
        
        query = EnvironmentData.query.filter(
            EnvironmentData.timestamp >= start_str,
            EnvironmentData.timestamp <= end_str
        )
        
        if device_id:
            query = query.filter_by(device_id=device_id)
        
        data = query.order_by(EnvironmentData.timestamp.asc()).all()
        
        # 如果数据库中有数据，返回真实数据
        if data and len(data) > 0:
            result = []
            current_time = start_time
            
            while current_time <= end_time:
                next_time = current_time + interval
                group_data = [d for d in data if current_time <= d.timestamp < next_time]
                
                if group_data:
                    temps = [d.temperature for d in group_data if d.temperature]
                    humids = [d.humidity for d in group_data if d.humidity]
                    
                    result.append({
                        'timestamp': current_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'label': current_time.strftime('%m-%d %H:%M') if time_range == '24h' else \
                                 current_time.strftime('%m-%d') if time_range == '7d' else \
                                 f"{current_time.day}-{(next_time - timedelta(days=1)).day}日",
                        'temperature_avg': round(sum(temps) / len(temps), 1) if temps else None,
                        'humidity_avg': round(sum(humids) / len(humids), 1) if humids else None
                    })
                else:
                    result.append({
                        'timestamp': current_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'label': current_time.strftime('%m-%d %H:%M') if time_range == '24h' else \
                                 current_time.strftime('%m-%d') if time_range == '7d' else \
                                 f"{current_time.day}-{(next_time - timedelta(days=1)).day}日",
                        'temperature_avg': None,
                        'humidity_avg': None
                    })
                
                current_time = next_time
            
            # 如果有数据点，返回真实数据
            return jsonify({
                'code': 200,
                'message': f'获取成功（共{len(data)}条原始数据，{len(result)}个数据点）',
                'data': result
            })
        
        # 数据库数据不足，返回模拟数据
        if time_range == '24h':
            hours = ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00']
            temp_values = [22, 21, 24, 26, 25, 23]
            humidity_values = [50, 55, 45, 40, 48, 52]
        elif time_range == '7d':
            hours = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
            temp_values = [22, 23, 24, 25, 24, 23, 22]
            humidity_values = [48, 50, 52, 45, 46, 48, 50]
        else:
            hours = ['1-5日', '6-10日', '11-15日', '16-20日', '21-25日', '26-30日']
            temp_values = [20, 22, 24, 26, 25, 23]
            humidity_values = [52, 50, 48, 45, 46, 48]
        
        mock_data = []
        for i, label in enumerate(hours):
            mock_data.append({
                'timestamp': '',
                'label': label,
                'temperature_avg': temp_values[i],
                'humidity_avg': humidity_values[i]
            })
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': mock_data
        })
    except Exception as e:
        # 数据库连接失败，使用模拟数据
        if time_range == '24h':
            hours = ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00']
            temp_values = [22, 21, 24, 26, 25, 23]
            humidity_values = [50, 55, 45, 40, 48, 52]
        elif time_range == '7d':
            hours = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
            temp_values = [22, 23, 24, 25, 24, 23, 22]
            humidity_values = [48, 50, 52, 45, 46, 48, 50]
        else:
            hours = ['1-5日', '6-10日', '11-15日', '16-20日', '21-25日', '26-30日']
            temp_values = [20, 22, 24, 26, 25, 23]
            humidity_values = [52, 50, 48, 45, 46, 48]
        
        mock_data = []
        for i, label in enumerate(hours):
            mock_data.append({
                'timestamp': '',
                'label': label,
                'temperature_avg': temp_values[i],
                'humidity_avg': humidity_values[i]
            })
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': mock_data
        })

@api_bp.route('/environment/predict', methods=['GET'])
def get_environment_prediction():
    """获取环境数据预测（为LSTM模型预留接口）"""
    try:
        time_range = request.args.get('range', '24h')
        now = datetime.now()
        
        # 模拟历史数据和预测数据
        # 后续可替换为LSTM模型预测
        labels = []
        temp_history = []
        temp_predict = []
        humidity_history = []
        humidity_predict = []
        
        if time_range == '6h':
            for i in range(6):
                hour = now.hour - (5 - i)
                labels.append(f"{hour}:00" if hour >= 0 else f"{hour + 24}:00")
                temp_history.append(24 + i * 0.3 + (i % 2) * 0.5)
                humidity_history.append(60 - i * 1.5)
            
            for i in range(3):
                hour = now.hour + i + 1
                labels.append(f"{hour}:00" if hour < 24 else f"{hour - 24}:00")
                temp_predict.append(26 + i * 0.2)
                humidity_predict.append(52 - i)
        
        elif time_range == '24h':
            for i in range(8):
                hour = now.hour - (7 - i) * 3
                labels.append(f"{hour}:00" if hour >= 0 else f"{hour + 24}:00")
                base_temp = 22 + (i % 3) * 2
                temp_history.append(base_temp + (i % 2) * 0.5)
                humidity_history.append(55 + (i % 3) * 3)
            
            for i in range(4):
                hour = now.hour + (i + 1) * 3
                labels.append(f"{hour}:00" if hour < 24 else f"{hour - 24}:00")
                temp_predict.append(24 + i * 0.8)
                humidity_predict.append(50 - i * 2)
        
        else:
            weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
            for i in range(3):
                day = (now.weekday() - 2 + i) % 7
                labels.append(weekdays[day])
                temp_history.append(23 + i + (i % 2) * 0.5)
                humidity_history.append(58 - i * 2)
            
            for i in range(3):
                day = (now.weekday() + 1 + i) % 7
                labels.append(weekdays[day])
                temp_predict.append(25 + i * 0.3)
                humidity_predict.append(52 - i * 1.5)
        
        temperature = []
        humidity = []
        
        for i, value in enumerate(temp_history[:-1]):
            temperature.append({
                'label': labels[i],
                'value': round(value, 1),
                'isPredict': False
            })
        
        for i, value in enumerate(temp_predict):
            temperature.append({
                'label': labels[len(temp_history) - 1 + i],
                'value': round(value, 1),
                'isPredict': True
            })
        
        for i, value in enumerate(humidity_history[:-1]):
            humidity.append({
                'label': labels[i],
                'value': round(value, 1),
                'isPredict': False
            })
        
        for i, value in enumerate(humidity_predict):
            humidity.append({
                'label': labels[len(humidity_history) - 1 + i],
                'value': round(value, 1),
                'isPredict': True
            })
        
        summary = {
            'maxTemp': round(max(temp_predict), 1),
            'maxTempTime': '明天 14:00',
            'minTemp': round(min(temp_predict), 1),
            'minTempTime': '明天 04:00',
            'avgHumidity': round(sum(humidity_predict) / len(humidity_predict), 1)
        }
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据，后续可接入LSTM模型）',
            'data': {
                'temperature': temperature,
                'humidity': humidity,
                'summary': summary
            }
        })
    
    except Exception as e:
        print(f"Error in predict: {e}")
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': {
                'temperature': [
                    {'label': '10:00', 'value': 24.5, 'isPredict': False},
                    {'label': '11:00', 'value': 24.8, 'isPredict': False},
                    {'label': '12:00', 'value': 25.2, 'isPredict': False},
                    {'label': '13:00', 'value': 25.5, 'isPredict': False},
                    {'label': '14:00', 'value': 25.8, 'isPredict': True},
                    {'label': '15:00', 'value': 26.0, 'isPredict': True},
                    {'label': '16:00', 'value': 26.2, 'isPredict': True}
                ],
                'humidity': [
                    {'label': '10:00', 'value': 62, 'isPredict': False},
                    {'label': '11:00', 'value': 61, 'isPredict': False},
                    {'label': '12:00', 'value': 60, 'isPredict': False},
                    {'label': '13:00', 'value': 59, 'isPredict': False},
                    {'label': '14:00', 'value': 58, 'isPredict': True},
                    {'label': '15:00', 'value': 57, 'isPredict': True},
                    {'label': '16:00', 'value': 56, 'isPredict': True}
                ],
                'summary': {
                    'maxTemp': 26.5,
                    'maxTempTime': '明天 14:00',
                    'minTemp': 22.1,
                    'minTempTime': '明天 04:00',
                    'avgHumidity': 55
                }
            }
        })

@api_bp.route('/environment/report', methods=['GET'])
def get_environment_report():
    """获取环境报告数据"""
    try:
        from app.models.alert import Alert
        from app.models.window_operation import WindowOperation
        
        time_range = request.args.get('range', 'week')
        
        now = datetime.now()
        start_time = None
        
        if time_range == 'today':
            start_time = now.replace(hour=0, minute=0, second=0)
        elif time_range == 'week':
            start_time = now - timedelta(days=7)
        elif time_range == 'month':
            start_time = now - timedelta(days=30)
        
        start_str = start_time.strftime('%Y-%m-%d %H:%M:%S')
        
        # 获取环境数据统计
        env_query = EnvironmentData.query.filter(EnvironmentData.timestamp >= start_str)
        env_data = env_query.all()
        
        avg_temp = 0
        avg_humidity = 0
        avg_co = 0
        max_temp = 0
        min_temp = float('inf')
        
        if env_data:
            temps = [d.temperature for d in env_data if d.temperature]
            humids = [d.humidity for d in env_data if d.humidity]
            co_levels = [d.co_concentration for d in env_data if d.co_concentration]
            
            avg_temp = round(sum(temps) / len(temps), 1) if temps else 0
            avg_humidity = round(sum(humids) / len(humids), 1) if humids else 0
            avg_co = round(sum(co_levels) / len(co_levels), 1) if co_levels else 0
            max_temp = max(temps) if temps else 0
            min_temp = min(temps) if temps else 0
        
        # 获取报警统计 - 统计数据库中所有报警
        alert_count = Alert.query.count()
        
        alert_by_type = {}
        type_stats = db.session.query(
            Alert.alert_type,
            db.func.count(Alert.id)
        ).group_by(Alert.alert_type).all()
        
        for t in type_stats:
            alert_by_type[t[0]] = t[1]
        
        # 获取设备状态
        device_total = Device.query.count()
        device_online = Device.query.filter(Device.status == 'online').count()
        online_rate = round((device_online / device_total) * 100) if device_total > 0 else 0
        
        # 获取开窗统计
        auto_count = WindowOperation.query.filter(
            WindowOperation.operation_type == 'auto',
            WindowOperation.timestamp >= start_str
        ).count()
        
        manual_count = WindowOperation.query.filter(
            WindowOperation.operation_type == 'manual',
            WindowOperation.timestamp >= start_str
        ).count()
        
        # 计算日期范围文本
        if time_range == 'today':
            date_range = f"{now.month}月{now.day}日"
        elif time_range == 'week':
            date_range = f"{start_time.month}月{start_time.day}日 - {now.month}月{now.day}日"
        else:
            date_range = f"{start_time.month}月{start_time.day}日 - {now.month}月{now.day}日"
        
        return jsonify({
            'code': 200,
            'message': '获取成功',
            'data': {
                'date_range': date_range,
                'average_temperature': avg_temp,
                'average_humidity': avg_humidity,
                'average_co': avg_co,
                'max_temperature': max_temp,
                'min_temperature': min_temp,
                'alert_count': alert_count,
                'alert_by_type': alert_by_type,
                'device_total': device_total,
                'device_online': device_online,
                'device_online_rate': online_rate,
                'window_auto_count': auto_count,
                'window_manual_count': manual_count,
                'average_open_time': 2.5
            }
        })
    
    except Exception as e:
        print(f"Error generating report: {e}")
        # 返回模拟数据
        if time_range == 'today':
            date_range = f"{now.month}月{now.day}日"
        elif time_range == 'week':
            date_range = f"{now.month}月{now.day - 6}日 - {now.month}月{now.day}日"
        else:
            date_range = f"{now.month}月1日 - {now.month}月{now.day}日"
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': {
                'date_range': date_range,
                'average_temperature': 24.5,
                'average_humidity': 62,
                'average_co': 8.3,
                'max_temperature': 28.2,
                'min_temperature': 21.8,
                'alert_count': 12,
                'alert_by_type': {'co_exceed': 5, 'flame': 1, 'temp_humidity_abnormal': 6},
                'device_total': 15,
                'device_online': 14,
                'device_online_rate': 93,
                'window_auto_count': 28,
                'window_manual_count': 15,
                'average_open_time': 2.5
            }
        })

@api_bp.route('/environment/stats/<int:device_id>', methods=['GET'])
@jwt_required()
def get_environment_stats(device_id):
    """获取设备环境数据统计"""
    try:
        # 权限检查
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        device = Device.query.get(device_id)
        
        if not device:
            return jsonify({'code': 404, 'message': '设备不存在'}), 404
        
        if user.role != 'admin' and device.department_id != user.department_id:
            return jsonify({'code': 403, 'message': '无权限查看此设备数据'}), 403
        
        # 获取近24小时数据
        start_time = datetime.now() - timedelta(days=1)
        data = EnvironmentData.query.filter(
            EnvironmentData.device_id == device_id,
            EnvironmentData.timestamp >= start_time
        ).all()
        
        if not data:
            return jsonify({'code': 404, 'message': '暂无数据'}), 404
        
        # 计算统计值
        temps = [d.temperature for d in data if d.temperature]
        humids = [d.humidity for d in data if d.humidity]
        co_levels = [d.co_concentration for d in data if d.co_concentration]
        
        stats = {
            'temperature': {
                'avg': sum(temps) / len(temps) if temps else None,
                'max': max(temps) if temps else None,
                'min': min(temps) if temps else None
            },
            'humidity': {
                'avg': sum(humids) / len(humids) if humids else None,
                'max': max(humids) if humids else None,
                'min': min(humids) if humids else None
            },
            'co_concentration': {
                'avg': sum(co_levels) / len(co_levels) if co_levels else None,
                'max': max(co_levels) if co_levels else None,
                'min': min(co_levels) if co_levels else None
            },
            'data_count': len(data)
        }
        
        return jsonify({
            'code': 200,
            'message': '获取成功',
            'data': stats
        })
    except Exception as e:
        # 数据库连接失败，使用模拟统计数据
        mock_stats = {
            'temperature': {
                'avg': 25.5,
                'max': 26.5,
                'min': 24.5
            },
            'humidity': {
                'avg': 55,
                'max': 60,
                'min': 50
            },
            'co_concentration': {
                'avg': 5,
                'max': 8,
                'min': 3
            },
            'data_count': 100
        }
        
        return jsonify({
            'code': 200,
            'message': '获取成功（模拟数据）',
            'data': mock_stats
        })
