'''
模块实现了以下功能：
文件类型支持
PDF文件解析
图片文件解析（JPG、PNG）
自动识别文件类型
图片预处理
灰度转换
降噪处理
自适应阈值处理
文本提取
PDF文本提取
OCR图片文字识别
中文支持
信息解析
金额提取
日期识别
发票号码识别
商户名称提取
错误处理
详细的日志记录
异常捕获和处理
要使用这个模块，您需要：
安装额外的依赖：

'''


import logging
from pathlib import Path
import cv2
import numpy as np
import pytesseract
from PIL import Image
import pandas as pd
from pypdf import PdfReader
import re
from datetime import datetime

class ExpenseParser:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def parse_file(self, file_path: str) -> dict:
        """解析文件，自动识别文件类型并调用相应的解析方法"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                raise FileNotFoundError(f"文件不存在: {file_path}")

            # 根据文件扩展名选择解析方法
            suffix = file_path.suffix.lower()
            if suffix == '.pdf':
                return self.parse_pdf(file_path)
            elif suffix in ['.jpg', '.jpeg', '.png']:
                return self.parse_image(file_path)
            else:
                raise ValueError(f"不支持的文件类型: {suffix}")

        except Exception as e:
            self.logger.error(f"文件解析失败: {str(e)}", exc_info=True)
            raise

    def parse_pdf(self, file_path: Path) -> dict:
        """解析PDF文件"""
        try:
            reader = PdfReader(str(file_path))
            text = ""
            for page in reader.pages:
                text += page.extract_text()

            # 解析提取的文本
            return self._extract_expense_info(text)

        except Exception as e:
            self.logger.error(f"PDF解析失败: {str(e)}", exc_info=True)
            raise

    def parse_image(self, file_path: Path) -> dict:
        """解析图片文件"""
        try:
            # 读取图片
            image = cv2.imread(str(file_path))
            if image is None:
                raise ValueError("无法读取图片")

            # 图片预处理
            processed_image = self._preprocess_image(image)
            
            # OCR文字识别
            text = pytesseract.image_to_string(processed_image, lang='chi_sim')
            
            # 解析提取的文本
            return self._extract_expense_info(text)

        except Exception as e:
            self.logger.error(f"图片解析失败: {str(e)}", exc_info=True)
            raise

    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """图片预处理"""
        try:
            # 转换为灰度图
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # 降噪
            denoised = cv2.fastNlMeansDenoising(gray)
            
            # 自适应阈值处理
            binary = cv2.adaptiveThreshold(
                denoised,
                255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                11,
                2
            )
            
            return binary

        except Exception as e:
            self.logger.error(f"图片预处理失败: {str(e)}", exc_info=True)
            raise

    def _extract_expense_info(self, text: str) -> dict:
        """从文本中提取报销信息"""
        try:
            # 初始化结果字典
            result = {
                'amount': None,
                'date': None,
                'type': None,
                'vendor': None,
                'invoice_number': None
            }

            # 金额匹配
            amount_pattern = r'金额[：:]\s*¥?(\d+\.?\d*)'
            amount_match = re.search(amount_pattern, text)
            if amount_match:
                result['amount'] = float(amount_match.group(1))

            # 日期匹配
            date_pattern = r'(\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2})'
            date_match = re.search(date_pattern, text)
            if date_match:
                date_str = date_match.group(1)
                # 统一日期格式
                if '年' in date_str:
                    date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '')
                result['date'] = datetime.strptime(date_str, '%Y-%m-%d').date()

            # 发票号码匹配
            invoice_pattern = r'发票号码[：:]\s*(\d+)'
            invoice_match = re.search(invoice_pattern, text)
            if invoice_match:
                result['invoice_number'] = invoice_match.group(1)

            # 商户名称匹配（通常在发票上方）
            vendor_pattern = r'^(.+?公司|.+?商店|.+?店)'
            vendor_match = re.search(vendor_pattern, text, re.MULTILINE)
            if vendor_match:
                result['vendor'] = vendor_match.group(1)

            return result

        except Exception as e:
            self.logger.error(f"信息提取失败: {str(e)}", exc_info=True)
            raise

    def validate_amount(self, amount: float, expense_type: str, limits: dict) -> bool:
        """验证金额是否在限制范围内"""
        if expense_type not in limits:
            return True
        return amount <= limits[expense_type] 