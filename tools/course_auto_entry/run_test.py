# -*- coding: utf-8 -*-
"""测试脚本：使用简化路径测试课程录入"""
import os
import sys
import datetime

# 日志文件
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_output.log")

def log(msg):
    """同时输出到控制台和日志文件"""
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# 清空日志
with open(LOG_FILE, "w", encoding="utf-8") as f:
    f.write(f"=== 测试开始: {datetime.datetime.now()} ===\n")

# 使用简化路径（已复制到此处）
resource_folder = r"D:\AI_course\test_course"
word_file = os.path.join(resource_folder, "01【人工智能通识课】1年级-1单元-《AI的小伙伴们》.docx")

log(f"资源文件夹: {resource_folder}")
log(f"Word 文档: {word_file}")
log(f"文件存在: {os.path.exists(word_file)}")

# 确认资源
log("\n资源文件夹内容：")
for f in os.listdir(resource_folder):
    log(f"  - {f}")

log("\n" + "="*60)
log("开始运行课程录入...")
log("="*60 + "\n")

# 导入并运行
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from course_auto_entry import BoyaCoursEntryBot, CourseWordParser

# 创建机器人（非无头模式，可以看到浏览器）
bot = BoyaCoursEntryBot(headless=False)

try:
    success = bot.process_course(word_file, resource_folder)
    if success:
        log("\n测试完成！课程录入成功！")
    else:
        log("\n测试未完全成功，请检查日志")
except Exception as e:
    log(f"\n测试出错: {e}")
    import traceback
    traceback.print_exc()
finally:
    log("\n日志保存到: " + LOG_FILE)
    log("5秒后关闭浏览器...")
    import time
    time.sleep(5)
    bot.close()
    log("浏览器已关闭")
