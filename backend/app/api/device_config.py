from flask import jsonify
from app.api import api_bp
from app.models.system_config import SystemConfig


@api_bp.route('/device/config/thresholds', methods=['GET'])
def get_device_thresholds():
    """设备端获取报警阈值配置（无需认证）"""
    thresholds = {
        'temp_min': 8.0,
        'temp_max': 38.0,
        'humidity_min': 5.0,
        'humidity_max': 60.0,
        'co_threshold': 10.0,
        'auto_window_angle': 45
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

        co_threshold_config = SystemConfig.query.filter_by(config_key='co_threshold').first()
        if co_threshold_config:
            thresholds['co_threshold'] = float(co_threshold_config.config_value)

        auto_window_angle_config = SystemConfig.query.filter_by(config_key='auto_window_angle').first()
        if auto_window_angle_config:
            thresholds['auto_window_angle'] = int(auto_window_angle_config.config_value)

    except Exception as e:
        print(f'获取阈值配置失败: {e}')

    return jsonify({
        'code': 200,
        'message': 'success',
        'data': thresholds
    })