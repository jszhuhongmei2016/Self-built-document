"""
Word文档解析模块
用于解析课程Word文档，提取课程信息、课时和任务内容
"""

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import re
from pathlib import Path
from typing import Dict, List, Optional


class CourseWordParser:
    """课程Word文档解析器"""
    
    def extract_course_name(self) -> str:
        """
        从文档第一个标题1提取课程名称
        格式：【课程名称】XXXXX
        
        Returns:
            课程名称字符串
        """
        for paragraph in self.doc.paragraphs:
            text = paragraph.text.strip()
            
            # 检查是否是标题一级别
            if paragraph.style.name.startswith('Heading 1') or paragraph.style.name == '标题 1':
                # 匹配【课程名称】格式
                match = re.search(r'【?课程名称】?[：:]?\s*(.+)', text)
                if match:
                    return match.group(1).strip()
                # 如果第一个标题1不是课程名称格式，使用文件名
                break
        
        # 如果没有找到，使用文件名
        return self.word_file_path.stem
    
    def __init__(self, word_file_path: str):
        """
        初始化解析器
        
        Args:
            word_file_path: Word文档路径
        """
        self.word_file_path = Path(word_file_path)
        self.doc = Document(word_file_path)
        # 从文档中的第一个标题1提取课程名称
        self.course_name = self.extract_course_name()
        
    def extract_course_info(self) -> Dict:
        """
        提取课程基本信息（课程简介部分）
        从第一个标题1（【课程名称】）下面的标题2部分提取
        遇到第二个标题1（如【课时1】）时停止
        
        Returns:
            包含课程目标、课程简介、课程特色、核心问题链的字典
        """
        course_info = {
            '课程目标': '',
            '课程简介': '',
            '课程特色': '',
            '核心问题链': ''
        }
        
        current_section = None
        found_course_name = False
        in_intro_section = False  # 标记是否在课程简介区域
        
        for paragraph in self.doc.paragraphs:
            text = paragraph.text.strip()
            
            # 检查是否是标题一级别
            if paragraph.style.name.startswith('Heading 1') or paragraph.style.name == '标题 1':
                if not found_course_name and '课程名称' in text:
                    # 找到第一个标题1（课程名称）
                    found_course_name = True
                    in_intro_section = True
                elif found_course_name and in_intro_section:
                    # 遇到第二个标题1（如【课时1】），停止收集
                    break
            
            # 只在课程简介区域内处理
            if not in_intro_section:
                continue
            
            # 检查是否是标题二级别的目标关键字
            if paragraph.style.name.startswith('Heading 2') or paragraph.style.name == '标题 2':
                if '课程目标' in text:
                    current_section = '课程目标'
                elif '课程简介' in text:
                    current_section = '课程简介'
                elif '课程特色' in text:
                    current_section = '课程特色'
                elif '核心问题链' in text:
                    current_section = '核心问题链'
                else:
                    # 遇到其他标题二，停止当前章节
                    current_section = None
            elif current_section and text:
                # 收集当前章节的内容（正文）
                if course_info[current_section]:
                    course_info[current_section] += '\n' + text
                else:
                    course_info[current_section] = text
        
        return course_info
    
    def format_course_intro_html(self, course_info: Dict) -> str:
        """
        将课程信息格式化为HTML（用于网页富文本编辑器）
        整体设置两端对齐
        
        Args:
            course_info: 课程信息字典
            
        Returns:
            格式化的HTML字符串
        """
        html_parts = []
        
        for section_name in ['课程目标', '课程简介', '课程特色', '核心问题链']:
            if course_info.get(section_name):
                # 添加标题（h3格式）
                html_parts.append(f'<h3>{section_name}</h3>')
                # 添加内容（段落格式）
                content = course_info[section_name].replace('\n', '<br>')
                html_parts.append(f'<p>{content}</p>')
        
        # 整体用div包裹，设置两端对齐
        return f'<div style="text-align: justify;">{"\n".join(html_parts)}</div>'
    
    def extract_lessons(self) -> List[Dict]:
        """
        提取课时信息（标题一级别，跳过第一个标题1【课程名称】）
        
        Returns:
            课时列表，每个课时包含编号和标题
        """
        lessons = []
        found_course_name = False
        
        for paragraph in self.doc.paragraphs:
            text = paragraph.text.strip()
            
            # 检查是否是标题一级别
            if paragraph.style.name.startswith('Heading 1') or paragraph.style.name == '标题 1':
                # 跳过第一个标题1（课程名称）
                if not found_course_name and '课程名称' in text:
                    found_course_name = True
                    continue
                
                # 匹配【课时N】格式
                match = re.search(r'【?课时\s*(\d+)】?[：:]?\s*(.+)', text)
                if match:
                    lesson_num = int(match.group(1))
                    lesson_title = match.group(2).strip()
                    lessons.append({
                        'number': lesson_num,
                        'title': lesson_title,
                        'full_title': text
                    })
        
        return lessons
    
    def extract_tasks_for_lesson(self, lesson_number: int) -> Dict[int, str]:
        """
        提取指定课时下的任务内容（标题二级别）
        
        Args:
            lesson_number: 课时编号
            
        Returns:
            任务字典，key为任务编号，value为任务内容
        """
        tasks = {}
        current_task_num = None
        in_target_lesson = False
        found_lesson = False
        
        print(f"\n  [调试] 开始解析课时{lesson_number}的任务...")
        
        for paragraph in self.doc.paragraphs:
            text = paragraph.text.strip()
            style = paragraph.style.name
            
            # 检查是否进入目标课时
            if style.startswith('Heading 1') or style == '标题 1':
                match = re.search(r'【?课时\s*(\d+)】?', text)
                if match:
                    current_lesson = int(match.group(1))
                    if current_lesson == lesson_number:
                        in_target_lesson = True
                        found_lesson = True
                        print(f"  [调试] 找到课时{lesson_number}: {text}")
                    else:
                        if in_target_lesson:
                            # 已经遇到下一个课时，停止
                            print(f"  [调试] 遇到课时{current_lesson}，停止解析")
                            break
                        in_target_lesson = False
                    current_task_num = None
                continue
            
            if not in_target_lesson:
                continue
            
            # 检查是否是任务标题（标题二）
            if style.startswith('Heading 2') or style == '标题 2':
                match = re.search(r'【?任务\s*(\d+)】?', text)
                if match:
                    current_task_num = int(match.group(1))
                    tasks[current_task_num] = ''
                    print(f"  [调试] 找到任务{current_task_num}: {text}")
                else:
                    # 遇到非任务的标题二，继续（不退出）
                    print(f"  [调试] 遇到非任务标题2: {text}")
                    pass
            elif current_task_num is not None and text:
                # 收集任务内容
                if tasks[current_task_num]:
                    tasks[current_task_num] += '\n' + text
                else:
                    tasks[current_task_num] = text
                print(f"  [调试] 为任务{current_task_num}添加内容: {text[:30]}...")
        
        if not found_lesson:
            print(f"  [调试] ✗ 未找到课时{lesson_number}")
        elif not tasks:
            print(f"  [调试] ✗ 课时{lesson_number}下没有找到任务（需要标题2格式的【任务N】）")
        else:
            print(f"  [调试] ✓ 课时{lesson_number}共找到 {len(tasks)} 个任务")
        
        return tasks
    
    def get_all_tasks(self) -> Dict[int, Dict[int, str]]:
        """
        获取所有课时的所有任务
        
        Returns:
            嵌套字典，第一层key为课时编号，第二层key为任务编号，value为任务内容
        """
        lessons = self.extract_lessons()
        all_tasks = {}
        
        for lesson in lessons:
            lesson_num = lesson['number']
            all_tasks[lesson_num] = self.extract_tasks_for_lesson(lesson_num)
        
        return all_tasks
    
    def format_task_content_html(self, task_content: str) -> str:
        """
        将任务内容格式化为HTML（两端对齐，清除格式）
        
        Args:
            task_content: 任务内容文本
            
        Returns:
            格式化的HTML字符串
        """
        # 替换换行为<br>
        content = task_content.replace('\n', '<br>')
        # 包裹在段落中，设置两端对齐
        return f'<p style="text-align: justify;">{content}</p>'


def test_parser():
    """测试解析器功能"""
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python word_parser.py <word文件路径>")
        return
    
    word_file = sys.argv[1]
    parser = CourseWordParser(word_file)
    
    print("=" * 50)
    print(f"课程名称: {parser.course_name}")
    print("=" * 50)
    
    # 测试课程信息提取
    print("\n【课程信息】")
    course_info = parser.extract_course_info()
    for key, value in course_info.items():
        print(f"\n{key}:")
        print(value)
    
    # 测试课时提取
    print("\n" + "=" * 50)
    print("【课时列表】")
    lessons = parser.extract_lessons()
    for lesson in lessons:
        print(f"课时{lesson['number']}: {lesson['title']}")
    
    # 测试任务提取
    print("\n" + "=" * 50)
    print("【任务内容】")
    all_tasks = parser.get_all_tasks()
    for lesson_num, tasks in all_tasks.items():
        print(f"\n课时{lesson_num}的任务:")
        for task_num, content in tasks.items():
            print(f"  任务{task_num}: {content[:50]}..." if len(content) > 50 else f"  任务{task_num}: {content}")


if __name__ == "__main__":
    test_parser()
