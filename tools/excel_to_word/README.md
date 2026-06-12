# Excel to Word

本地小工具：从Excel批量生成Word文档，文件名来自Excel列。

## 使用方法

1. 安装依赖：

```bash
pip install -r requirements.txt
```

2. 运行脚本（两种方式）：

**方式一：拖拽文件**
- 直接把 Excel 文件拖到 `excel_to_word.py` 上

**方式二：命令行**
```bash
python excel_to_word.py your_file.xlsx
```

3. 生成的Word文档会输出到Excel同目录的 `output` 文件夹。

## Excel要求

- 默认列名：`序号`、`名称`
- 文档文件名取自 `名称` 列

如果列名不同，请在 `excel_to_word.py` 中修改 `COLUMNS` 和 `FILENAME_COLUMN`。
