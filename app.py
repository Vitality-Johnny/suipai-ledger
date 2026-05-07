"""
随拍记账 · Flask 应用工厂
"""
import os
from flask import Flask, render_template
from config import Config
from models import db, Category


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 初始化目录
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['SCREENSHOT_DIR'], exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'), exist_ok=True)

    # 数据库
    db.init_app(app)
    with app.app_context():
        db.create_all()
        Category.seed_defaults()

    # 注册蓝图
    from routes.ledger import ledger_bp
    from routes.stats import stats_bp
    from routes.budget import budget_bp
    from routes.ocr import ocr_bp

    app.register_blueprint(ledger_bp, url_prefix='/api/entries')
    app.register_blueprint(stats_bp, url_prefix='/api/stats')
    app.register_blueprint(budget_bp, url_prefix='/api/budget')
    app.register_blueprint(ocr_bp, url_prefix='/api/ocr')

    # 前端 SPA
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        if path and os.path.exists(os.path.join(app.root_path, 'templates', path)):
            return app.send_static_file(path)
        return render_template('index.html')

    return app
