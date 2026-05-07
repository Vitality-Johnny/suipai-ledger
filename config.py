"""
随拍记账 · 配置文件
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'suipai-ledger-dev-key-2026')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'data', 'ledger.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # 上传文件（截图/拍照）存放路径
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'data', 'uploads')

    # OCR 配置
    OCR_LANG = 'ch'  # 中文识别
    OCR_USE_GPU = False

    # 截图临时目录
    SCREENSHOT_DIR = os.path.join(BASE_DIR, 'data', 'screenshots')

    DEFAULT_BUDGET = 3000  # 默认月预算
