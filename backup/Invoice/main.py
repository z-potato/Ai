'''
 报销管理助手
'''
'''
主程序入口文件实现了以下功能：
日志系统设置
配置日志记录格式
同时输出到文件和控制台
配置文件管理
加载配置文件
如果配置文件不存在，创建默认配置
支持中文配置
目录结构初始化
自动创建必要的目录（templates、output、logs等）
应用程序初始化
创建QT应用实例
设置应用程序样式
创建并显示主窗口
错误处理
全局异常捕获


主要更新包括：
核心服务整合
添加了 ExpenseParser、ExpenseValidator 和 ExpenseExporter 的导入
创建了 create_core_services 函数来初始化所有核心服务
配置扩展
添加了 UI 相关配置
扩展了默认配置项
服务注入
将核心服务传递给主窗口
要完成整合，我们还需要：
创建 requirements.txt 文件来管理依赖
创建项目的完整目录结构

'''

import sys
import json
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from ui.main_window import MainWindow
from core.parser import ExpenseParser
from core.validator import ExpenseValidator
from core.exporter import ExpenseExporter

def setup_logging():
    """配置日志系统"""
    log_path = Path("logs")
    log_path.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("logs/expense_manager.log", encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

def load_config():
    """加载配置文件"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        # 如果配置文件不存在，创建默认配置
        default_config = {
            "expense_types": ["差旅", "办公用品", "业务招待", "其他"],
            "amount_limits": {
                "差旅": 5000,
                "办公用品": 2000,
                "业务招待": 3000,
                "其他": 1000
            },
            "file_paths": {
                "template": "./templates",
                "output": "./output",
                "logs": "./logs"
            },
            "ui_settings": {
                "theme": "light",
                "language": "zh_CN",
                "window_size": [800, 600]
            }
        }
        
        # 创建必要的目录
        for path in default_config["file_paths"].values():
            Path(path).mkdir(parents=True, exist_ok=True)
            
        # 保存默认配置
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(default_config, f, ensure_ascii=False, indent=2)
            
        return default_config

def init_directories(config):
    """初始化必要的目录结构"""
    for path in config["file_paths"].values():
        Path(path).mkdir(parents=True, exist_ok=True)

def create_core_services(config):
    """创建核心服务实例"""
    return {
        'parser': ExpenseParser(),
        'validator': ExpenseValidator(config),
        'exporter': ExpenseExporter(config)
    }

def main():
    # 设置日志
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("启动报销管理助手")
    
    try:
        # 加载配置
        config = load_config()
        
        # 初始化目录
        init_directories(config)
        
        # 创建核心服务
        services = create_core_services(config)
        
        # 创建QT应用
        app = QApplication(sys.argv)
        
        # 设置应用程序样式
        app.setStyle("Fusion")
        
        # 创建主窗口，传入配置和服务
        window = MainWindow(config, services)
        window.show()
        
        # 运行应用程序
        sys.exit(app.exec())
        
    except Exception as e:
        logger.error(f"程序运行出错: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()


