# 文档处理工具集

一套用于处理文档、Excel等的自动化小工具。

## 工具列表

### 1. Excel转Word (excel_to_word)
批量从Excel生成Word文档，文件名来自Excel列。

**使用方法：**
- 进入 `tools/excel_to_word/` 文件夹
- 把Excel文件拖到 `运行.bat` 上

**详细说明：** [tools/excel_to_word/README.md](tools/excel_to_word/README.md)

### 2. 批量图片压缩与缩放 (image_resize)
批量调整图片尺寸并压缩，保持原始扩展名。

**使用方法：**
- 进入 `tools/image_resize/` 文件夹
- 把图片文件夹拖到 `运行.bat` 上

**详细说明：** [tools/image_resize/README.md](tools/image_resize/README.md)

### 3. Word 引号纠正（批处理）(word_quote_fixer)
批量修正 `.docx` 中前后颠倒的中文双引号（如 `”内容“` -> `“内容”`）。

**使用方法：**
- 进入 `tools/word_quote_fixer/` 文件夹
- 双击 `运行.bat`，或把文件/文件夹拖到 `运行.bat` 上

**详细说明：** [tools/word_quote_fixer/README.md](tools/word_quote_fixer/README.md)

### 4. 课程文档批处理（任务结构调整）(course_task_docx_editor_v2)
按 `【课时n】/【任务n】/Pn` 文本标记识别结构，批量调整 Word 文档中的任务标题、子任务标识与指定正文。

**使用方法：**
- 进入 `tools/course_task_docx_editor_v2/` 文件夹
- 双击 `运行.bat`，或拖拽文件/文件夹到 `运行.bat`

**详细说明：** [tools/course_task_docx_editor_v2/README.md](tools/course_task_docx_editor_v2/README.md)

---

## 环境配置

**首次使用需要：**
1. 安装 Python 3.12+
2. 创建虚拟环境（已完成）
3. 各工具依赖在各自文件夹内

## 添加新工具

1. 在 `tools/` 下创建新文件夹
2. 添加工具代码、README 和使用说明
3. 更新此文档的工具列表
