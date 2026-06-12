# -*- coding: utf-8 -*-
"""
改进版 GUI - 课程转Word工具 v3.0
分离设置和主功能，安全处理 API 密钥
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import sys
import threading
import webbrowser
from pathlib import Path

try:
    # PyInstaller 环境
    from core.ai_processor import process_webpage_to_course
    from core.core import CourseParser
    from core.word_generator import WordGenerator
except ImportError:
    # 开发环境 - 相对导入
    from .ai_processor import process_webpage_to_course
    from .core import CourseParser
    from .word_generator import WordGenerator


class SettingsWindow:
    """独立的设置窗口 - 改进版本，更清晰易用"""
    
    def __init__(self, parent, callback=None):
        self.parent = parent
        self.callback = callback
        self.window = tk.Toplevel(parent)
        self.window.title("⚙️ API 密钥设置")
        self.window.geometry("700x600")
        self.window.resizable(False, False)
        
        # 变量
        self.api_key = tk.StringVar()
        self.secret_key = tk.StringVar()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Desktop" / "CourseOutput"))
        
        self._create_widgets()
        self._load_settings()
        
        # 模态窗口
        self.window.transient(parent)
        self.window.grab_set()
    
    def _create_widgets(self):
        """创建设置界面 - 超大清晰版本"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # ============ 标题区域 ============
        title = tk.Label(
            main_frame,
            text="⚙️  应用设置",
            font=("Microsoft YaHei", 20, "bold"),
            bg="#F0F0F0",
            fg="#333333",
            pady=20
        )
        title.pack(fill=tk.X, padx=-20, pady=-20, pady_before=0)
        
        # 说明文本
        info = tk.Label(
            main_frame,
            text="请输入您的 API 密钥。获取方式:\n• OpenAI: https://platform.openai.com/api-keys  (密钥以 sk- 开头)\n• 火山引擎: https://console.volcengine.com/  (其他格式)",
            font=("Microsoft YaHei", 11),
            justify=tk.LEFT,
            fg="#666666"
        )
        info.pack(anchor=tk.W, pady=(15, 20))
        
        # ============ API 密钥输入区域 ============
        api_label = tk.Label(
            main_frame,
            text="✏️  API 密钥 (必填)",
            font=("Microsoft YaHei", 13, "bold"),
            fg="#222222"
        )
        api_label.pack(anchor=tk.W, pady=(10, 8))
        
        # API 密钥输入框
        api_entry = ttk.Entry(main_frame, textvariable=self.api_key, show="●", font=("Microsoft YaHei", 12), width=60)
        api_entry.pack(fill=tk.X, pady=(0, 12), ipady=10)
        
        # API 密钥按钮行
        api_button_frame = tk.Frame(main_frame)
        api_button_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 显示按钮 - 超大超清晰
        show_btn = tk.Button(
            api_button_frame,
            text="👁️  显示密钥",
            command=self._show_api_key,
            bg="#0066CC",
            fg="white",
            font=("Microsoft YaHei", 12, "bold"),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#004499"
        )
        show_btn.pack(side=tk.LEFT, padx=(0, 12))
        
        # 获取密钥按钮
        get_btn = tk.Button(
            api_button_frame,
            text="📎  获取密钥",
            command=self._open_api_page,
            bg="#CC0000",
            fg="white",
            font=("Microsoft YaHei", 12, "bold"),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#990000"
        )
        get_btn.pack(side=tk.LEFT, padx=(0, 12))
        
        # 清除按钮
        clear_btn = tk.Button(
            api_button_frame,
            text="🗑️  清除",
            command=lambda: self.api_key.set(""),
            bg="#CCCCCC",
            fg="#333333",
            font=("Microsoft YaHei", 11, "bold"),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#999999"
        )
        clear_btn.pack(side=tk.LEFT)
        
        # ============ Secret Key 输入区域 ============
        secret_label = tk.Label(
            main_frame,
            text="✏️  Secret Key (火山引擎可选)",
            font=("Microsoft YaHei", 13, "bold"),
            fg="#222222"
        )
        secret_label.pack(anchor=tk.W, pady=(15, 8))
        
        # Secret 密钥输入框
        secret_entry = ttk.Entry(main_frame, textvariable=self.secret_key, show="●", font=("Microsoft YaHei", 12), width=60)
        secret_entry.pack(fill=tk.X, pady=(0, 12), ipady=10)
        
        # Secret 密钥按钮行
        secret_button_frame = tk.Frame(main_frame)
        secret_button_frame.pack(fill=tk.X, pady=(0, 25))
        
        secret_show_btn = tk.Button(
            secret_button_frame,
            text="👁️  显示 Secret",
            command=self._show_secret_key,
            bg="#0066CC",
            fg="white",
            font=("Microsoft YaHei", 12, "bold"),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#004499"
        )
        secret_show_btn.pack(side=tk.LEFT, padx=(0, 12))
        
        secret_clear_btn = tk.Button(
            secret_button_frame,
            text="🗑️  清除",
            command=lambda: self.secret_key.set(""),
            bg="#CCCCCC",
            fg="#333333",
            font=("Microsoft YaHei", 11, "bold"),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#999999"
        )
        secret_clear_btn.pack(side=tk.LEFT)
        
        # ============ 输出目录设置 ============
        output_label = tk.Label(
            main_frame,
            text="📁  输出目录",
            font=("Microsoft YaHei", 13, "bold"),
            fg="#222222"
        )
        output_label.pack(anchor=tk.W, pady=(15, 10))
        
        output_frame = tk.Frame(main_frame)
        output_frame.pack(fill=tk.X, pady=(0, 25))
        
        output_path = tk.Label(
            output_frame,
            text=self.output_dir.get(),
            font=("Microsoft YaHei", 10),
            fg="#0066CC",
            wraplength=500,
            justify=tk.LEFT
        )
        output_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        browse_btn = tk.Button(
            output_frame,
            text="📂  浏览",
            command=self._browse_output_dir,
            bg="#009900",
            fg="white",
            font=("Microsoft YaHei", 12, "bold"),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#007700"
        )
        browse_btn.pack(side=tk.RIGHT)
        
        # ============ 底部按钮 ============
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(30, 0))
        
        # 取消按钮
        cancel_btn = tk.Button(
            button_frame,
            text="✕  取消",
            command=self.window.destroy,
            bg="#999999",
            fg="white",
            font=("Microsoft YaHei", 13, "bold"),
            padx=30,
            pady=12,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#666666"
        )
        cancel_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        # 保存按钮 - 主要按钮，特别突出
        save_btn = tk.Button(
            button_frame,
            text="✓  保存设置",
            command=self._save_settings,
            bg="#007ACC",
            fg="white",
            font=("Microsoft YaHei", 13, "bold"),
            padx=40,
            pady=12,
            relief=tk.RAISED,
            cursor="hand2",
            activebackground="#005A9E",
            width=15
        )
        save_btn.pack(side=tk.RIGHT, padx=(0, 0))
        cancel_btn.pack(side=tk.RIGHT, padx=(0, 10))
    
    def _load_settings(self):
        """从环境变量加载设置"""
        api_key = os.getenv('OPENAI_API_KEY') or os.getenv('VOLCANO_API_KEY') or os.getenv('API_KEY', '')
        secret_key = os.getenv('VOLCANO_SECRET_KEY', '')
        
        self.api_key.set(api_key)
        self.secret_key.set(secret_key)
    
    def _save_settings(self):
        """保存设置到环境变量"""
        api_key = self.api_key.get()
        secret_key = self.secret_key.get()
        
        if not api_key:
            messagebox.showwarning("警告", "请输入 API 密钥")
            return
        
        try:
            # 自动识别并保存到对应的环境变量
            if api_key.startswith('sk-'):
                os.environ['OPENAI_API_KEY'] = api_key
                os.environ.pop('VOLCANO_API_KEY', None)  # 清除火山引擎密钥
                env_name = "OPENAI_API_KEY"
            else:
                os.environ['VOLCANO_API_KEY'] = api_key
                os.environ.pop('OPENAI_API_KEY', None)  # 清除 OpenAI 密钥
                env_name = "VOLCANO_API_KEY"
            
            if secret_key:
                os.environ['VOLCANO_SECRET_KEY'] = secret_key
            
            messagebox.showinfo("成功", f"✓ 已保存到环境变量\n使用: {env_name}")
            self.window.destroy()
            
            if self.callback:
                self.callback()
        
        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {e}")
    
    def _show_api_key(self):
        """显示 API 密钥预览"""
        key = self.api_key.get()
        if not key:
            messagebox.showinfo("提示", "请先输入 API 密钥")
            return
        messagebox.showinfo("API 密钥预览", f"前 10 个字符: {key[:10]}...{'*'*30}")
    
    def _show_secret_key(self):
        """显示 Secret Key 预览"""
        key = self.secret_key.get()
        if not key:
            messagebox.showinfo("提示", "Secret Key 为空")
            return
        messagebox.showinfo("Secret Key 预览", f"前 10 个字符: {key[:10]}...{'*'*30}")
    
    def _browse_output_dir(self):
        """选择输出目录"""
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_dir.set(dir_path)
    
    def _open_api_page(self):
        """打开 API 获取页面"""
        webbrowser.open("https://platform.openai.com/account/api-keys")


class CourseToWordGUI:
    """主 GUI 应用 - 仅处理转换功能"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("📚 课程网页转Word工具 v3.0")
        self.root.geometry("900x650")
        self.root.resizable(True, True)
        
        # 变量
        self.course_name = tk.StringVar()
        self.input_mode = tk.StringVar(value="url")
        self.output_dir = tk.StringVar(value=str(Path.home() / "Desktop" / "CourseOutput"))
        self.processing = False
        
        # 创建菜单栏
        self._create_menu()
        
        # 创建主界面
        self._create_widgets()
        
        # 检查 API 密钥
        self._check_api_key()
    
    def _create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="📄 文件", menu=file_menu)
        file_menu.add_command(label="打开输出目录", command=self._open_output_dir)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        # 编辑菜单
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="✏️ 编辑", menu=edit_menu)
        edit_menu.add_command(label="清空输入", command=self._clear_all)
        
        # 设置菜单
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="⚙️ 设置", menu=settings_menu)
        settings_menu.add_command(label="🔑 API 密钥配置...", command=self._open_settings)
        settings_menu.add_separator()
        settings_menu.add_command(label="🔄 重新检查 API...", command=self._check_api_key)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="❓ 帮助", menu=help_menu)
        help_menu.add_command(label="📖 使用说明", command=self._show_help)
        help_menu.add_command(label="🌐 访问官网", command=lambda: webbrowser.open("https://github.com"))
        help_menu.add_separator()
        help_menu.add_command(label="ℹ️ 关于", command=self._show_about)
    
    def _create_widgets(self):
        """创建主界面小部件"""
        
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 标题
        title = ttk.Label(
            main_frame,
            text="📚 课程网页转Word工具",
            font=("Arial", 16, "bold")
        )
        title.grid(row=0, column=0, columnspan=3, pady=10)
        
        # ===== 课程信息 =====
        course_frame = ttk.LabelFrame(main_frame, text="📖 课程信息", padding="10")
        course_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(course_frame, text="课程名称:").grid(row=0, column=0, sticky=tk.W)
        course_entry = ttk.Entry(course_frame, textvariable=self.course_name, width=60)
        course_entry.grid(row=0, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5)
        course_frame.columnconfigure(1, weight=1)
        
        # ===== 输入方式 =====
        input_frame = ttk.LabelFrame(main_frame, text="📝 输入内容", padding="10")
        input_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Radiobutton(
            input_frame, text="🌐 网址 (URL)",
            variable=self.input_mode, value="url"
        ).grid(row=0, column=0, sticky=tk.W, padx=5)
        
        ttk.Radiobutton(
            input_frame, text="📄 文件路径",
            variable=self.input_mode, value="file"
        ).grid(row=0, column=1, sticky=tk.W, padx=5)
        
        ttk.Radiobutton(
            input_frame, text="📋 直接粘贴文本",
            variable=self.input_mode, value="text"
        ).grid(row=0, column=2, sticky=tk.W, padx=5)
        
        # 输入框
        ttk.Label(input_frame, text="内容:").grid(row=1, column=0, sticky=(tk.W, tk.N), pady=(10, 0))
        
        self.input_text = scrolledtext.ScrolledText(
            input_frame, height=6, width=80,
            wrap=tk.WORD, font=("Courier", 10)
        )
        self.input_text.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        
        # ===== 输出设置 =====
        output_frame = ttk.LabelFrame(main_frame, text="💾 输出目录", padding="10")
        output_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(output_frame, text="保存位置:").pack(side=tk.LEFT, padx=5)
        ttk.Label(output_frame, textvariable=self.output_dir, foreground="blue").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(output_frame, text="📂 浏览", command=self._browse_output_dir).pack(side=tk.RIGHT, padx=5)
        
        # ===== 处理状态 =====
        status_frame = ttk.LabelFrame(main_frame, text="⚙️ 处理状态", padding="10")
        status_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        self.status_text = tk.StringVar(value="就绪")
        self.progress_bar = ttk.Progressbar(status_frame, mode='indeterminate', length=400)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        status_label = ttk.Label(status_frame, textvariable=self.status_text, font=("Arial", 10))
        status_label.pack(anchor=tk.W)
        
        # ===== 操作按钮 =====
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=15)
        
        ttk.Button(button_frame, text="🚀 开始转换", command=self._start_conversion).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🗑 清空", command=self._clear_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="⚙️ 设置", command=self._open_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="❓ 帮助", command=self._show_help).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="✕ 退出", command=self.root.quit).pack(side=tk.RIGHT, padx=5)
    
    def _check_api_key(self):
        """检查 API 密钥"""
        api_key = os.getenv('OPENAI_API_KEY') or os.getenv('VOLCANO_API_KEY') or os.getenv('API_KEY', '')
        
        if not api_key:
            # 没有 API 密钥，提示用户配置
            result = messagebox.askokcancel(
                "⚠️ 需要配置 API 密钥",
                "检测到未配置 API 密钥。\n\n"
                "请先进行配置:\n"
                "1. 点击菜单 ⚙️ 设置\n"
                "2. 输入你的 API 密钥\n"
                "3. 点击保存\n\n"
                "现在要打开设置吗？"
            )
            if result:
                self._open_settings()
        else:
            # 识别 API 类型
            if api_key.startswith('sk-'):
                api_type = "OpenAI"
            else:
                api_type = "火山引擎"
            
            self.status_text.set(f"✓ 已配置 {api_type} API")
    
    def _open_settings(self):
        """打开设置窗口"""
        settings = SettingsWindow(self.root, callback=self._check_api_key)
    
    def _browse_output_dir(self):
        """浏览输出目录"""
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_dir.set(dir_path)
    
    def _clear_all(self):
        """清空所有输入"""
        self.input_text.delete("1.0", tk.END)
        self.course_name.set("")
        self.status_text.set("已清空")
    
    def _open_output_dir(self):
        """打开输出目录"""
        try:
            os.startfile(self.output_dir.get())
        except Exception as e:
            messagebox.showerror("错误", f"无法打开目录: {e}")
    
    def _show_help(self):
        """显示帮助"""
        help_text = """
【课程转Word工具 v3.0 - 使用说明】

🔑 API 配置
  1. 点击菜单 "⚙️ 设置" → "API 密钥配置"
  2. 输入你的 API 密钥（OpenAI 或火山引擎）
  3. 点击保存（密钥仅保存在本地环境变量）

📝 录入课程
  1. 输入课程名称
  2. 选择输入方式：
     • 网址：粘贴课程 URL
     • 文件：选择 HTML/TXT 文件
     • 文本：直接粘贴课程内容

🚀 开始转换
  1. 点击 "🚀 开始转换" 按钮
  2. 等待 AI 进行理解和转换
  3. Word 文档自动生成到输出目录

💡 提示
  • API 密钥不会被打包到 EXE
  • 每次发送 EXE 给他人需要让他们自行配置密钥
  • 设置在菜单栏中，让功能更清晰

❓ 常见问题
  Q: 密钥怎么保存？
  A: 仅保存到本地环境变量，不会泄露

  Q: 能打包给别人用吗？
  A: 可以，但接收端需要自行配置 API 密钥

  Q: 支持哪些 API？
  A: OpenAI 和火山引擎（自动识别）
        """
        messagebox.showinfo("帮助", help_text)
    
    def _show_about(self):
        """关于"""
        messagebox.showinfo(
            "关于",
            "📚 课程网页转Word工具\n"
            "版本: 3.0\n\n"
            "功能:\n"
            "• 自动识别 OpenAI/火山引擎 API\n"
            "• 将网页课程转换为结构化 Word\n"
            "• 安全的密钥管理\n\n"
            "© 2026"
        )
    
    def _validate_input(self):
        """验证输入"""
        api_key = os.getenv('OPENAI_API_KEY') or os.getenv('VOLCANO_API_KEY') or os.getenv('API_KEY', '')
        
        if not api_key:
            messagebox.showerror("错误", "请先配置 API 密钥\n菜单 → ⚙️ 设置 → API 密钥配置")
            return False
        
        if not self.course_name.get():
            messagebox.showerror("错误", "请输入课程名称")
            return False
        
        input_content = self.input_text.get("1.0", tk.END).strip()
        if not input_content:
            messagebox.showerror("错误", "请输入课程内容")
            return False
        
        return True
    
    def _start_conversion(self):
        """开始转换"""
        if not self._validate_input():
            return
        
        if self.processing:
            messagebox.showwarning("警告", "正在处理中，请等待")
            return
        
        self.processing = True
        self.progress_bar.start()
        
        thread = threading.Thread(target=self._conversion_worker)
        thread.daemon = True
        thread.start()
    
    def _conversion_worker(self):
        """后台转换工作"""
        try:
            api_key = os.getenv('OPENAI_API_KEY') or os.getenv('VOLCANO_API_KEY') or os.getenv('API_KEY')
            secret_key = os.getenv('VOLCANO_SECRET_KEY')
            course_name = self.course_name.get()
            input_mode = self.input_mode.get()
            input_content = self.input_text.get("1.0", tk.END).strip()
            output_dir = self.output_dir.get()
            
            os.makedirs(output_dir, exist_ok=True)
            
            is_html = False
            if input_mode == "file":
                is_html = input_content.lower().endswith('.html')
                with open(input_content, 'r', encoding='utf-8') as f:
                    input_content = f.read()
            
            self.status_text.set("正在提取内容...")
            self.root.update()
            
            self.status_text.set("正在调用 AI 进行理解...")
            self.root.update()
            
            course_text = process_webpage_to_course(
                input_content,
                course_name=course_name,
                output_file=None,
                api_key=api_key,
                secret_key=secret_key,
                is_html=is_html
            )
            
            self.status_text.set("正在解析课程结构...")
            self.root.update()
            
            parser = CourseParser(course_text)
            course_doc = parser.parse()
            
            self.status_text.set("正在生成 Word 文档...")
            self.root.update()
            
            generator = WordGenerator(output_dir)
            output_file = generator.generate(course_doc)
            
            self.status_text.set(f"✓ 完成！")
            self.processing = False
            self.progress_bar.stop()
            
            messagebox.showinfo(
                "✅ 成功",
                f"Word 文档已生成！\n\n"
                f"位置: {output_file}\n"
                f"课程: {course_name}\n"
                f"课时: {len(course_doc.sections)}"
            )
        
        except Exception as e:
            self.status_text.set(f"✗ 错误: {str(e)[:30]}...")
            self.processing = False
            self.progress_bar.stop()
            messagebox.showerror("错误", f"转换失败:\n{e}")


def main():
    """主程序"""
    root = tk.Tk()
    gui = CourseToWordGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
