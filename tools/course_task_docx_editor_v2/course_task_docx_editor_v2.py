import argparse
import re
import sys
import traceback
import unicodedata
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

CORE_CHAIN_TITLE = "【核心问题链】"
TASK5_INTRO = "选择下面的问题回答，或者和同伴讨论，有条件的话，也可以和AI讨论。"

TASK2_NEW = "【任务2】AI的邀请函/导学任务"
TASK3_NEW = "【任务3】AI视界旅程/观看视频"
TASK5_NEW = "【任务5】AI实验室/和AI一起讨论吧"

TASK_RE = re.compile(r"^【?\s*任务\s*(\d+)\s*】")
LESSON_RE = re.compile(r"^【?\s*课时\s*(\d+)\s*】")
P_MARKER_RE = re.compile(r"^P\s*\d+$", re.IGNORECASE)
LESSON_INTRO_RE = re.compile(r"^【?\s*课时介绍\s*】?")
KNOWLEDGE_BASE_RE = re.compile(r"^【?\s*知识库\s*】?")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "").strip()


def text_of(p: Paragraph) -> str:
    try:
        return p.text or ""
    except Exception:
        return ""


def is_blank(p: Paragraph) -> bool:
    return normalize(text_of(p)) == ""


def parse_task_no(p: Paragraph) -> Optional[int]:
    m = TASK_RE.match(normalize(text_of(p)))
    if not m:
        return None
    return int(m.group(1))


def is_lesson_heading(p: Paragraph) -> bool:
    return LESSON_RE.match(normalize(text_of(p))) is not None


def is_p_marker(p: Paragraph) -> bool:
    return P_MARKER_RE.match(normalize(text_of(p))) is not None


def is_lesson_intro_or_knowledge(p: Paragraph) -> bool:
    txt = normalize(text_of(p))
    return LESSON_INTRO_RE.match(txt) is not None or KNOWLEDGE_BASE_RE.match(txt) is not None


def delete_paragraph(p: Paragraph) -> None:
    el = p._element
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def insert_after(p: Paragraph, text: str = "", style_name: Optional[str] = None) -> Paragraph:
    new_p = OxmlElement("w:p")
    p._p.addnext(new_p)
    new_para = Paragraph(new_p, p._parent)
    if text:
        new_para.add_run(text)
    if style_name:
        try:
            new_para.style = style_name
        except Exception:
            pass
    return new_para


def collect_docx_files(paths: Sequence[Path], recursive: bool) -> List[Path]:
    files: List[Path] = []
    for p in paths:
        if p.is_file() and p.suffix.lower() == ".docx" and not p.name.startswith("~$"):
            files.append(p.resolve())
        elif p.is_dir():
            pattern = "**/*.docx" if recursive else "*.docx"
            for file in p.glob(pattern):
                if file.is_file() and file.suffix.lower() == ".docx" and not file.name.startswith("~$"):
                    files.append(file.resolve())
    return sorted(set(files))


def backup_file(path: Path) -> None:
    backup = path.with_suffix(".bak.docx")
    if not backup.exists():
        backup.write_bytes(path.read_bytes())


def remove_all_blank_lines(doc: Document) -> int:
    paragraphs = list(doc.paragraphs)
    to_delete = [p for p in paragraphs if is_blank(p)]
    for p in to_delete:
        delete_paragraph(p)
    return len(to_delete)


def find_first_lesson_index(paragraphs: List[Paragraph]) -> Optional[int]:
    for idx, p in enumerate(paragraphs):
        if is_lesson_heading(p):
            return idx
    return None


def ensure_core_chain(doc: Document) -> int:
    paragraphs = list(doc.paragraphs)
    if not paragraphs:
        doc.add_paragraph(CORE_CHAIN_TITLE)
        doc.add_paragraph("")
        return 1

    first_lesson_idx = find_first_lesson_index(paragraphs)
    section_end = first_lesson_idx if first_lesson_idx is not None else len(paragraphs)

    for p in paragraphs[:section_end]:
        if normalize(text_of(p)) == normalize(CORE_CHAIN_TITLE):
            return 0

    # 找到课程信息区中最后一个标题二（如【课程目标】【课程简介】【课程特色】）
    last_heading2_idx = None
    last_heading2_style = None
    heading2_markers = ["【课程目标】", "【课程简介】", "【课程特色】", "【课程"]
    
    for i, p in enumerate(paragraphs[:section_end]):
        txt = normalize(text_of(p))
        for marker in heading2_markers:
            if txt.startswith(marker):
                last_heading2_idx = i
                try:
                    last_heading2_style = p.style.name
                except Exception:
                    last_heading2_style = None
                break
    
    # 找到插入位置：课时1之前的最后一个段落
    if section_end > 0:
        anchor = paragraphs[section_end - 1]
    else:
        anchor = paragraphs[0]
    
    style_name = last_heading2_style or "Heading 2"

    h2 = insert_after(anchor, CORE_CHAIN_TITLE, style_name=style_name)
    insert_after(h2, "")
    return 1


def find_task_block_end(paragraphs: List[Paragraph], start_idx: int) -> int:
    i = start_idx + 1
    while i < len(paragraphs):
        if parse_task_no(paragraphs[i]) is not None or is_lesson_heading(paragraphs[i]):
            return i
        i += 1
    return len(paragraphs)


def remove_p_markers(paragraphs: List[Paragraph], start: int, end: int, only_nums: Optional[set[int]] = None) -> int:
    to_delete: List[Paragraph] = []
    for p in paragraphs[start:end]:
        if not is_p_marker(p):
            continue
        if only_nums is not None:
            n_text = re.sub(r"\D", "", normalize(text_of(p)))
            if not n_text:
                continue
            if int(n_text) not in only_nums:
                continue
        to_delete.append(p)

    for p in to_delete:
        delete_paragraph(p)
    return len(to_delete)


def normalize_task_title(paragraph: Paragraph, new_title: str) -> int:
    if normalize(text_of(paragraph)) != normalize(new_title):
        paragraph.text = new_title
        return 1
    return 0


def is_task_body_already_blank(paragraphs: List[Paragraph], task_idx: int) -> bool:
    end = find_task_block_end(paragraphs, task_idx)
    body = paragraphs[task_idx + 1:end]
    return len(body) == 1 and is_blank(body[0])


def clear_task_body_and_add_blank(paragraphs: List[Paragraph], task_idx: int) -> int:
    if is_task_body_already_blank(paragraphs, task_idx):
        return 0
    end = find_task_block_end(paragraphs, task_idx)
    deleted = 0
    for j in range(end - 1, task_idx, -1):
        delete_paragraph(paragraphs[j])
        deleted += 1
    insert_after(paragraphs[task_idx], "")
    return deleted


def ensure_task5_intro(doc: Document, task_idx: int) -> int:
    paragraphs = list(doc.paragraphs)
    if task_idx + 1 < len(paragraphs):
        if normalize(text_of(paragraphs[task_idx + 1])) == normalize(TASK5_INTRO):
            return 0
    insert_after(paragraphs[task_idx], TASK5_INTRO)
    return 1


def find_section_end(paragraphs: List[Paragraph], start_idx: int) -> int:
    """找到当前标题二区块的结束位置（下一个标题二或标题一或文档结尾）"""
    i = start_idx + 1
    while i < len(paragraphs):
        txt = normalize(text_of(paragraphs[i]))
        if parse_task_no(paragraphs[i]) is not None:
            return i
        if is_lesson_heading(paragraphs[i]):
            return i
        if is_lesson_intro_or_knowledge(paragraphs[i]):
            return i
        i += 1
    return len(paragraphs)


def remove_lesson_intro_and_knowledge(doc: Document, verbose: bool = False) -> int:
    """删除【课时介绍】【知识库】及其下面的正文"""
    deleted_total = 0
    changed = True
    
    while changed:
        changed = False
        paragraphs = list(doc.paragraphs)
        
        for i, p in enumerate(paragraphs):
            if is_lesson_intro_or_knowledge(p):
                if verbose:
                    print(f"  [发现] 准备删除: {text_of(p)[:50]}")
                
                end = find_section_end(paragraphs, i)
                
                for j in range(end - 1, i - 1, -1):
                    delete_paragraph(paragraphs[j])
                    deleted_total += 1
                
                changed = True
                break
    
    return deleted_total


def debug_print_structure(doc: Document) -> None:
    """打印文档结构，用于调试"""
    print("\n=== 文档结构调试输出 ===")
    paragraphs = list(doc.paragraphs)
    for i, p in enumerate(paragraphs):
        txt = normalize(text_of(p))
        if not txt:
            continue
        
        prefix = ""
        if is_lesson_heading(p):
            prefix = "[课时] "
        elif parse_task_no(p) is not None:
            prefix = f"[任务{parse_task_no(p)}] "
        elif is_p_marker(p):
            prefix = "[P标记] "
        elif is_lesson_intro_or_knowledge(p):
            prefix = "[课时介绍/知识库] "
        
        display_txt = txt[:60] + ("..." if len(txt) > 60 else "")
        print(f"  {i:3d}: {prefix}{display_txt}")
    print("=== 结构输出结束 ===\n")


def process_document(doc: Document, verbose: bool = False) -> dict:
    stats = {
        "blank_deleted": 0,
        "core_chain_added": 0,
        "task_title_changed": 0,
        "content_deleted": 0,
        "p_marker_deleted": 0,
        "intro_added": 0,
        "lesson_intro_deleted": 0,
    }

    if verbose:
        print("  [步骤] 删除空行...")
    stats["blank_deleted"] += remove_all_blank_lines(doc)
    
    if verbose:
        print("  [步骤] 删除【课时介绍】【知识库】...")
    stats["lesson_intro_deleted"] += remove_lesson_intro_and_knowledge(doc, verbose)
    
    if verbose:
        print("  [步骤] 添加【核心问题链】...")
    stats["core_chain_added"] += ensure_core_chain(doc)

    if verbose:
        print("  [步骤] 处理任务...")
        
    changed = True
    while changed:
        changed = False
        paragraphs = list(doc.paragraphs)

        for i, p in enumerate(paragraphs):
            task_no = parse_task_no(p)
            if task_no is None:
                continue

            end = find_task_block_end(paragraphs, i)

            if task_no == 1:
                deleted = remove_p_markers(paragraphs, i + 1, end)
                if deleted:
                    stats["p_marker_deleted"] += deleted
                    changed = True
                    break

            elif task_no == 2:
                title_changed = normalize_task_title(p, TASK2_NEW)
                stats["task_title_changed"] += title_changed
                content_deleted = clear_task_body_and_add_blank(paragraphs, i)
                stats["content_deleted"] += content_deleted
                if title_changed or content_deleted:
                    changed = True
                    break

            elif task_no == 3:
                title_changed = normalize_task_title(p, TASK3_NEW)
                stats["task_title_changed"] += title_changed
                content_deleted = clear_task_body_and_add_blank(paragraphs, i)
                stats["content_deleted"] += content_deleted
                if title_changed or content_deleted:
                    changed = True
                    break

            elif task_no == 5:
                title_changed = normalize_task_title(p, TASK5_NEW)
                stats["task_title_changed"] += title_changed
                if title_changed:
                    changed = True
                    break
                deleted = remove_p_markers(paragraphs, i + 1, end, only_nums={1, 2})
                if deleted:
                    stats["p_marker_deleted"] += deleted
                    changed = True
                    break
                added = ensure_task5_intro(doc, i)
                if added:
                    stats["intro_added"] += added
                    changed = True
                    break

            elif task_no in {6, 7, 8}:
                deleted = remove_p_markers(paragraphs, i + 1, end)
                if deleted:
                    stats["p_marker_deleted"] += deleted
                    changed = True
                    break

    return stats


def process_file(path: Path, no_backup: bool, dry_run: bool, debug: bool = False) -> Tuple[bool, dict]:
    if not dry_run and not no_backup:
        backup_file(path)

    doc = Document(path)
    
    if debug:
        debug_print_structure(doc)
    
    before = doc._element.xml
    stats = process_document(doc, verbose=debug)
    after = doc._element.xml

    changed = before != after
    if changed and not dry_run:
        doc.save(path)
    return changed, stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="课程文档规则化批处理 v2")
    parser.add_argument("paths", nargs="*", default=["."], help="待处理文件或目录")
    parser.add_argument("--no-recursive", action="store_true", help="目录模式下不递归子目录")
    parser.add_argument("--no-backup", action="store_true", help="不生成 .bak.docx 备份")
    parser.add_argument("--dry-run", action="store_true", help="仅预览，不写回")
    parser.add_argument("--debug", action="store_true", help="输出调试信息，显示文档结构")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = [Path(p).expanduser().resolve() for p in args.paths]
    files = collect_docx_files(paths, recursive=not args.no_recursive)

    if not files:
        print("未找到 .docx 文件")
        return 1

    print(f"待处理文件：{len(files)}")
    if args.dry_run:
        print("预览模式：不写回文件")

    total_changed = 0
    total = {
        "blank_deleted": 0,
        "core_chain_added": 0,
        "task_title_changed": 0,
        "content_deleted": 0,
        "p_marker_deleted": 0,
        "intro_added": 0,
        "lesson_intro_deleted": 0,
    }

    for file in files:
        try:
            changed, stats = process_file(file, no_backup=args.no_backup, dry_run=args.dry_run, debug=args.debug)
        except Exception as exc:  # noqa: BLE001
            print(f"[失败] {file}: {exc}")
            traceback.print_exc()
            continue

        if changed:
            total_changed += 1
            for k in total:
                total[k] += stats.get(k, 0)
            print(f"[{'预览将修改' if args.dry_run else '已修改'}] {file}")
        else:
            print(f"[无改动] {file}")

    print("-" * 60)
    print(f"完成：共修改文件 {total_changed} 个")
    print(
        "统计："
        f"删除空行 {total['blank_deleted']} 段，"
        f"删除课时介绍/知识库 {total['lesson_intro_deleted']} 段，"
        f"新增核心问题链 {total['core_chain_added']} 处，"
        f"任务标题改名 {total['task_title_changed']} 处，"
        f"删除正文段落 {total['content_deleted']} 段，"
        f"删除P标识 {total['p_marker_deleted']} 个，"
        f"新增任务5导语 {total['intro_added']} 处"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
