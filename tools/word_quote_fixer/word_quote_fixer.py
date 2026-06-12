import argparse
import re
import sys
from pathlib import Path
from typing import Iterable, List

from docx import Document

REVERSED_QUOTE_PATTERN = re.compile(r'”([^“”\r\n]+?)“')


def fix_reversed_quotes(text: str) -> tuple[str, int]:
    total = 0
    updated = text
    while True:
        updated, count = REVERSED_QUOTE_PATTERN.subn(r'“\1”', updated)
        total += count
        if count == 0:
            break
    return updated, total


def fix_paragraph_runs(paragraph) -> int:
    if not paragraph.runs:
        return 0

    original_chunks = [run.text for run in paragraph.runs]
    original_text = "".join(original_chunks)
    fixed_text, count = fix_reversed_quotes(original_text)

    if count == 0:
        return 0

    index = 0
    for run, chunk in zip(paragraph.runs, original_chunks):
        length = len(chunk)
        run.text = fixed_text[index:index + length]
        index += length

    return count


def iter_cell_paragraphs(cell) -> Iterable:
    for paragraph in cell.paragraphs:
        yield paragraph
    for table in cell.tables:
        yield from iter_table_paragraphs(table)


def iter_table_paragraphs(table) -> Iterable:
    for row in table.rows:
        for cell in row.cells:
            yield from iter_cell_paragraphs(cell)


def iter_document_paragraphs(document: Document) -> Iterable:
    for paragraph in document.paragraphs:
        yield paragraph

    for table in document.tables:
        yield from iter_table_paragraphs(table)

    for section in document.sections:
        for paragraph in section.header.paragraphs:
            yield paragraph
        for table in section.header.tables:
            yield from iter_table_paragraphs(table)

        for paragraph in section.footer.paragraphs:
            yield paragraph
        for table in section.footer.tables:
            yield from iter_table_paragraphs(table)


def collect_docx_files(paths: List[Path], recursive: bool) -> List[Path]:
    files: List[Path] = []

    for path in paths:
        if path.is_file() and path.suffix.lower() == ".docx" and not path.name.startswith("~$"):
            files.append(path)
            continue

        if path.is_dir():
            pattern = "**/*.docx" if recursive else "*.docx"
            for file in path.glob(pattern):
                if file.is_file() and not file.name.startswith("~$"):
                    files.append(file)

    unique_sorted_files = sorted(set(file.resolve() for file in files))
    return unique_sorted_files


def backup_file(path: Path) -> Path:
    backup_path = path.with_suffix(".bak.docx")
    if not backup_path.exists():
        backup_path.write_bytes(path.read_bytes())
    return backup_path


def process_docx_file(file_path: Path, create_backup: bool) -> tuple[int, bool]:
    if create_backup:
        backup_file(file_path)

    document = Document(file_path)
    total_fixes = 0

    for paragraph in iter_document_paragraphs(document):
        total_fixes += fix_paragraph_runs(paragraph)

    if total_fixes > 0:
        document.save(file_path)
        return total_fixes, True

    return 0, False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="批量修正 Word(.docx) 里前后颠倒的中文双引号：将 ”内容“ 改为 “内容”"
    )
    parser.add_argument(
        "paths",
        nargs="*",
        default=["."],
        help="要处理的文件或文件夹（不传则处理当前目录）",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="目录模式下不递归子目录",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="不生成 .bak.docx 备份文件",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_paths = [Path(p).expanduser().resolve() for p in args.paths]

    docx_files = collect_docx_files(input_paths, recursive=not args.no_recursive)
    if not docx_files:
        print("未找到可处理的 .docx 文件。")
        return 1

    total_files_changed = 0
    total_quote_fixes = 0

    print(f"待处理文件数：{len(docx_files)}")
    for file_path in docx_files:
        try:
            fixes, changed = process_docx_file(file_path, create_backup=not args.no_backup)
        except Exception as exc:  # noqa: BLE001
            print(f"[失败] {file_path}: {exc}")
            continue

        if changed:
            total_files_changed += 1
            total_quote_fixes += fixes
            print(f"[已修正] {file_path}  共 {fixes} 处")
        else:
            print(f"[无改动] {file_path}")

    print("-" * 40)
    print(f"完成：修改文件 {total_files_changed} 个，总修正 {total_quote_fixes} 处。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
