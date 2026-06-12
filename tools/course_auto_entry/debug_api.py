# -*- coding: utf-8 -*-
"""API调试脚本：测试SPOC API调用"""
import os
import sys
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "https://study.edu-by.com"
USERNAME = "博雅梅老师"
PASSWORD = "Byykt6445"

# 设置Selenium
chrome_options = Options()
chrome_options.add_argument('--start-maximized')
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

# 登录
print("登录中...")
driver.get(f"{BASE_URL}/login?goto=/")
import time
time.sleep(3)

from selenium.webdriver.common.by import By
driver.find_element(By.ID, "login_username").send_keys(USERNAME)
driver.find_element(By.ID, "login_password").send_keys(PASSWORD)
driver.find_element(By.CLASS_NAME, "js-btn-login").click()
time.sleep(3)
print(f"登录后URL: {driver.current_url}")

# 同步cookies到requests
session = requests.Session()
for cookie in driver.get_cookies():
    session.cookies.set(cookie['name'], cookie['value'], domain=cookie.get('domain', ''))
session.headers.update({
    'User-Agent': driver.execute_script('return navigator.userAgent'),
    'Referer': driver.current_url,
    'X-Requested-With': 'XMLHttpRequest',
})
print("Cookies已同步")

# 访问课时管理页面获取现有课程
# 使用之前创建的课程ID
course_set_id = "44215"  # 刚才测试创建的
course_id = "51487"

tasks_url = f"{BASE_URL}/course_set/{course_set_id}/manage/course/{course_id}/tasks"
print(f"访问课时管理页面: {tasks_url}")
driver.get(tasks_url)
time.sleep(2)

# 测试API: 创建"课"(Unit)
print("\n" + "="*50)
print("测试1: 创建课 (POST /course/{id}/manage/chapter/manage?type=unit)")
print("="*50)

# 获取 CSRF token
csrf_token = None
try:
    csrf_meta = driver.find_element(By.CSS_SELECTOR, "meta[name='csrf-token']")
    csrf_token = csrf_meta.get_attribute('content')
    print(f"CSRF Token: {csrf_token[:30]}...")
except Exception as e:
    print(f"获取CSRF Token失败: {e}")

api_path = f"/course/{course_id}/manage/chapter/manage?type=unit"
api_url = f"{BASE_URL}{api_path}"
data = {'title': 'API测试课2', '_csrf_token': csrf_token}

print(f"请求URL: {api_url}")
print(f"请求数据: {data}")

resp = session.post(api_url, data=data)
print(f"响应状态码: {resp.status_code}")
print(f"响应头Content-Type: {resp.headers.get('Content-Type')}")
print(f"响应内容 (前1000字符):")
print(resp.text[:1000])

# 刷新页面检查是否创建成功
print("\n刷新页面检查...")
driver.refresh()
time.sleep(2)

# 检查页面是否有新创建的课
page_source = driver.page_source
if 'API测试课2' in page_source:
    print("SUCCESS: 在页面中找到 'API测试课2'")
else:
    print("FAILED: 未在页面中找到 'API测试课2'")
    # 保存页面用于调试
    with open('api_debug_page.html', 'w', encoding='utf-8') as f:
        f.write(page_source)
    print("页面已保存到 api_debug_page.html")

# 测试2: 查看页面上的创建按钮的data-url
print("\n" + "="*50)
print("检查页面上的创建按钮URL")
print("="*50)

from selenium.webdriver.common.by import By
try:
    add_unit_link = driver.find_element(By.CSS_SELECTOR, "a[data-url*='type=unit']")
    data_url = add_unit_link.get_attribute('data-url')
    print(f"添加课按钮的data-url: {data_url}")
except Exception as e:
    print(f"未找到添加课按钮: {e}")

try:
    add_lesson_btn = driver.find_element(By.CSS_SELECTOR, ".js-lesson-create-btn")
    data_url = add_lesson_btn.get_attribute('data-url')
    print(f"添加课时按钮的data-url: {data_url}")
except Exception as e:
    print(f"未找到添加课时按钮: {e}")

input("\n按回车键关闭浏览器...")
driver.quit()
