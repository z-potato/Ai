import logging
from pathlib import Path
import pandas as pd
from datetime import datetime
import json
from typing import List, Dict, Any, Optional
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

class ExpenseExporter:
    def __init__(self, config: dict):
        """
        初始化导出器
        :param config: 配置信息，包含输出路径等设置
        """
        self.logger = logging.getLogger(__name__)
        self.config = config
        self.output_path = Path(config['file_paths']['output'])
        self.template_path = Path(config['file_paths']['template'])
        
        # 确保输出目录存在
        self.output_path.mkdir(parents=True, exist_ok=True)

    def export_to_excel(self, expenses: List[dict], filename: Optional[str] = None) -> Path:
        """
        将报销数据导出为Excel文件
        :param expenses: 报销数据列表
        :param filename: 可选的文件名
        :return: 导出文件的路径
        """
        try:
            if not filename:
                filename = f"expense_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            output_file = self.output_path / filename
            
            # 创建工作簿和样式
            wb = Workbook()
            ws = wb.active
            ws.title = "报销明细"
            
            # 设置表头
            headers = ['序号', '报销类型', '金额', '日期', '发票号码', '商户名称', '备注']
            self._setup_headers(ws, headers)
            
            # 填充数据
            self._fill_data(ws, expenses)
            
            # 设置列宽
            self._adjust_column_width(ws)
            
            # 添加汇总信息
            self._add_summary(ws, expenses)
            
            # 保存文件
            wb.save(output_file)
            self.logger.info(f"Excel报表已导出到: {output_file}")
            
            return output_file
            
        except Exception as e:
            self.logger.error(f"Excel导出失败: {str(e)}", exc_info=True)
            raise

    def _setup_headers(self, worksheet, headers: List[str]):
        """设置表头样式"""
        # 表头样式
        header_fill = PatternFill(start_color="CCE5FF", end_color="CCE5FF", fill_type="solid")
        header_font = Font(bold=True, size=11)
        header_alignment = Alignment(horizontal='center', vertical='center')
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # 写入表头
        for col, header in enumerate(headers, 1):
            cell = worksheet.cell(row=1, column=col)
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment
            cell.border = border

    def _fill_data(self, worksheet, expenses: List[dict]):
        """填充数据并设置样式"""
        data_alignment = Alignment(horizontal='center', vertical='center')
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row, expense in enumerate(expenses, 2):
            # 序号
            worksheet.cell(row=row, column=1, value=row-1)
            
            # 报销类型
            worksheet.cell(row=row, column=2, value=expense.get('type', '其他'))
            
            # 金额
            amount_cell = worksheet.cell(row=row, column=3, value=expense.get('amount', 0))
            amount_cell.number_format = '¥#,##0.00'
            
            # 日期
            date_cell = worksheet.cell(row=row, column=4, value=expense.get('date'))
            date_cell.number_format = 'yyyy-mm-dd'
            
            # 发票号码
            worksheet.cell(row=row, column=5, value=expense.get('invoice_number', ''))
            
            # 商户名称
            worksheet.cell(row=row, column=6, value=expense.get('vendor', ''))
            
            # 备注
            worksheet.cell(row=row, column=7, value=expense.get('notes', ''))

            # 应用样式
            for col in range(1, 8):
                cell = worksheet.cell(row=row, column=col)
                cell.alignment = data_alignment
                cell.border = border

    def _adjust_column_width(self, worksheet):
        """调整列宽"""
        column_widths = {
            1: 8,   # 序号
            2: 15,  # 报销类型
            3: 15,  # 金额
            4: 12,  # 日期
            5: 20,  # 发票号码
            6: 30,  # 商户名称
            7: 20   # 备注
        }
        
        for col, width in column_widths.items():
            worksheet.column_dimensions[get_column_letter(col)].width = width

    def _add_summary(self, worksheet, expenses: List[dict]):
        """添加汇总信息"""
        last_row = worksheet.max_row + 2
        
        # 计算各类型总额
        type_totals = {}
        for expense in expenses:
            exp_type = expense.get('type', '其他')
            amount = expense.get('amount', 0)
            type_totals[exp_type] = type_totals.get(exp_type, 0) + amount

        # 添加汇总标题
        summary_cell = worksheet.cell(row=last_row, column=1, value='汇总信息')
        summary_cell.font = Font(bold=True)
        worksheet.merge_cells(start_row=last_row, start_column=1, end_row=last_row, end_column=7)

        # 添加各类型汇总
        for i, (exp_type, total) in enumerate(type_totals.items(), 1):
            row = last_row + i
            worksheet.cell(row=row, column=1, value=exp_type)
            total_cell = worksheet.cell(row=row, column=2, value=total)
            total_cell.number_format = '¥#,##0.00'

        # 添加总计
        total_row = last_row + len(type_totals) + 1
        worksheet.cell(row=total_row, column=1, value='总计')
        total_cell = worksheet.cell(row=total_row, column=2, value=sum(type_totals.values()))
        total_cell.font = Font(bold=True)
        total_cell.number_format = '¥#,##0.00'

    def export_to_json(self, expenses: List[dict], filename: Optional[str] = None) -> Path:
        """导出为JSON格式"""
        try:
            if not filename:
                filename = f"expense_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            output_file = self.output_path / filename
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(expenses, f, ensure_ascii=False, indent=2, default=str)
            
            self.logger.info(f"JSON报表已导出到: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"JSON导出失败: {str(e)}", exc_info=True)
            raise

    def export_to_csv(self, expenses: List[dict], filename: Optional[str] = None) -> Path:
        """导出为CSV格式"""
        try:
            if not filename:
                filename = f"expense_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            output_file = self.output_path / filename
            
            df = pd.DataFrame(expenses)
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            
            self.logger.info(f"CSV报表已导出到: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"CSV导出失败: {str(e)}", exc_info=True)
            raise

    def generate_summary_report(self, expenses: List[dict]) -> dict:
        """生成汇总报告"""
        try:
            summary = {
                'total_amount': sum(exp.get('amount', 0) for exp in expenses),
                'total_count': len(expenses),
                'by_type': {},
                'by_date': {},
                'by_vendor': {}
            }

            # 按类型统计
            for expense in expenses:
                exp_type = expense.get('type', '其他')
                amount = expense.get('amount', 0)
                if exp_type not in summary['by_type']:
                    summary['by_type'][exp_type] = {'count': 0, 'amount': 0}
                summary['by_type'][exp_type]['count'] += 1
                summary['by_type'][exp_type]['amount'] += amount

            # 按日期统计
            for expense in expenses:
                date = expense.get('date')
                if date:
                    date_str = date.strftime('%Y-%m') if isinstance(date, datetime) else date[:7]
                    if date_str not in summary['by_date']:
                        summary['by_date'][date_str] = {'count': 0, 'amount': 0}
                    summary['by_date'][date_str]['count'] += 1
                    summary['by_date'][date_str]['amount'] += expense.get('amount', 0)

            # 按商户统计
            for expense in expenses:
                vendor = expense.get('vendor', '未知')
                if vendor not in summary['by_vendor']:
                    summary['by_vendor'][vendor] = {'count': 0, 'amount': 0}
                summary['by_vendor'][vendor]['count'] += 1
                summary['by_vendor'][vendor]['amount'] += expense.get('amount', 0)

            return summary

        except Exception as e:
            self.logger.error(f"生成汇总报告失败: {str(e)}", exc_info=True)
            raise 