from app import db
from datetime import datetime, timedelta

class Alert(db.Model):
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False, comment='设备ID')
    alert_type = db.Column(db.Enum('co_exceed', 'flame', 'temp_humidity_abnormal', 'prediction_based_action'), nullable=False, comment='报警类型：co_exceed-CO超标，flame-火焰，temp_humidity_abnormal-温湿度异常，prediction_based_action-预测驱动动作')
    message = db.Column(db.String(255), nullable=False, comment='报警信息')
    status = db.Column(db.Enum('unprocessed', 'viewed', 'processed', 'false_alarm'), default='unprocessed', comment='处理状态：unprocessed-未处理，viewed-已查看，processed-已处理，false_alarm-误报')
    timestamp = db.Column(db.DATETIME, nullable=False, comment='报警时间')
    processed_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), comment='处理人ID')
    processed_at = db.Column(db.DATETIME, comment='处理时间')
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    updated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        def format_time(dt):
            if dt:
                local_time = dt + timedelta(hours=8)
                return local_time.strftime('%Y-%m-%d %H:%M:%S')
            return None
        
        return {
            'id': self.id,
            'device_id': self.device_id,
            'device_name': self.device.name if self.device else None,
            'alert_type': self.alert_type,
            'message': self.message,
            'status': self.status,
            'timestamp': format_time(self.timestamp),
            'processed_by': self.processed_by,
            'processor_name': self.processor.nickname if self.processor else None,
            'processed_at': format_time(self.processed_at),
            'created_at': format_time(self.created_at),
            'updated_at': format_time(self.updated_at)
        }
