"""
随拍记账 · 截图服务

使用 PIL 实现屏幕区域截图
(PyWebView 环境下通过 JavaScript 调用前端截图)
"""
import os
from PIL import ImageGrab, Image


class ScreenshotService:
    """截图服务"""

    @staticmethod
    def grab_region(bounds: tuple) -> Image.Image:
        """
        截取屏幕指定区域
        bounds: (left, top, right, bottom)
        """
        return ImageGrab.grab(bbox=bounds)

    @staticmethod
    def save_screenshot(image: Image.Image, save_path: str) -> str:
        """保存截图到文件"""
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        image.save(save_path, 'PNG')
        return save_path
