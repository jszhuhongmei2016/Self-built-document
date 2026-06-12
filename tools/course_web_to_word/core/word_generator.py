# -*- coding: utf-8 -*-
"""
Word文档生成模块
"""
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os
from core import CourseDocument

class WordGenerator:
    """Word文档生成器"""
    
    # 字体大小映射（单位：磅）
    FONT_SIZE = {
        '小一': 26,
        '小二': 22,
        '小三': 16,
    }
    
    # 页面设置
    PAGE_SETTINGS = {
        'left_margin': Inches(1.0),      # 左边距 1英寸
        'right_margin': Inches(1.0),     # 右边距 1英寸
        'top_margin': Inches(1.0),       # 上边距 1英寸
        'bottom_margin': Inches(1.0),    # 下边距 1英寸
        'page_width': Inches(8.5),       # A4纸宽度
        'page_height': Inches(11.0),     # A4纸高度
    }
    
    # 字体配置
    FONTS = {
        '宋体': {'cn': '宋体', 'en': 'Calibri'},
        '思源黑体': {'cn': '思源黑体', 'en': 'Arial'},
    }
    
    def __init__(self, output_dir: str = '.'):
        self.output_dir = output_dir
        self.doc = None
        # 模板文件路径
        self.template_path = os.path.join(os.path.dirname(__file__), 'course_template.dotx')
    
    def generate(self, course_doc: CourseDocument) -> str:
        """生成Word文档"""
        # 加载模板文件
        if os.path.exists(self.template_path):
            self.doc = Document(self.template_path)
            # 清空模板内容但保留样式和格式
            self._clear_document_content()
        else:
            # 如果模板不存在，创建新文档
            self.doc = Document()
            self._setup_page_properties()
        
        # 生成各页面
        self._generate_cover_page(course_doc)
        self._add_page_break()
        self._generate_course_info_page(course_doc)
        self._generate_course_sections(course_doc)
        
        # 创建文件夹结构并保存
        course_folder = self._create_folder_structure(course_doc)
        course_name = course_doc.metadata.course_name
        
        # 直接在output_dir中保存Word文件
        output_file = os.path.join(
            self.output_dir,
            f"{course_name}.docx"
        )
        self.doc.save(output_file)
        
        return output_file
    
    def _generate_cover_page(self, course_doc: CourseDocument):
        """生成封面页"""
        meta = course_doc.metadata
        
        # 第一行：课程标题
        p = self.doc.add_paragraph(meta.course_name)
        self._set_paragraph_style(p, 'cover_title', alignment=WD_PARAGRAPH_ALIGNMENT.CENTER)
        self._set_font(p, '宋体', self.FONT_SIZE['小一'], bold=True)
        
        # 第二行：课程副标题
        p = self.doc.add_paragraph(meta.course_subtitle)
        self._set_paragraph_style(p, 'cover_title', alignment=WD_PARAGRAPH_ALIGNMENT.CENTER)
        self._set_font(p, '宋体', self.FONT_SIZE['小一'], bold=True)
        
        # 第三行：年级
        p = self.doc.add_paragraph(meta.grade)
        self._set_paragraph_style(p, 'cover_title', alignment=WD_PARAGRAPH_ALIGNMENT.CENTER)
        self._set_font(p, '宋体', self.FONT_SIZE['小一'], bold=True)
    
    def _generate_course_info_page(self, course_doc: CourseDocument):
        """生成课程信息页"""
        meta = course_doc.metadata
        
        # 课程基础信息
        self._add_title_1(f"【课程名称】{meta.course_name}")
        self._add_text(f"【课程副标题】{meta.course_subtitle}")
        self._add_text("【年级】")
        self._add_text("【分类】")
        self._add_text("【场馆】")
        
        # 课程目标 - 不重复加序号，原网页已有
        self._add_title_2("【课程目标】")
        for target in meta.course_targets:
            self._add_text(target)
        
        # 课程简介
        self._add_title_2("【课程简介】")
        self._add_text(meta.course_summary)
        
        # 课程特色 - 不重复加序号，原网页已有
        self._add_title_2("【课程特色】")
        for feature in meta.course_features:
            self._add_text(feature)
        
        # 核心问题链
        self._add_title_2("【核心问题链】")
        if meta.core_questions:
            for course_num, question in meta.core_questions:
                self._add_text(f"{course_num}：{question}")
        else:
            self._add_text("（无）")
    
    def _generate_course_sections(self, course_doc: CourseDocument):
        """生成课时页"""
        for section_idx, section in enumerate(course_doc.sections, 1):
            self._add_page_break()
            
            # 课时标题 - 添加序号（【课时1】【课时2】等）
            self._add_title_1(f"【课时{section_idx}】{section.title}")
            
            # 课时介绍
            if section.introduction:
                self._add_title_2("【课时介绍】")
                self._add_text(section.introduction)
            
            # 知识库
            if section.knowledge_base:
                self._add_title_2("【知识库】")
                self._add_text(section.knowledge_base)
            
            # 任务
            for task_idx, task in enumerate(section.tasks, 1):
                self._add_title_2(f"【任务{task_idx}】{task.name}")
                
                # 处理子任务
                for subtask_label, subtask_content in task.subtasks:
                    self._add_title_3(subtask_label)
                    self._add_text(subtask_content)
    
    def _clear_document_content(self):
        """清空文档内容但保留样式"""
        # 删除所有段落（除了首个空段落）
        for paragraph in self.doc.paragraphs[:-1]:
            p = paragraph._element
            p.getparent().remove(p)
    
    def _setup_page_properties(self):
        """设置页面属性（边距、纸张大小等）"""
        # 获取默认section
        section = self.doc.sections[0]
        
        # 设置页边距
        section.left_margin = self.PAGE_SETTINGS['left_margin']
        section.right_margin = self.PAGE_SETTINGS['right_margin']
        section.top_margin = self.PAGE_SETTINGS['top_margin']
        section.bottom_margin = self.PAGE_SETTINGS['bottom_margin']
        
        # 设置纸张大小（A4）
        section.page_height = self.PAGE_SETTINGS['page_height']
        section.page_width = self.PAGE_SETTINGS['page_width']
    
    def _add_page_break(self):
        """添加分页符"""
        self.doc.add_page_break()
    
    def _add_title_1(self, text: str):
        """添加标题一"""
        p = self.doc.add_paragraph(text, style='Heading 1')
    
    def _add_title_2(self, text: str):
        """添加标题二"""
        p = self.doc.add_paragraph(text, style='Heading 2')
    
    def _add_title_3(self, text: str):
        """添加标题三"""
        p = self.doc.add_paragraph(text, style='Heading 3')
    
    def _add_text(self, text: str):
        """添加正文"""
        if not text.strip():
            return
        p = self.doc.add_paragraph(text, style='Normal')
    
    def _set_title_1_style(self, paragraph):
        """设置标题一样式"""
        # 宋体，小一，加粗，左对齐，行间距1.5倍，段前1行，段后1行，无缩进
        self._set_font(paragraph, '宋体', self.FONT_SIZE['小一'], bold=True)
        self._set_paragraph_props(
            paragraph,
            alignment=WD_PARAGRAPH_ALIGNMENT.LEFT,
            line_spacing=1.5,
            space_before=12,  # 1行 ≈ 12pt
            space_after=12,
            first_line_indent=0
        )
    
    def _set_title_2_style(self, paragraph):
        """设置标题二样式"""
        # 思源黑体，小二，左对齐，行间距1.5倍，段前1行，段后1行，无缩进
        self._set_font(paragraph, '思源黑体', self.FONT_SIZE['小二'], bold=False)
        self._set_paragraph_props(
            paragraph,
            alignment=WD_PARAGRAPH_ALIGNMENT.LEFT,
            line_spacing=1.5,
            space_before=12,
            space_after=12,
            first_line_indent=0
        )
    
    def _set_title_3_style(self, paragraph):
        """设置标题三样式"""
        # 思源黑体，小三，左对齐，行间距1.5倍，段前1行，段后1行，首行缩进2字符
        self._set_font(paragraph, '思源黑体', self.FONT_SIZE['小三'], bold=False)
        self._set_paragraph_props(
            paragraph,
            alignment=WD_PARAGRAPH_ALIGNMENT.LEFT,
            line_spacing=1.5,
            space_before=12,
            space_after=12,
            first_line_indent=Inches(0.3)  # 2字符 ≈ 0.3英寸
        )
    
    def _set_body_style(self, paragraph):
        """设置正文样式"""
        # 宋体，小三，左对齐，行间距1.5倍，段前0.5行，段后0.5行，首行缩进2字符
        self._set_font(paragraph, '宋体', self.FONT_SIZE['小三'], bold=False)
        self._set_paragraph_props(
            paragraph,
            alignment=WD_PARAGRAPH_ALIGNMENT.LEFT,
            line_spacing=1.5,
            space_before=6,  # 0.5行 ≈ 6pt
            space_after=6,
            first_line_indent=Inches(0.3)  # 2字符缩进
        )
    
    def _set_font(self, paragraph, font_name: str, font_size: int, bold: bool = False):
        """设置字体（中文+英文双字体）"""
        # 获取字体配置
        font_config = self.FONTS.get(font_name, {'cn': font_name, 'en': 'Calibri'})
        cn_font = font_config['cn']
        en_font = font_config['en']
        
        for run in paragraph.runs:
            run.font.name = en_font
            run.font.size = Pt(font_size)
            run.font.bold = bold
        
        # 应用到整个段落的XML属性
        pPr = paragraph._element.get_or_add_pPr()
        rPr = pPr.find(qn('w:rPr'))
        if rPr is None:
            rPr = OxmlElement('w:rPr')
            pPr.insert(0, rPr)
        
        # 设置字体（支持中英文混排）
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = OxmlElement('w:rFonts')
            rPr.append(rFonts)
        
        # ascii为英文字体，hAnsi为中文字体，cs为复杂文本脚本
        rFonts.set(qn('w:ascii'), en_font)
        rFonts.set(qn('w:hAnsi'), en_font)
        rFonts.set(qn('w:cs'), cn_font)
        
        # 设置字体大小
        sz = rPr.find(qn('w:sz'))
        if sz is None:
            sz = OxmlElement('w:sz')
            rPr.append(sz)
        sz.set(qn('w:val'), str(font_size * 2))  # Word中字体大小以半磅为单位
        
        # 设置粗体
        if bold:
            b = rPr.find(qn('w:b'))
            if b is None:
                b = OxmlElement('w:b')
                rPr.append(b)
    
    def _set_paragraph_props(self, paragraph, alignment=None, line_spacing=None,
                             space_before=None, space_after=None, first_line_indent=None):
        """设置段落属性"""
        pPr = paragraph._element.get_or_add_pPr()
        
        # 对齐方式
        if alignment is not None:
            jc = pPr.find(qn('w:jc'))
            if jc is not None:
                pPr.remove(jc)
            jc = OxmlElement('w:jc')
            jc.set(qn('w:val'), {
                WD_PARAGRAPH_ALIGNMENT.LEFT: 'left',
                WD_PARAGRAPH_ALIGNMENT.CENTER: 'center',
                WD_PARAGRAPH_ALIGNMENT.RIGHT: 'right',
            }.get(alignment, 'left'))
            pPr.append(jc)
        
        # 行间距
        if line_spacing is not None:
            spacing = pPr.find(qn('w:spacing'))
            if spacing is None:
                spacing = OxmlElement('w:spacing')
                pPr.append(spacing)
            spacing.set(qn('w:line'), str(int(line_spacing * 240)))
            spacing.set(qn('w:lineRule'), 'exact')
        
        # 段前间距
        if space_before is not None:
            spacing = pPr.find(qn('w:spacing'))
            if spacing is None:
                spacing = OxmlElement('w:spacing')
                pPr.append(spacing)
            spacing.set(qn('w:before'), str(int(space_before * 20)))
        
        # 段后间距
        if space_after is not None:
            spacing = pPr.find(qn('w:spacing'))
            if spacing is None:
                spacing = OxmlElement('w:spacing')
                pPr.append(spacing)
            spacing.set(qn('w:after'), str(int(space_after * 20)))
        
        # 首行缩进
        if first_line_indent is not None:
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:firstLine'), str(int(first_line_indent * 1440)))  # 1英寸 = 1440缇
    
    def _set_paragraph_style(self, paragraph, style_name: str, alignment=None):
        """设置段落基础样式"""
        if alignment is not None:
            pPr = paragraph._element.get_or_add_pPr()
            jc = pPr.find(qn('w:jc'))
            if jc is not None:
                pPr.remove(jc)
            jc = OxmlElement('w:jc')
            jc.set(qn('w:val'), {
                WD_PARAGRAPH_ALIGNMENT.CENTER: 'center',
                WD_PARAGRAPH_ALIGNMENT.LEFT: 'left',
                WD_PARAGRAPH_ALIGNMENT.RIGHT: 'right',
            }.get(alignment, 'left'))
            pPr.append(jc)
    
    def _create_folder_structure(self, course_doc: CourseDocument) -> str:
        """创建文件夹结构
        直接在output_dir下生成images文件夹，存放课时素材
        output_dir/
            course_name.docx
            images/
                course_name01课/
                course_name02课/
                ...
        """
        course_name = course_doc.metadata.course_name
        
        # 创建images文件夹在output_dir中
        images_folder = os.path.join(self.output_dir, 'images')
        os.makedirs(images_folder, exist_ok=True)
        
        # 根据课时数创建子文件夹
        for i, section in enumerate(course_doc.sections, 1):
            section_folder_name = f"{course_name}{i:02d}课"
            section_folder = os.path.join(images_folder, section_folder_name)
            os.makedirs(section_folder, exist_ok=True)
        
        return self.output_dir
