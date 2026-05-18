from app import db
from datetime import datetime

class ManualWindowCount(db.Model):
    __tablename__ = 'manual_window_counts'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False, comment='设备ID')
    count = db.Column(db.Integer, default=0, comment='手动开窗次数')
    last_updated = db.Column(db.DATETIME, default=datetime.utcnow, onupdate=datetime.utcnow, comment='最后更新时间')
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'device_name': self.device.name if self.device else None,
            'count': self.count,
            'last_updated': self.last_updated.strftime('%Y-%m-%d %H:%M:%S') if self.last_updated else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
