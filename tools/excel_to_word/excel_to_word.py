import os
import re
import sys

import pandas as pd
from docx import Document

# Excel column names to export.
COLUMNS = ["命名"]
FILENAME_COLUMN = "命名"


def sanitize_filename(name: str) -> str:
    name = name.strip()
    name = re.sub(r"[\\/:*?\"<>|]", "_", name)
    return name or "未命名"


def pick_excel_file() -> str:
    if len(sys.argv) > 1:
        return sys.argv[1]
    else:
        print("请将Excel文件拖到此脚本上，或者在命令行中执行：")
        print("python excel_to_word.py your_file.xlsx")
        input("\n按回车键退出...")
        sys.exit(0)


def build_doc(row: pd.Series) -> Document:
    doc = Document()
    doc.add_heading("信息", level=1)
    for col in COLUMNS:
        value = "" if pd.isna(row.get(col)) else str(row.get(col))
        doc.add_paragraph(f"{col}: {value}")
    return doc


def ensure_unique_path(base_path: str) -> str:
    if not os.path.exists(base_path):
        return base_path
    base, ext = os.path.splitext(base_path)
    counter = 1
    while True:
        candidate = f"{base}_{counter}{ext}"
        if not os.path.exists(candidate):
            return candidate
        counter += 1


def main() -> None:
    excel_path = pick_excel_file()
    if not excel_path:
        return

    try:
        df = pd.read_excel(excel_path)
    except Exception as exc:
        print(f"错误：无法读取Excel文件\n{exc}")
        input("\n按回车键退出...")
        return

    missing_cols = [col for col in COLUMNS if col not in df.columns]
    if missing_cols:
        print(f"错误：Excel中缺少列: {', '.join(missing_cols)}")
        print(f"当前Excel的列有: {', '.join(df.columns.tolist())}")
        input("\n按回车键退出...")
        return

    output_dir = os.path.join(os.path.dirname(excel_path), "output")
    os.makedirs(output_dir, exist_ok=True)

    success_count = 0
    for _, row in df.iterrows():
        name_value = "" if pd.isna(row.get(FILENAME_COLUMN)) else str(row.get(FILENAME_COLUMN))
        filename = sanitize_filename(name_value)
        doc_path = os.path.join(output_dir, f"{filename}.docx")
        doc_path = ensure_unique_path(doc_path)

        doc = build_doc(row)
        doc.save(doc_path)
        success_count += 1

    print(f"\n✅ 已生成 {success_count} 个Word文档")
    print(f"📁 输出目录: {output_dir}")
    input("\n按回车键退出...")


if __name__ == "__main__":
    main()
