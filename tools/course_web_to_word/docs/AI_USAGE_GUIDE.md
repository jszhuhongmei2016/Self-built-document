【OpenAI API集成 - 快速使用指南】

═══════════════════════════════════════════════════════════════════════════════

【第1步】获取OpenAI API密钥

1. 访问 https://platform.openai.com/account/api-keys
2. 登录你的OpenAI账户（没有则注册）
3. 点击 "Create new secret key"
4. 复制生成的密钥（格式: sk-...）
5. ⚠️ 妥善保管密钥！不要分享给他人

【第2步】安装依赖

在 course_web_to_word 文件夹中运行：

pip install openai requests beautifulsoup4

如果你已经有 requirements.txt，运行：
pip install -r requirements.txt

【第3步】设置环境变量

★ Windows (PowerShell):
$env:OPENAI_API_KEY = "sk-your-api-key"

★ Windows (命令行):
SET OPENAI_API_KEY=sk-your-api-key

★ Mac/Linux:
export OPENAI_API_KEY=sk-your-api-key

或者编辑 .env 文件（在项目根目录创建）:
OPENAI_API_KEY=sk-your-api-key

═══════════════════════════════════════════════════════════════════════════════

【使用方式】

【方式1】交互式 - 一步步输入信息

python webpage_to_word.py

然后按提示输入：
- OpenAI API密钥（如果环境变量中没有）
- 网页URL/文件路径/文本内容
- 课程名称
- 输出目录

【方式2】命令行 - 快速处理单个课程

python webpage_to_word.py --url "网址或文件" --name "课程名" [--api-key "密钥"] [--html]

示例：
# 从Gemini网页链接生成
python webpage_to_word.py --url "https://gemini.google.com/share/..." --name "《银河铁道之夜》"

# 从本地HTML文件生成
python webpage_to_word.py --url "C:\course.html" --html --name "我的课程"

# 指定输出目录
python webpage_to_word.py --url "course.txt" --name "课程" --output ".\output"

═══════════════════════════════════════════════════════════════════════════════

【直接在Python代码中调用】

from webpage_to_word import webpage_to_word

# 方式1：从URL处理
result = webpage_to_word(
    webpage_url_or_content="https://gemini.google.com/share/...",
    course_name="《银河铁道之夜》精读课程",
    api_key="sk-your-api-key"
)
print(f"生成的文件: {result}")

# 方式2：从本地文件处理
result = webpage_to_word(
    webpage_url_or_content="C:\\course.html",
    course_name="我的课程",
    is_html=True,
    api_key="sk-your-api-key"
)

# 方式3：从文本内容处理
with open("course.txt", "r", encoding="utf-8") as f:
    content = f.read()

result = webpage_to_word(
    webpage_url_or_content=content,
    course_name="文本课程",
    api_key="sk-your-api-key"
)

═══════════════════════════════════════════════════════════════════════════════

【完整流程说明】

网页内容
    ↓
[1] WebPageProcessor.fetch_webpage()
    - 从URL获取HTML
    - 或从本地文件读取
    ↓
[2] WebPageProcessor.extract_text_from_html()
    - 提取纯文本内容
    ↓
[3] CourseUnderstandingAI.understand_course_from_webpage()
    - 调用 OpenAI API (GPT-3.5-turbo/GPT-4)
    - AI理解课程内容
    - 转换为结构化文本格式
    ↓
结构化文本（【课程名称】【课时1】【任务1】【P1】等）
    ↓
[4] CourseParser.parse()
    - 解析结构化文本
    ↓
[5] WordGenerator.generate()
    - 生成Word文档
    ↓
Word文件（.docx）✅

═══════════════════════════════════════════════════════════════════════════════

【常见问题解决】

❓ Q: 提示 "OPENAI_API_KEY 未设置"

A: 确保环境变量正确设置：

Windows (PowerShell):
$env:OPENAI_API_KEY = "sk-..."
[System.Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "sk-...", "User")  # 永久设置

然后重启PowerShell或IDE

❓ Q: API错误 "401 Unauthorized" 或 "Invalid API key"

A: 检查：
1. API密钥是否正确复制（完整的 sk-... 字符串）
2. 密钥是否已过期或被禁用（在OpenAI网站查看）
3. 账户是否还有充值/配额

❓ Q: API错误 "Rate limit exceeded"

A: 请求过于频繁，等待几秒钟后重试，或升级API配额

❓ Q: 生成的内容不符合预期

A: 改进方法：
1. 使用 GPT-4 而不是 GPT-3.5-turbo（更准确但更贵）
   在 ai_processor.py 中改：self.model = "gpt-4"

2. 提供更清晰的网页内容
   - 确保网页信息完整
   - 避免被截断的内容

3. 在调用AI前先查看提取的文本是否正确
   print(content)

═══════════════════════════════════════════════════════════════════════════════

【成本估算】

OpenAI API 定价（当前）：

GPT-3.5-Turbo:
- Input: $0.50 per 1M tokens
- Output: $1.50 per 1M tokens

GPT-4:
- Input: $30 per 1M tokens
- Output: $60 per 1M tokens

估计费用（每个课程）：
- GPT-3.5-Turbo: ¥0.02-0.05 (一个5课时课程)
- GPT-4: ¥0.10-0.30 (一个5课时课程)

建议：
- 普通课程用 GPT-3.5-Turbo（快速、便宜）
- 复杂课程用 GPT-4（更准确）

═══════════════════════════════════════════════════════════════════════════════

【高级用法】

【1】批量处理多个课程

import os
from webpage_to_word import webpage_to_word

courses = [
    ("https://gemini.google.com/share/course1", "课程1"),
    ("https://gemini.google.com/share/course2", "课程2"),
    ("https://gemini.google.com/share/course3", "课程3"),
]

api_key = os.getenv("OPENAI_API_KEY")

for url, name in courses:
    try:
        print(f"处理: {name}")
        webpage_to_word(url, name, api_key=api_key)
    except Exception as e:
        print(f"失败: {e}")

【2】处理来自Gemini的链接

Gemini会生成 https://gemini.google.com/share/... 格式的链接

直接使用：
python webpage_to_word.py --url "https://gemini.google.com/share/..." --name "课程名"

【3】使用本地HTML文件

如果你已经保存了HTML文件：

python webpage_to_word.py --url "C:\course.html" --html --name "课程"

or

from webpage_to_word import webpage_to_word

with open("course.html", "r", encoding="utf-8") as f:
    html = f.read()

webpage_to_word(html, "课程", is_html=True, api_key="sk-...")

【4】自定义AI提示词

编辑 ai_processor.py 中的 _build_understanding_prompt() 方法，
修改prompt来改变AI的理解方式。

═══════════════════════════════════════════════════════════════════════════════

【测试示例】

为了快速测试，创建一个 test_api.py 文件：

import os
from webpage_to_word import webpage_to_word

# 测试内容
sample_content = """
【课程名称】测试课程
【课程副标题】API测试
【年级】小学5-6年级
【课程目标】
· 目标1
· 目标2

【课时1】第一课
【课时介绍】简介

【任务1】任务1 / 批判性思维讨论
P1
这是测试内容
"""

# 运行
api_key = os.getenv("OPENAI_API_KEY")
result = webpage_to_word(
    sample_content,
    "测试课程",
    api_key=api_key
)
print(f"成功: {result}")

运行：python test_api.py

═══════════════════════════════════════════════════════════════════════════════

【帮助和支持】

有问题时：
1. 检查 api_processor.py 中的 _call_openai_api() 方法
2. 查看OpenAI官方文档: https://platform.openai.com/docs
3. 在API密钥页面检查账户状态和配额
4. 运行 test_my_fixes.py 验证核心功能是否正常

═══════════════════════════════════════════════════════════════════════════════
