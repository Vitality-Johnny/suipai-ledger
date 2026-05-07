"""
随拍记账 · 统计 API
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
from sqlalchemy import func
from models import db, Entry

stats_bp = Blueprint('stats', __name__)


@stats_bp.route('/summary', methods=['GET'])
def summary():
    """获取概览统计"""
    today = datetime.today().date()

    # 本周起止（周一~周日）
    weekday = today.weekday()
    week_start = today - timedelta(days=weekday)
    week_end = week_start + timedelta(days=6)

    # 本月起止
    month_start = today.replace(day=1)
    if today.month == 12:
        month_end = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        month_end = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

    def total_between(start, end):
        result = db.session.query(func.sum(Entry.amount)) \
            .filter(Entry.date >= start, Entry.date <= end).scalar()
        return round(result, 2) if result else 0.0

    def count_between(start, end):
        return Entry.query.filter(Entry.date >= start, Entry.date <= end).count()

    # 今日
    today_total = total_between(today, today)
    today_count = count_between(today, today)

    # 本周
    week_total = total_between(week_start, week_end)
    week_count = count_between(week_start, week_end)

    # 本月
    month_total = total_between(month_start, month_end)
    month_count = count_between(month_start, month_end)

    # 按分类汇总（本月）
    category_breakdown = db.session.query(
        Entry.category_id,
        func.sum(Entry.amount).label('total'),
        func.count(Entry.id).label('count'),
    ).filter(Entry.date >= month_start, Entry.date <= month_end) \
     .group_by(Entry.category_id).all()

    breakdown = []
    for cat_id, total, count in category_breakdown:
        cat = Entry.category
        breakdown.append({
            'category_id': cat_id,
            'total': round(total, 2),
            'count': count,
        })

    return jsonify({
        'today': {'total': today_total, 'count': today_count},
        'week': {'total': week_total, 'count': week_count},
        'month': {'total': month_total, 'count': month_count},
        'breakdown': breakdown,
    })


@stats_bp.route('/daily', methods=['GET'])
def daily_trend():
    """每日消费趋势（最近30天）"""
    today = datetime.today().date()
    start = today - timedelta(days=30)

    rows = db.session.query(
        Entry.date,
        func.sum(Entry.amount).label('total'),
        func.count(Entry.id).label('count'),
    ).filter(Entry.date >= start, Entry.date <= today) \
     .group_by(Entry.date) \
     .order_by(Entry.date).all()

    data = [{'date': r.date.strftime('%Y-%m-%d'), 'total': round(r.total, 2), 'count': r.count} for r in rows]
    return jsonify(data)


@stats_bp.route('/by-category', methods=['GET'])
def by_category():
    """本月各分类消费占比"""
    today = datetime.today().date()
    month_start = today.replace(day=1)

    rows = db.session.query(
        Entry.category_id,
        func.sum(Entry.amount).label('total'),
        func.count(Entry.id).label('count'),
    ).filter(Entry.date >= month_start, Entry.date <= today) \
     .group_by(Entry.category_id).all()

    result = []
    for cat_id, total, count in rows:
        cat = db.session.query(Entry.category).filter(Entry.category.id == cat_id).first()
        icon = ''
        name = f'分类{cat_id}'
        color = '#666'
        if cat:
            icon = cat.icon if hasattr(cat, 'icon') else ''
            name = cat.name
            color = cat.color if hasattr(cat, 'color') else '#666'
        result.append({
            'category_id': cat_id,
            'name': name,
            'icon': icon,
            'color': color,
            'total': round(total, 2),
            'count': count,
        })

    total_spent = sum(r['total'] for r in result)
    for r in result:
        r['percentage'] = round(r['total'] / total_spent * 100, 1) if total_spent > 0 else 0

    return jsonify(result)
