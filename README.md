# 随拍记账 📱💰

一个基于 **Flask + SQLite** 的轻量级记账应用，支持手工录入、拍照 OCR 识别、截图 OCR 识别三种记账方式。

## ✨ 功能

- **📝 手工记账** — 选择分类、输入金额、添加备注
- **📷 拍照记账** — 拍照识别小票/收据金额
- **🖼️ 截图记账** — 粘贴或上传截图自动提取金额与商户名
- **📊 统计报表** — 分类饼图、月度趋势
- **💰 预算管理** — 设置月预算，实时跟踪支出

## 🛠️ 技术栈

| 组件 | 技术 |
|------|------|
| 后端 | Flask + SQLAlchemy |
| 数据库 | SQLite |
| OCR | 百度 OCR API（首选） / PaddleOCR（本地备选） |
| 前端 | HTML + CSS + JavaScript（毛玻璃极简风格） |
| 桌面壳 | PyWebView |

## 🚀 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/Vitality-Johnny/suipai-ledger.git
cd suipai-ledger

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 OCR（可选）
cp .env.example .env
# 编辑 .env 填入百度 OCR API Key（https://console.bce.baidu.com/）

# 4. 运行
python run.py
```

访问 http://127.0.0.1:5000 即可使用。

## 📁 项目结构

```
随拍记账/
├── app.py              # 应用工厂
├── config.py           # 配置
├── models.py           # 数据库模型
├── run.py              # 入口
├── requirements.txt    # 依赖
├── routes/
│   ├── ledger.py      # 账目 CRUD
│   ├── stats.py       # 统计报表
│   ├── budget.py      # 预算管理
│   └── ocr.py         # OCR 识别接口
├── services/
│   ├── ocr.py         # OCR 引擎（百度/Paddle）
│   └── screenshot.py  # 截图处理
├── static/
│   ├── css/style.css  # 毛玻璃风格样式
│   └── js/app.js      # 前端 SPA
├── templates/
│   └── index.html     # 单页入口
└── data/
    ├── uploads/       # OCR 原图
    └── screenshots/   # 截图缓存
```

## 📄 License

MIT
