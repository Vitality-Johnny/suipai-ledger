"""
随拍记账 · 预算 API
"""
from flask import Blueprint, request, jsonify
from datetime import datetime
from models import db, Budget
from sqlalchemy import func
from models import Entry

budget_bp = Blueprint('budget', __name__)


@budget_bp.route('', methods=['GET'])
def get_budget():
    """获取当前月预算"""
    month = request.args.get('month', datetime.today().strftime('%Y-%m'))
    budget = Budget.query.filter_by(month=month).first()

    # 当月已支出
    spent = db.session.query(func.sum(Entry.amount)) \
        .filter(Entry.date.like(f'{month}-%')).scalar() or 0.0

    return jsonify({
        'month': month,
        'budget': round(budget.amount, 2) if budget else 3000.0,
        'spent': round(float(spent), 2),
        'remaining': round((budget.amount - float(spent)), 2) if budget else round(3000.0 - float(spent), 2),
    })


@budget_bp.route('', methods=['POST'])
def set_budget():
    """设置月度预算"""
    data = request.get_json()
    month = data.get('month', datetime.today().strftime('%Y-%m'))
    amount = data.get('amount')
    if not amount or amount <= 0:
        return jsonify({'error': '预算金额无效'}), 400

    budget = Budget.query.filter_by(month=month).first()
    if budget:
        budget.amount = float(amount)
    else:
        budget = Budget(month=month, amount=float(amount))
        db.session.add(budget)

    db.session.commit()
    return jsonify(budget.to_dict()), 201


@budget_bp.route('/history', methods=['GET'])
def budget_history():
    """历史预算列表"""
    budgets = Budget.query.order_by(Budget.month.desc()).limit(12).all()
    return jsonify([b.to_dict() for b in budgets])
