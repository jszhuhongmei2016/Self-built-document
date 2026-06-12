# -*- coding: utf-8 -*-
"""
核心数据模型和解析逻辑
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict
import re

@dataclass
class Task:
    """任务（包括P1、P2等子任务）"""
    name: str
    content: str = ""
    subtasks: List[tuple] = field(default_factory=list)  # [(P1, content), (P2, content), ...]
    
@dataclass
class CourseSection:
    """课时"""
    title: str
    introduction: str = ""
    knowledge_base: str = ""
    tasks: List[Task] = field(default_factory=list)

@dataclass
class CourseMetadata:
    """课程元数据"""
    course_name: str = ""
    course_subtitle: str = ""
    grade: str = ""
    category: str = ""
    venue: str = ""
    course_targets: List[str] = field(default_factory=list)
    course_summary: str = ""
    course_features: List[str] = field(default_factory=list)
    core_questions: List[tuple] = field(default_factory=list)  # [(01课, content), (02课, content), ...]

@dataclass
class CourseDocument:
    """完整课程文档"""
    metadata: CourseMetadata
    sections: List[CourseSection] = field(default_factory=list)


class CourseParser:
    """课程内容解析器"""
    
    def __init__(self, text_content: str):
        self.text = text_content
        self.lines = text_content.split('\n')
        self.doc = CourseDocument(metadata=CourseMetadata())
    
    def parse(self) -> CourseDocument:
        """主解析函数"""
        self._parse_metadata()
        self._parse_sections()
        return self.doc
    
    def _parse_metadata(self):
        """解析课程基础信息"""
        meta = self.doc.metadata
        
        for i, line in enumerate(self.lines):
            line = line.strip()
            
            if line.startswith('【课程名称】'):
                meta.course_name = line.replace('【课程名称】', '').strip()
            elif line.startswith('【课程副标题】'):
                meta.course_subtitle = line.replace('【课程副标题】', '').strip()
            elif line.startswith('【年级】'):
                meta.grade = line.replace('【年级】', '').strip()
            elif line.startswith('【分类】'):
                meta.category = line.replace('【分类】', '').strip()
            elif line.startswith('【场馆】'):
                meta.venue = line.replace('【场馆】', '').strip()
            elif line.startswith('【课程目标】'):
                meta.course_targets = self._extract_list_content(i, '【课程简介】')
            elif line.startswith('【课程简介】'):
                meta.course_summary = self._extract_section_content(i)
            elif line.startswith('【课程特色】'):
                meta.course_features = self._extract_list_content(i, '【核心问题链】')
            elif line.startswith('【核心问题链】'):
                meta.core_questions = self._extract_core_questions(i)
    
    def _parse_sections(self):
        """解析课时"""
        section_pattern = r'【课时(\d+)】(.+?)$'
        
        for i, line in enumerate(self.lines):
            match = re.search(section_pattern, line.strip())
            if match:
                section_num = match.group(1)
                section_title = match.group(2)
                section = self._parse_single_section(i, section_num, section_title)
                self.doc.sections.append(section)
    
    def _parse_single_section(self, start_idx: int, section_num: str, section_title: str) -> CourseSection:
        """解析单个课时"""
        section = CourseSection(title=section_title)
        
        # 找课时目标、介绍、知识库、任务
        j = start_idx
        while j < len(self.lines):
            line = self.lines[j].strip()
            
            if j > start_idx and re.match(r'^【课时\d+】', line):
                # 下一个课时开始，停止
                break
            
            if line.startswith('【课时目标】'):
                # 提取课时目标（目标是列表形式）
                j += 1
                while j < len(self.lines):
                    target_line = self.lines[j].strip()
                    if target_line.startswith('【') or target_line == '':
                        break
                    if target_line and not target_line.startswith('【'):
                        section_targets = self._extract_list_content(j - 1, '【课时介绍】')
                        break
                    j += 1
            elif line.startswith('【课时介绍】'):
                section.introduction = self._extract_section_content(j)
            elif line.startswith('【当学生理解困难时的知识库提示】') or line.startswith('【知识库】'):
                section.knowledge_base = self._extract_until_next_bracket(j)
            elif re.match(r'^【任务\d+】', line):
                task_match = re.search(r'^【任务\d+】(.+?)$', line)
                if task_match:
                    task_name = task_match.group(1)  # 保留完整标题，包括"/"后的教学模式
                    task = self._parse_task(j, task_name)
                    section.tasks.append(task)
            
            j += 1
        
        return section
    
    def _parse_task(self, start_idx: int, task_name: str) -> Task:
        """解析单个任务"""
        task = Task(name=task_name)
        subtasks = []
        current_p = None
        current_content = []
        
        for j in range(start_idx + 1, len(self.lines)):
            line = self.lines[j].strip()
            
            # 检查是否到达下一个任务或课时或其他主要块（这些是块级标记）
            if re.match(r'^【任务\d+】|^【课时\d+】|^【课程|^【知识库】|^【当学生', line):
                break
            
            # 检查是否是P1、P2等标记
            p_match = re.match(r'^P(\d+)\s*$', line)
            if p_match:
                # 保存前一个P的内容
                if current_p is not None and current_content:
                    subtasks.append((current_p, '\n'.join(current_content).strip()))
                current_p = f"P{p_match.group(1)}"
                current_content = []
            elif current_p is not None:
                # 收集P内的内容（包括【题干】【A】【答案】等对象标记）
                if line:
                    current_content.append(line)
            elif not current_p and line and not line.startswith('【'):
                # 如果没有P标记，直接作为任务说明
                current_p = 'intro'
                current_content.append(line)
        
        # 保存最后一个P
        if current_p is not None and current_content:
            subtasks.append((current_p, '\n'.join(current_content).strip()))
        
        task.subtasks = subtasks
        return task
    
    def _extract_list_content(self, start_idx: int, end_keyword: str = None) -> List[str]:
        """提取列表内容"""
        result = []
        for j in range(start_idx + 1, len(self.lines)):
            line = self.lines[j].strip()
            if line.startswith(end_keyword) or (end_keyword is None and line.startswith('【')):
                break
            if line and not line.startswith('【'):
                result.append(line)
        return result
    
    def _extract_section_content(self, start_idx: int) -> str:
        """提取章节内容"""
        content = []
        for j in range(start_idx + 1, len(self.lines)):
            line = self.lines[j].strip()
            # 如果遇到新的【xxx】标记，停止
            if re.match(r'^【', line):
                break
            if line:  # 只添加非空行
                content.append(line)
        return '\n'.join(content)
    
    def _extract_until_next_bracket(self, start_idx: int) -> str:
        """提取内容直到下一个【字段】"""
        content = []
        for j in range(start_idx + 1, len(self.lines)):
            line = self.lines[j].strip()
            # 如果遇到任何【开头的行，停止
            if re.match(r'^【', line):
                break
            if line:  # 只添加非空行
                content.append(line)
        return '\n'.join(content)
    
    def _extract_core_questions(self, start_idx: int) -> List[tuple]:
        """提取核心问题链"""
        result = []
        for j in range(start_idx + 1, len(self.lines)):
            line = self.lines[j].strip()
            if line.startswith('【') and not line.startswith('【课时'):
                break
            match = re.match(r'^(\d+课)[：:]\s*(.+)$', line)
            if match:
                result.append((match.group(1), match.group(2)))
        return result
