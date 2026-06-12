# -*- coding: utf-8 -*-
"""
AI教学案Word文档自动排版工具
根据内容特征自动识别并应用正确的标题样式

排版规则：
- 标题一：【课程名称】xxx、【课时N】xxx
- 标题二：【课程目标】【课程简介】【课程特色】【核心问题链】【知识库】【课时简介】【任务N】xxx
- 标题三：P1、P2...PN（子页面）
- 正文：【课程副标题】【年级】【分类】【场馆】及其他内容

格式规则：
- 标题一：黑体/小一/1.5倍行距/段前1行段后1行/左对齐/无缩进
- 标题二：黑体/小二/1.5倍行距/段前1行段后1行/左对齐/无缩进
- 标题三：黑体/小三/1.5倍行距/段前1行段后1行/左对齐/无缩进
- 正文：宋体/小四/1.5倍行距/段前0.5行段后0.5行/首行缩进2字符
"""


import re
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from docx import Document
from docx.shared import Pt, Twips, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from datetime import datetime


# 字号定义（中文字号对应磅值）
FONT_SIZES = {
    '小一': Pt(24),
    '小二': Pt(18),
    '小三': Pt(15),
    '小四': Pt(12),
}

# 样式对应的字体名称（使用Windows系统自带字体）
STYLE_FONTS = {
    '标题一': '黑体',
    '标题二': '黑体',
    '标题三': '黑体',
    '正文': '宋体',
}


class CourseDocxFormatter:
    def fix_chinese_quotes_v2(self, text):
        """
        将中文语境下的英文引号、逗号、句号、分号、冒号等替换为中文标点，并自动修正引号方向。
        规则：
        1. 中文字符包围的英文双引号" 替换为 “ ”
        2. 中文字符包围的英文单引号' 替换为 ‘ ’
        3. 中文字符包围的英文逗号、句号、分号、冒号等替换为中文标点
        4. 修正常见的引号方向错误（如“内容"、“内容'等）
        """
        import re
        # 先处理双引号
        def replace_double_quotes(m):
            s = m.group(0)
            if not hasattr(replace_double_quotes, 'count'):
                replace_double_quotes.count = 0
            replace_double_quotes.count += 1
            return '“' if replace_double_quotes.count % 2 == 1 else '”'
        replace_double_quotes.count = 0
        text = re.sub(r'([\u4e00-\u9fff])"', r'\1”', text)
        text = re.sub(r'"([\u4e00-\u9fff])', r'“\1', text)
        text = re.sub(r'"', replace_double_quotes, text)
        # 单引号
        def replace_single_quotes(m):
            s = m.group(0)
            if not hasattr(replace_single_quotes, 'count'):
                replace_single_quotes.count = 0
            replace_single_quotes.count += 1
            return '‘' if replace_single_quotes.count % 2 == 1 else '’'
        replace_single_quotes.count = 0
        text = re.sub(r'([\u4e00-\u9fff])\'', r'\1’', text)
        text = re.sub(r'\'([\u4e00-\u9fff])', r'‘\1', text)
        text = re.sub(r'\'', replace_single_quotes, text)
        # 英文逗号、句号、分号、冒号等
        text = re.sub(r'([\u4e00-\u9fff]),', r'\1，', text)
        text = re.sub(r',([\u4e00-\u9fff])', r'，\1', text)
        text = re.sub(r'([\u4e00-\u9fff])\.', r'\1。', text)
        text = re.sub(r'\.([\u4e00-\u9fff])', r'。\1', text)
        text = re.sub(r'([\u4e00-\u9fff]);', r'\1；', text)
        text = re.sub(r';([\u4e00-\u9fff])', r'；\1', text)
        text = re.sub(r'([\u4e00-\u9fff]):', r'\1：', text)
        text = re.sub(r':([\u4e00-\u9fff])', r'：\1', text)
        # 修正常见方向错误
        text = text.replace('“', '“').replace('”', '”').replace('‘', '‘').replace('’', '’')
        return text

class CourseDocxFormatter:
    """课程文档格式化器"""
    def __init__(self):
        self.log_messages = []
        
    def log(self, message):
        """记录日志"""
        self.log_messages.append(message)
        print(message)
        
    def get_target_style(self, text):
        """
        根据段落文本内容判断应该使用的样式
        返回: 样式名称 或 None（表示保持不变/作为正文）
        
        匹配优先级：标题一 > 标题二 > 标题三 > 正文字段 > None
        """
        text = text.strip()
        if not text:
            return None
        
        # ========== 标题一 ==========
        # 【课程名称】xxx
        if re.match(r'^【课程名称】', text):
            return 'Heading 1'
        # 【课时N】xxx（N为数字）
        if re.match(r'^【课时\d+】', text):
            return 'Heading 1'
            
        # ========== 标题二 ==========
        # 课程信息区的二级标题
        if re.match(r'^【课程目标】', text):
            return 'Heading 2'
        if re.match(r'^【课程简介】', text):
            return 'Heading 2'
        if re.match(r'^【课程特色】', text):
            return 'Heading 2'
        if re.match(r'^【核心问题链】', text):
            return 'Heading 2'
        # 课时内的二级标题
        if re.match(r'^【课时简介】', text):
            return 'Heading 2'
        if re.match(r'^【知识库】', text):
            return 'Heading 2'
        # 【任务N】xxx（N为数字，后面可能有任务名称和类型）
        if re.match(r'^【任务\d+】', text):
            return 'Heading 2'
            
        # ========== 标题三 ==========
        # P1、P2...PN 子页面标记
        # 匹配：P + 数字，后面可能有空格，但不应有大量其他内容
        # 例如：P1、P2、P 1、P1 （允许P和数字之间有空格）
        # 也匹配连续的如：P1P2P3... 只取第一个
        if re.match(r'^P\s*\d+\s*$', text):
            return 'Heading 3'
        # 匹配类似 "P1P2P3P4..." 的连续页码标记
        if re.match(r'^P\d+(P\d+)+\s*$', text):
            return 'Heading 3'
            
        # ========== 保持为正文的特殊字段 ==========
        # 这些字段虽然以【】开头，但应该是正文样式
        if re.match(r'^【课程副标题】', text):
            return 'Normal'
        if re.match(r'^【年级】', text):
            return 'Normal'
        if re.match(r'^【分类】', text):
            return 'Normal'
        if re.match(r'^【场馆】', text):
            return 'Normal'
            
        # 其他内容不做处理，返回None
        return None
    
    def apply_paragraph_format(self, para, style_name):
        """
        应用段落格式
        
        Args:
            para: 段落对象
            style_name: 样式名称 ('Heading 1', 'Heading 2', 'Heading 3', 'Normal')
        """
        if not style_name:
            return
            
        # 获取段落格式和字体对象
        pf = para.paragraph_format
        
        # 行间距1.5倍（所有样式通用）
        pf.line_spacing = 1.5
        
        if style_name == 'Heading 1':
            # 标题一：小一/段前1行段后1行/左对齐/无缩进
            font_name = STYLE_FONTS.get('标题一', '黑体')
            font_size = FONT_SIZES['小一']
            pf.space_before = Pt(24)  # 段前1行（小一字号）
            pf.space_after = Pt(24)   # 段后1行
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.first_line_indent = Pt(0)  # 无缩进
            
        elif style_name == 'Heading 2':
            # 标题二：小二/段前1行段后1行/左对齐/无缩进
            font_name = STYLE_FONTS.get('标题二', '黑体')
            font_size = FONT_SIZES['小二']
            pf.space_before = Pt(18)  # 段前1行（小二字号）
            pf.space_after = Pt(18)
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.first_line_indent = Pt(0)
            
        elif style_name == 'Heading 3':
            # 标题三：小三/段前1行段后1行/左对齐/无缩进
            font_name = STYLE_FONTS.get('标题三', '黑体')
            font_size = FONT_SIZES['小三']
            pf.space_before = Pt(15)  # 段前1行（小三字号）
            pf.space_after = Pt(15)
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.first_line_indent = Pt(0)  # 标题无缩进
            
        else:  # Normal
            # 正文：小四/段前0.5行段后0.5行/首行缩进2字符
            font_name = STYLE_FONTS.get('正文', '宋体')
            font_size = FONT_SIZES['小四']
            pf.space_before = Pt(6)   # 段前0.5行
            pf.space_after = Pt(6)    # 段后0.5行
            pf.first_line_indent = Pt(24)  # 首行缩进2字符（小四约24pt）
            
        # 应用字体格式到所有runs
        for run in para.runs:
            run.font.name = font_name
            # 设置东亚字体
            run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), font_name)
            run.font.size = font_size
            # 标题一不加粗
            if style_name == 'Heading 1':
                run.font.bold = False
            
        # 如果段落没有runs（只有text），创建run并设置格式
        if not para.runs and para.text:
            text = para.text
            para.clear()
            run = para.add_run(text)
            run.font.name = font_name
            run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), font_name)
            run.font.size = font_size
    
    def check_need_split(self, text):
        """
        检查段落是否需要拆分（P数字后面紧跟正文内容，且不是纯数字）
        
        返回: (需要拆分, P标记部分, 正文部分) 或 (False, None, None)
        """
        text = text.strip()
        if not text:
            return False, None, None
        # 只拆分形如 P1正文内容、P2abc 这种，且P+数字后紧跟的不是数字或空白
        match = re.match(r'^(P\s*\d+)([^\d\s].+)$', text)
        if match:
            p_part = match.group(1).strip()  # P2
            content_part = match.group(2).strip()  # book这个单词...
            if content_part:
                return True, p_part, content_part
        return False, None, None
    def format_document(self, input_path, output_path=None):
        """
        格式化文档
        
        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径，默认在原文件名后加_formatted
            
        Returns:
            (bool, str): 成功标志和消息
        """
        self.log_messages = []
        
        try:
            self.log(f"正在读取文档: {input_path}")
            
            doc = Document(input_path)

            # ========== 预处理：删除多余空行 ========== 
            # 记录需要删除的空段落索引
            blank_indexes = [i for i, para in enumerate(doc.paragraphs) if not para.text.strip()]
            # 倒序删除，避免索引错乱
            for i in reversed(blank_indexes):
                p = doc.paragraphs[i]
                p._element.getparent().remove(p._element)
            self.log(f"已删除多余空行 {len(blank_indexes)} 处")

            # ========== 预处理：课时分页 ========== 
            # 新增分页符：每遇到【课时N】的Heading 1前插入分页（第一个不分页）
            heading1_indexes = []
            for i, para in enumerate(doc.paragraphs):
                if para.style.name == 'Heading 1' and para.text.strip().startswith('【课时'):
                    heading1_indexes.append(i)
            # 跳过第一个，后续每个前插入分页
            for idx in reversed(heading1_indexes[1:]):
                para = doc.paragraphs[idx]
                parent = para._element.getparent()
                para_index = list(parent).index(para._element)
                # 新建分页段落
                from docx.oxml import OxmlElement
                page_break_para = doc.add_paragraph()
                run = page_break_para.add_run()
                run.add_break(WD_BREAK.PAGE)  # 分页符
                # 移动分页段落到目标位置
                page_break_element = page_break_para._element
                parent.remove(page_break_element)
                parent.insert(para_index, page_break_element)
            if len(heading1_indexes) > 1:
                self.log(f"已自动分页 {len(heading1_indexes)-1} 处课时")
            
            # 生成输出路径
            if output_path is None:
                base, ext = os.path.splitext(input_path)
                output_path = f"{base}_formatted{ext}"
            
            # 统计变更
            changes = {
                'Heading 1': 0,
                'Heading 2': 0,
                'Heading 3': 0,
                'Normal': 0,
                'list_to_normal': 0,  # List Paragraph转Normal
                'split': 0,  # 拆分的段落数
                'format': 0,  # 格式化的段落数
            }
            
            # ========== 第一步：处理段落拆分 ==========
            # 收集需要拆分的段落（P数字+正文粘连的情况）
            splits_to_do = []
            for i, para in enumerate(doc.paragraphs):
                text = para.text.strip()
                if not text:
                    continue
                need_split, p_part, content_part = self.check_need_split(text)
                if need_split:
                    splits_to_do.append((i, para, p_part, content_part))
            
            # 逆序处理拆分（从后往前，避免索引变化影响）
            for i, para, p_part, content_part in reversed(splits_to_do):
                self.log(f"  段落 {i}: 拆分 [{p_part}] + [正文内容]")
                
                # 获取段落在父元素中的位置
                parent = para._element.getparent()
                para_index = list(parent).index(para._element)
                
                # 修改原段落只保留P部分
                para.text = p_part
                
                # 在原段落后插入新段落
                new_para = doc.add_paragraph(content_part)
                new_para.style = 'Normal'
                
                # 移动新段落到正确位置（原段落之后）
                new_para_element = new_para._element
                parent.remove(new_para_element)
                parent.insert(para_index + 1, new_para_element)
                
                changes['split'] += 1
            
            # ========== 第二步：处理样式和引号 ========== 
            # 遍历所有段落（包括新拆分出来的）
            for i, para in enumerate(doc.paragraphs):
                text = para.text.strip()
                if not text:
                    continue
                # 先修正引号
                fixed_text = self.fix_chinese_quotes_v2(text)
                if fixed_text != para.text:
                    para.text = fixed_text
                current_style = para.style.name
                # 特殊处理：List Paragraph 统一转为 Normal
                if current_style == 'List Paragraph':
                    target_style = self.get_target_style(fixed_text)
                    if target_style:
                        para.style = target_style
                        changes[target_style] += 1
                        self.log(f"  段落 {i}: [List Paragraph] -> [{target_style}] | {fixed_text[:50]}...")
                    else:
                        para.style = 'Normal'
                        changes['list_to_normal'] += 1
                        self.log(f"  段落 {i}: [List Paragraph] -> [Normal] | {fixed_text[:50]}...")
                    continue
                # 常规处理
                target_style = self.get_target_style(fixed_text)
                if target_style and current_style != target_style:
                    self.log(f"  段落 {i}: [{current_style}] -> [{target_style}] | {fixed_text[:50]}...")
                    para.style = target_style
                    changes[target_style] += 1
            
            # ========== 第三步：应用格式 ==========
            self.log("\n正在应用字体和段落格式...")
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                    
                style_name = para.style.name
                # 只处理标题和正文
                if style_name in ['Heading 1', 'Heading 2', 'Heading 3', 'Normal']:
                    try:
                        self.apply_paragraph_format(para, style_name)
                        changes['format'] += 1
                    except Exception as e:
                        self.log(f"  格式化失败: {text[:30]}... - {str(e)}")
                    
            # 保存文档
            doc.save(output_path)
            
            # 生成汇总
            total_changes = sum(changes.values())
            summary_parts = []
            if changes['Heading 1'] > 0:
                summary_parts.append(f"标题一: {changes['Heading 1']}")
            if changes['Heading 2'] > 0:
                summary_parts.append(f"标题二: {changes['Heading 2']}")
            if changes['Heading 3'] > 0:
                summary_parts.append(f"标题三: {changes['Heading 3']}")
            if changes['Normal'] > 0:
                summary_parts.append(f"正文: {changes['Normal']}")
            if changes['list_to_normal'] > 0:
                summary_parts.append(f"列表转正文: {changes['list_to_normal']}")
            if changes['split'] > 0:
                summary_parts.append(f"段落拆分: {changes['split']}")
            if changes['format'] > 0:
                summary_parts.append(f"格式化: {changes['format']}")
                
            summary = ", ".join(summary_parts) if summary_parts else "无修改"
            
            result_msg = f"完成！共修改 {total_changes} 处\n修改详情: {summary}\n输出文件: {output_path}"
            self.log(result_msg)
            return True, result_msg
            
        except Exception as e:
            error_msg = f"处理失败: {str(e)}"
            self.log(error_msg)
            return False, error_msg


class FormatterGUI:
    """图形界面"""
    
    def __init__(self):
        self.formatter = CourseDocxFormatter()
        self.setup_ui()
        
    def setup_ui(self):
        self.root = tk.Tk()
        self.root.title("AI教学案Word文档自动排版工具")
        self.root.geometry("700x500")
        
        # 文件选择区
        file_frame = tk.Frame(self.root, padx=10, pady=10)
        file_frame.pack(fill=tk.X)
        
        tk.Label(file_frame, text="选择文件:").pack(side=tk.LEFT)
        
        self.file_entry = tk.Entry(file_frame, width=50)
        self.file_entry.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        
        tk.Button(file_frame, text="浏览...", command=self.browse_file).pack(side=tk.LEFT)
        
        # 按钮区
        btn_frame = tk.Frame(self.root, padx=10, pady=5)
        btn_frame.pack(fill=tk.X)
        
        tk.Button(btn_frame, text="开始排版", command=self.format_file, 
                  bg="#4CAF50", fg="white", width=15).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="批量处理", command=self.batch_format,
                  bg="#2196F3", fg="white", width=15).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="清空日志", command=self.clear_log,
                  width=15).pack(side=tk.LEFT, padx=5)
        
        # 日志区
        log_frame = tk.Frame(self.root, padx=10, pady=10)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(log_frame, text="处理日志:").pack(anchor=tk.W)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 样式规则说明
        info_frame = tk.Frame(self.root, padx=10, pady=5)
        info_frame.pack(fill=tk.X)
        
        info_text = """样式规则: 【课程名称】【课时N】→标题一 | 【课程目标】【课程简介】【课程特色】【核心问题链】【知识库】【任务N】→标题二 | P1~PN→标题三 | 其他→正文"""
        tk.Label(info_frame, text=info_text, fg="gray", wraplength=680, justify=tk.LEFT).pack()
        
    def browse_file(self):
        filepath = filedialog.askopenfilename(
            title="选择Word文档",
            filetypes=[("Word文档", "*.docx"), ("所有文件", "*.*")]
        )
        if filepath:
            self.file_entry.delete(0, tk.END)
            self.file_entry.insert(0, filepath)
            
    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update()
        
    def clear_log(self):
        self.log_text.delete(1.0, tk.END)
        
    def format_file(self):
        filepath = self.file_entry.get().strip()
        if not filepath:
            messagebox.showwarning("提示", "请先选择文件")
            return
            
        if not os.path.exists(filepath):
            messagebox.showerror("错误", "文件不存在")
            return
            
        self.log(f"\n{'='*50}")
        self.log(f"开始处理: {os.path.basename(filepath)}")
        self.log(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.log(f"{'='*50}")
        
        success, message = self.formatter.format_document(filepath)
        
        for msg in self.formatter.log_messages:
            self.log(msg)
            
        if success:
            messagebox.showinfo("完成", message)
        else:
            messagebox.showerror("错误", message)
            
    def batch_format(self):
        folder = filedialog.askdirectory(title="选择包含Word文档的文件夹")
        if not folder:
            return
            
        docx_files = [f for f in os.listdir(folder) if f.endswith('.docx') and not f.startswith('~')]
        
        if not docx_files:
            messagebox.showwarning("提示", "文件夹中没有找到Word文档")
            return
            
        self.log(f"\n{'='*50}")
        self.log(f"批量处理: {folder}")
        self.log(f"找到 {len(docx_files)} 个文档")
        self.log(f"{'='*50}")
        
        success_count = 0
        for filename in docx_files:
            filepath = os.path.join(folder, filename)
            self.log(f"\n处理: {filename}")
            
            success, _ = self.formatter.format_document(filepath)
            for msg in self.formatter.log_messages:
                self.log(msg)
                
            if success:
                success_count += 1
                
        self.log(f"\n{'='*50}")
        self.log(f"批量处理完成: {success_count}/{len(docx_files)} 成功")
        messagebox.showinfo("完成", f"批量处理完成\n成功: {success_count}/{len(docx_files)}")
        
    def run(self):
        self.root.mainloop()


def main():
    app = FormatterGUI()
    app.run()


if __name__ == "__main__":
    main()
