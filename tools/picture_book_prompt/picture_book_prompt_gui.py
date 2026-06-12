# -*- coding: utf-8 -*-
"""
动态绘本提示词生成工具（桌面版）
基于 Tkinter 的本地 GUI，可录入数据、规划页面、预览与导出提示词。
"""

import json
import os
import re
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from urllib import error, request, parse

from prompt_templates import (
    DEFAULT_STYLE,
    CHARACTER_TEMPLATE,
    PROP_TEMPLATE,
    SCENE_TEMPLATE,
    PAGE_TEMPLATE,
    SCENE_TYPES,
)


class PictureBookPromptDesktop:
    def __init__(self, root):
        self.root = root
        self.root.title("动态绘本提示词生成工具（桌面版）")
        self.root.geometry("1200x780")

        self.output_dir = "output"
        self.api_config_path = os.path.join(self.output_dir, "api_config.json")

        self.style = DEFAULT_STYLE
        self.target_age = "7-9岁"
        self.course_intro = ""
        self.pages_content = {}
        self.characters = []
        self.props = []
        self.scenes = []
        self.page_plans = []
        self.api_config = {
            "provider": "OpenAI",
            "api_key": "",
            "model": "gpt-4o-mini",
            "base_url": "https://api.openai.com/v1",
            "google_model": "gemini-2.0-flash",
        }

        self._build_ui()
        self.load_api_config(silent=True)
        self.refresh_all_views()

    def _build_ui(self):
        top_bar = ttk.Frame(self.root, padding=(10, 8))
        top_bar.pack(fill="x")

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(top_bar, textvariable=self.status_var).pack(side="left")

        ttk.Button(top_bar, text="保存项目", command=self.save_project).pack(side="right", padx=4)
        ttk.Button(top_bar, text="加载项目", command=self.load_project).pack(side="right", padx=4)
        ttk.Button(top_bar, text="导出全部", command=self.export_all_prompts).pack(side="right", padx=4)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.tab_base = ttk.Frame(self.notebook)
        self.tab_character = ttk.Frame(self.notebook)
        self.tab_prop_scene = ttk.Frame(self.notebook)
        self.tab_plan = ttk.Frame(self.notebook)
        self.tab_api = ttk.Frame(self.notebook)
        self.tab_preview = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_base, text="1. 基础内容")
        self.notebook.add(self.tab_character, text="2. 人物角色")
        self.notebook.add(self.tab_prop_scene, text="3. 道具与场景")
        self.notebook.add(self.tab_plan, text="4. 页面规划")
        self.notebook.add(self.tab_api, text="5. API 设置")
        self.notebook.add(self.tab_preview, text="6. 预览与导出")

        self._build_base_tab()
        self._build_character_tab()
        self._build_prop_scene_tab()
        self._build_plan_tab()
        self._build_api_tab()
        self._build_preview_tab()

    def _build_api_tab(self):
        wrapper = ttk.Frame(self.tab_api, padding=12)
        wrapper.pack(fill="both", expand=True)

        tip = (
            "提示：请在本机输入并保存 API Key，不要把密钥写入代码或发给他人。"
            "会员账号与 API 配额通常是分开的。"
        )
        ttk.Label(wrapper, text=tip, foreground="#666666").pack(anchor="w", pady=(0, 10))

        form = ttk.LabelFrame(wrapper, text="模型服务配置")
        form.pack(fill="x")

        self.api_provider = tk.StringVar(value="OpenAI")
        self.api_key_var = tk.StringVar()
        self.api_model_var = tk.StringVar(value="gpt-4o-mini")
        self.api_base_url_var = tk.StringVar(value="https://api.openai.com/v1")
        self.google_model_var = tk.StringVar(value="gemini-2.0-flash")

        ttk.Label(form, text="服务商").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        self.provider_combo = ttk.Combobox(
            form,
            textvariable=self.api_provider,
            state="readonly",
            values=["OpenAI", "Google Gemini"],
        )
        self.provider_combo.grid(row=0, column=1, sticky="ew", padx=8, pady=6)
        self.provider_combo.bind("<<ComboboxSelected>>", self.on_provider_change)

        ttk.Label(form, text="API Key").grid(row=1, column=0, sticky="w", padx=8, pady=6)
        self.api_key_entry = ttk.Entry(form, textvariable=self.api_key_var, show="*")
        self.api_key_entry.grid(row=1, column=1, sticky="ew", padx=8, pady=6)

        ttk.Label(form, text="OpenAI Base URL").grid(row=2, column=0, sticky="w", padx=8, pady=6)
        self.base_url_entry = ttk.Entry(form, textvariable=self.api_base_url_var)
        self.base_url_entry.grid(row=2, column=1, sticky="ew", padx=8, pady=6)

        ttk.Label(form, text="OpenAI 模型").grid(row=3, column=0, sticky="w", padx=8, pady=6)
        self.model_entry = ttk.Entry(form, textvariable=self.api_model_var)
        self.model_entry.grid(row=3, column=1, sticky="ew", padx=8, pady=6)

        ttk.Label(form, text="Gemini 模型").grid(row=4, column=0, sticky="w", padx=8, pady=6)
        self.google_model_entry = ttk.Entry(form, textvariable=self.google_model_var)
        self.google_model_entry.grid(row=4, column=1, sticky="ew", padx=8, pady=6)

        action_row = ttk.Frame(form)
        action_row.grid(row=5, column=0, columnspan=2, sticky="w", padx=8, pady=8)
        ttk.Button(action_row, text="保存 API 设置", command=self.save_api_config).pack(side="left")
        ttk.Button(action_row, text="测试连通", command=self.test_api_connection).pack(side="left", padx=8)
        ttk.Button(action_row, text="重新加载", command=self.load_api_config).pack(side="left")

        form.columnconfigure(1, weight=1)
        self.on_provider_change()

    def _build_base_tab(self):
        wrapper = ttk.Frame(self.tab_base, padding=12)
        wrapper.pack(fill="both", expand=True)

        ttk.Label(wrapper, text="整体风格").pack(anchor="w")
        self.style_text = tk.Text(wrapper, height=5, wrap="word")
        self.style_text.pack(fill="x", pady=(4, 10))
        self.style_text.insert("1.0", self.style)

        pages_row = ttk.Frame(wrapper)
        pages_row.pack(fill="both", expand=True)

        left = ttk.Frame(pages_row)
        left.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(pages_row)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        ttk.Label(left, text="页面文本（支持粘贴 P1、P2... 分段文本）").pack(anchor="w")
        self.pages_text = tk.Text(left, wrap="word")
        self.pages_text.pack(fill="both", expand=True, pady=(4, 8))
        ttk.Button(left, text="解析并更新页面内容", command=self.update_pages_from_text).pack(anchor="w")

        ttk.Label(right, text="当前页面预览").pack(anchor="w")
        self.pages_preview = tk.Text(right, wrap="word", state="disabled")
        self.pages_preview.pack(fill="both", expand=True, pady=(4, 0))

    def _build_character_tab(self):
        wrapper = ttk.Frame(self.tab_character, padding=12)
        wrapper.pack(fill="both", expand=True)

        ai_row = ttk.LabelFrame(wrapper, text="AI 自动生成人物")
        ai_row.pack(fill="x", pady=(0, 10))
        ttk.Button(ai_row, text="AI 生成全部人物角色", command=self.ai_generate_characters).pack(side="left", padx=8, pady=8)
        ttk.Button(ai_row, text="重新生成选中角色", command=self.ai_regenerate_selected_character).pack(side="left", padx=8, pady=8)

        form = ttk.LabelFrame(wrapper, text="新增人物")
        form.pack(fill="x")

        self.char_name = tk.StringVar()
        self.char_identity = tk.StringVar()
        self.char_facial = tk.StringVar()
        self.char_hair = tk.StringVar()
        self.char_body = tk.StringVar()
        self.char_clothing = tk.StringVar()
        self.char_shoes = tk.StringVar()
        self.char_extra = tk.StringVar()
        self.char_temperament = tk.StringVar()

        self._labeled_entry(form, "角色名称", self.char_name, 0, 0)
        self._labeled_entry(form, "身份与年龄", self.char_identity, 0, 2)
        self._labeled_entry(form, "五官特征", self.char_facial, 1, 0)
        self._labeled_entry(form, "头发/发型", self.char_hair, 1, 2)
        self._labeled_entry(form, "体型", self.char_body, 2, 0)
        self._labeled_entry(form, "服饰", self.char_clothing, 2, 2)
        self._labeled_entry(form, "鞋子", self.char_shoes, 3, 0)
        self._labeled_entry(form, "其他特征", self.char_extra, 3, 2)
        self._labeled_entry(form, "角色气质", self.char_temperament, 4, 0, colspan=3)

        btn_row = ttk.Frame(form)
        btn_row.grid(row=5, column=0, columnspan=4, sticky="w", padx=8, pady=8)
        ttk.Button(btn_row, text="添加人物", command=self.add_character).pack(side="left")

        list_wrap = ttk.LabelFrame(wrapper, text="人物列表")
        list_wrap.pack(fill="both", expand=True, pady=(10, 0))
        self.character_list = tk.Listbox(list_wrap)
        self.character_list.pack(fill="both", expand=True, padx=8, pady=8)

        list_btn = ttk.Frame(list_wrap)
        list_btn.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(list_btn, text="删除选中", command=self.delete_selected_character).pack(side="left")

    def _build_prop_scene_tab(self):
        wrapper = ttk.Frame(self.tab_prop_scene, padding=12)
        wrapper.pack(fill="both", expand=True)

        ai_row = ttk.LabelFrame(wrapper, text="AI 自动生成道具与场景")
        ai_row.pack(fill="x", pady=(0, 10))
        ttk.Button(ai_row, text="AI 生成全部道具", command=self.ai_generate_props).pack(side="left", padx=8, pady=8)
        ttk.Button(ai_row, text="重新生成选中道具", command=self.ai_regenerate_selected_prop).pack(side="left", padx=8, pady=8)
        ttk.Button(ai_row, text="AI 生成全部场景", command=self.ai_generate_scenes).pack(side="left", padx=8, pady=8)
        ttk.Button(ai_row, text="重新生成选中场景", command=self.ai_regenerate_selected_scene).pack(side="left", padx=8, pady=8)

        top = ttk.Frame(wrapper)
        top.pack(fill="x")

        prop_form = ttk.LabelFrame(top, text="新增非人物角色（道具）")
        prop_form.pack(side="left", fill="x", expand=True)
        scene_form = ttk.LabelFrame(top, text="新增场景")
        scene_form.pack(side="left", fill="x", expand=True, padx=(12, 0))

        self.prop_name = tk.StringVar()
        self.prop_type = tk.StringVar()
        self.prop_material = tk.StringVar()
        self.prop_placement = tk.StringVar()

        self._labeled_entry(prop_form, "物件名称", self.prop_name, 0, 0)
        self._labeled_entry(prop_form, "物件类型", self.prop_type, 1, 0)
        self._labeled_entry(prop_form, "材质与颜色", self.prop_material, 2, 0)
        self._labeled_entry(prop_form, "摆放与尺度", self.prop_placement, 3, 0)
        ttk.Button(prop_form, text="添加道具", command=self.add_prop).grid(row=4, column=0, sticky="w", padx=8, pady=8)

        self.scene_name = tk.StringVar()
        self.scene_detail = tk.StringVar()
        self.scene_env = tk.StringVar()
        self.scene_culture = tk.StringVar()

        self._labeled_entry(scene_form, "场景名称", self.scene_name, 0, 0)
        self._labeled_entry(scene_form, "地理位置/室内外", self.scene_detail, 1, 0)
        self._labeled_entry(scene_form, "环境与空间结构", self.scene_env, 2, 0)
        self._labeled_entry(scene_form, "历史/文化定位", self.scene_culture, 3, 0)
        ttk.Button(scene_form, text="添加场景", command=self.add_scene).grid(row=4, column=0, sticky="w", padx=8, pady=8)

        bottom = ttk.Frame(wrapper)
        bottom.pack(fill="both", expand=True, pady=(12, 0))

        prop_list_frame = ttk.LabelFrame(bottom, text="道具列表")
        prop_list_frame.pack(side="left", fill="both", expand=True)
        scene_list_frame = ttk.LabelFrame(bottom, text="场景列表")
        scene_list_frame.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self.prop_list = tk.Listbox(prop_list_frame)
        self.prop_list.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(prop_list_frame, text="删除选中", command=self.delete_selected_prop).pack(anchor="w", padx=8, pady=(0, 8))

        self.scene_list = tk.Listbox(scene_list_frame)
        self.scene_list.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(scene_list_frame, text="删除选中", command=self.delete_selected_scene).pack(anchor="w", padx=8, pady=(0, 8))

    def _build_plan_tab(self):
        wrapper = ttk.Frame(self.tab_plan, padding=12)
        wrapper.pack(fill="both", expand=True)

        ai_row = ttk.LabelFrame(wrapper, text="AI 自动生成页面规划")
        ai_row.pack(fill="x", pady=(0, 10))
        ttk.Button(ai_row, text="AI 生成全部页面规划", command=self.ai_generate_page_plans).pack(side="left", padx=8, pady=8)
        ttk.Button(ai_row, text="重新生成选中页面规划", command=self.ai_regenerate_selected_plan).pack(side="left", padx=8, pady=8)

        form = ttk.LabelFrame(wrapper, text="页面规划")
        form.pack(fill="x")

        self.plan_page = tk.StringVar()
        self.plan_type = tk.StringVar(value="真实场景")
        self.plan_main = tk.StringVar()
        self.plan_scene = tk.StringVar()
        self.plan_camera = tk.StringVar()
        self.plan_comp = tk.StringVar()

        ttk.Label(form, text="页码").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        self.page_combo = ttk.Combobox(form, textvariable=self.plan_page, state="readonly")
        self.page_combo.grid(row=0, column=1, sticky="ew", padx=8, pady=6)

        ttk.Label(form, text="画面类型").grid(row=0, column=2, sticky="w", padx=8, pady=6)
        self.type_combo = ttk.Combobox(
            form,
            textvariable=self.plan_type,
            state="readonly",
            values=["真实场景", "知识点讲解", "抽象概念"],
        )
        self.type_combo.grid(row=0, column=3, sticky="ew", padx=8, pady=6)

        self._labeled_entry(form, "画面主要内容", self.plan_main, 1, 0, colspan=3)

        ttk.Label(form, text="场景（真实场景可选）").grid(row=2, column=0, sticky="w", padx=8, pady=6)
        self.scene_combo = ttk.Combobox(form, textvariable=self.plan_scene, state="readonly")
        self.scene_combo.grid(row=2, column=1, sticky="ew", padx=8, pady=6)

        ttk.Label(form, text="人物（多选）").grid(row=2, column=2, sticky="w", padx=8, pady=6)
        self.plan_char_list = tk.Listbox(form, selectmode="multiple", height=5)
        self.plan_char_list.grid(row=2, column=3, sticky="nsew", padx=8, pady=6)

        self._labeled_entry(form, "镜头与景别", self.plan_camera, 3, 0)
        self._labeled_entry(form, "画面构图", self.plan_comp, 3, 2)

        btn_row = ttk.Frame(form)
        btn_row.grid(row=4, column=0, columnspan=4, sticky="w", padx=8, pady=8)
        ttk.Button(btn_row, text="新增/更新规划", command=self.add_or_update_plan).pack(side="left")
        ttk.Button(btn_row, text="删除选中规划", command=self.delete_selected_plan).pack(side="left", padx=8)

        for c in range(4):
            form.columnconfigure(c, weight=1)

        plan_list_frame = ttk.LabelFrame(wrapper, text="已规划页面")
        plan_list_frame.pack(fill="both", expand=True, pady=(10, 0))

        self.plan_list = tk.Listbox(plan_list_frame)
        self.plan_list.pack(fill="both", expand=True, padx=8, pady=8)
        self.plan_list.bind("<<ListboxSelect>>", self.on_plan_select)

    def _build_preview_tab(self):
        wrapper = ttk.Frame(self.tab_preview, padding=12)
        wrapper.pack(fill="both", expand=True)

        btn_row = ttk.Frame(wrapper)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="预览参考图提示词", command=self.preview_reference).pack(side="left")
        ttk.Button(btn_row, text="预览页面提示词", command=self.preview_pages).pack(side="left", padx=8)
        ttk.Button(btn_row, text="导出 Markdown", command=self.export_all_prompts).pack(side="left", padx=8)

        self.preview_text = tk.Text(wrapper, wrap="word")
        self.preview_text.pack(fill="both", expand=True, pady=(10, 0))

    def _labeled_entry(self, parent, label, var, row, col, colspan=1):
        ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=8, pady=6)
        entry = ttk.Entry(parent, textvariable=var)
        entry.grid(row=row, column=col + 1, columnspan=colspan, sticky="ew", padx=8, pady=6)
        parent.columnconfigure(col + 1, weight=1)
        return entry

    def refresh_all_views(self):
        self.refresh_status()
        self.refresh_pages_preview()
        self.refresh_character_list()
        self.refresh_prop_scene_lists()
        self.refresh_plan_options()
        self.refresh_plan_list()

    def refresh_status(self):
        self.status_var.set(
            f"页面 {len(self.pages_content)} | 人物 {len(self.characters)} | 道具 {len(self.props)} | 场景 {len(self.scenes)} | 规划 {len(self.page_plans)}"
        )

    def on_provider_change(self, _event=None):
        provider = self.api_provider.get().strip()
        is_openai = provider == "OpenAI"
        is_google = provider == "Google Gemini"

        self.base_url_entry.configure(state="normal" if is_openai else "disabled")
        self.model_entry.configure(state="normal" if is_openai else "disabled")
        self.google_model_entry.configure(state="normal" if is_google else "disabled")

    def save_api_config(self):
        self.api_config = {
            "provider": self.api_provider.get().strip() or "OpenAI",
            "api_key": self.api_key_var.get().strip(),
            "model": self.api_model_var.get().strip() or "gpt-4o-mini",
            "base_url": self.api_base_url_var.get().strip() or "https://api.openai.com/v1",
            "google_model": self.google_model_var.get().strip() or "gemini-2.0-flash",
        }

        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

        with open(self.api_config_path, "w", encoding="utf-8") as f:
            json.dump(self.api_config, f, ensure_ascii=False, indent=2)

        messagebox.showinfo("保存成功", f"API 配置已保存到：\n{self.api_config_path}")

    def load_api_config(self, silent=False):
        if os.path.exists(self.api_config_path):
            try:
                with open(self.api_config_path, "r", encoding="utf-8") as f:
                    self.api_config = json.load(f)
            except Exception:
                self.api_config = {
                    "provider": "OpenAI",
                    "api_key": "",
                    "model": "gpt-4o-mini",
                    "base_url": "https://api.openai.com/v1",
                    "google_model": "gemini-2.0-flash",
                }

        if hasattr(self, "api_provider"):
            self.api_provider.set(self.api_config.get("provider", "OpenAI"))
            self.api_key_var.set(self.api_config.get("api_key", ""))
            self.api_model_var.set(self.api_config.get("model", "gpt-4o-mini"))
            self.api_base_url_var.set(self.api_config.get("base_url", "https://api.openai.com/v1"))
            self.google_model_var.set(self.api_config.get("google_model", "gemini-2.0-flash"))
            self.on_provider_change()

        if not silent:
            messagebox.showinfo("加载完成", "API 配置已加载")

    def test_api_connection(self):
        provider = self.api_provider.get().strip()
        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("缺少 Key", "请先输入 API Key")
            return

        try:
            if provider == "OpenAI":
                base_url = self.api_base_url_var.get().strip().rstrip("/")
                if not base_url:
                    base_url = "https://api.openai.com/v1"

                url = f"{base_url}/models"
                req = request.Request(
                    url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    method="GET",
                )
                with request.urlopen(req, timeout=12) as resp:
                    if resp.status != 200:
                        raise RuntimeError(f"HTTP {resp.status}")
                messagebox.showinfo("测试成功", "OpenAI API 连通正常")

            else:
                model_name = self.google_model_var.get().strip() or "gemini-2.0-flash"
                query = parse.urlencode({"key": api_key})
                url = f"https://generativelanguage.googleapis.com/v1beta/models?{query}"
                req = request.Request(url, method="GET")
                with request.urlopen(req, timeout=12) as resp:
                    body = resp.read().decode("utf-8", errors="ignore")
                    if resp.status != 200:
                        raise RuntimeError(f"HTTP {resp.status}")
                    if model_name not in body and "models/" not in body:
                        messagebox.showwarning("测试结果", "已连通 Google API，但未在返回中匹配到当前模型名，请确认模型可用性")
                        return
                messagebox.showinfo("测试成功", "Google Gemini API 连通正常")

            self.save_api_config()
        except error.HTTPError as exc:
            msg = exc.read().decode("utf-8", errors="ignore")
            messagebox.showerror("测试失败", f"HTTPError: {exc.code}\n{msg[:600]}")
        except Exception as exc:
            messagebox.showerror("测试失败", str(exc))

    def refresh_pages_preview(self):
        self.pages_preview.configure(state="normal")
        self.pages_preview.delete("1.0", "end")
        for page in sorted(self.pages_content.keys(), key=lambda x: int(x[1:])):
            self.pages_preview.insert("end", f"{page}: {self.pages_content[page]}\n")
        self.pages_preview.configure(state="disabled")

    def refresh_character_list(self):
        self.character_list.delete(0, "end")
        for item in self.characters:
            self.character_list.insert("end", f"{item['name']} | {item['identity']} | {item['temperament']}")

    def refresh_prop_scene_lists(self):
        self.prop_list.delete(0, "end")
        for item in self.props:
            self.prop_list.insert("end", f"{item['name']} | {item['item_type']}")

        self.scene_list.delete(0, "end")
        for item in self.scenes:
            self.scene_list.insert("end", f"{item['name']} | {item['scene_name']}")

    def refresh_plan_options(self):
        pages = sorted(self.pages_content.keys(), key=lambda x: int(x[1:]))
        self.page_combo["values"] = pages
        if pages and self.plan_page.get() not in pages:
            self.plan_page.set(pages[0])

        scene_names = [s["name"] for s in self.scenes]
        self.scene_combo["values"] = [""] + scene_names
        if self.plan_scene.get() not in self.scene_combo["values"]:
            self.plan_scene.set("")

        self.plan_char_list.delete(0, "end")
        for char in self.characters:
            self.plan_char_list.insert("end", char["name"])

    def refresh_plan_list(self):
        self.plan_list.delete(0, "end")
        ordered = sorted(self.page_plans, key=lambda x: int(x["page"][1:]))
        self.page_plans = ordered
        for plan in self.page_plans:
            chars = "、".join(plan["characters"]) if plan["characters"] else "无人物"
            self.plan_list.insert(
                "end",
                f"{plan['page']} | {plan['type_name']} | 场景:{plan['scene'] or '无'} | 人物:{chars}"
            )

    def update_pages_from_text(self):
        self.style = self.style_text.get("1.0", "end").strip() or DEFAULT_STYLE

        raw_text = self.pages_text.get("1.0", "end").strip()
        if not raw_text:
            messagebox.showwarning("缺少内容", "请先粘贴页面文本")
            return

        parsed_pages = self.parse_pages_content(raw_text)
        if not parsed_pages:
            messagebox.showwarning("解析失败", "未识别到有效页面内容，请检查 P1/P2 标记")
            return

        self.pages_content = parsed_pages

        self.page_plans = [p for p in self.page_plans if p["page"] in self.pages_content]
        self.refresh_all_views()
        messagebox.showinfo("完成", f"已解析并更新页面内容，共 {len(self.pages_content)} 页")

    def parse_pages_content(self, raw_text):
        lines = raw_text.splitlines()
        has_markers = any(re.match(r"^\s*[Pp]\d+\s*[:：]?", line) for line in lines)

        pages = {}
        if has_markers:
            current_page = None
            buffer = []

            def flush_page():
                if current_page:
                    content = "\n".join([x for x in buffer if x is not None]).strip()
                    if content:
                        pages[current_page] = content

            for line in lines:
                match = re.match(r"^\s*[Pp](\d+)\s*[:：]?\s*(.*)$", line)
                if match:
                    flush_page()
                    current_page = f"P{int(match.group(1))}"
                    first_line = match.group(2).strip()
                    buffer = [first_line] if first_line else []
                else:
                    if current_page:
                        buffer.append(line.rstrip())

            flush_page()
        else:
            simple_lines = [line.strip() for line in lines if line.strip()]
            pages = {f"P{i}": content for i, content in enumerate(simple_lines, 1)}

        return dict(sorted(pages.items(), key=lambda kv: int(kv[0][1:])))

    def _pages_text_for_ai(self):
        if not self.pages_content:
            return ""
        parts = []
        for page in sorted(self.pages_content.keys(), key=lambda x: int(x[1:])):
            parts.append(f"{page}\n{self.pages_content[page]}")
        return "\n\n".join(parts)

    def _clean_json_text(self, text):
        text = (text or "").strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        return text.strip()

    def _extract_json(self, text):
        text = self._clean_json_text(text)
        try:
            return json.loads(text)
        except Exception:
            pass

        for start_char, end_char in [("{", "}"), ("[", "]")]:
            start = text.find(start_char)
            end = text.rfind(end_char)
            if start >= 0 and end > start:
                candidate = text[start:end + 1]
                try:
                    return json.loads(candidate)
                except Exception:
                    continue
        raise ValueError("模型返回的内容不是有效 JSON")

    def _call_openai(self, prompt):
        base_url = self.api_base_url_var.get().strip().rstrip("/") or "https://api.openai.com/v1"
        model = self.api_model_var.get().strip() or "gpt-4o-mini"
        api_key = self.api_key_var.get().strip()
        url = f"{base_url}/chat/completions"

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "你是绘本提示词设计专家。请仅输出合法 JSON，不要输出额外说明。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.4,
        }

        body = self._http_request_with_retry(
            url=url,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=60,
        )
        data = json.loads(body)
        return data["choices"][0]["message"]["content"]

    def _call_gemini(self, prompt):
        model = self.google_model_var.get().strip() or "gemini-2.0-flash"
        api_key = self.api_key_var.get().strip()
        query = parse.urlencode({"key": api_key})
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?{query}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "responseMimeType": "application/json",
            },
        }
        body = self._http_request_with_retry(
            url=url,
            method="POST",
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=60,
        )
        data = json.loads(body)
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        return "\n".join([p.get("text", "") for p in parts]).strip()

    def _http_request_with_retry(self, url, method="GET", headers=None, data=None, timeout=60, retries=3):
        headers = headers or {}
        last_error = None

        for attempt in range(retries + 1):
            try:
                req = request.Request(url, data=data, headers=headers, method=method)
                with request.urlopen(req, timeout=timeout) as resp:
                    return resp.read().decode("utf-8", errors="ignore")
            except error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="ignore")
                last_error = exc

                # 仅对限流和服务端错误重试
                if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                    wait_sec = 2 ** attempt
                    time.sleep(wait_sec)
                    continue

                if exc.code == 429:
                    lower_body = body.lower()
                    if "quota exceeded" in lower_body or "limit: 0" in lower_body or "resource_exhausted" in lower_body:
                        raise RuntimeError(
                            "API 配额不足（429）：当前模型可用额度为 0 或已耗尽。\n"
                            "请在 Google AI Studio / GCP 中开通计费并检查配额，"
                            "或更换有可用额度的 API Key 后重试。"
                        )
                    raise RuntimeError("API 触发限流（429）。请稍等 10-30 秒后重试，或降低并发调用次数。")
                raise RuntimeError(f"HTTP {exc.code}: {body[:300]}")
            except Exception as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(2 ** attempt)
                    continue
                raise

        if last_error:
            raise last_error
        raise RuntimeError("请求失败：未知错误")

    def call_llm_json(self, prompt):
        provider = self.api_provider.get().strip()
        api_key = self.api_key_var.get().strip()
        if not api_key:
            raise ValueError("请先在 API 设置里填写 API Key")

        if provider == "Google Gemini":
            raw = self._call_gemini(prompt)
        else:
            raw = self._call_openai(prompt)
        return self._extract_json(raw)

    def ai_generate_characters(self):
        if not self.pages_content:
            messagebox.showwarning("缺少页面", "请先在基础内容中解析页面文本")
            return
        try:
            prompt = (
                "请根据以下绘本页面内容，自动识别会反复出现或重要的人物角色。"
                "输出 JSON：{\"characters\":[{\"name\":\"\",\"identity\":\"\",\"appearance\":\"\",\"temperament\":\"\"}]}。"
                "要求：角色名称简洁；identity含身份+年龄；appearance为完整外形短句；temperament为气质。"
                "\n\n页面内容：\n"
                + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            chars = data.get("characters", []) if isinstance(data, dict) else []
            cleaned = []
            for item in chars:
                if not isinstance(item, dict):
                    continue
                name = item.get("name", "").strip()
                identity = item.get("identity", "").strip()
                appearance = item.get("appearance", "").strip()
                temperament = item.get("temperament", "").strip()
                if name and identity and appearance and temperament:
                    cleaned.append({
                        "name": name,
                        "identity": identity,
                        "appearance": appearance,
                        "temperament": temperament,
                    })
            if not cleaned:
                messagebox.showwarning("生成结果为空", "AI 未返回有效人物，请稍后重试")
                return
            self.characters = cleaned
            self.refresh_all_views()
            messagebox.showinfo("完成", f"已自动生成人物角色 {len(cleaned)} 个")
        except Exception as exc:
            messagebox.showerror("生成人物失败", str(exc))

    def ai_regenerate_selected_character(self):
        sel = self.character_list.curselection()
        if not sel:
            messagebox.showwarning("未选择", "请先在人物列表中选中一个角色")
            return
        idx = sel[0]
        old_char = self.characters[idx]
        try:
            prompt = (
                "请仅重写以下角色设定并输出 JSON："
                "{\"character\":{\"name\":\"\",\"identity\":\"\",\"appearance\":\"\",\"temperament\":\"\"}}。"
                f"保持名字一致：{old_char['name']}。\n"
                "页面内容：\n"
                + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            ch = data.get("character", {}) if isinstance(data, dict) else {}
            new_char = {
                "name": (ch.get("name") or old_char["name"]).strip() or old_char["name"],
                "identity": ch.get("identity", old_char["identity"]).strip() or old_char["identity"],
                "appearance": ch.get("appearance", old_char["appearance"]).strip() or old_char["appearance"],
                "temperament": ch.get("temperament", old_char["temperament"]).strip() or old_char["temperament"],
            }
            self.characters[idx] = new_char
            self.refresh_all_views()
            self.character_list.selection_set(idx)
            messagebox.showinfo("完成", f"已重新生成角色：{new_char['name']}")
        except Exception as exc:
            messagebox.showerror("重生失败", str(exc))

    def ai_generate_props(self):
        if not self.pages_content:
            messagebox.showwarning("缺少页面", "请先在基础内容中解析页面文本")
            return
        try:
            prompt = (
                "请根据页面内容提取会反复出现或关键的非人物角色（道具）。"
                "输出 JSON：{\"props\":[{\"name\":\"\",\"item_type\":\"\",\"material_color\":\"\",\"placement\":\"\"}]}。"
                "要求 item_type 包含名称+类型描述。\n\n页面内容：\n"
                + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            props = data.get("props", []) if isinstance(data, dict) else []
            cleaned = []
            for item in props:
                if not isinstance(item, dict):
                    continue
                name = item.get("name", "").strip()
                item_type = item.get("item_type", "").strip()
                material_color = item.get("material_color", "").strip()
                placement = item.get("placement", "").strip()
                if name and item_type and material_color and placement:
                    cleaned.append({
                        "name": name,
                        "item_type": item_type,
                        "material_color": material_color,
                        "placement": placement,
                    })
            if not cleaned:
                messagebox.showwarning("生成结果为空", "AI 未返回有效道具，请稍后重试")
                return
            self.props = cleaned
            self.refresh_all_views()
            messagebox.showinfo("完成", f"已自动生成道具 {len(cleaned)} 个")
        except Exception as exc:
            messagebox.showerror("生成道具失败", str(exc))

    def ai_regenerate_selected_prop(self):
        sel = self.prop_list.curselection()
        if not sel:
            messagebox.showwarning("未选择", "请先在道具列表中选中一个道具")
            return
        idx = sel[0]
        old_prop = self.props[idx]
        try:
            prompt = (
                "请仅重写以下道具设定并输出 JSON："
                "{\"prop\":{\"name\":\"\",\"item_type\":\"\",\"material_color\":\"\",\"placement\":\"\"}}。"
                f"保持名字一致：{old_prop['name']}。\n"
                "页面内容：\n"
                + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            p = data.get("prop", {}) if isinstance(data, dict) else {}
            new_prop = {
                "name": (p.get("name") or old_prop["name"]).strip() or old_prop["name"],
                "item_type": p.get("item_type", old_prop["item_type"]).strip() or old_prop["item_type"],
                "material_color": p.get("material_color", old_prop["material_color"]).strip() or old_prop["material_color"],
                "placement": p.get("placement", old_prop["placement"]).strip() or old_prop["placement"],
            }
            self.props[idx] = new_prop
            self.refresh_all_views()
            self.prop_list.selection_set(idx)
            messagebox.showinfo("完成", f"已重新生成道具：{new_prop['name']}")
        except Exception as exc:
            messagebox.showerror("重生失败", str(exc))

    def ai_generate_scenes(self):
        if not self.pages_content:
            messagebox.showwarning("缺少页面", "请先在基础内容中解析页面文本")
            return
        try:
            prompt = (
                "请根据页面内容提取核心场景（2-8个），用于绘本插画。"
                "输出 JSON：{\"scenes\":[{\"name\":\"\",\"scene_name\":\"\",\"environment\":\"\",\"cultural_context\":\"\"}]}。"
                "\n\n页面内容：\n"
                + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            scenes = data.get("scenes", []) if isinstance(data, dict) else []
            cleaned = []
            for item in scenes:
                if not isinstance(item, dict):
                    continue
                name = item.get("name", "").strip()
                scene_name = item.get("scene_name", "").strip()
                environment = item.get("environment", "").strip()
                cultural_context = item.get("cultural_context", "").strip()
                if name and scene_name and environment and cultural_context:
                    cleaned.append({
                        "name": name,
                        "scene_name": scene_name,
                        "environment": environment,
                        "cultural_context": cultural_context,
                    })
            if not cleaned:
                messagebox.showwarning("生成结果为空", "AI 未返回有效场景，请稍后重试")
                return
            self.scenes = cleaned
            self.refresh_all_views()
            messagebox.showinfo("完成", f"已自动生成场景 {len(cleaned)} 个")
        except Exception as exc:
            messagebox.showerror("生成场景失败", str(exc))

    def ai_regenerate_selected_scene(self):
        sel = self.scene_list.curselection()
        if not sel:
            messagebox.showwarning("未选择", "请先在场景列表中选中一个场景")
            return
        idx = sel[0]
        old_scene = self.scenes[idx]
        try:
            prompt = (
                "请仅重写以下场景设定并输出 JSON："
                "{\"scene\":{\"name\":\"\",\"scene_name\":\"\",\"environment\":\"\",\"cultural_context\":\"\"}}。"
                f"保持名字一致：{old_scene['name']}。\n"
                "页面内容：\n"
                + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            s = data.get("scene", {}) if isinstance(data, dict) else {}
            new_scene = {
                "name": (s.get("name") or old_scene["name"]).strip() or old_scene["name"],
                "scene_name": s.get("scene_name", old_scene["scene_name"]).strip() or old_scene["scene_name"],
                "environment": s.get("environment", old_scene["environment"]).strip() or old_scene["environment"],
                "cultural_context": s.get("cultural_context", old_scene["cultural_context"]).strip() or old_scene["cultural_context"],
            }
            self.scenes[idx] = new_scene
            self.refresh_all_views()
            self.scene_list.selection_set(idx)
            messagebox.showinfo("完成", f"已重新生成场景：{new_scene['name']}")
        except Exception as exc:
            messagebox.showerror("重生失败", str(exc))

    def ai_generate_page_plans(self):
        if not self.pages_content:
            messagebox.showwarning("缺少页面", "请先在基础内容中解析页面文本")
            return
        try:
            character_names = [c["name"] for c in self.characters]
            scene_names = [s["name"] for s in self.scenes]
            prompt = (
                "请按每个页面生成绘本页面规划，输出 JSON："
                "{\"page_plans\":[{\"page\":\"P1\",\"type\":\"real|knowledge|abstract\",\"main_content\":\"\",\"scene\":\"\",\"characters\":[],\"camera\":\"\",\"composition\":\"\"}]}。"
                "要求：每页必须有一条；type=real 时可使用 scene 和 characters；其余类型 scene 置空，characters 置空。"
                "\n可用人物：" + ("、".join(character_names) if character_names else "无") +
                "\n可用场景：" + ("、".join(scene_names) if scene_names else "无") +
                "\n\n页面内容：\n" + self._pages_text_for_ai()
            )
            data = self.call_llm_json(prompt)
            plans = data.get("page_plans", []) if isinstance(data, dict) else []

            valid_pages = set(self.pages_content.keys())
            cleaned = []
            for item in plans:
                if not isinstance(item, dict):
                    continue
                page = (item.get("page") or "").strip().upper()
                page = f"P{int(page[1:])}" if re.match(r"^P\d+$", page) else ""
                if not page or page not in valid_pages:
                    continue

                ptype = (item.get("type") or "real").strip().lower()
                if ptype not in ["real", "knowledge", "abstract"]:
                    ptype = "real"

                chars = item.get("characters", [])
                if not isinstance(chars, list):
                    chars = []
                chars = [c for c in chars if isinstance(c, str)]

                scene_value = (item.get("scene") or "").strip()
                if ptype != "real":
                    scene_value = ""
                    chars = []

                cleaned.append({
                    "page": page,
                    "type": ptype,
                    "type_name": SCENE_TYPES[ptype],
                    "main_content": (item.get("main_content") or self.pages_content.get(page, "")).strip() or self.pages_content.get(page, ""),
                    "scene": scene_value,
                    "characters": chars,
                    "camera": (item.get("camera") or "中景 平视").strip() or "中景 平视",
                    "composition": (item.get("composition") or "主体清晰，层次明确，留白适度").strip() or "主体清晰，层次明确，留白适度",
                })

            if not cleaned:
                messagebox.showwarning("生成结果为空", "AI 未返回有效页面规划，请稍后重试")
                return

            page_to_plan = {p["page"]: p for p in cleaned}
            final_plans = []
            for page in sorted(self.pages_content.keys(), key=lambda x: int(x[1:])):
                if page in page_to_plan:
                    final_plans.append(page_to_plan[page])
                else:
                    final_plans.append({
                        "page": page,
                        "type": "real",
                        "type_name": SCENE_TYPES["real"],
                        "main_content": self.pages_content[page],
                        "scene": "",
                        "characters": [],
                        "camera": "中景 平视",
                        "composition": "主体清晰，层次明确，留白适度",
                    })

            self.page_plans = final_plans
            self.refresh_all_views()
            messagebox.showinfo("完成", f"已自动生成页面规划 {len(self.page_plans)} 页")
        except Exception as exc:
            messagebox.showerror("生成页面规划失败", str(exc))

    def ai_regenerate_selected_plan(self):
        sel = self.plan_list.curselection()
        if not sel:
            messagebox.showwarning("未选择", "请先在规划列表中选中一页")
            return
        idx = sel[0]
        old_plan = self.page_plans[idx]
        page = old_plan["page"]
        try:
            character_names = [c["name"] for c in self.characters]
            scene_names = [s["name"] for s in self.scenes]
            prompt = (
                f"请仅重写 {page} 的页面规划并输出 JSON："
                "{\"plan\":{\"page\":\"P1\",\"type\":\"real|knowledge|abstract\",\"main_content\":\"\",\"scene\":\"\",\"characters\":[],\"camera\":\"\",\"composition\":\"\"}}。"
                f"\n页面原文：\n{self.pages_content.get(page, '')}"
                f"\n可用人物：{'、'.join(character_names) if character_names else '无'}"
                f"\n可用场景：{'、'.join(scene_names) if scene_names else '无'}"
            )
            data = self.call_llm_json(prompt)
            plan_data = data.get("plan", {}) if isinstance(data, dict) else {}

            ptype = (plan_data.get("type") or old_plan["type"]).strip().lower()
            if ptype not in ["real", "knowledge", "abstract"]:
                ptype = old_plan["type"]
            chars = plan_data.get("characters", old_plan["characters"])
            if not isinstance(chars, list):
                chars = old_plan["characters"]
            chars = [c for c in chars if isinstance(c, str)]
            scene_value = (plan_data.get("scene") or old_plan.get("scene", "")).strip()
            if ptype != "real":
                scene_value = ""
                chars = []

            new_plan = {
                "page": page,
                "type": ptype,
                "type_name": SCENE_TYPES[ptype],
                "main_content": (plan_data.get("main_content") or old_plan["main_content"]).strip() or old_plan["main_content"],
                "scene": scene_value,
                "characters": chars,
                "camera": (plan_data.get("camera") or old_plan["camera"]).strip() or old_plan["camera"],
                "composition": (plan_data.get("composition") or old_plan["composition"]).strip() or old_plan["composition"],
            }
            self.page_plans[idx] = new_plan
            self.refresh_all_views()
            self.plan_list.selection_set(idx)
            messagebox.showinfo("完成", f"已重新生成 {page} 规划")
        except Exception as exc:
            messagebox.showerror("重生失败", str(exc))

    def add_character(self):
        required = [
            self.char_name.get().strip(),
            self.char_identity.get().strip(),
            self.char_facial.get().strip(),
            self.char_hair.get().strip(),
            self.char_body.get().strip(),
            self.char_clothing.get().strip(),
            self.char_shoes.get().strip(),
            self.char_temperament.get().strip(),
        ]
        if not all(required):
            messagebox.showwarning("缺少信息", "请完整填写人物必填字段")
            return

        appearance = (
            f"五官{self.char_facial.get().strip()}，{self.char_hair.get().strip()}，"
            f"{self.char_body.get().strip()}体型，{self.char_clothing.get().strip()}，{self.char_shoes.get().strip()}"
        )
        extra = self.char_extra.get().strip()
        if extra:
            appearance += f"，{extra}"

        self.characters.append(
            {
                "name": self.char_name.get().strip(),
                "identity": self.char_identity.get().strip(),
                "appearance": appearance,
                "temperament": self.char_temperament.get().strip(),
            }
        )

        for v in [
            self.char_name,
            self.char_identity,
            self.char_facial,
            self.char_hair,
            self.char_body,
            self.char_clothing,
            self.char_shoes,
            self.char_extra,
            self.char_temperament,
        ]:
            v.set("")

        self.refresh_all_views()

    def add_prop(self):
        values = [
            self.prop_name.get().strip(),
            self.prop_type.get().strip(),
            self.prop_material.get().strip(),
            self.prop_placement.get().strip(),
        ]
        if not all(values):
            messagebox.showwarning("缺少信息", "请完整填写道具字段")
            return

        name = self.prop_name.get().strip()
        self.props.append(
            {
                "name": name,
                "item_type": f"{name}，{self.prop_type.get().strip()}",
                "material_color": self.prop_material.get().strip(),
                "placement": self.prop_placement.get().strip(),
            }
        )

        self.prop_name.set("")
        self.prop_type.set("")
        self.prop_material.set("")
        self.prop_placement.set("")
        self.refresh_all_views()

    def add_scene(self):
        values = [
            self.scene_name.get().strip(),
            self.scene_detail.get().strip(),
            self.scene_env.get().strip(),
            self.scene_culture.get().strip(),
        ]
        if not all(values):
            messagebox.showwarning("缺少信息", "请完整填写场景字段")
            return

        self.scenes.append(
            {
                "name": self.scene_name.get().strip(),
                "scene_name": self.scene_detail.get().strip(),
                "environment": self.scene_env.get().strip(),
                "cultural_context": self.scene_culture.get().strip(),
            }
        )

        self.scene_name.set("")
        self.scene_detail.set("")
        self.scene_env.set("")
        self.scene_culture.set("")
        self.refresh_all_views()

    def delete_selected_character(self):
        sel = self.character_list.curselection()
        if not sel:
            return
        index = sel[0]
        deleted_name = self.characters[index]["name"]
        del self.characters[index]
        for plan in self.page_plans:
            if deleted_name in plan["characters"]:
                plan["characters"].remove(deleted_name)
        self.refresh_all_views()

    def delete_selected_prop(self):
        sel = self.prop_list.curselection()
        if not sel:
            return
        del self.props[sel[0]]
        self.refresh_all_views()

    def delete_selected_scene(self):
        sel = self.scene_list.curselection()
        if not sel:
            return
        scene_name = self.scenes[sel[0]]["name"]
        del self.scenes[sel[0]]
        for plan in self.page_plans:
            if plan["scene"] == scene_name:
                plan["scene"] = ""
        self.refresh_all_views()

    def add_or_update_plan(self):
        page = self.plan_page.get().strip()
        if not page or page not in self.pages_content:
            messagebox.showwarning("缺少页码", "请先在基础内容中设置页面，再选择页码")
            return

        scene_type_map = {"真实场景": "real", "知识点讲解": "knowledge", "抽象概念": "abstract"}
        scene_type_name = self.plan_type.get().strip() or "真实场景"
        scene_type = scene_type_map.get(scene_type_name, "real")

        main_content = self.plan_main.get().strip()
        camera = self.plan_camera.get().strip()
        composition = self.plan_comp.get().strip()

        if not main_content or not camera or not composition:
            messagebox.showwarning("缺少信息", "请填写画面主要内容、镜头与构图")
            return

        selected_indices = self.plan_char_list.curselection()
        selected_characters = [self.plan_char_list.get(i) for i in selected_indices]

        plan = {
            "page": page,
            "type": scene_type,
            "type_name": SCENE_TYPES[scene_type],
            "main_content": main_content,
            "scene": self.plan_scene.get().strip() if scene_type == "real" else "",
            "characters": selected_characters if scene_type == "real" else [],
            "camera": camera,
            "composition": composition,
        }

        existing_idx = next((i for i, p in enumerate(self.page_plans) if p["page"] == page), None)
        if existing_idx is None:
            self.page_plans.append(plan)
        else:
            self.page_plans[existing_idx] = plan

        self.refresh_all_views()
        messagebox.showinfo("完成", f"{page} 规划已保存")

    def delete_selected_plan(self):
        sel = self.plan_list.curselection()
        if not sel:
            return
        del self.page_plans[sel[0]]
        self.refresh_all_views()

    def on_plan_select(self, _event):
        sel = self.plan_list.curselection()
        if not sel:
            return
        plan = self.page_plans[sel[0]]

        type_map = {"real": "真实场景", "knowledge": "知识点讲解", "abstract": "抽象概念"}
        self.plan_page.set(plan["page"])
        self.plan_type.set(type_map.get(plan["type"], "真实场景"))
        self.plan_main.set(plan["main_content"])
        self.plan_scene.set(plan["scene"])
        self.plan_camera.set(plan["camera"])
        self.plan_comp.set(plan["composition"])

        self.plan_char_list.selection_clear(0, "end")
        names = [self.plan_char_list.get(i) for i in range(self.plan_char_list.size())]
        for char_name in plan["characters"]:
            if char_name in names:
                idx = names.index(char_name)
                self.plan_char_list.selection_set(idx)

    def generate_character_prompts(self):
        prompts = []
        for i, char in enumerate(self.characters, 1):
            prompts.append(
                CHARACTER_TEMPLATE.format(
                    index=i,
                    name=char["name"],
                    style=self.style,
                    identity=char["identity"],
                    appearance=char["appearance"],
                    temperament=char["temperament"],
                )
            )
        return prompts

    def generate_prop_prompts(self):
        prompts = []
        for i, prop in enumerate(self.props, 1):
            prompts.append(
                PROP_TEMPLATE.format(
                    index=i,
                    name=prop["name"],
                    style=self.style,
                    item_type=prop["item_type"],
                    material_color=prop["material_color"],
                    placement=prop["placement"],
                )
            )
        return prompts

    def generate_scene_prompts(self):
        prompts = []
        for i, scene in enumerate(self.scenes, 1):
            prompts.append(
                SCENE_TEMPLATE.format(
                    index=i,
                    name=scene["name"],
                    style=self.style,
                    scene_name=scene["scene_name"],
                    environment=scene["environment"],
                    cultural_context=scene["cultural_context"],
                )
            )
        return prompts

    def generate_page_prompt(self, plan):
        characters_text = ""
        if plan["characters"]:
            for i, char_name in enumerate(plan["characters"], 1):
                char = next((c for c in self.characters if c["name"] == char_name), None)
                if char:
                    characters_text += f"【人物角色{i}】：（调用{char_name}参考图，{char['identity']}，严格保持参考图不变，五官清晰）\n"
                    characters_text += "位置与动作：待补充人物在画面中的具体位置、动作、表情、情绪\n\n"
        else:
            characters_text = "无"

        props_text = ""
        if self.props:
            for i, prop in enumerate(self.props, 1):
                props_text += f"【非人物角色{i}】：（调用{prop['name']}参考图，严格保持参考图的外形、颜色不变；大小与真实物理世界保持一致）\n"
        else:
            props_text = "无"

        if plan["type"] == "real" and plan["scene"]:
            scene_text = f"（调用{plan['scene']}场景参考图，严格保持参考图不变）\n{plan['main_content']}"
        elif plan["type"] == "knowledge":
            scene_text = f"【知识点讲解】\n{plan['main_content']}\n用清晰的图示、图表、逻辑图表现知识点，背景符合整体风格"
        else:
            scene_text = f"【抽象概念】\n{plan['main_content']}\n用概念图、主要元素表达抽象理念，背景符合整体风格"

        extra_warnings = ""
        if plan["characters"]:
            extra_warnings += "严禁改变人物样貌；\n"
        if plan["scene"]:
            extra_warnings += "严禁改变场景空间结构，包含地面、墙面、家具、装饰、绿植、窗子等；"

        return PAGE_TEMPLATE.format(
            page_number=plan["page"],
            scene_type=plan["type_name"],
            style=self.style,
            characters=characters_text.strip(),
            props=props_text.strip(),
            scene=scene_text,
            composition=plan["composition"],
            lighting="柔和自然光线，明亮温暖",
            camera=plan["camera"],
            extra_warnings=extra_warnings,
        )

    def preview_reference(self):
        content = "# 动态绘本参考图提示词\n\n"
        content += "## 整体风格\n\n"
        content += f"{self.style}\n\n"

        content += "## 人物角色提示词\n\n"
        if self.characters:
            for prompt in self.generate_character_prompts():
                content += prompt + "\n\n---\n\n"
        else:
            content += "暂无\n\n"

        content += "## 非人物角色提示词\n\n"
        if self.props:
            for prompt in self.generate_prop_prompts():
                content += prompt + "\n\n---\n\n"
        else:
            content += "暂无\n\n"

        content += "## 场景提示词\n\n"
        if self.scenes:
            for prompt in self.generate_scene_prompts():
                content += prompt + "\n\n---\n\n"
        else:
            content += "暂无\n\n"

        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", content)
        self.notebook.select(self.tab_preview)

    def preview_pages(self):
        if not self.page_plans:
            messagebox.showwarning("暂无规划", "请先在“页面规划”中新增至少一页")
            return

        content = "# 动态绘本页面提示词\n\n"
        for plan in self.page_plans:
            content += self.generate_page_prompt(plan)
            content += "\n\n---\n\n"

        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", content)
        self.notebook.select(self.tab_preview)

    def save_output(self, content, filename):
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return filepath

    def export_all_prompts(self):
        self.style = self.style_text.get("1.0", "end").strip() or DEFAULT_STYLE
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        ref_content = "# 动态绘本参考图提示词\n\n"
        ref_content += f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        ref_content += "## 整体风格\n\n"
        ref_content += f"{self.style}\n\n"

        ref_content += "## 人物角色提示词\n\n"
        for prompt in self.generate_character_prompts():
            ref_content += prompt + "\n\n---\n\n"

        ref_content += "## 非人物角色提示词\n\n"
        for prompt in self.generate_prop_prompts():
            ref_content += prompt + "\n\n---\n\n"

        ref_content += "## 场景提示词\n\n"
        for prompt in self.generate_scene_prompts():
            ref_content += prompt + "\n\n---\n\n"

        ref_file = self.save_output(ref_content, f"参考图提示词_{timestamp}.md")

        page_file = ""
        if self.page_plans:
            page_content = "# 动态绘本页面提示词\n\n"
            page_content += f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            for plan in self.page_plans:
                page_content += self.generate_page_prompt(plan)
                page_content += "\n\n---\n\n"
            page_file = self.save_output(page_content, f"页面提示词_{timestamp}.md")

        self.save_project(silent=True)
        msg = f"导出完成：\n{ref_file}"
        if page_file:
            msg += f"\n{page_file}"
        messagebox.showinfo("导出成功", msg)

    def save_project(self, silent=False):
        self.style = self.style_text.get("1.0", "end").strip() or DEFAULT_STYLE
        data = {
            "style": self.style,
            "target_age": self.target_age,
            "course_intro": self.course_intro,
            "pages_content": self.pages_content,
            "characters": self.characters,
            "props": self.props,
            "scenes": self.scenes,
            "page_plans": self.page_plans,
        }

        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
        filepath = os.path.join(self.output_dir, "project_data.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        if not silent:
            messagebox.showinfo("保存成功", f"项目数据已保存到：\n{filepath}")

    def load_project(self):
        default_path = os.path.join(self.output_dir, "project_data.json")
        filepath = default_path
        if not os.path.exists(default_path):
            filepath = filedialog.askopenfilename(
                title="选择项目数据 JSON",
                filetypes=[("JSON 文件", "*.json"), ("所有文件", "*.*")],
            )
            if not filepath:
                return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as exc:
            messagebox.showerror("加载失败", str(exc))
            return

        self.style = data.get("style", DEFAULT_STYLE)
        self.pages_content = data.get("pages_content", {})
        self.characters = data.get("characters", [])
        self.props = data.get("props", [])
        self.scenes = data.get("scenes", [])
        self.page_plans = data.get("page_plans", [])

        self.style_text.delete("1.0", "end")
        self.style_text.insert("1.0", self.style)
        self.pages_text.delete("1.0", "end")

        ordered_pages = sorted(self.pages_content.items(), key=lambda x: int(x[0][1:]))
        for _, content in ordered_pages:
            self.pages_text.insert("end", content + "\n")

        self.refresh_all_views()
        messagebox.showinfo("加载成功", f"项目已加载：\n{filepath}")


def main():
    root = tk.Tk()
    app = PictureBookPromptDesktop(root)
    project_path = os.path.join(app.output_dir, "project_data.json")
    if os.path.exists(project_path):
        if messagebox.askyesno("加载项目", "检测到已保存项目，是否自动加载？"):
            app.load_project()
    root.mainloop()


if __name__ == "__main__":
    main()
