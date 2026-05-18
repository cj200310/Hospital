from app import db
from datetime import datetime

class Device(db.Model):
    __tablename__ = 'devices'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(50), nullable=False, unique=True, comment='设备编号')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), comment='所属科室ID')
    name = db.Column(db.String(100), nullable=False, comment='设备名称')
    ip_address = db.Column(db.String(50), comment='设备IP地址')
    port = db.Column(db.Integer, comment='设备端口')
    status = db.Column(db.Enum('online', 'offline'), default='offline', comment='设备状态：online-在线，offline-离线')
    auto_window_angle = db.Column(db.Integer, default=90, comment='自动开窗基准角度（0-180°）')
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    updated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    environment_data = db.relationship('EnvironmentData', backref='device', lazy=True)
    window_operations = db.relationship('WindowOperation', backref='device', lazy=True)
    alerts = db.relationship('Alert', backref='device', lazy=True)
    manual_window_count = db.relationship('ManualWindowCount', backref='device', lazy=True, uselist=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'department_id': self.department_id,
            'department_name': self.department.name if self.department else None,
            'name': self.name,
            'ip_address': self.ip_address,
            'port': self.port,
            'status': self.status,
            'auto_window_angle': self.auto_window_angle,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
