from app.models.system_config import SystemConfig
from app.models.device import Device
from app.models.window_operation import WindowOperation
from app.models.alert import Alert
from app.services.tcp_server import send_command_to_device
from app.services.lstm_model import LSTMEnvironmentPredictor
from app.models.environment_data import EnvironmentData
from app import db
from datetime import datetime, timedelta
import logging

logger = logging.getLogger('predictive_control')

class PredictiveWindowController:
    def __init__(self):
        self.predictor = LSTMEnvironmentPredictor()
    
    def get_thresholds(self):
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
                logger.info(f'读取温度最小值阈值: {thresholds["temp_min"]}°C')
            
            temp_max_config = SystemConfig.query.filter_by(config_key='temp_max').first()
            if temp_max_config:
                thresholds['temp_max'] = float(temp_max_config.config_value)
                logger.info(f'读取温度最大值阈值: {thresholds["temp_max"]}°C')
            
            humidity_min_config = SystemConfig.query.filter_by(config_key='humidity_min').first()
            if humidity_min_config:
                thresholds['humidity_min'] = float(humidity_min_config.config_value)
                logger.info(f'读取湿度最小值阈值: {thresholds["humidity_min"]}%')
            
            humidity_max_config = SystemConfig.query.filter_by(config_key='humidity_max').first()
            if humidity_max_config:
                thresholds['humidity_max'] = float(humidity_max_config.config_value)
                logger.info(f'读取湿度最大值阈值: {thresholds["humidity_max"]}%')
        except Exception as e:
            logger.error(f'获取阈值配置失败: {e}')
        
        return thresholds
    
    def get_prediction_config(self):
        """获取预测自动开窗配置"""
        config = {
            'enabled': False,
            'angle': 45,
            'hours': 24
        }

        try:
            enabled_config = SystemConfig.query.filter_by(config_key='auto_window_prediction_enabled').first()
            if enabled_config:
                config_value = str(enabled_config.config_value).lower()
                config['enabled'] = config_value == 'true'
                logger.info(f'预测自动开窗功能: {"启用" if config["enabled"] else "禁用"}')
            
            angle_config = SystemConfig.query.filter_by(config_key='auto_window_prediction_angle').first()
            if angle_config:
                config['angle'] = int(angle_config.config_value)
                logger.info(f'预测自动开窗角度: {config["angle"]}°')
            
            hours_config = SystemConfig.query.filter_by(config_key='auto_window_prediction_hours').first()
            if hours_config:
                config['hours'] = int(hours_config.config_value)
                logger.info(f'预测时间范围: {config["hours"]}小时')
        except Exception as e:
            logger.error(f'获取预测配置失败: {e}')
        
        return config
    
    def check_prediction_and_control(self, device_id=None):
        """检查预测数据并执行自动开窗控制"""
        logger.info('========== 开始预测控制检查 ==========')
        
        if not self.predictor.is_model_trained():
            logger.info('❌ LSTM模型未训练，跳过预测控制')
            return {'status': 'skipped', 'reason': '模型未训练'}
        
        prediction_config = self.get_prediction_config()
        if not prediction_config['enabled']:
            logger.info('❌ 预测自动开窗功能未启用')
            return {'status': 'skipped', 'reason': '预测自动开窗功能未启用'}
        
        thresholds = self.get_thresholds()
        results = []
        
        if device_id:
            devices = [Device.query.get(device_id)]
        else:
            devices = Device.query.filter(Device.status == 'online').all()
        
        logger.info(f'找到 {len(devices)} 个在线设备')
        
        for device in devices:
            if not device:
                continue
            
            try:
                logger.info(f'处理设备: {device.device_id} - {device.name}')
                
                recent_data = EnvironmentData.query.filter_by(
                    device_id=device.id
                ).order_by(EnvironmentData.timestamp.desc()).limit(24).all()
                
                if len(recent_data) < 24:
                    logger.info(f'❌ 设备 {device.device_id} 历史数据不足24条(当前{len(recent_data)}条)，跳过预测')
                    continue
                
                logger.info(f'✅ 设备 {device.device_id} 有足够历史数据({len(recent_data)}条)')
                
                temp_data = [d.temperature or 0 for d in recent_data]
                humi_data = [d.humidity or 0 for d in recent_data]
                
                logger.info(f'最近温度范围: {min(temp_data):.1f}~{max(temp_data):.1f}°C')
                logger.info(f'最近湿度范围: {min(humi_data):.1f}~{max(humi_data):.1f}%')
                
                prediction = self.predictor.predict(temp_data, humi_data, steps=24)
                
                need_action = False
                action_reason = []
                max_predicted_temp = max(prediction['temperature'])
                min_predicted_temp = min(prediction['temperature'])
                max_predicted_humi = max(prediction['humidity'])
                min_predicted_humi = min(prediction['humidity'])
                
                logger.info(f'预测温度范围: {min_predicted_temp:.1f}~{max_predicted_temp:.1f}°C (阈值: {thresholds["temp_min"]}~{thresholds["temp_max"]}°C)')
                logger.info(f'预测湿度范围: {min_predicted_humi:.1f}~{max_predicted_humi:.1f}% (阈值: {thresholds["humidity_min"]}~{thresholds["humidity_max"]}%)')
                
                if max_predicted_temp > thresholds['temp_max']:
                    need_action = True
                    action_reason.append(f'预测最高温度 {max_predicted_temp:.1f}°C 超过阈值 {thresholds["temp_max"]}°C')
                    logger.info(f'⚠️ 预测最高温度超过阈值')
                
                if min_predicted_temp < thresholds['temp_min']:
                    need_action = True
                    action_reason.append(f'预测最低温度 {min_predicted_temp:.1f}°C 低于阈值 {thresholds["temp_min"]}°C')
                    logger.info(f'⚠️ 预测最低温度低于阈值')
                
                if max_predicted_humi > thresholds['humidity_max']:
                    need_action = True
                    action_reason.append(f'预测最高湿度 {max_predicted_humi:.1f}% 超过阈值 {thresholds["humidity_max"]}%')
                    logger.info(f'⚠️ 预测最高湿度超过阈值')
                
                if min_predicted_humi < thresholds['humidity_min']:
                    need_action = True
                    action_reason.append(f'预测最低湿度 {min_predicted_humi:.1f}% 低于阈值 {thresholds["humidity_min"]}%')
                    logger.info(f'⚠️ 预测最低湿度低于阈值')
                
                if need_action:
                    logger.info(f'✅ 需要执行自动开窗操作')
                    result = self.execute_auto_window(device, action_reason)
                    results.append(result)
                else:
                    logger.info(f'ℹ️ 预测值在正常范围内，无需操作')
                    results.append({
                        'device_id': device.device_id,
                        'device_name': device.name,
                        'status': 'no_action',
                        'reason': '预测值在正常范围内',
                        'predicted_max_temp': max_predicted_temp,
                        'predicted_min_temp': min_predicted_temp,
                        'predicted_max_humi': max_predicted_humi,
                        'predicted_min_humi': min_predicted_humi
                    })
            
            except Exception as e:
                logger.error(f'❌ 处理设备 {device.device_id} 预测控制失败: {e}', exc_info=True)
                results.append({
                    'device_id': device.device_id,
                    'device_name': device.name,
                    'status': 'error',
                    'reason': str(e)
                })
        
        logger.info('========== 预测控制检查完成 ==========')
        return results
    
    def execute_auto_window(self, device, reasons):
        """执行自动开窗操作"""
        prediction_config = self.get_prediction_config()
        angle = prediction_config.get('angle', 45)
        reason_str = '; '.join(reasons)
        
        trigger_content = f'预测驱动自动开窗: {reason_str}'
        if len(trigger_content) > 255:
            trigger_content = trigger_content[:252] + '...'
        
        operation = WindowOperation(
            device_id=device.id,
            operation_type='auto',
            trigger_condition=trigger_content,
            angle=angle,
            timestamp=datetime.utcnow()
        )
        db.session.add(operation)
        
        message_content = f'预测到环境异常，自动开窗 {angle}°: {reason_str}'
        if len(message_content) > 255:
            message_content = message_content[:252] + '...'
        
        alert = Alert(
            device_id=device.id,
            alert_type='prediction_based_action',
            message=message_content,
            timestamp=datetime.utcnow()
        )
        db.session.add(alert)
        
        db.session.commit()
        
        success, command_id = send_command_to_device(device.device_id, {
            'type': 'prediction_alert',
            'angle': angle,
            'reason': reason_str
        })
        
        logger.info(f'✅ 预测驱动预警已发送: 设备={device.device_id}, 角度={angle}°, 原因={reason_str}')
        
        return {
            'device_id': device.device_id,
            'device_name': device.name,
            'status': 'success' if success else 'queued',
            'action': 'prediction_alert',
            'angle': angle,
            'reason': reason_str,
            'command_id': command_id,
            'timestamp': operation.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def predict_and_control_single_device(self, device_id):
        """对单个设备执行预测控制"""
        device = Device.query.get(device_id)
        if not device:
            return {'status': 'error', 'reason': '设备不存在'}
        
        return self.check_prediction_and_control(device_id)[0] if device else None