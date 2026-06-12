# -*- coding: utf-8 -*-
"""
完整流程脚本：网页 → AI理解 → Word文档
"""
import os
import sys
from ai_processor import process_webpage_to_course
from core import CourseParser
from word_generator import WordGenerator


def webpage_to_word(
    webpage_url_or_content: str,
    course_name: str,
    output_dir: str = '.',
    api_key: str = None,
    is_html: bool = False
) -> str:
    """
    完整流程：网页 → AI理解 → 解析 → Word生成
    
    Args:
        webpage_url_or_content: 网页URL、HTML或文本内容
        course_name: 课程名称
        output_dir: 输出目录
        api_key: OpenAI API密钥
        is_html: 是否为HTML格式
    
    Returns:
        生成的Word文件路径
    
    【使用示例】
    
    # 方式1：通过Gemini(Google AI)的链接
    result = webpage_to_word(
        webpage_url_or_content="https://gemini.google.com/... (某个课程链接)",
        course_name="《银河铁道之夜》精读课程",
        api_key="sk-your-api-key"
    )
    
    # 方式2：直接传入文本内容
    with open("course.txt", "r", encoding="utf-8") as f:
        content = f.read()
    result = webpage_to_word(
        webpage_url_or_content=content,
        course_name="我的课程",
        api_key="sk-your-api-key"
    )
    """
    
    print("\n" + "=" * 80)
    print("【网页→AI理解→Word完整流程】")
    print("=" * 80)
    
    # 第1步：网页 → AI理解 → 结构化文本
    print("\n【第1步】网页内容 → AI理解 → 结构化文本")
    print("-" * 80)
    
    # 创建临时文件保存AI生成的结构化文本
    temp_course_file = os.path.join(output_dir, f"_temp_{course_name}.txt")
    
    course_text = process_webpage_to_course(
        webpage_url_or_content=webpage_url_or_content,
        course_name=course_name,
        output_file=temp_course_file,
        api_key=api_key,
        is_html=is_html
    )
    
    # 第2步：结构化文本 → 解析
    print("\n【第2步】结构化文本 → 课程结构解析")
    print("-" * 80)
    
    parser = CourseParser(course_text)
    course_doc = parser.parse()
    print(f"✓ 解析完成:")
    print(f"  - 课程名: {course_doc.metadata.course_name}")
    print(f"  - 课时数: {len(course_doc.sections)}")
    print(f"  - 总任务数: {sum(len(s.tasks) for s in course_doc.sections)}")
    
    # 第3步：课程结构 → Word文档
    print("\n【第3步】课程结构 → Word文档生成")
    print("-" * 80)
    
    generator = WordGenerator(output_dir)
    output_file = generator.generate(course_doc)
    
    # 清理临时文件
    if os.path.exists(temp_course_file):
        os.remove(temp_course_file)
    
    print("\n" + "=" * 80)
    print("【完成！】")
    print("=" * 80)
    print(f"✓ Word文档已生成: {output_file}\n")
    
    return output_file


def interactive_mode():
    """交互式模式"""
    print("\n" + "=" * 80)
    print("【网页→Word一键生成工具】")
    print("=" * 80)
    print("\n请提供以下信息:\n")
    
    # 获取API密钥
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("⚠️  OpenAI API密钥未在环境变量中找到")
        print("请输入你的API密钥（或按Enter跳过，使用--api-key参数）:")
        api_key = input().strip()
        if not api_key:
            print("✗ 需要API密钥才能继续")
            return
    else:
        print(f"✓ 已检测到OpenAI API密钥")
    
    # 获取网页URL或内容
    print("\n请输入网页URL或文件路径（或粘贴HTML/文本内容）:")
    print("示例: https://gemini.google.com/... 或 C:\\course.html")
    source = input().strip().strip('"').strip("'")
    
    if not source:
        print("✗ 输入不能为空")
        return
    
    # 判断是否为URL
    is_url = source.startswith("http://") or source.startswith("https://")
    is_file = os.path.isfile(source)
    is_html = False
    
    if is_url:
        print(f"✓ 识别为URL: {source}")
        content = source
    elif is_file:
        with open(source, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"✓ 已读取文件: {source}")
        is_html = source.lower().endswith('.html')
    else:
        # 直接作为文本内容
        content = source
        print(f"✓ 识别为文本内容 ({len(content)} 字符)")
    
    # 获取课程名称
    print("\n请输入课程名称:")
    course_name = input().strip()
    if not course_name:
        course_name = "我的课程"
        print(f"✓ 使用默认名称: {course_name}")
    
    # 获取输出目录
    print("\n请输入输出目录 (按Enter使用当前目录):")
    output_dir = input().strip().strip('"').strip("'") or '.'
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    try:
        webpage_to_word(
            webpage_url_or_content=content,
            course_name=course_name,
            output_dir=output_dir,
            api_key=api_key,
            is_html=is_html
        )
    except Exception as e:
        print(f"\n✗ 处理失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="网页→AI理解→Word文档一键生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
【快速开始】

1. 设置你的OpenAI API密钥:
   SET OPENAI_API_KEY=sk-your-api-key    (Windows)
   export OPENAI_API_KEY=sk-your-api-key (Mac/Linux)

2. 使用脚本:
   python webpage_to_word.py --url "https://example.com/course" --name "课程名"
   
   或者交互式
   python webpage_to_word.py

【参数说明】
  --url URL          网页URL或本地文件路径
  --name NAME        课程名称
  --html             输入是HTML格式
  --api-key KEY      OpenAI API密钥（可以用--api-key或环境变量）
  --output DIR       输出目录

【示例】
  python webpage_to_word.py --url "gemini.google.com/..." --name "《银河铁道之夜》"
  python webpage_to_word.py --url "course.html" --html --name "课程"
  python webpage_to_word.py  # 交互式模式
        """
    )
    
    parser.add_argument('--url', type=str, help='网页URL、HTML文件或文本文件路径')
    parser.add_argument('--name', type=str, help='课程名称')
    parser.add_argument('--html', action='store_true', help='输入是HTML格式')
    parser.add_argument('--api-key', type=str, help='OpenAI API密钥')
    parser.add_argument('--output', type=str, default='.', help='输出目录')
    
    args = parser.parse_args()
    
    # 如果提供了URL和名称，使用命令行模式
    if args.url and args.name:
        api_key = args.api_key or os.getenv('OPENAI_API_KEY')
        if not api_key:
            print("✗ 错误: 需要提供API密钥")
            print("使用 --api-key 或设置环境变量 OPENAI_API_KEY")
            sys.exit(1)
        
        try:
            webpage_to_word(
                webpage_url_or_content=args.url,
                course_name=args.name,
                output_dir=args.output,
                api_key=api_key,
                is_html=args.html
            )
        except Exception as e:
            print(f"✗ 处理失败: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    else:
        # 交互式模式
        interactive_mode()
