import logging
from datetime import datetime, date
import re
from pathlib import Path
import pandas as pd
from typing import Dict, List, Optional, Union

class ExpenseValidator:
    def __init__(self, config: dict):
        """
        初始化验证器
        :param config: 配置信息，包含金额限制等规则
        """
        self.logger = logging.getLogger(__name__)
        self.config = config
        self.amount_limits = config.get('amount_limits', {})
        self.processed_invoices = set()  # 用于存储已处理的发票号码
        
    def validate_expense(self, expense_data: dict) -> tuple[bool, List[str]]:
        """
        验证单个报销数据
        :param expense_data: 报销数据字典
        :return: (是否通过验证, 错误信息列表)
        """
        errors = []
        
        try:
            # 验证必填字段
            if not self._validate_required_fields(expense_data):
                errors.append("缺少必填字段")
            
            # 验证金额
            if not self._validate_amount(expense_data):
                errors.append(f"金额超出限制或格式不正确: {expense_data.get('amount')}")
            
            # 验证日期
            if not self._validate_date(expense_data):
                errors.append(f"日期格式不正确或超出有效期: {expense_data.get('date')}")
            
            # 验证发票号码
            if not self._validate_invoice_number(expense_data):
                errors.append(f"发票号码无效或重复: {expense_data.get('invoice_number')}")
            
            # 验证商户信息
            if not self._validate_vendor(expense_data):
                errors.append(f"商户信息不完整: {expense_data.get('vendor')}")
            
            return len(errors) == 0, errors
            
        except Exception as e:
            self.logger.error(f"验证过程发生错误: {str(e)}", exc_info=True)
            errors.append(f"验证过程发生错误: {str(e)}")
            return False, errors

    def _validate_required_fields(self, data: dict) -> bool:
        """验证必填字段"""
        required_fields = ['amount', 'date', 'invoice_number', 'vendor']
        return all(data.get(field) is not None for field in required_fields)

    def _validate_amount(self, data: dict) -> bool:
        """
        验证金额
        - 检查金额是否在限制范围内
        - 验证金额格式
        """
        try:
            amount = data.get('amount')
            expense_type = data.get('type', '其他')
            
            if not isinstance(amount, (int, float)):
                return False
                
            if amount <= 0:
                return False
                
            # 检查是否超出限额
            limit = self.amount_limits.get(expense_type)
            if limit and amount > limit:
                return False
                
            return True
            
        except Exception as e:
            self.logger.error(f"金额验证失败: {str(e)}")
            return False

    def _validate_date(self, data: dict) -> bool:
        """
        验证日期
        - 检查日期格式
        - 验证是否在有效期内
        """
        try:
            expense_date = data.get('date')
            if not expense_date:
                return False
                
            if isinstance(expense_date, str):
                expense_date = datetime.strptime(expense_date, '%Y-%m-%d').date()
            elif not isinstance(expense_date, date):
                return False
                
            # 验证日期是否在当前日期之前
            today = date.today()
            if expense_date > today:
                return False
                
            # 验证是否在3个月内的发票
            three_months_ago = today.replace(month=today.month - 3) if today.month > 3 else \
                             today.replace(year=today.year - 1, month=today.month + 9)
            if expense_date < three_months_ago:
                return False
                
            return True
            
        except Exception as e:
            self.logger.error(f"日期验证失败: {str(e)}")
            return False

    def _validate_invoice_number(self, data: dict) -> bool:
        """
        验证发票号码
        - 检查格式是否正确
        - 验证是否重复
        """
        try:
            invoice_number = data.get('invoice_number')
            if not invoice_number:
                return False
                
            # 验证发票号码格式（假设为8-20位数字）
            if not re.match(r'^\d{8,20}$', str(invoice_number)):
                return False
                
            # 检查是否重复
            if invoice_number in self.processed_invoices:
                return False
                
            # 添加到已处理集合
            self.processed_invoices.add(invoice_number)
            return True
            
        except Exception as e:
            self.logger.error(f"发票号码验证失败: {str(e)}")
            return False

    def _validate_vendor(self, data: dict) -> bool:
        """
        验证商户信息
        - 检查商户名称是否合法
        """
        try:
            vendor = data.get('vendor')
            if not vendor or len(vendor.strip()) < 2:
                return False
                
            # 验证商户名称格式（不能只包含数字和特殊字符）
            if re.match(r'^[\d\W]+$', vendor):
                return False
                
            return True
            
        except Exception as e:
            self.logger.error(f"商户信息验证失败: {str(e)}")
            return False

    def check_duplicate_expenses(self, expenses_list: List[dict]) -> List[tuple[int, int]]:
        """
        检查重复报销
        :param expenses_list: 报销数据列表
        :return: 重复项的索引对列表
        """
        duplicates = []
        for i in range(len(expenses_list)):
            for j in range(i + 1, len(expenses_list)):
                if self._is_duplicate(expenses_list[i], expenses_list[j]):
                    duplicates.append((i, j))
        return duplicates

    def _is_duplicate(self, expense1: dict, expense2: dict) -> bool:
        """判断两个报销项是否重复"""
        # 检查发票号码
        if expense1.get('invoice_number') == expense2.get('invoice_number'):
            return True
            
        # 检查金额、日期和商户是否完全相同
        if (expense1.get('amount') == expense2.get('amount') and
            expense1.get('date') == expense2.get('date') and
            expense1.get('vendor') == expense2.get('vendor')):
            return True
            
        return False

    def validate_batch(self, expenses_list: List[dict]) -> Dict[int, List[str]]:
        """
        批量验证报销数据
        :param expenses_list: 报销数据列表
        :return: 包含错误信息的字典，键为数据索引
        """
        errors = {}
        for idx, expense in enumerate(expenses_list):
            is_valid, error_msgs = self.validate_expense(expense)
            if not is_valid:
                errors[idx] = error_msgs
        return errors 