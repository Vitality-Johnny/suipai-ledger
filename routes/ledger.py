"""
随拍记账 · 账目 CRUD API
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, date
from models import db, Entry, Category

ledger_bp = Blueprint('ledger', __name__)


@ledger_bp.route('', methods=['GET'])
def list_entries():
    """获取账目列表，支持筛选和分页"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    category_id = request.args.get('category_id', type=int)
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    search = request.args.get('q', '')

    query = Entry.query

    if category_id:
        query = query.filter(Entry.category_id == category_id)
    if date_from:
        query = query.filter(Entry.date >= datetime.strptime(date_from, '%Y-%m-%d').date())
    if date_to:
        query = query.filter(Entry.date <= datetime.strptime(date_to, '%Y-%m-%d').date())
    if search:
        query = query.filter(Entry.note.contains(search))

    query = query.order_by(Entry.date.desc(), Entry.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'entries': [e.to_dict() for e in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
    })


@ledger_bp.route('/<int:entry_id>', methods=['GET'])
def get_entry(entry_id):
    """获取单条账目"""
    entry = Entry.query.get_or_404(entry_id)
    return jsonify(entry.to_dict())


@ledger_bp.route('', methods=['POST'])
def create_entry():
    """新增账目"""
    data = request.get_json()
    if not data:
        return jsonify({'error': '请求体为空'}), 400

    amount = data.get('amount')
    if amount is None or amount <= 0:
        return jsonify({'error': '金额无效'}), 400

    entry = Entry(
        amount=float(amount),
        category_id=data.get('category_id', 8),  # 默认"其他"
        note=data.get('note', ''),
        date=datetime.strptime(data.get('date', date.today().strftime('%Y-%m-%d')), '%Y-%m-%d').date(),
        source=data.get('source', 'manual'),
        image_path=data.get('image_path'),
    )
    db.session.add(entry)
    db.session.commit()
    return jsonify(entry.to_dict()), 201


@ledger_bp.route('/<int:entry_id>', methods=['PUT'])
def update_entry(entry_id):
    """修改账目"""
    entry = Entry.query.get_or_404(entry_id)
    data = request.get_json()

    if 'amount' in data:
        entry.amount = float(data['amount'])
    if 'category_id' in data:
        entry.category_id = data['category_id']
    if 'note' in data:
        entry.note = data['note']
    if 'date' in data:
        entry.date = datetime.strptime(data['date'], '%Y-%m-%d').date()

    db.session.commit()
    return jsonify(entry.to_dict())


@ledger_bp.route('/<int:entry_id>', methods=['DELETE'])
def delete_entry(entry_id):
    """删除账目"""
    entry = Entry.query.get_or_404(entry_id)
    db.session.delete(entry)
    db.session.commit()
    return jsonify({'message': '已删除'}), 200


@ledger_bp.route('/categories', methods=['GET'])
def list_categories():
    """获取所有分类"""
    categories = Category.query.all()
    return jsonify([c.to_dict() for c in categories])
