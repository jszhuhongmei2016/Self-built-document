# -*- coding: utf-8 -*-
"""
course_web_to_word 包初始化
"""

__version__ = "0.1.0"
__author__ = "Course Tools"

# 导出主要类供外部使用
from .core import CourseParser, CourseDocument, CourseSection, Task

__all__ = ['CourseParser', 'CourseDocument', 'CourseSection', 'Task']
