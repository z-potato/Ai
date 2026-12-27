import os
from datetime import datetime
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                           QPushButton, QLabel, QComboBox, QTableWidget, 
                           QTableWidgetItem, QFileDialog, QMessageBox,
                           QProgressBar)
from PyQt6.QtCore import Qt, QSize, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QBrush, QDragEnterEvent, QDropEvent

class FileProcessThread(QThread):
    """文件处理线程"""
    progress_updated = pyqtSignal(int, int)  # (行号, 进度)
    process_completed = pyqtSignal(int, dict)  # (行号, 结果)
    
    def __init__(self, file_path, parser, validator, row):
        super().__init__()
        self.file_path = file_path
        self.parser = parser
        self.validator = validator
        self.row = row

    def run(self):
        try:
            # 模拟文件处理过程
            for progress in range(0, 101, 10):
                self.progress_updated.emit(self.row, progress)
                self.msleep(100)  # 模拟处理时间
            
            # 实际的文件处理
            result = self.parser.parse_file(self.file_path)
            is_valid, errors = self.validator.validate_expense(result)
            
            result['status'] = '验证通过' if is_valid else f'验证失败: {", ".join(errors)}'
            self.process_completed.emit(self.row, result)
            
        except Exception as e:
            self.process_completed.emit(self.row, {'error': str(e)})

class CustomProgressBar(QProgressBar):
    """自定义进度条"""
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QProgressBar {
                border: 1px solid #BDBDBD;
                border-radius: 3px;
                text-align: center;
                background-color: #F5F5F5;
            }
            QProgressBar::chunk {
                background-color: #81D4FA;
                border-radius: 2px;
            }
        """)
        self.setTextVisible(True)
        self.setMinimum(0)
        self.setMaximum(100)

class CustomTableItem(QTableWidgetItem):
    def __init__(self, text, bg_color=None):
        super().__init__(text)
        if bg_color:
            self.setBackground(QBrush(QColor(bg_color)))

class MainWindow(QMainWindow):
    def __init__(self, config, services):
        super().__init__()
        self.config = config
        self.services = services
        self.template_path = None
        self.processing_threads = []  # 保存处理线程
        
        # 定义颜色方案
        self.colors = {
            'project': '#E3F2FD',
            'file': '#F3E5F5',
            'type': '#E8F5E9',
            'amount': '#FFF3E0',
            'status': '#FFEBEE',
            'header': '#F5F5F5',
            'button': '#E1F5FE'
        }
        
        self.init_ui()

    def init_ui(self):
        """初始化主窗口UI"""
        self.setWindowTitle('报销管理助手')
        self.setMinimumSize(800, 600)
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: white;
            }}
            QPushButton {{
                background-color: {self.colors['button']};
                border: none;
                padding: 5px 15px;
                border-radius: 3px;
            }}
            QPushButton:hover {{
                background-color: #B3E5FC;
            }}
            QComboBox {{
                border: 1px solid #BDBDBD;
                border-radius: 3px;
                padding: 3px;
                background-color: white;
            }}
            QTableWidget {{
                border: 1px solid #BDBDBD;
                gridline-color: #E0E0E0;
            }}
            QHeaderView::section {{
                background-color: {self.colors['header']};
                padding: 5px;
                border: none;
                border-right: 1px solid #BDBDBD;
            }}
        """)

        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        # 顶部控制区域
        self.create_top_controls(layout)
        
        # 模板设置区域
        self.create_template_controls(layout)
        
        # 中间表格区域
        self.create_table_area(layout)
        
        # 底部按钮区域
        self.create_bottom_controls(layout)

        # 设置窗口接受拖放
        self.setAcceptDrops(True)

    def create_top_controls(self, layout):
        """创建顶部控制区域"""
        top_layout = QHBoxLayout()

        # 项目选择
        self.project_type = QComboBox()
        self.project_type.addItems(['项目A', '项目B', '项目C', '其他'])
        top_layout.addWidget(QLabel('项目:'))
        top_layout.addWidget(self.project_type)

        # 报销类型选择
        self.expense_type = QComboBox()
        self.expense_type.addItems(self.config['expense_types'])
        top_layout.addWidget(QLabel('报销类型:'))
        top_layout.addWidget(self.expense_type)

        # 上传按钮
        upload_btn = QPushButton('上传文件')
        upload_btn.clicked.connect(self.upload_files)
        top_layout.addWidget(upload_btn)

        # 添加到主布局
        layout.addLayout(top_layout)

    def create_template_controls(self, layout):
        """创建模板设置区域"""
        template_layout = QHBoxLayout()
        
        # 模板状态标签
        self.template_label = QLabel('未设置Excel模板')
        template_layout.addWidget(self.template_label)
        
        # 上传模板按钮
        template_btn = QPushButton('上传Excel模板')
        template_btn.clicked.connect(self.upload_template)
        template_layout.addWidget(template_btn)
        
        # 查看模板按钮
        view_template_btn = QPushButton('查看当前模板')
        view_template_btn.clicked.connect(self.view_template)
        template_layout.addWidget(view_template_btn)
        
        template_layout.addStretch()
        layout.addLayout(template_layout)

    def create_table_area(self, layout):
        """创建表格区域"""
        # 创建表格
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(['项目', '文件名', '类型', '金额', '状态', '操作'])
        
        # 调整表格属性
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        
        # 设置列宽
        self.table.setColumnWidth(0, 100)  # 项目列
        self.table.setColumnWidth(1, 200)  # 文件名列
        self.table.setColumnWidth(2, 100)  # 类型列
        self.table.setColumnWidth(3, 100)  # 金额列
        self.table.setColumnWidth(4, 100)  # 状态列
        
        layout.addWidget(self.table)

    def create_bottom_controls(self, layout):
        """创建底部控制区域"""
        bottom_layout = QHBoxLayout()

        # 生成报表按钮
        generate_btn = QPushButton('生成报表')
        generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #C8E6C9;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #A5D6A7;
            }
        """)
        generate_btn.clicked.connect(self.generate_report)
        bottom_layout.addWidget(generate_btn)

        # 清空列表按钮
        clear_btn = QPushButton('清空列表')
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFCCBC;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #FFAB91;
            }
        """)
        clear_btn.clicked.connect(self.clear_table)
        bottom_layout.addWidget(clear_btn)

        layout.addLayout(bottom_layout)

    def upload_template(self):
        """上传Excel模板"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择Excel模板",
            "",
            "Excel文件 (*.xlsx *.xls)"
        )
        
        if file_path:
            try:
                # 复制模板到模板目录
                from shutil import copy2
                import os
                template_dir = self.config['file_paths']['template']
                template_name = os.path.basename(file_path)
                new_path = os.path.join(template_dir, template_name)
                copy2(file_path, new_path)
                
                self.template_path = new_path
                self.template_label.setText(f'当前模板: {template_name}')
                QMessageBox.information(self, "成功", "Excel模板设置成功！")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"设置模板失败: {str(e)}")

    def view_template(self):
        """查看当前模板"""
        if not self.template_path or not os.path.exists(self.template_path):
            QMessageBox.warning(self, "警告", "未设置模板或模板文件不存在！")
            return
            
        # 使用系统默认程序打开Excel文件
        import os
        os.startfile(self.template_path)

    def upload_files(self):
        """上传文件处理"""
        if not self.template_path:
            QMessageBox.warning(self, "警告", "请先设置Excel模板！")
            return
            
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择文件",
            "",
            "所有文件 (*.pdf *.jpg *.png *.jpeg);;PDF文件 (*.pdf);;图片文件 (*.jpg *.png *.jpeg)"
        )
        
        if files:
            self.process_files(files)

    def process_files(self, files):
        """处理上传的文件"""
        for file in files:
            row_position = self.table.rowCount()
            self.table.insertRow(row_position)
            
            # 添加基本信息
            self.table.setItem(row_position, 0, 
                CustomTableItem(self.project_type.currentText(), self.colors['project']))
            self.table.setItem(row_position, 1, 
                CustomTableItem(os.path.basename(file), self.colors['file']))
            self.table.setItem(row_position, 2, 
                CustomTableItem(self.expense_type.currentText(), self.colors['type']))
            
            # 添加进度条
            progress_bar = CustomProgressBar()
            self.table.setCellWidget(row_position, 3, progress_bar)
            
            # 状态列
            self.table.setItem(row_position, 4, 
                CustomTableItem("处理中...", self.colors['status']))
            
            # 添加删除按钮
            delete_btn = QPushButton("删除")
            delete_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FFCDD2;
                    border: none;
                    padding: 3px 10px;
                    border-radius: 2px;
                }
                QPushButton:hover {
                    background-color: #EF9A9A;
                }
            """)
            delete_btn.clicked.connect(lambda checked, row=row_position: self.delete_row(row))
            self.table.setCellWidget(row_position, 5, delete_btn)
            
            # 创建并启动处理线程
            thread = FileProcessThread(
                file,
                self.services['parser'],
                self.services['validator'],
                row_position
            )
            thread.progress_updated.connect(self.update_progress)
            thread.process_completed.connect(self.process_completed)
            thread.start()
            
            self.processing_threads.append(thread)

    def update_progress(self, row, progress):
        """更新进度条"""
        progress_bar = self.table.cellWidget(row, 3)
        if isinstance(progress_bar, CustomProgressBar):
            progress_bar.setValue(progress)
            progress_bar.setFormat(f"{progress}%")

    def process_completed(self, row, result):
        """处理完成的回调"""
        try:
            if 'error' in result:
                # 处理错误
                self.table.setItem(row, 3, 
                    CustomTableItem(f"处理失败: {result['error']}", '#FFCDD2'))
                self.table.setItem(row, 4, 
                    CustomTableItem("失败", '#FFCDD2'))
            else:
                # 处理金额，确保有有效值
                amount = result.get('amount')
                if amount is None:
                    amount_text = "金额未知"
                    amount_color = '#FFCDD2'  # 错误状态使用浅红色
                else:
                    try:
                        amount_text = f"¥{float(amount):.2f}"
                        amount_color = self.colors['amount']
                    except (ValueError, TypeError):
                        amount_text = "金额格式错误"
                        amount_color = '#FFCDD2'

                # 更新金额列
                self.table.setItem(row, 3, 
                    CustomTableItem(amount_text, amount_color))

                # 更新状态列
                status = result.get('status', '完成')
                status_color = '#C8E6C9' if '通过' in status else '#FFCDD2'
                self.table.setItem(row, 4, 
                    CustomTableItem(status, status_color))

        except Exception as e:
            # 处理任何其他可能的错误
            import traceback
            print(f"处理完成回调时出错: {str(e)}")
            print(traceback.format_exc())
            
            self.table.setItem(row, 3, 
                CustomTableItem("处理异常", '#FFCDD2'))
            self.table.setItem(row, 4, 
                CustomTableItem(f"错误: {str(e)}", '#FFCDD2'))

    def delete_row(self, row):
        """删除行并清理相关资源"""
        # 停止对应的处理线程
        if row < len(self.processing_threads):
            thread = self.processing_threads[row]
            if thread.isRunning():
                thread.terminate()
                thread.wait()
            self.processing_threads.pop(row)
        
        self.table.removeRow(row)

    def closeEvent(self, event):
        """关闭窗口时清理资源"""
        # 停止所有处理线程
        for thread in self.processing_threads:
            if thread.isRunning():
                thread.terminate()
                thread.wait()
        super().closeEvent(event)

    def generate_report(self):
        """生成报销报表"""
        if self.table.rowCount() == 0:
            QMessageBox.warning(self, "警告", "没有可生成的报表数据！")
            return
        
        if not self.template_path:
            QMessageBox.warning(self, "警告", "请先设置Excel模板！")
            return
        
        try:
            # 收集表格数据
            expenses_data = []
            for row in range(self.table.rowCount()):
                expense = {
                    'project': self.table.item(row, 0).text(),
                    'filename': self.table.item(row, 1).text(),
                    'type': self.table.item(row, 2).text(),
                    'amount': float(self.table.item(row, 3).text()) if self.table.item(row, 3) else 0,
                    'status': self.table.item(row, 4).text()
                }
                expenses_data.append(expense)
            
            # 使用导出器生成报表
            output_file = self.services['exporter'].export_to_excel(
                expenses_data,
                f"expense_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            )
            
            QMessageBox.information(self, "成功", f"报表已生成：{output_file}")
            
            # 询问是否打开生成的文件
            reply = QMessageBox.question(self, '确认', '是否打开生成的报表？',
                                       QMessageBox.StandardButton.Yes | 
                                       QMessageBox.StandardButton.No)
            
            if reply == QMessageBox.StandardButton.Yes:
                import os
                os.startfile(str(output_file))
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"报表生成失败：{str(e)}")

    def clear_table(self):
        """清空表格"""
        if self.table.rowCount() > 0:
            reply = QMessageBox.question(self, '确认', '确定要清空所有数据吗？',
                                       QMessageBox.StandardButton.Yes | 
                                       QMessageBox.StandardButton.No)
            
            if reply == QMessageBox.StandardButton.Yes:
                self.table.setRowCount(0)

    def dragEnterEvent(self, event: QDragEnterEvent):
        """处理拖入事件"""
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        """处理放下事件"""
        files = [url.toLocalFile() for url in event.mimeData().urls()]
        self.process_files(files) 