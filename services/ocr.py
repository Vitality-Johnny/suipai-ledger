"""
随拍记账 · OCR 文字识别服务

识别方式（按优先级）：
1. 百度 OCR API — 免费 500次/天，最快最准（推荐）
   - 去 https://console.bce.baidu.com/ 创建"文字识别"应用
   - 免费领取资源包，获取 API Key + Secret Key
   - 在下方 BaiduOCRCredentials 填入
2. PaddleOCR — 本地离线（需下载模型，首次较慢）
3. 手动填写 — 无可用引擎时前端手动输入

"""

import re
import os
import json
import time
import urllib.request
import urllib.parse

# 从 .env 文件加载环境变量
_env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
if os.path.exists(_env_path):
    with open(_env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                key, _, val = line.partition('=')
                os.environ.setdefault(key.strip(), val.strip())


# ====== 百度 OCR API Key 配置 ======
# 优先从环境变量读取，未设置则尝试硬编码（不推荐）
# 设置方式：export BAIDU_OCR_API_KEY='xxx' BAIDU_OCR_SECRET_KEY='xxx'
# 或在项目根目录创建 .env 文件
BaiduOCRCredentials = {
    'api_key': os.environ.get('BAIDU_OCR_API_KEY', ''),
    'secret_key': os.environ.get('BAIDU_OCR_SECRET_KEY', ''),
}
# =====================================


class OCRService:
    def __init__(self):
        self._engine = None
        self._baidu_token = None
        self._baidu_token_expires = 0
        self._init_engines()

    def _init_engines(self):
        """初始化可用引擎"""
        # 1. 百度 OCR API
        if self._try_init_baidu():
            return
        # 2. PaddleOCR（本地备选）
        if self._try_init_paddle():
            return
        self._engine = None

    def _try_init_baidu(self) -> bool:
        """检查百度 OCR 是否配置"""
        if BaiduOCRCredentials.get('api_key') and BaiduOCRCredentials.get('secret_key'):
            self._engine = 'baidu'
            return True
        return False

    def _try_init_paddle(self) -> bool:
        try:
            from paddleocr import PaddleOCR
            self._ocr = PaddleOCR(lang='ch', show_log=False)
            self._engine = 'paddle'
            return True
        except Exception:
            return False

    def _get_baidu_token(self) -> str:
        """获取百度 OCR access_token"""
        now = time.time()
        if now < self._baidu_token_expires and self._baidu_token:
            return self._baidu_token

        try:
            params = urllib.parse.urlencode({
                'grant_type': 'client_credentials',
                'client_id': BaiduOCRCredentials['api_key'],
                'client_secret': BaiduOCRCredentials['secret_key'],
            })
            url = f'https://aip.baidubce.com/oauth/2.0/token?{params}'
            req = urllib.request.Request(url)
            resp = urllib.request.urlopen(req, timeout=10)
            data = json.loads(resp.read())
            self._baidu_token = data['access_token']
            self._baidu_token_expires = now + data.get('expires_in', 2592000) - 300
            return self._baidu_token
        except Exception as e:
            print(f'[OCR] Baidu token error: {e}')
            return ''

    def recognize(self, image_path: str) -> list:
        """识别图片文字，返回 [(text, confidence), ...]"""
        if not os.path.exists(image_path):
            return []

        if self._engine == 'baidu':
            return self._recognize_baidu(image_path)
        elif self._engine == 'paddle':
            return self._recognize_paddle(image_path)

        return []

    def _recognize_baidu(self, image_path: str) -> list:
        """百度 OCR 识别"""
        try:
            token = self._get_baidu_token()
            if not token:
                return []

            # 读取图片并 base64 编码
            import base64
            with open(image_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode()

            # 调用百度 OCR API（通用文字识别）
            url = f'https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic?access_token={token}'
            data = urllib.parse.urlencode({'image': img_data}).encode()
            req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/x-www-form-urlencoded'})
            resp = urllib.request.urlopen(req, timeout=15)
            result = json.loads(resp.read())

            texts = []
            for item in result.get('words_result', []):
                word = item.get('words', '').strip()
                if word:
                    texts.append((word, 0.95))
            return texts

        except Exception as e:
            print(f'[OCR] Baidu识别失败: {e}')
            return []

    def _recognize_paddle(self, image_path: str) -> list:
        """PaddleOCR 本地识别"""
        try:
            result = self._ocr.ocr(image_path, cls=False)
            texts = []
            if result and result[0]:
                for item in result[0]:
                    text = item[1][0]
                    confidence = item[1][1]
                    texts.append((text, confidence))
            return texts
        except Exception:
            return []

    def parse_result(self, raw_result: list, image_path: str = None) -> dict:
        """从 OCR 结果中解析金额和品名（单笔）"""
        if not raw_result:
            return self._fallback(image_path)

        full_text = ' '.join([t[0] for t in raw_result])
        amount = self._extract_amount(full_text)
        name = self._extract_name(raw_result)

        return {
            'amount': round(amount, 2),
            'name': name[:100],
            'raw_text': full_text[:500],
        }

    def parse_multi_result(self, raw_result: list, image_path: str = None) -> list:
        """从 OCR 结果中解析多笔交易，返回 [{amount, name}, ...]"""
        if not raw_result:
            return []

        lines = [t[0].strip() for t in raw_result if t[0].strip()]

        items = []
        current_name = ''

        for line in lines:
            # 跳过噪音
            if self._is_noise(line):
                continue

            # 检测金额行（¥xxx）
            amount = self._extract_amount(line)
            if amount > 0:
                if current_name:
                    items.append({
                        'amount': round(amount, 2),
                        'name': current_name[:100],
                    })
                    current_name = ''
                else:
                    # 没找到商户名就只记金额
                    items.append({
                        'amount': round(amount, 2),
                        'name': '',
                    })
            else:
                # 非金额行 → 视为商户名
                if len(line) >= 2:
                    current_name = line

        # 只剩名字没金额的情况（异常）
        if current_name and not items:
            items.append({
                'amount': 0.0,
                'name': current_name[:100],
            })

        if not items:
            full_text = ' '.join(lines)
            return [{'amount': round(self._extract_amount(full_text), 2), 'name': '', 'raw_text': full_text[:200]}]

        return items

    _SKIP_KEYWORDS = [
        '合计', '总计', '实付', '找零', '支付', '微信', '支付宝',
        '收据', '小票', '订单', '日期', '时间', '电话', '地址',
        '谢谢', '欢迎', '元', '二维码', '账单详情',
        '交易详情', '我的账单', '支付服务', '摇优惠', '新消息',
    ]

    def _is_noise(self, line: str) -> bool:
        """判断是否为界面噪音行"""
        # 纯数字/符号
        if re.match(r'^[\d\.\-\+\<\>\:\(\)\[\]\{\}]+$', line):
            return True
        # 以 : < > 开头
        if line.startswith(':') or line.startswith('<') or line.startswith('>'):
            return True
        # 时间格式 14:13
        if re.match(r'^\d{1,2}:\d{2}', line):
            return True
        # 单字符非中文
        if len(line) == 1 and not '\u4e00' <= line <= '\u9fff':
            return True
        # 包含关键字
        if any(k in line for k in self._SKIP_KEYWORDS):
            return True
        return False

    def _extract_amount(self, text: str) -> float:
        patterns = [
            r'[¥￥]\s*(\d+\.\d{2})',
            r'[¥￥]\s*(\d+\.\d{1})',
            r'(\d+\.\d{2})\s*元',
            r'合计[：:]?\s*[¥￥]?\s*(\d+\.?\d*)',
            r'总计[：:]?\s*[¥￥]?\s*(\d+\.?\d*)',
            r'实付[：:]?\s*[¥￥]?\s*(\d+\.?\d*)',
            r'小计[：:]?\s*[¥￥]?\s*(\d+\.?\d*)',
            r'(\d+\.\d{2})',
        ]
        for pat in patterns:
            match = re.search(pat, text)
            if match:
                return float(match.group(1))
        return 0.0

    def _extract_name(self, raw_result: list) -> str:
        """从 OCR 结果中提取品名/商户名（单笔兼容）"""
        lines = [t[0].strip() for t in raw_result if t[0].strip()]
        for line in lines:
            if self._is_noise(line):
                continue
            if len(line) >= 2:
                return line
        return ''

    def _fallback(self, image_path=None):
        return {'amount': 0.0, 'name': '', 'raw_text': ''}
