# 课程网页转Word工具 - 使用指南

## 📋 概述

本工具可以将课程内容从文本格式快速转换为格式精美的 Word 文档，包括：
- 完整的课程结构（5个课时 × 8个任务）
- AI 自动理解和优化（支持 OpenAI 和火山引擎）
- 格式精美的 Word 输出

---

## 📁 项目结构

```
course_web_to_word/
├── core/                          # 核心代码
│   ├── gui_app_v3.py             # 启动器：图形界面应用（推荐使用）
│   ├── core.py                   # 课程解析核心
│   ├── word_generator.py         # Word 文档生成
│   ├── ai_processor.py           # AI 理解处理
│   ├── api_manager.py            # API 管理（自动识别 OpenAI/火山引擎）
│   ├── main.py                   # 命令行入口
│   ├── webpage_to_word.py        # 网页转 Word 管道
│   └── requirements.txt          # 依赖包列表
│
├── docs/                          # 使用文档
│   ├── START_HERE_立即开始.md     # 快速开始指南
│   ├── GUI_v3改进说明.md         # GUI 功能详解
│   ├── 软件分发安全指南.md        # 安全部署指南
│   ├── v3完整方案总结.md         # 完整方案说明
│   ├── EXE快速启动指南.md        # EXE 使用指南
│   ├── 火山引擎集成-快速启动指南.md
│   └── ... 其他文档
│
├── examples/                      # 示例输出
│   ├── 01【人工智能通识课】...    # 示例输出文件
│   └── ... 其他示例
│
├── course_template.dotx           # Word 格式模板
├── .env.example                  # 环境变量示例
├── 打包为EXE.bat                 # EXE 打包脚本
├── 启动工具.bat                  # 快速启动脚本
└── 设置API密钥.ps1              # API 密钥设置脚本
```

---

## 🚀 快速开始

### 推荐方式：使用 GUI（图形界面）

1. 启动程序：
```bash
python core/gui_app_v3.py
```

2. 在菜单栏 ⚙️ 设置中配置 API 密钥
3. 输入课程内容并点击转换

### 命令行方式

```bash
python core/main.py 课程文件.txt
```

---

## 📝 课程文件格式说明

### 必须的字段

```
【课程名称】              - 课程标题
【课程副标题】            - 课程副标题  
【年级】                  - 目标年级
【课程目标】              - 4条目标
【课程简介】              - 课程介绍
【课程特色】              - 3条特色
```

### 每个课时的结构

```
【课时1】标题
【课时目标】4条目标
【课时介绍】课时描述
【当学生理解困难时的知识库提示】教学提示

【任务1】标题
P1
任务内容

P2
任务内容

P3
任务内容

【任务2】...【任务3】...【任务4】...
【任务5】...【任务6】...【任务7】...
【任务8】...
```

**重点**：每个课时必须有 8 个【任务】，每个任务包含 P1、P2、P3 三个子项。

---

## 🎨 核心文件

- `text_template.txt` - 课程模板框架（文本）
- `course_template.dotx` - Word文档模板
- `main.py` - 主程序入口
- `core.py` - 解析引擎
- `word_generator.py` - Word生成器
- `create_course_from_template.py` - 快速创建脚本

---

## 💡 使用示例

### Python脚本中使用

```python
from main import create_new_course, process_course

# 创建新课程模板
create_new_course("小学数学基础", num_lessons=5)

# 生成Word文档
process_course("小学数学基础_未完成_20260226_235939.txt")
```

---

## ✅ 生成的Word文档特点

- 自动应用格式模板
- 清晰的标题分级（Heading 1/2/3）
- 完整的文件夹结构
- 中文字体优化
- 适配打印和屏幕阅读

---

## 📚 文件结构

```
输出目录/
├── 课程名称.docx           (Word文档)
└── images/
    ├── 课程名称01课/
    ├── 课程名称02课/
    ├── 课程名称03课/
    ├── 课程名称04课/
    └── 课程名称05课/
```

---

## 🔧 依赖

```
python-docx>=0.8.11
```

安装所有依赖：
```bash
pip install -r requirements.txt
```

