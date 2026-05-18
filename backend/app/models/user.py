from app import db
from datetime import datetime

import hashlib


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    account = db.Column(db.String(50), unique=True, comment='登录账号')
    password_hash = db.Column(db.String(255), comment='密码哈希')
    nickname = db.Column(db.String(50), nullable=False, comment='用户昵称')
    avatar_url = db.Column(db.String(255), comment='头像URL')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), comment='所属科室ID')
    role = db.Column(db.Enum('user', 'admin'), nullable=False, default='user',
                     comment='角色：user-普通用户，admin-管理员')
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    updated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 密码设置
    @property
    def password(self):
        raise AttributeError('password is not a readable attribute')

    @password.setter
    def password(self, password):
        # 使用简单的MD5哈希（仅用于测试，生产环境应使用更安全的方法）
        self.password_hash = hashlib.md5(password.encode()).hexdigest()

    # 密码验证
    def verify_password(self, password):
        # 验证密码
        return self.password_hash == hashlib.md5(password.encode()).hexdigest()

    # 关系
    alerts_processed = db.relationship('Alert', backref='processor', lazy=True, foreign_keys='Alert.processed_by')

    def to_dict(self):
        return {
            'id': self.id,
            'account': self.account,
            'nickname': self.nickname,
            'avatar_url': self.avatar_url,
            'department_id': self.department_id,
            'department_name': self.department.name if self.department else None,
            'role': self.role,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }