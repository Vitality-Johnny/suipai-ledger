"""
随拍记账 · OCR 识别 API（拍照/截图入账）
"""
import os
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from services.ocr import OCRService
from datetime import date

ocr_bp = Blueprint('ocr', __name__)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'bmp', 'webp'}


@ocr_bp.route('/recognize', methods=['POST'])
def recognize():
    """上传图片并 OCR 识别"""
    # 方式1: 上传文件
    if 'file' in request.files:
        file = request.files['file']
        if not file or not allowed_file(file.filename):
            return jsonify({'error': '不支持的文件格式'}), 400

        filename = secure_filename(f'ocr_{date.today().strftime("%Y%m%d_%H%M%S")}_{file.filename}')
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

    # 方式2: 传入 base64
    elif request.is_json and 'image_base64' in request.get_json():
        import base64
        data = request.get_json()
        img_data = base64.b64decode(data['image_base64'])
        filename = f'ocr_{date.today().strftime("%Y%m%d_%H%M%S")}_{data.get("filename", "capture.png")}'
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        with open(filepath, 'wb') as f:
            f.write(img_data)

    else:
        return jsonify({'error': '请上传图片或提供 base64 数据'}), 400

    # OCR 识别
    ocr = OCRService()
    result = ocr.recognize(filepath)

    # 智能解析金额和品名（支持多笔）
    items = ocr.parse_multi_result(result, filepath)

    return jsonify({
        'image_path': filepath,
        'raw_text': result,
        'items': items,
        'count': len(items),
    })


@ocr_bp.route('/confirm', methods=['POST'])
def confirm_entry():
    """确认 OCR 结果并入账"""
    data = request.get_json()
    if not data:
        return jsonify({'error': '请求体为空'}), 400

    # 直接调用 ledger 的创建接口
    from routes.ledger import create_entry
    # 构造请求
    class MockRequest:
        def __init__(self, d):
            self._json = d
        def get_json(self):
            return self._json

    req = MockRequest({
        'amount': data.get('amount'),
        'category_id': data.get('category_id', 8),
        'note': data.get('note', ''),
        'date': data.get('date', date.today().strftime('%Y-%m-%d')),
        'source': data.get('source', 'photo'),
        'image_path': data.get('image_path'),
    })

    # 临时把 request 对象换掉并调用
    import flask
    old_request = flask.request
    flask.request = req
    try:
        resp = create_entry()
        return resp
    finally:
        flask.request = old_request
