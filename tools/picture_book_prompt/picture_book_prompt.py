# -*- coding: utf-8 -*-
"""
动态绘本提示词生成工具
用于生成动态绘本的人物角色、非人物角色、场景和页面提示词

功能：
1. 第一阶段（提问6-1）：生成参考图提示词
   - 人物角色提示词
   - 非人物角色提示词
   - 场景提示词

2. 第二阶段（提问6-2）：生成页面提示词
   - 规划每页画面
   - 生成完整页面提示词
"""

import os
import sys
import json
from datetime import datetime
from prompt_templates import (
    DEFAULT_STYLE,
    CHARACTER_TEMPLATE,
    PROP_TEMPLATE,
    SCENE_TEMPLATE,
    PAGE_TEMPLATE,
    SCENE_TYPES,
    PAGE_PLAN_HEADERS
)


class PictureBookPromptGenerator:
    """动态绘本提示词生成器"""
    
    def __init__(self):
        self.style = DEFAULT_STYLE
        self.target_age = "7-9岁"
        self.course_intro = ""
        self.pages_content = {}  # {P1: "内容", P2: "内容", ...}
        self.characters = []     # 人物角色列表
        self.props = []          # 非人物角色列表
        self.scenes = []         # 场景列表
        self.page_plans = []     # 页面规划列表
        self.output_dir = "output"
        
    def clear_screen(self):
        """清屏"""
        os.system('cls' if os.name == 'nt' else 'clear')
        
    def print_header(self, title):
        """打印标题"""
        print("\n" + "=" * 60)
        print(f"  {title}")
        print("=" * 60 + "\n")
        
    def print_menu(self, options):
        """打印菜单选项"""
        for i, option in enumerate(options, 1):
            print(f"  [{i}] {option}")
        print()
        
    def get_input(self, prompt, required=True):
        """获取用户输入"""
        while True:
            value = input(prompt).strip()
            if value or not required:
                return value
            print("  ⚠ 此项为必填，请输入内容\n")
            
    def get_multiline_input(self, prompt):
        """获取多行输入"""
        print(prompt)
        print("  (输入空行结束)")
        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        return "\n".join(lines)
    
    # ==================== 第一阶段：参考图提示词 ====================
    
    def input_pages_content(self):
        """输入绘本每页文本"""
        self.print_header("输入绘本内容")
        print("请输入绘本每页文本（格式：P1、P2、P3...）")
        print("输入 'done' 完成输入\n")
        
        page_num = 1
        while True:
            page_key = f"P{page_num}"
            content = self.get_input(f"{page_key} 内容（输入 done 完成）: ", required=False)
            if content.lower() == 'done':
                break
            if content:
                self.pages_content[page_key] = content
                page_num += 1
        
        print(f"\n✓ 已输入 {len(self.pages_content)} 页内容")
        
    def add_character(self):
        """添加人物角色"""
        self.print_header("添加人物角色")
        
        name = self.get_input("角色名称: ")
        identity = self.get_input("身份与年龄（如：中国男孩 9岁）: ")
        
        print("\n外形特征描述：")
        facial = self.get_input("  五官特征: ")
        hair = self.get_input("  头发/发型: ")
        body = self.get_input("  体型: ")
        clothing = self.get_input("  服饰: ")
        shoes = self.get_input("  鞋子: ")
        extra = self.get_input("  其他特征（可选）: ", required=False)
        
        appearance = f"五官{facial}，{hair}，{body}体型，{clothing}，{shoes}"
        if extra:
            appearance += f"，{extra}"
            
        temperament = self.get_input("角色气质: ")
        
        character = {
            "name": name,
            "identity": identity,
            "appearance": appearance,
            "temperament": temperament
        }
        self.characters.append(character)
        
        print(f"\n✓ 已添加人物角色：{name}")
        
    def add_prop(self):
        """添加非人物角色（道具）"""
        self.print_header("添加非人物角色")
        
        name = self.get_input("物件名称: ")
        item_type = self.get_input("物件类型（如：电子设备、书籍、玩具）: ")
        material_color = self.get_input("外形材质与颜色: ")
        placement = self.get_input("摆放方式与尺度: ")
        
        prop = {
            "name": name,
            "item_type": f"{name}，{item_type}",
            "material_color": material_color,
            "placement": placement
        }
        self.props.append(prop)
        
        print(f"\n✓ 已添加非人物角色：{name}")
        
    def add_scene(self):
        """添加场景"""
        self.print_header("添加场景")
        
        name = self.get_input("场景名称（如：客厅一角、教室）: ")
        scene_name = self.get_input("具体地理位置/室内外/建筑或自然细节: ")
        environment = self.get_input("环境与空间结构（家具、配饰、树木等）: ")
        cultural_context = self.get_input("历史/文化定位（国别、历史时期）: ")
        
        scene = {
            "name": name,
            "scene_name": scene_name,
            "environment": environment,
            "cultural_context": cultural_context
        }
        self.scenes.append(scene)
        
        print(f"\n✓ 已添加场景：{name}")
        
    def generate_character_prompts(self):
        """生成所有人物角色提示词"""
        prompts = []
        for i, char in enumerate(self.characters, 1):
            prompt = CHARACTER_TEMPLATE.format(
                index=i,
                name=char["name"],
                style=self.style,
                identity=char["identity"],
                appearance=char["appearance"],
                temperament=char["temperament"]
            )
            prompts.append(prompt)
        return prompts
    
    def generate_prop_prompts(self):
        """生成所有非人物角色提示词"""
        prompts = []
        for i, prop in enumerate(self.props, 1):
            prompt = PROP_TEMPLATE.format(
                index=i,
                name=prop["name"],
                style=self.style,
                item_type=prop["item_type"],
                material_color=prop["material_color"],
                placement=prop["placement"]
            )
            prompts.append(prompt)
        return prompts
    
    def generate_scene_prompts(self):
        """生成所有场景提示词"""
        prompts = []
        for i, scene in enumerate(self.scenes, 1):
            prompt = SCENE_TEMPLATE.format(
                index=i,
                name=scene["name"],
                style=self.style,
                scene_name=scene["scene_name"],
                environment=scene["environment"],
                cultural_context=scene["cultural_context"]
            )
            prompts.append(prompt)
        return prompts
    
    # ==================== 第二阶段：页面提示词 ====================
    
    def plan_page(self, page_key):
        """规划单页画面"""
        self.print_header(f"规划 {page_key} 画面")
        
        if page_key in self.pages_content:
            print(f"页面内容：{self.pages_content[page_key]}\n")
        
        print("选择画面类型：")
        self.print_menu(["真实场景（有人物）", "知识点讲解（无人物）", "抽象概念（无人物）"])
        
        type_choice = self.get_input("请选择 [1-3]: ")
        scene_type = {"1": "real", "2": "knowledge", "3": "abstract"}.get(type_choice, "real")
        
        main_content = self.get_input("画面主要内容: ")
        
        plan = {
            "page": page_key,
            "type": scene_type,
            "type_name": SCENE_TYPES[scene_type],
            "main_content": main_content,
            "scene": "",
            "characters": [],
            "camera": "",
            "composition": ""
        }
        
        if scene_type == "real":
            # 选择场景
            if self.scenes:
                print("\n可用场景：")
                for i, s in enumerate(self.scenes, 1):
                    print(f"  [{i}] {s['name']}")
                scene_idx = self.get_input("选择场景编号: ", required=False)
                if scene_idx.isdigit() and 0 < int(scene_idx) <= len(self.scenes):
                    plan["scene"] = self.scenes[int(scene_idx) - 1]["name"]
            
            # 选择人物
            if self.characters:
                print("\n可用人物（最多选3个，用逗号分隔）：")
                for i, c in enumerate(self.characters, 1):
                    print(f"  [{i}] {c['name']}")
                char_indices = self.get_input("选择人物编号: ", required=False)
                if char_indices:
                    for idx in char_indices.split(","):
                        idx = idx.strip()
                        if idx.isdigit() and 0 < int(idx) <= len(self.characters):
                            plan["characters"].append(self.characters[int(idx) - 1]["name"])
        
        plan["camera"] = self.get_input("镜头与景别（如：中景 平视）: ")
        plan["composition"] = self.get_input("画面构图描述: ")
        
        self.page_plans.append(plan)
        print(f"\n✓ 已规划 {page_key}")
        
    def generate_page_prompt(self, plan):
        """生成单页完整提示词"""
        # 人物角色部分
        characters_text = ""
        if plan["characters"]:
            for i, char_name in enumerate(plan["characters"], 1):
                char = next((c for c in self.characters if c["name"] == char_name), None)
                if char:
                    characters_text += f"【人物角色{i}】：（调用{char_name}参考图，{char['identity']}，严格保持参考图不变，五官清晰）\n"
                    characters_text += f"位置与动作：待补充人物在画面中的具体位置、动作、表情、情绪\n\n"
        else:
            characters_text = "无"
        
        # 非人物角色部分
        props_text = ""
        if self.props:
            for i, prop in enumerate(self.props, 1):
                props_text += f"【非人物角色{i}】：（调用{prop['name']}参考图，严格保持参考图的外形、颜色不变；大小与真实物理世界保持一致）\n"
        else:
            props_text = "无"
        
        # 场景部分
        scene_text = ""
        if plan["type"] == "real" and plan["scene"]:
            scene_text = f"（调用{plan['scene']}场景参考图，严格保持参考图不变）\n{plan['main_content']}"
        elif plan["type"] == "knowledge":
            scene_text = f"【知识点讲解】\n{plan['main_content']}\n用清晰的图示、图表、逻辑图表现知识点，背景符合整体风格"
        else:
            scene_text = f"【抽象概念】\n{plan['main_content']}\n用概念图、主要元素表达抽象理念，背景符合整体风格"
        
        # 额外警告
        extra_warnings = ""
        if plan["characters"]:
            extra_warnings += "严禁改变人物样貌；\n"
        if plan["scene"]:
            extra_warnings += "严禁改变场景空间结构，包含地面、墙面、家具、装饰、绿植、窗子等；"
        
        prompt = PAGE_TEMPLATE.format(
            page_number=plan["page"],
            scene_type=plan["type_name"],
            style=self.style,
            characters=characters_text.strip(),
            props=props_text.strip(),
            scene=scene_text,
            composition=plan["composition"],
            lighting="柔和自然光线，明亮温暖",
            camera=plan["camera"],
            extra_warnings=extra_warnings
        )
        
        return prompt
    
    # ==================== 输出与保存 ====================
    
    def save_output(self, content, filename):
        """保存输出到文件"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
        
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✓ 已保存到：{filepath}")
        
    def export_all_prompts(self):
        """导出所有提示词"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 导出参考图提示词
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
        
        self.save_output(ref_content, f"参考图提示词_{timestamp}.md")
        
        # 导出页面提示词
        if self.page_plans:
            page_content = "# 动态绘本页面提示词\n\n"
            page_content += f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            
            for plan in self.page_plans:
                page_content += self.generate_page_prompt(plan)
                page_content += "\n\n---\n\n"
            
            self.save_output(page_content, f"页面提示词_{timestamp}.md")
    
    def save_project(self):
        """保存项目数据"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            
        data = {
            "style": self.style,
            "target_age": self.target_age,
            "course_intro": self.course_intro,
            "pages_content": self.pages_content,
            "characters": self.characters,
            "props": self.props,
            "scenes": self.scenes,
            "page_plans": self.page_plans
        }
        
        filepath = os.path.join(self.output_dir, "project_data.json")
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✓ 项目数据已保存到：{filepath}")
        
    def load_project(self):
        """加载项目数据"""
        filepath = os.path.join(self.output_dir, "project_data.json")
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.style = data.get("style", DEFAULT_STYLE)
            self.target_age = data.get("target_age", "7-9岁")
            self.course_intro = data.get("course_intro", "")
            self.pages_content = data.get("pages_content", {})
            self.characters = data.get("characters", [])
            self.props = data.get("props", [])
            self.scenes = data.get("scenes", [])
            self.page_plans = data.get("page_plans", [])
            
            print("✓ 项目数据已加载")
            return True
        return False
    
    # ==================== 主菜单 ====================
    
    def show_status(self):
        """显示当前状态"""
        print("\n当前状态：")
        print(f"  - 绘本页数：{len(self.pages_content)}")
        print(f"  - 人物角色：{len(self.characters)}")
        print(f"  - 非人物角色：{len(self.props)}")
        print(f"  - 场景：{len(self.scenes)}")
        print(f"  - 已规划页面：{len(self.page_plans)}")
        print()
        
    def main_menu(self):
        """主菜单"""
        while True:
            self.clear_screen()
            self.print_header("动态绘本提示词生成工具")
            self.show_status()
            
            print("【第一阶段：参考图提示词】")
            self.print_menu([
                "输入绘本内容（P1、P2...）",
                "添加人物角色",
                "添加非人物角色（道具）",
                "添加场景",
                "查看/导出参考图提示词"
            ])
            
            print("【第二阶段：页面提示词】")
            options_2 = [
                "规划页面画面",
                "生成页面提示词",
                "导出所有提示词"
            ]
            for i, opt in enumerate(options_2, 6):
                print(f"  [{i}] {opt}")
            print()
            
            print("【其他】")
            print("  [9] 设置整体风格")
            print("  [S] 保存项目")
            print("  [L] 加载项目")
            print("  [Q] 退出")
            print()
            
            choice = self.get_input("请选择操作: ").upper()
            
            if choice == '1':
                self.input_pages_content()
            elif choice == '2':
                self.add_character()
            elif choice == '3':
                self.add_prop()
            elif choice == '4':
                self.add_scene()
            elif choice == '5':
                self.show_reference_prompts()
            elif choice == '6':
                self.plan_pages_menu()
            elif choice == '7':
                self.show_page_prompts()
            elif choice == '8':
                self.export_all_prompts()
            elif choice == '9':
                self.set_style()
            elif choice == 'S':
                self.save_project()
            elif choice == 'L':
                self.load_project()
            elif choice == 'Q':
                print("\n再见！")
                break
            
            input("\n按 Enter 继续...")
    
    def set_style(self):
        """设置整体风格"""
        self.print_header("设置整体风格")
        print("当前风格：")
        print(f"  {self.style}\n")
        print("选择操作：")
        self.print_menu(["使用默认风格", "自定义风格"])
        
        choice = self.get_input("请选择 [1-2]: ")
        if choice == '1':
            self.style = DEFAULT_STYLE
            print("✓ 已设置为默认风格")
        elif choice == '2':
            new_style = self.get_multiline_input("请输入新的整体风格描述：")
            if new_style:
                self.style = new_style
                print("✓ 已更新整体风格")
    
    def show_reference_prompts(self):
        """显示参考图提示词"""
        self.print_header("参考图提示词预览")
        
        print("=" * 40)
        print("人物角色提示词")
        print("=" * 40)
        for prompt in self.generate_character_prompts():
            print(prompt)
            print("\n" + "-" * 40 + "\n")
        
        print("=" * 40)
        print("非人物角色提示词")
        print("=" * 40)
        for prompt in self.generate_prop_prompts():
            print(prompt)
            print("\n" + "-" * 40 + "\n")
        
        print("=" * 40)
        print("场景提示词")
        print("=" * 40)
        for prompt in self.generate_scene_prompts():
            print(prompt)
            print("\n" + "-" * 40 + "\n")
    
    def plan_pages_menu(self):
        """页面规划菜单"""
        self.print_header("页面规划")
        
        if not self.pages_content:
            print("⚠ 请先输入绘本内容")
            return
        
        print("已有页面：")
        for page_key in sorted(self.pages_content.keys(), key=lambda x: int(x[1:])):
            planned = "✓" if any(p["page"] == page_key for p in self.page_plans) else " "
            print(f"  [{planned}] {page_key}: {self.pages_content[page_key][:30]}...")
        
        print("\n选择要规划的页面（如 P1），或输入 'all' 规划所有未规划页面：")
        choice = self.get_input("页面编号: ").upper()
        
        if choice == 'ALL':
            for page_key in sorted(self.pages_content.keys(), key=lambda x: int(x[1:])):
                if not any(p["page"] == page_key for p in self.page_plans):
                    self.plan_page(page_key)
        elif choice in self.pages_content:
            self.plan_page(choice)
        else:
            print("⚠ 无效的页面编号")
    
    def show_page_prompts(self):
        """显示页面提示词"""
        self.print_header("页面提示词预览")
        
        if not self.page_plans:
            print("⚠ 请先规划页面")
            return
        
        for plan in self.page_plans:
            print("=" * 40)
            print(self.generate_page_prompt(plan))
            print("\n" + "-" * 40 + "\n")


def main():
    """主函数"""
    generator = PictureBookPromptGenerator()
    
    # 尝试加载已有项目
    if os.path.exists(os.path.join(generator.output_dir, "project_data.json")):
        print("检测到已保存的项目，是否加载？")
        if input("[Y/N]: ").upper() == 'Y':
            generator.load_project()
    
    generator.main_menu()


if __name__ == "__main__":
    main()
