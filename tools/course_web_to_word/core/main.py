# -*- coding: utf-8 -*-
"""
入口脚本：课程网页转Word工具
"""
import os
import sys
from docx import Document
from core import CourseParser
from cleaner import TextCleaner
from word_generator import WordGenerator

def load_course_text(source: str) -> str:
    """从网址或本地文件加载课程文本"""
    if source.endswith('.docx'):
        # 从Word文件读取
        doc = Document(source)
        text_lines = [para.text for para in doc.paragraphs]
        return '\n'.join(text_lines)
    elif source.startswith('http'):
        # 从网址获取（TODO：需要requests和beautifulsoup4）
        print("网址解析功能开发中...")
        raise NotImplementedError("网址解析功能尚未实现")
    elif os.path.isfile(source):
        # 从文本文件读取
        with open(source, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        raise FileNotFoundError(f"找不到文件：{source}")

def process_course(source: str, output_dir: str = '.') -> str:
    """处理课程文档的完整流程"""
    print(f"[1/4] 加载课程内容: {source}")
    course_text = load_course_text(source)
    
    print("[2/4] 解析课程结构...")
    parser = CourseParser(course_text)
    course_doc = parser.parse()
    
    print("[3/4] 清洗文本内容...")
    cleaner = TextCleaner()
    if course_doc.metadata.course_name:
        course_doc.metadata.course_name = cleaner.clean_all(course_doc.metadata.course_name)
    if course_doc.metadata.course_subtitle:
        course_doc.metadata.course_subtitle = cleaner.clean_all(course_doc.metadata.course_subtitle)
    
    print("[4/4] 生成Word文档和文件夹结构...")
    generator = WordGenerator(output_dir)
    output_file = generator.generate(course_doc)
    
    print(f"\n✓ 成功生成: {output_file}")
    print(f"\n文件夹结构:")
    course_name = course_doc.metadata.course_name
    course_folder = os.path.dirname(output_file)
    print(f"  {course_name}/")
    print(f"    ├─ {course_name}.docx")
    print(f"    └─ images/")
    for i in range(1, len(course_doc.sections) + 1):
        section_name = f"{course_name}{i:02d}课"
        prefix = "       └─" if i == len(course_doc.sections) else "       ├─"
        print(f"{prefix} {section_name}/")
    
    return output_file

def interactive_mode():
    """交互式模式"""
    print("\n=== 课程网页转Word工具 ===")
    print("支持格式: .docx 文件")
    source = input("请输入课程文件路径（或拖放文件）: ").strip().strip('"').strip("'")
    
    if not source:
        print("错误：路径不能为空")
        return
    
    if not os.path.exists(source):
        print(f"错误：文件不存在 - {source}")
        return
    
    output_dir = os.path.dirname(source) or '.'
    try:
        process_course(source, output_dir)
    except Exception as e:
        print(f"✗ 处理失败: {e}")
        import traceback
        traceback.print_exc()

def create_new_course(course_name: str, num_lessons: int = 5) -> str:
    """
    快速创建新的课程模板文件
    
    Args:
        course_name: 课程名称
        num_lessons: 课时数（默认5个课时）
    
    Returns:
        生成的文件路径
    
    使用示例:
        from main import create_new_course
        create_new_course("小学数学基础", num_lessons=5)
    """
    from datetime import datetime
    
    template_path = os.path.join(os.path.dirname(__file__), 'text_template.txt')
    
    if not os.path.exists(template_path):
        print(f"❌ 错误: 模板文件不存在: {template_path}")
        return None
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_filename = f"{course_name}_未完成_{timestamp}.txt"
    new_filepath = os.path.join(os.path.dirname(__file__), new_filename)
    
    try:
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        with open(new_filepath, 'w', encoding='utf-8') as f:
            f.write(template_content)
        
        print(f"✓ 新课程文件已创建!")
        print(f"  文件名: {new_filename}")
        print(f"  路径: {new_filepath}")
        print()
        print("📝 请在文本编辑器中打开此文件，将 [填入...] 替换为实际内容")
        print()
        print("完成编辑后，使用以下命令生成Word文档:")
        print(f"  python -c \"from main import process_course; process_course('{new_filename}')\"")
        
        return new_filepath
        
    except Exception as e:
        print(f"❌ 错误: 创建文件失败 - {e}")
        return None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # 命令行模式
        source = sys.argv[1]
        output_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(source) or '.'
        try:
            process_course(source, output_dir)
        except Exception as e:
            print(f"✗ 处理失败: {e}")
            import traceback
            traceback.print_exc()
    else:
        # 交互式模式
        interactive_mode()
