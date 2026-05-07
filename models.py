"""
随拍记账 · 数据库模型
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Entry(db.Model):
    """账目记录"""
    __tablename__ = 'entries'

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)       # 金额（正数=支出）
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    note = db.Column(db.String(200), default='')        # 备注
    date = db.Column(db.Date, nullable=False)           # 消费日期
    source = db.Column(db.String(20), default='manual') # manual / photo / screenshot
    image_path = db.Column(db.String(300))              # OCR 原图路径
    created_at = db.Column(db.DateTime, default=datetime.now)

    category = db.relationship('Category', backref='entries')

    def to_dict(self):
        return {
            'id': self.id,
            'amount': self.amount,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'category_icon': self.category.icon if self.category else None,
            'note': self.note,
            'date': self.date.strftime('%Y-%m-%d'),
            'source': self.source,
            'image_path': self.image_path,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M'),
        }


class Category(db.Model):
    """消费分类"""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    icon = db.Column(db.String(10), default='📦')
    color = db.Column(db.String(7), default='#616161')

    @staticmethod
    def seed_defaults():
        """初始化默认分类"""
        defaults = [
            {'name': '餐饮',    'icon': '🍜', 'color': '#e65100'},
            {'name': '交通',    'icon': '🚌', 'color': '#1565c0'},
            {'name': '购物',    'icon': '🛒', 'color': '#7b1fa2'},
            {'name': '娱乐',    'icon': '🎮', 'color': '#2e7d32'},
            {'name': '学习',    'icon': '📚', 'color': '#00695c'},
            {'name': '医疗',    'icon': '🏥', 'color': '#c62828'},
            {'name': '通讯',    'icon': '📱', 'color': '#37474f'},
            {'name': '其他',    'icon': '📦', 'color': '#616161'},
        ]
        for data in defaults:
            if not Category.query.filter_by(name=data['name']).first():
                db.session.add(Category(**data))
        db.session.commit()

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'icon': self.icon,
            'color': self.color,
        }


class Budget(db.Model):
    """月度预算"""
    __tablename__ = 'budgets'

    id = db.Column(db.Integer, primary_key=True)
    month = db.Column(db.String(7), nullable=False, unique=True)  # '2026-05'
    amount = db.Column(db.Float, nullable=False)  # 预算金额

    def to_dict(self):
        return {
            'id': self.id,
            'month': self.month,
            'amount': self.amount,
        }
