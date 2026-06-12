# -*- coding: utf-8 -*-
"""
网页内容AI理解模块 - 支持自动识别 OpenAI/火山引擎 API
用于将网页HTML或原始文本转换为结构化的课程文本格式
"""
import os
import json
from typing import Optional
import requests
from bs4 import BeautifulSoup

# 需要安装: pip install openai requests beautifulsoup4
# 可选导入 api_manager 以支持自动 API 识别


class WebPageProcessor:
    """网页处理器 - 提取和清理网页内容"""
    
    @staticmethod
    def fetch_webpage(url: str) -> str:
        """从URL获取网页内容"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'utf-8'
            return response.text
        except Exception as e:
            raise Exception(f"无法获取网页: {e}")
    
    @staticmethod
    def extract_text_from_html(html: str) -> str:
        """从HTML中提取文本内容"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            # 删除脚本和样式
            for script in soup(["script", "style"]):
                script.decompose()
            # 获取文本
            text = soup.get_text()
            # 清理空行
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            return text
        except Exception as e:
            raise Exception(f"无法解析HTML: {e}")


class CourseUnderstandingAI:
    """课程理解AI - 支持自动识别的 API（OpenAI/火山引擎）"""
    
    def __init__(self, api_key: Optional[str] = None, secret_key: Optional[str] = None):
        """
        初始化AI助手 - 自动识别 API 类型
        
        Args:
            api_key: API密钥，如果不提供则从环境变量读取
            secret_key: 秘密密钥（火山引擎），如果不提供则从环境变量读取
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY') or os.getenv('VOLCANO_API_KEY') or os.getenv('API_KEY')
        if not self.api_key:
            raise ValueError(
                "Error: API 密钥未设置。\n"
                "请设置以下环境变量之一：\n"
                "  - OPENAI_API_KEY (OpenAI)\n"
                "  - VOLCANO_API_KEY (火山引擎)\n"
                "  - API_KEY (通用)\n"
                "或在调用时传入 api_key 参数。"
            )
        
        self.secret_key = secret_key or os.getenv('VOLCANO_SECRET_KEY')
        
        # 尝试导入自动检测模块
        try:
            from api_manager import UnifiedAPIClient, APIAutoDetector
            self.use_auto_detect = True
            self.client = UnifiedAPIClient(self.api_key, self.secret_key)
            print(f"✓ 已加载 {self.client.get_provider_name()} API")
        except ImportError:
            # 如果没有 api_manager 模块，回退到 OpenAI
            print("⚠ 未找到自动检测模块，使用 OpenAI API")
            self.use_auto_detect = False
            if not self.api_key.startswith("sk-"):
                print("⚠ 警告: 密钥格式似乎不是 OpenAI (sk-...)，可能会失败")
            self.model = "gpt-3.5-turbo"
    
    def understand_course_from_webpage(
        self,
        webpage_content: str,
        course_name: str = "课程",
        num_lessons: int = 5,
        tasks_per_lesson: int = 8
    ) -> str:
        """
        AI理解网页内容并生成结构化课程文本
        
        Args:
            webpage_content: 网页的原始文本内容
            course_name: 课程名称
            num_lessons: 课时数
            tasks_per_lesson: 每个课时的任务数
        
        Returns:
            结构化的课程文本
        """
        
        prompt = self._build_understanding_prompt(
            webpage_content,
            course_name,
            num_lessons,
            tasks_per_lesson
        )
        
        response = self._call_ai_api(prompt)
        return response
    
    def _build_understanding_prompt(
        self,
        content: str,
        course_name: str,
        num_lessons: int,
        tasks_per_lesson: int
    ) -> str:
        """构建发送给AI的提示词"""
        
        prompt = f"""你是一位专业的课程设计师。请仔细分析以下网页内容，并将其转换为结构化的课程文本格式。

【网页内容】
{content[:3000]}  # 限制长度以避免超出token限制

【转换要求】

请按照以下格式输出完整的课程文本：

1. **课程基础信息**（必需）：
   - 【课程名称】{course_name}
   - 【课程副标题】...
   - 【年级】...
   - 【分类】...
   - 【场馆】...
   - 【课程目标】（列表形式，每行一项，不需要序号）
   - 【课程简介】...
   - 【课程特色】（列表形式，每行一项，不需要序号）
   - 【核心问题链】（格式: 01课：问题内容）

2. **课时部分**（{num_lessons}个课时）：
   对于每个课时，按照这个格式：
   
   【课时1】课时标题
   【课时目标】
   · 目标1
   · 目标2
   
   【课时介绍】
   ...介绍文本...
   
   【知识库】
   ...完整的知识库内容...
   
   【任务1】任务标题 / 教学模式（例如：批判性思维讨论、AI老师朗读、闯关练习等）
   P1
   ...P1的完整内容...
   P2
   ...P2的完整内容...
   
   【任务2】...以此类推

【关键格式规则】

1. **P标记必须单独占一行**：不能是"P1 内容"，必须是：
   P1
   ...内容...

2. **任务标题包含教学模式**：
   格式: 【任务N】任务名称 / 教学模式
   教学模式示例: 批判性思维讨论、AI老师朗读、动态绘本讲解、闯关练习、角色扮演、深度思考等

3. **对象标记作为P块的内容**：
   【题干】【A】【B】【C】【D】【答案】【解析】等应该作为P块的内容的一部分，不是分割点

4. **知识库要完整**：
   - 包含所有子部分（【背景知识】【时代背景】【人物分析】等）
   - 完整导入所有相关内容
   - 一直导入到下一个【任务1】之前

5. **内容完整性**：
   - 不要删减或重新组织原有内容
   - 保留所有的例子、案例、详细说明
   - 如果是动态绘本等P1-P20，要保留所有内容

【输出格式】

直接输出结构化的课程文本，不需要任何额外说明或markdown标记。
开始输出：

---
"""
        
        return prompt
    
    def _call_ai_api(self, prompt: str) -> str:
        """调用 AI API（自动识别类型）"""
        if self.use_auto_detect:
            # 使用自动检测的统一客户端
            try:
                return self.client.call(prompt)
            except Exception as e:
                raise Exception(f"AI API 调用失败: {e}")
        else:
            # 回退到 OpenAI（如果没有api_manager模块）
            return self._call_openai_api(prompt)
    
    def _call_openai_api(self, prompt: str) -> str:
        """调用 OpenAI API（备用方法）"""
        try:
            import openai
            openai.api_key = self.api_key
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位专业的课程设计师和教育专家。你擅长分析和转换复杂的课程内容。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,  # 降低温度以获得更一致的输出
                max_tokens=4000,
                top_p=0.9
            )
            
            return response.choices[0].message.content
        
        except ImportError:
            raise ImportError("需要安装 openai 库: pip install openai")
        except Exception as e:
            raise Exception(f"OpenAI API 调用失败: {e}")


def process_webpage_to_course(
    webpage_url_or_content: str,
    course_name: str = "课程",
    output_file: str = None,
    api_key: str = None,
    secret_key: str = None,
    is_html: bool = False
) -> str:
    """
    核心函数：网页 → AI理解 → 结构化文本
    支持自动识别 OpenAI/火山引擎 API
    
    Args:
        webpage_url_or_content: 网页URL或直接的HTML/文本内容
        course_name: 课程名称
        output_file: 输出文件路径（如果None则不保存）
        api_key: API密钥（支持 OpenAI sk-... 或火山引擎密钥）
        secret_key: 秘密密钥（火山引擎，可选）
        is_html: 是否为HTML格式（True则解析HTML，False则直接使用文本）
    
    Returns:
        结构化的课程文本
    
    使用示例：
        # 方式1：OpenAI - 从URL处理
        result = process_webpage_to_course(
            "https://example.com/course",
            course_name="《银河铁道之夜》课程",
            api_key="sk-..."
        )
        
        # 方式2：火山引擎 - 从本地HTML文件处理
        result = process_webpage_to_course(
            html_content,
            course_name="《银河铁道之夜》课程",
            is_html=True,
            api_key="your-volcano-key",
            secret_key="your-secret-key"
        )
        
        # 方式3：自动从环境变量读取 API 密钥
        result = process_webpage_to_course(
            "https://example.com/course",
            course_name="课程"
        )
    """
    
    print("[1/3] 提取网页内容...")
    
    # 获取文本内容
    if webpage_url_or_content.startswith("http://") or webpage_url_or_content.startswith("https://"):
        # 从URL获取
        html_content = WebPageProcessor.fetch_webpage(webpage_url_or_content)
        if is_html:
            content = WebPageProcessor.extract_text_from_html(html_content)
        else:
            content = html_content
        print(f"✓ 成功获取网页（{len(content)} 字符）")
    else:
        # 直接使用提供的内容
        if is_html:
            content = WebPageProcessor.extract_text_from_html(webpage_url_or_content)
        else:
            content = webpage_url_or_content
        print(f"✓ 已加载内容（{len(content)} 字符）")
    
    print("\n[2/3] 调用AI进行理解和转换...")
    
    # 调用AI进行理解
    ai = CourseUnderstandingAI(api_key=api_key, secret_key=secret_key)
    course_text = ai.understand_course_from_webpage(
        content,
        course_name=course_name
    )
    print("✓ AI理解完成")
    
    # 保存到文件
    if output_file:
        print(f"\n[3/3] 保存到文件: {output_file}")
        os.makedirs(os.path.dirname(output_file) or '.', exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(course_text)
        print(f"✓ 成功保存到 {output_file}")
    
    return course_text


if __name__ == "__main__":
    # 示例使用
    print("课程网页AI理解工具")
    print("=" * 80)
    
    # 这里可以替换为实际的网页URL或内容
    sample_content = """
    你的网页内容或HTML在这里
    """
    
    try:
        result = process_webpage_to_course(
            sample_content,
            course_name="示例课程",
            output_file="course_output.txt"
        )
        print("\n" + "=" * 80)
        print("【生成的课程文本预览】")
        print(result[:500] + "...\n")
    except Exception as e:
        print(f"错误: {e}")
