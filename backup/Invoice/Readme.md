# 报销管理助手

这是一个基于PyQt6开发的报销管理系统，帮助员工管理报销表格，报销发票，和上传报销数据到网页的软件。

## 主要功能

1. 文件处理能力
   - PDF文件数据提取
   - 图片文件数据识别（支持JPG、PNG格式）
   - Excel模板处理（支持.xlsx格式）

2. 自动化功能
   - 智能数据提取和分类
   - 自动填写报销表格
   - 批量处理多个文件
   - 拖拽上传功能

3. 数据验证
   - 重复报销检测
   - 金额核对验证
   - 发票真实性验证
   - 数据合规性检查

4. 界面功能
   - 现代化UI界面
   - 文件预览功能
   - 进度显示
   - 操作日志记录
   - 暗黑模式支持

## 使用要求

- Python 3.8+
- 依赖库：
  - PyQt6
  - pandas
  - opencv-python
  - pytesseract
  - pypdf2
  - openpyxl

## 安装说明

1. 安装Python依赖：
   ```bash
   pip install -r requirements.txt
   ```

2. 运行程序：
   ```bash
   python main.py
   ```

## 使用说明

1. 准备文件
   - 将需要处理的发票文件（PDF/图片）放入指定文件夹或直接拖拽到程序界面
   - 准备Excel模板文件

2. 操作步骤
   - 选择报销类型
   - 上传发票文件
   - 确认提取的数据
   - 生成报销表格

## 配置说明

在config.json中配置：
```json
{
  "expense_types": ["差旅", "办公用品", "业务招待", "其他"],
  "amount_limits": {
    "差旅": 5000,
    "办公用品": 2000,
    "业务招待": 3000
  },
  "file_paths": {
    "template": "./templates",
    "output": "./output",
    "logs": "./logs"
  }
}
```

## 注意事项

- 请确保上传文件清晰可读
- 定期备份数据
- 遵守公司报销规定
- 首次运行需要配置相关路径

## 开发说明

项目结构：
```
expense_manager/
├── main.py              # 主程序入口
├── ui/                  # UI相关文件
│   ├── main_window.py   # 主窗口
│   └── dialogs.py       # 对话框
├── core/                # 核心功能
│   ├── parser.py        # 文件解析
│   ├── validator.py     # 数据验证
│   └── exporter.py      # 数据导出
├── utils/               # 工具函数
├── resources/           # 资源文件
├── config.json          # 配置文件
└── requirements.txt     # 依赖清单
```