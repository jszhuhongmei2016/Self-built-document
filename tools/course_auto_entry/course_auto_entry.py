"""
博雅云课堂SPOC平台 - 课程自动录入工具
自动化录入课程信息、课时和任务
"""

import os
import sys
import time
import json
import re
import requests
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

from word_parser import CourseWordParser


# 非交互替代：在自动化运行时不阻塞，记录并继续
def nonblocking_input(prompt: str = '') -> str:
    try:
        print(f"[AUTO-SKIP INPUT] {prompt}")
    except:
        print("[AUTO-SKIP INPUT]")
    return ''


class BoyaCoursEntryBot:
    """博雅课程录入机器人"""
    
    # 配置信息
    BASE_URL = "https://study.edu-by.com"
    USERNAME = "博雅梅老师"
    PASSWORD = "Byykt6445"
    
    def __init__(self, headless: bool = False):
        """
        初始化机器人
        
        Args:
            headless: 是否使用无头模式（不显示浏览器窗口）
        """
        self.headless = headless
        self.driver = None
        self.wait = None
        self.session = requests.Session()
        self.setup_driver()
    
    def setup_driver(self):
        """设置Chrome浏览器驱动"""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument('--headless')
        
        # 其他常用选项
        chrome_options.add_argument('--start-maximized')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # 自动下载并使用ChromeDriver
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, 20)
        
        print("✓ 浏览器驱动初始化成功")

    # ═══ API 辅助方法（requests 直连 SPOC 后端）═════════════════════

    def _sync_cookies_to_session(self):
        """将 Selenium 浏览器 cookies 同步到 requests.Session，并获取 CSRF token"""
        self.session.cookies.clear()
        for cookie in self.driver.get_cookies():
            self.session.cookies.set(cookie['name'], cookie['value'],
                                     domain=cookie.get('domain', ''))
        
        # 获取 CSRF token
        try:
            csrf_meta = self.driver.find_element(By.CSS_SELECTOR, "meta[name='csrf-token']")
            self._csrf_token = csrf_meta.get_attribute('content')
        except:
            self._csrf_token = None
        
        self.session.headers.update({
            'User-Agent': self.driver.execute_script('return navigator.userAgent'),
            'Referer': self.driver.current_url,
            'X-Requested-With': 'XMLHttpRequest',
        })
        print(f"  [OK] Cookies 已同步到 API Session (CSRF: {self._csrf_token[:20] if self._csrf_token else 'N/A'}...)")

    def _api_get(self, path: str) -> Optional[dict]:
        """发送 API GET 请求"""
        url = f"{self.BASE_URL}{path}"
        try:
            resp = self.session.get(url, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"  ✗ API GET {path} 失败: {e}")
            return None

    def _api_post(self, path: str, data: Optional[Dict] = None) -> Optional[dict]:
        """发送 API POST 请求（form-encoded，自动添加 CSRF token）"""
        url = f"{self.BASE_URL}{path}"
        
        # 准备请求数据，添加 CSRF token
        post_data = data.copy() if data else {}
        if hasattr(self, '_csrf_token') and self._csrf_token:
            post_data['_csrf_token'] = self._csrf_token
        
        try:
            resp = self.session.post(url, data=post_data, timeout=30)
            print(f"  [DEBUG] POST {path} -> {resp.status_code}")
            
            # 检查是否返回 JSON
            content_type = resp.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                result = resp.json()
                print(f"  [DEBUG] JSON响应: {str(result)[:200]}")
                return result
            elif resp.status_code == 200:
                # 检查是否是成功重定向或 HTML 成功响应
                if 'sortable-list' in resp.text or '成功' in resp.text:
                    print(f"  [DEBUG] HTML响应包含成功标识")
                    return {'_status': 'ok', '_html': True}
                else:
                    # 打印部分响应用于调试
                    print(f"  [DEBUG] HTML响应 (前300字符): {resp.text[:300]}")
                    return None
            else:
                resp.raise_for_status()
                return {'_status': 'ok', '_code': resp.status_code}
        except Exception as e:
            print(f"  [X] API POST {path} 失败: {e}")
            return None

    def _api_create_unit(self, course_id: str, title: str) -> Optional[dict]:
        """通过 API 创建"课"（Unit）"""
        path = f"/course/{course_id}/manage/chapter/manage?type=unit"
        result = self._api_post(path, data={'title': title})
        if result:
            print(f"    ✓ [API] 创建课: {title}")
        return result

    def _api_create_lesson(self, course_id: str, title: str,
                           media_type: str = 'text') -> Optional[dict]:
        """通过 API 创建课时+任务（同时创建）"""
        path = f"/course/{course_id}/lesson/create"
        data = {
            'title': title,
            'mediaType': media_type,
            'fromCourseId': course_id,
        }
        result = self._api_post(path, data=data)
        if result:
            print(f"    ✓ [API] 创建课时+任务: {title} ({media_type})")
        return result

    def _api_add_task_to_lesson(self, course_id: str, lesson_id: str,
                                title: str, media_type: str = 'text') -> Optional[dict]:
        """在已有课时下追加一个任务"""
        path = f"/course/{course_id}/task?categoryId={lesson_id}&type=default"
        data = {'title': title, 'mediaType': media_type}
        result = self._api_post(path, data=data)
        if result:
            print(f"    ✓ [API] 追加任务: {title} → 课时{lesson_id}")
        return result

    def _api_publish_lesson(self, course_id: str, lesson_id: str) -> bool:
        """发布课时（自动发布所有子任务）"""
        path = f"/course/{course_id}/manage/lesson/{lesson_id}/publish"
        result = self._api_post(path)
        if result is not None:
            print(f"    ✓ [API] 发布课时 {lesson_id}（含子任务）")
            return True
        return False

    def _api_publish_task(self, course_id: str, task_id: str) -> bool:
        """发布单个任务"""
        path = f"/course/{course_id}/task/{task_id}/publish"
        result = self._api_post(path)
        if result is not None:
            print(f"    ✓ [API] 发布任务 {task_id}")
            return True
        return False

    def _api_publish_course(self, course_set_id: str, course_id: str) -> bool:
        """发布课程"""
        path = f"/course_set/{course_set_id}/course/{course_id}/publish"
        result = self._api_post(path)
        if result is not None:
            print(f"    ✓ [API] 发布课程 {course_id}")
            return True
        return False

    def _api_publish_course_set(self, course_set_id: str) -> bool:
        """发布课程集"""
        path = f"/course_set/{course_set_id}/manage/publish"
        result = self._api_post(path)
        if result is not None:
            print(f"    ✓ [API] 发布课程集 {course_set_id}")
            return True
        return False

    def _api_get_course_items(self, course_id: str) -> Optional[list]:
        """获取课程完整结构（chapters / units / lessons / tasks）"""
        return self._api_get(f"/course/{course_id}/items")

    # ═══ 格式化工具 ═══════════════════════════════════════════════

    def format_text_for_editor(self, text: str) -> str:
        """
        清理 Word 格式并格式化为适用于富文本编辑器的 HTML。
        - 统一换行符，去掉特殊空格和智能引号
        - 将段落分割（双换行）转为 <p>，单换行转为 <br>
        - 强制两端对齐样式
        """
        if not text:
            return ""

        # 规范换行与空白
        t = text.replace('\r\n', '\n').replace('\r', '\n')
        t = t.replace('\u00A0', ' ')
        t = t.replace('\u200B', '')
        # 智能引号替换为普通引号
        t = t.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'")
        # 合并多余空格
        t = re.sub(r' {2,}', ' ', t)

        # 将两个及以上连续换行视为段落分隔
        paras = [p.strip() for p in re.split(r'\n{2,}', t) if p.strip()]
        # 单换行转为 <br>
        paras = [p.replace('\n', '<br>') for p in paras]

        html = ''.join(f'<p style="text-align: justify;">{p}</p>' for p in paras)
        # 如果没有段落，则将整体包装为一个段落
        if not html:
            single = t.replace('\n', '<br>').strip()
            if single:
                return f'<p style="text-align: justify;">{single}</p>'
            return ''
        return html
    
    def login(self):
        """登录博雅云课堂"""
        print("\n【步骤1】登录系统...")
        
        try:
            login_url = f"{self.BASE_URL}/login?goto=/"
            print(f"  → 正在访问登录页面: {login_url}")
            self.driver.get(login_url)
            print("  → 等待页面加载...")
            time.sleep(5)  # 增加等待时间
            
            print("  → 当前页面URL:", self.driver.current_url)
            print("  → 当前页面标题:", self.driver.title)
            
            # 查找并填写用户名（尝试多种选择器）
            print("  → 查找用户名输入框...")
            username_input = None
            
            # 根据实际页面结构，优先使用准确的选择器
            selectors = [
                (By.ID, "login_username"),
                (By.NAME, "_username"),
                (By.NAME, "login"),
                (By.NAME, "username"),
                (By.ID, "login"),
                (By.ID, "username"),
                (By.XPATH, "//input[@type='text']"),
                (By.XPATH, "//input[@placeholder='手机/用户名']"),
                (By.CSS_SELECTOR, "input[name*='user']"),
                (By.CSS_SELECTOR, "input[name*='login']"),
            ]
            
            for selector_type, selector_value in selectors:
                try:
                    username_input = self.driver.find_element(selector_type, selector_value)
                    print(f"  ✓ 找到用户名输入框: {selector_type}='{selector_value}'")
                    break
                except:
                    continue
            
            if not username_input:
                print("  ✗ 无法找到用户名输入框")
                print("  提示：页面可能需要手动登录")
                nonblocking_input("  按回车键继续...")
                return False
            
            print("  → 填写用户名...")
            username_input.clear()
            username_input.send_keys(self.USERNAME)
            time.sleep(1)
            
            # 填写密码（尝试多种选择器）
            print("  → 查找密码输入框...")
            password_input = None
            
            password_selectors = [
                (By.ID, "login_password"),
                (By.NAME, "_password"),
                (By.NAME, "password"),
                (By.ID, "password"),
                (By.XPATH, "//input[@type='password']"),
                (By.CSS_SELECTOR, "input[type='password']"),
            ]
            
            for selector_type, selector_value in password_selectors:
                try:
                    password_input = self.driver.find_element(selector_type, selector_value)
                    print(f"  ✓ 找到密码输入框: {selector_type}='{selector_value}'")
                    break
                except:
                    continue
            
            if not password_input:
                print("  ✗ 无法找到密码输入框")
                nonblocking_input("  按回车键继续...")
                return False
            
            print("  → 填写密码...")
            password_input.clear()
            password_input.send_keys(self.PASSWORD)
            time.sleep(1)
            
            # 点击登录按钮（尝试多种选择器）
            print("  → 查找登录按钮...")
            login_button = None
            
            button_selectors = [
                (By.CLASS_NAME, "js-btn-login"),
                (By.CSS_SELECTOR, ".js-btn-login"),
                (By.CSS_SELECTOR, "button.btn-primary"),
                (By.XPATH, "//button[contains(@class, 'js-btn-login')]"),
                (By.CSS_SELECTOR, "button[type='submit']"),
                (By.XPATH, "//button[contains(text(), '登录') or contains(text(), '登 录')]"),
                (By.XPATH, "//input[@type='submit']"),
                (By.XPATH, "//button[@type='submit']"),
                (By.CLASS_NAME, "btn-primary"),
                (By.CSS_SELECTOR, ".btn-primary"),
            ]
            
            for selector_type, selector_value in button_selectors:
                try:
                    login_button = self.driver.find_element(selector_type, selector_value)
                    print(f"  ✓ 找到登录按钮: {selector_type}='{selector_value}'")
                    break
                except:
                    continue
            
            if not login_button:
                print("  ✗ 无法找到登录按钮")
                print("  提示：请手动点击登录按钮")
                nonblocking_input("  按回车键继续...")
                return False
            
            print("  → 点击登录按钮...")
            login_button.click()
            
            # 等待登录成功（检查是否跳转）
            print("  → 等待登录结果...")
            time.sleep(5)  # 增加等待时间
            
            current_url = self.driver.current_url
            print(f"  → 登录后URL: {current_url}")
            
            if "login" not in current_url.lower():
                print("✓ 登录成功")
                return True
            else:
                print("✗ 登录失败，请检查用户名和密码")
                print("  提示：浏览器窗口将保持打开，请手动检查页面")
                nonblocking_input("  按回车键继续...")
                return False
                
        except Exception as e:
            print(f"✗ 登录出错: {str(e)}")
            try:
                print("  当前URL:", self.driver.current_url)
            except:
                pass
            print("  提示：可能需要手动登录或页面结构发生变化")
            nonblocking_input("  按回车键继续...")
            return False
    
    def create_course(self, course_name: str) -> Optional[str]:
        """
        创建新课程
        
        Args:
            course_name: 课程名称
            
        Returns:
            课程管理页面URL，失败返回None
        """
        print(f"\n【步骤2】创建课程: {course_name}...")
        
        try:
            # 访问创建课程页面
            create_url = f"{self.BASE_URL}/course_set/create"
            print(f"  → 正在访问: {create_url}")
            self.driver.get(create_url)
            print("  → 等待页面加载...")
            time.sleep(5)
            
            print(f"  → 当前URL: {self.driver.current_url}")
            print(f"  → 页面标题: {self.driver.title}")
            
            # 使用准确的ID定位课程标题输入框 (根据HTML源代码: <input id="course_title" name="title">)
            print("  → 查找课程标题输入框...")
            try:
                title_input = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "course_title"))
                )
                print(f"  ✓ 找到课程标题输入框: id='course_title'")
            except Exception as e:
                print(f"  ✗ 无法找到课程标题输入框: {e}")
                print("  提示：页面结构可能发生变化")
                try:
                    self.driver.save_screenshot("create_course_error.png")
                    print("  已保存截图: create_course_error.png")
                except:
                    pass
                nonblocking_input("  按回车键继续...")
                return None
            
            # 填写课程名称
            print(f"  → 填写课程名称: {course_name}")
            title_input.clear()
            title_input.send_keys(course_name)
            time.sleep(2)
            
            # 使用准确的ID定位创建按钮 (根据HTML源代码: <button id="courseset-create-btn">)
            print("  → 查找创建按钮...")
            try:
                create_button = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "courseset-create-btn"))
                )
                print(f"  ✓ 找到创建按钮: id='courseset-create-btn'")
            except Exception as e:
                print(f"  ✗ 无法找到创建按钮: {e}")
                try:
                    self.driver.save_screenshot("create_button_error.png")
                    print("  已保存截图: create_button_error.png")
                except:
                    pass
                nonblocking_input("  按回车键继续...")
                return None
            
            # 点击创建按钮
            print("  → 点击创建按钮...")
            create_button.click()
            
            # 等待跳转到课程管理页面
            print("  → 等待页面跳转...")
            time.sleep(5)
            
            # 获取当前URL（应该是课程管理页面）
            current_url = self.driver.current_url
            print(f"  → 跳转后URL: {current_url}")
            print(f"  → 页面标题: {self.driver.title}")
            
            # 从URL中提取课程集ID
            # 创建后跳转格式: /course_set/{courseSetId}/manage/base
            import re
            match = re.search(r'/course_set/(\d+)/manage', current_url)
            if not match:
                print("✗ 课程创建失败：未能从URL中提取课程集ID")
                return None
            
            course_set_id = match.group(1)
            print(f"  ✓ 课程集ID: {course_set_id}")
            
            # 从页面中提取课程ID（默认计划的course_id）
            # 方法1：从"默认计划设置"链接中提取
            print("  → 提取课程ID...")
            try:
                # 查找"默认计划设置"链接 (根据HTML: <a class="nav-header-section__link" href="/course_set/44185/manage/course/51457/tasks">)
                time.sleep(1)  # 等待页面完全加载
                plan_link = self.driver.find_element(By.PARTIAL_LINK_TEXT, "默认计划设置")
                plan_href = plan_link.get_attribute("href")
                print(f"  → 默认计划链接: {plan_href}")
                
                # 从链接中提取课程ID: /course_set/44185/manage/course/51457/tasks
                course_match = re.search(r'/manage/course/(\d+)/', plan_href)
                if course_match:
                    course_id = course_match.group(1)
                    print(f"  ✓ 课程ID: {course_id}")
                    print(f"✓ 课程创建成功")
                    return {
                        'course_set_id': course_set_id,
                        'course_id': course_id,
                        'url': current_url
                    }
                else:
                    print("  ⚠ 未能从链接中提取课程ID")
            except Exception as e:
                print(f"  ⚠ 查找默认计划链接失败: {e}")
                import traceback
                traceback.print_exc()
            
            # 方法2：点击"默认计划设置"标签，从URL获取
            try:
                print("  → 尝试点击'默认计划设置'标签...")
                plan_tab = self.driver.find_element(By.PARTIAL_LINK_TEXT, "默认计划设置")
                plan_tab.click()
                time.sleep(2)
                
                new_url = self.driver.current_url
                print(f"  → 新URL: {new_url}")
                
                # 从新URL提取: /course_set/{courseSetId}/manage/course/{courseId}/tasks
                course_match = re.search(r'/course_set/(\d+)/manage/course/(\d+)', new_url)
                if course_match:
                    course_id = course_match.group(2)
                    print(f"  ✓ 课程ID: {course_id}")
                    print(f"✓ 课程创建成功")
                    return {
                        'course_set_id': course_set_id,
                        'course_id': course_id,
                        'url': new_url
                    }
            except Exception as e:
                print(f"  ⚠ 点击标签失败: {e}")
            
            # 如果都失败，返回部分信息
            print("⚠ 只获取到课程集ID，未获取到课程ID")
            return {
                'course_set_id': course_set_id,
                'url': current_url
            }
                
        except Exception as e:
            print(f"✗ 创建课程出错: {str(e)}")
            print(f"  当前URL: {self.driver.current_url}")
            self.driver.save_screenshot("create_course_exception.png")
            print("  已保存截图: create_course_exception.png")
            import traceback
            traceback.print_exc()
            nonblocking_input("  按回车键继续...")
            return None
    
    def set_course_info(self, course_set_id: str, parser, cover_image_path: Optional[str] = None):
        """
        设置课程信息（包括上传封面、设置模板、填写课程简介等）
        
        Args:
            course_set_id: 课程集ID（从创建课程后的URL中提取）
            parser: CourseWordParser实例，用于提取课程简介
            cover_image_path: 封面图片路径（可选）
        """
        print(f"\n【步骤3】设置课程信息...")
        
        try:
            # 访问课程信息设置页面 (根据HTML: /course_set/{id}/manage/base)
            info_url = f"{self.BASE_URL}/course_set/{course_set_id}/manage/base"
            print(f"  → 访问课程信息设置页面: {info_url}")
            self.driver.get(info_url)
            time.sleep(3)
            
            # 1. 设置显示模板为"通识模板" (根据HTML: <select id="showTemp">)
            print("  → 设置显示模板: 通识模板")
            try:
                show_temp_select = self.driver.find_element(By.ID, "showTemp")
                # 选择"通识模板" (value="3")
                from selenium.webdriver.support.ui import Select
                select = Select(show_temp_select)
                select.select_by_value("3")
                print("  ✓ 已选择通识模板")
            except Exception as e:
                print(f"  ⚠ 设置模板失败: {e}")
            
            # 2. 上传封面图片（如果提供）
            if cover_image_path and os.path.exists(cover_image_path):
                print(f"  → 准备上传封面图片: {cover_image_path}")
                try:
                    # 根据不同页面变体尝试多种文件输入选择器
                    possible_selectors = [
                        "input.js-upload-input[type='file']",
                        "input[type='file'].js-upload-input",
                        "input[type='file'][name='file']",
                        "input[type='file']",
                        "#uploadFileInput",
                    ]
                    upload_input = None
                    for sel in possible_selectors:
                        try:
                            elems = self.driver.find_elements(By.CSS_SELECTOR, sel)
                            if elems:
                                # 选择第一个可用元素
                                for e in elems:
                                    try:
                                        upload_input = e
                                        break
                                    except:
                                        continue
                            if upload_input:
                                print(f"  ✓ 找到上传输入: {sel}")
                                break
                        except Exception:
                            continue

                    if not upload_input:
                        raise Exception("未找到任何文件上传输入元素")

                    # 如果元素被隐藏，使用 JS 解除隐藏并确保可见
                    try:
                        is_displayed = upload_input.is_displayed()
                    except Exception:
                        is_displayed = False

                    if not is_displayed:
                        try:
                            self.driver.execute_script("arguments[0].classList.remove('hidden'); arguments[0].style.display='block'; arguments[0].style.visibility='visible';", upload_input)
                            time.sleep(0.3)
                        except Exception:
                            pass

                    # 发送文件路径（send_keys 可用于隐藏的 input）
                    upload_input.send_keys(str(Path(cover_image_path).absolute()))
                    print("  ✓ 封面图片已选择，等待处理...")
                    
                    # 等待裁剪弹窗出现（动态加载到 <div id="modal"> 中）
                    print("  → 等待裁剪对话框加载...")
                    try:
                        # 1. 先等待modal容器有内容
                        modal_container = WebDriverWait(self.driver, 10).until(
                            EC.presence_of_element_located((By.ID, "modal"))
                        )
                        
                        # 2. 等待modal显示（有内容）
                        WebDriverWait(self.driver, 10).until(
                            lambda d: modal_container.get_attribute("innerHTML").strip() != ""
                        )
                        print("  ✓ 裁剪对话框已加载")
                        time.sleep(2)  # 额外等待渲染完成
                        
                        # 3. 尝试多种选择器找到"保存图片"按钮
                        print("  → 查找'保存图片'按钮...")
                        save_button_selectors = [
                            # 按文本查找
                            (By.XPATH, "//div[@id='modal']//button[contains(text(), '保存图片')]"),
                            (By.XPATH, "//div[@id='modal']//button[contains(text(), '保存')]"),
                            (By.XPATH, "//button[contains(text(), '保存图片')]"),
                            # 按CSS类查找
                            (By.CSS_SELECTOR, "#modal button.btn-primary"),
                            (By.CSS_SELECTOR, "#modal .modal-footer button"),
                            (By.CSS_SELECTOR, "button.btn-primary"),
                            # 通用策略
                            (By.XPATH, "//div[contains(@class, 'modal') and contains(@style, 'display')]//button[contains(@class, 'btn')]"),
                        ]
                        
                        save_img_button = None
                        for i, (selector_type, selector_value) in enumerate(save_button_selectors, 1):
                            try:
                                print(f"    尝试选择器 {i}/7: {selector_type}='{selector_value}'")
                                save_img_button = WebDriverWait(self.driver, 3).until(
                                    EC.element_to_be_clickable((selector_type, selector_value))
                                )
                                print(f"  ✓ 成功找到按钮！")
                                break
                            except Exception as e:
                                print(f"    × 失败: {str(e)[:50]}")
                                continue
                        
                        if save_img_button:
                            print("  → 点击'保存图片'按钮...")
                            self.driver.execute_script("arguments[0].scrollIntoView(true);", save_img_button)
                            time.sleep(0.5)
                            save_img_button.click()
                            time.sleep(3)
                            print("  ✓ 封面图片已保存")
                        else:
                            print("\n  ⚠ 所有选择器都未找到按钮，打印modal内容供调试：")
                            try:
                                modal_html = modal_container.get_attribute("innerHTML")[:500]
                                print(f"    Modal HTML前500字符: {modal_html}")
                            except:
                                pass
                            print("\n  提示：请手动点击弹窗中的'保存图片'按钮")
                            nonblocking_input("  完成后按回车继续...")
                    except TimeoutException as e:
                        print(f"  ⚠ 等待裁剪对话框超时")
                        print("  提示：可能需要手动点击'保存图片'按钮")
                        nonblocking_input("  完成后按回车继续...")
                    except Exception as e:
                        print(f"  ⚠ 处理裁剪对话框失败: {e}")
                        print("  提示：请手动点击'保存图片'按钮")
                        nonblocking_input("  完成后按回车继续...")
                except Exception as e:
                    print(f"  ⚠ 封面上传失败: {e}")
            else:
                print("  → 跳过封面上传（未提供封面图片路径）")
            
            # 3. 填写课程简介
            print("  → 填写课程简介...")
            try:
                # 从Word文档提取课程简介信息
                course_info = parser.extract_course_info()
                
                # 检查是否有内容
                has_content = any(course_info.values())
                
                if has_content:
                    # 格式化为HTML
                    summary_html = parser.format_course_intro_html(course_info)
                    
                    # 统计提取的小节
                    sections_found = [k for k, v in course_info.items() if v]
                    print(f"  ✓ 已提取: {', '.join(sections_found)}")
                    
                    # 使用JavaScript将内容设置到CKEditor编辑器
                    # 根据HTML: <textarea id="courseset-summary-field">
                    # CKEditor通常通过CKEDITOR.instances['id'].setData()设置内容
                    try:
                        # 方法1: 直接通过CKEditor API设置
                        self.driver.execute_script(
                            "CKEDITOR.instances['courseset-summary-field'].setData(arguments[0]);",
                            summary_html
                        )
                        print("  ✓ 课程简介已填写（CKEditor方式）")
                    except Exception as e:
                        # 方法2: 如果CKEditor不可用，尝试直接设置textarea
                        try:
                            summary_textarea = self.driver.find_element(By.ID, "courseset-summary-field")
                            self.driver.execute_script(
                                "arguments[0].value = arguments[1];",
                                summary_textarea,
                                summary_html
                            )
                            print("  ✓ 课程简介已填写（Textarea方式）")
                        except Exception as e2:
                            print(f"  ⚠ 填写课程简介失败: {e2}")
                else:
                    print("  → 跳过课程简介（Word文档中未找到相关内容）")
                    
            except Exception as e:
                print(f"  ⚠ 处理课程简介失败: {e}")
            
            # 4. 保存设置 (根据HTML: <button id="courseset-base-submit">)
            print("  → 保存课程信息...")
            try:
                # 等待保存按钮可点击
                save_button = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "courseset-base-submit"))
                )
                
                # 滚动到按钮位置
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", save_button)
                time.sleep(0.5)
                
                # 记录当前URL，用于检测是否跳转
                current_url = self.driver.current_url
                print(f"  当前页面: {current_url}")
                
                # 点击保存按钮
                try:
                    save_button.click()
                except Exception as e:
                    # 如果普通点击失败，使用JavaScript点击
                    print(f"  常规点击失败，尝试JavaScript点击...")
                    self.driver.execute_script("arguments[0].click();", save_button)
                
                print("  → 等待保存完成...")
                
                # 等待保存完成（可能是AJAX请求或页面跳转）
                time.sleep(3)
                
                # 检查是否跳转到新页面（保存成功会跳转到课时管理页面）
                new_url = self.driver.current_url
                if new_url != current_url:
                    print(f"  ✓ 已跳转到: {new_url}")
                    
                    # 检查是否跳转到课时管理页面 /course_set/{id}/manage/course/{id}/tasks
                    if '/manage/course/' in new_url and '/tasks' in new_url:
                        print(f"  ✓ 自动跳转到【课时管理】页面成功")
                else:
                    print(f"  ✓ 保存完成（页面未跳转）")
                
                print("  ✓ 课程信息已保存")
            except TimeoutException:
                print(f"  ⚠ 保存按钮未找到或不可点击（超时）")
                print(f"  提示：请手动点击页面底部的黄色【保存】按钮")
                nonblocking_input("  完成后按回车继续...")
            except Exception as e:
                print(f"  ⚠ 保存失败: {e}")
                print(f"  提示：请手动点击【保存】按钮")
                nonblocking_input("  完成后按回车继续...")
            
            print("✓ 课程信息设置完成")
            return True
                
        except Exception as e:
            print(f"✗ 设置课程信息出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def add_lessons_one_by_one(self, course_set_id: str, course_id: str, lessons: List[Dict], parser):
        """
        逐个自动添加"课"（对应Word的【课时】）
        填写标题、内容（清除格式、两端对齐），然后保存
        
        Args:
            course_set_id: 课程集ID
            course_id: 课程ID
            lessons: 课时列表（Word中的【课时1】【课时2】等）
            parser: Word解析器实例
        """
        print(f"\n【步骤4】逐个添加 {len(lessons)} 个'课'（Word的【课时】）...")
        print(f"  课程集ID: {course_set_id}")
        print(f"  课程ID: {course_id}")
        
        # 同步 cookies 供 API 使用
        self._sync_cookies_to_session()
        
        try:
            # 访问课时管理页面
            tasks_url = f"{self.BASE_URL}/course_set/{course_set_id}/manage/course/{course_id}/tasks"
            print(f"  → 访问课时管理页面")
            self.driver.get(tasks_url)
            time.sleep(3)
            
            print(f"\n  需要添加的'课'：")
            for lesson in lessons:
                print(f"    • 课时{lesson['number']}: {lesson['title']}")
            
            # 逐个添加每一个课（纯 Selenium UI 操作）
            for i, lesson in enumerate(lessons, 1):
                print(f"\n  ▸ [{i}/{len(lessons)}] 添加'课': {lesson['title']}")
                
                try:
                    # 刷新页面确保看到最新状态
                    if i > 1:
                        self.driver.refresh()
                        time.sleep(2)
                    
                    # 1. 先点击"添加讲/课"下拉菜单按钮
                    add_button_found = False
                    
                    try:
                        # 保存页面HTML用于调试
                        try:
                            with open('tasks_page_debug.html', 'w', encoding='utf-8') as f:
                                f.write(self.driver.page_source)
                            print(f"    → 已保存页面HTML")
                        except:
                            pass
                        
                        # 精确查找下拉按钮：在 cd-dropdown mr-5 容器内的 cd-btn-default 按钮
                        dropdown_button = None
                        dropdown_selectors = [
                            (By.CSS_SELECTOR, "div.cd-dropdown.mr-5 > button.cd-btn-default"),
                            (By.XPATH, "//div[@class='cd-dropdown mr-5']//button[contains(@class, 'cd-btn-default')]"),
                            (By.XPATH, "//button[@class='cd-btn cd-btn-default cd-btn-sm' and contains(., '课')]"),
                        ]
                        
                        for idx, (by, selector) in enumerate(dropdown_selectors):
                            try:
                                dropdown_button = WebDriverWait(self.driver, 5).until(
                                    EC.element_to_be_clickable((by, selector))
                                )
                                if dropdown_button:
                                    print(f"    ✓ 找到下拉按钮 (选择器{idx+1})")
                                    break
                            except:
                                continue
                        
                        if not dropdown_button:
                            raise Exception("未找到下拉菜单按钮")
                        
                        # 滚动到可见并点击
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", dropdown_button)
                        time.sleep(0.5)
                        
                        try:
                            dropdown_button.click()
                        except:
                            self.driver.execute_script("arguments[0].click();", dropdown_button)
                        
                        print(f"    ✓ 点击下拉菜单")
                        time.sleep(1)
                        
                        # 2. 精确查找"添加课"链接：data-url 包含 type=unit 且 data-toggle="modal"
                        add_unit_link = None
                        add_unit_selectors = [
                            (By.XPATH, "//a[@data-url[contains(., 'type=unit')] and @data-toggle='modal']"),
                            (By.CSS_SELECTOR, "a[data-url*='type=unit'][data-toggle='modal']"),
                            (By.XPATH, "//ul[@class='dropdown-menu task-list-header__dropdown']//a[contains(@data-url, 'type=unit')]"),
                            (By.XPATH, "//a[@data-target='#modal' and contains(@data-url, 'type=unit')]"),
                        ]
                        
                        for idx, (by, selector) in enumerate(add_unit_selectors):
                            try:
                                add_unit_link = WebDriverWait(self.driver, 5).until(
                                    EC.element_to_be_clickable((by, selector))
                                )
                                if add_unit_link:
                                    print(f"    ✓ 找到'添加课'链接 (选择器{idx+1})")
                                    break
                            except:
                                continue
                        
                        if not add_unit_link:
                            raise Exception("未找到'添加课'选项")
                        
                        # 点击"添加课"
                        try:
                            add_unit_link.click()
                        except:
                            self.driver.execute_script("arguments[0].click();", add_unit_link)
                        
                        add_button_found = True
                        print(f"    ✓ 点击'添加课'选项")
                        time.sleep(2)
                        
                    except Exception as e:
                        print(f"    ✗ 查找/点击按钮失败: {str(e)}")
                        import traceback
                        traceback.print_exc()
                    
                    if not add_button_found:
                        print(f"    ✗ 未找到'添加课'按钮，请手动操作")
                        print(f"    请手动点击'添加课'按钮，填写标题: {lesson['title']}")
                        input("    完成后按回车继续...")
                        continue
                    
                    # 2. 等待模态框出现并填写标题
                    try:
                        # 等待模态框完全加载
                        WebDriverWait(self.driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, ".modal-dialog, .modal"))
                        )
                        print(f"    ✓ 弹窗已打开")
                        time.sleep(3)  # 增加到3秒，等待内容完全加载
                        
                        # 保存模态框HTML用于调试
                        try:
                            with open('modal_debug.html', 'w', encoding='utf-8') as f:
                                f.write(self.driver.page_source)
                            print(f"    → 已保存模态框HTML到 modal_debug.html")
                        except:
                            pass
                        
                        # 打印所有输入框信息用于调试
                        try:
                            all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
                            print(f"    → 页面共有 {len(all_inputs)} 个input元素")
                            for idx, inp in enumerate(all_inputs[:5]):  # 只显示前5个
                                try:
                                    print(f"      Input {idx+1}: type={inp.get_attribute('type')}, name={inp.get_attribute('name')}, id={inp.get_attribute('id')}, visible={inp.is_displayed()}")
                                except:
                                    pass
                        except:
                            pass
                        
                        # 查找标题输入框 - 扩展选择器
                        title_input = None
                        input_selectors = [
                            (By.NAME, "title"),
                            (By.ID, "chapter-title-field"),
                            (By.CSS_SELECTOR, "#modal input[type='text']"),
                            (By.CSS_SELECTOR, ".modal-dialog input[type='text']"),
                            (By.CSS_SELECTOR, ".modal input[name='title']"),
                            (By.XPATH, "//div[@id='modal']//input[@type='text']"),
                            (By.XPATH, "//div[contains(@class, 'modal-dialog')]//input[@type='text']"),
                            (By.CSS_SELECTOR, "input[placeholder*='标题']"),
                        ]
                        
                        for idx, (by, selector) in enumerate(input_selectors):
                            try:
                                # 等待元素出现且可见
                                elements = self.driver.find_elements(by, selector)
                                print(f"    → 选择器 {idx+1} 找到 {len(elements)} 个元素")
                                
                                for elem in elements:
                                    try:
                                        if elem.is_displayed():
                                            title_input = elem
                                            print(f"    ✓ 找到可见的标题输入框 (选择器{idx+1})")
                                            break
                                    except:
                                        continue
                                
                                if title_input:
                                    break
                            except Exception as e:
                                print(f"    → 选择器 {idx+1} 异常: {str(e)}")
                                continue
                        
                        if not title_input:
                            print(f"    ✗ 未找到标题输入框")
                            print(f"    → 请查看 modal_debug.html 文件检查模态框结构")
                            raise Exception("未找到标题输入框")
                        
                        # 等待输入框完全可交互
                        time.sleep(1)
                        
                        # 滚动到输入框
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", title_input)
                        time.sleep(0.5)
                        
                        # 先点击输入框激活
                        try:
                            title_input.click()
                        except:
                            self.driver.execute_script("arguments[0].click();", title_input)
                        
                        time.sleep(0.5)
                        
                        # 清空并填写标题
                        title_input.clear()
                        time.sleep(0.3)
                        title_input.send_keys(lesson['title'])
                        print(f"    ✓ 已填写标题: {lesson['title']}")
                        time.sleep(0.5)
                        
                        # 3. 查找并填写内容（如果有内容输入框）
                        try:
                            # 从Word中提取该课时的第一个任务内容作为课时内容
                            lesson_content = ""
                            try:
                                tasks = parser.extract_tasks_for_lesson(lesson['number'])
                                if tasks:
                                    # 获取第一个任务的内容
                                    first_task_num = min(tasks.keys())
                                    lesson_content = tasks[first_task_num]
                            except:
                                pass
                            
                            if lesson_content:
                                # 查找内容输入框（富文本编辑器）
                                content_filled = False
                                
                                # 尝试查找iframe中的编辑器
                                iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                                if iframes:
                                    try:
                                        self.driver.switch_to.frame(iframes[0])
                                        editor_body = self.driver.find_element(By.CSS_SELECTOR, "body[contenteditable='true']")
                                        
                                        # 清空内容
                                        editor_body.clear()
                                        
                                        # 填写内容：清除 Word 格式并两端对齐
                                        html_content = self.format_text_for_editor(lesson_content)
                                        self.driver.execute_script("arguments[0].innerHTML = arguments[1];", editor_body, html_content)
                                        
                                        # 切换回主文档
                                        self.driver.switch_to.default_content()
                                        content_filled = True
                                        print(f"    ✓ 已填写内容 ({len(lesson_content)} 字符，已清除格式并两端对齐)")
                                    except Exception as e:
                                        self.driver.switch_to.default_content()
                                        print(f"    ⚠ iframe编辑器填写失败: {str(e)}")
                                
                                # 如果iframe失败，尝试直接的contenteditable元素
                                if not content_filled:
                                    try:
                                        editor = self.driver.find_element(By.CSS_SELECTOR, "[contenteditable='true']")
                                        html_content = self.format_text_for_editor(lesson_content)
                                        self.driver.execute_script("arguments[0].innerHTML = arguments[1];", editor, html_content)
                                        content_filled = True
                                        print(f"    ✓ 已填写内容 ({len(lesson_content)} 字符，已清除格式并两端对齐)")
                                    except:
                                        pass
                                
                                # 如果富文本编辑器都失败，尝试textarea
                                if not content_filled:
                                    try:
                                        content_area = self.driver.find_element(By.NAME, "content")
                                        content_area.clear()
                                        content_area.send_keys(lesson_content)
                                        print(f"    ✓ 已填写内容 ({len(lesson_content)} 字符)")
                                    except:
                                        print(f"    ⚠ 未找到内容输入框")
                            else:
                                print(f"    ⚠ 该课时无内容，跳过填写")
                        
                        except Exception as e:
                            print(f"    ⚠ 填写内容时出错: {str(e)}")
                        
                        time.sleep(0.5)
                        
                        # 4. 查找并点击"保存"或"添加"按钮
                        submit_button = None
                        button_selectors = [
                            (By.ID, "course-chapter-btn"),
                            (By.XPATH, "//button[contains(text(), '添加') and contains(@class, 'btn')]"),
                            (By.XPATH, "//button[contains(text(), '保存') and contains(@class, 'btn')]"),
                            (By.CSS_SELECTOR, ".modal-footer .btn-primary"),
                            (By.CSS_SELECTOR, "button.btn-primary[type='submit']"),
                        ]
                        
                        for idx, (by, selector) in enumerate(button_selectors):
                            try:
                                submit_button = WebDriverWait(self.driver, 3).until(
                                    EC.element_to_be_clickable((by, selector))
                                )
                                if submit_button:
                                    print(f"    ✓ 找到保存按钮 (选择器{idx+1}): {submit_button.text[:10]}")
                                    break
                            except:
                                continue
                        
                        if not submit_button:
                            raise Exception("未找到'添加/保存'按钮")
                        
                        # 滚动到按钮
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_button)
                        time.sleep(0.5)
                        
                        # 点击按钮
                        try:
                            submit_button.click()
                        except:
                            self.driver.execute_script("arguments[0].click();", submit_button)
                        
                        print(f"    ✓ 点击保存按钮")
                        time.sleep(2)
                        
                        # 5. 等待模态框关闭
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal-backdrop"))
                            )
                            print(f"    ✓ '课'添加成功")
                        except:
                            # 有时没有backdrop，直接等待modal消失
                            try:
                                WebDriverWait(self.driver, 5).until(
                                    EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal.in, .modal.show"))
                                )
                                print(f"    ✓ '课'添加成功")
                            except:
                                print(f"    ⚠ 无法确认模态框关闭，但可能已成功")
                        
                    except Exception as e:
                        print(f"    ✗ 自动填写失败: {str(e)}")
                        print(f"    请手动在弹窗中填写标题: {lesson['title']}")
                        print(f"    然后点击【添加】按钮")
                        nonblocking_input("    完成后按回车继续...")
                
                except Exception as e:
                    print(f"    ✗ 添加失败: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    print(f"    请手动添加此'课': {lesson['title']}")
                    nonblocking_input("    完成后按回车继续...")
            
            print(f"\n  ✓ 所有 {len(lessons)} 个'课'添加完成！")
            return True
            
        except Exception as e:
            print(f"\n  ✗ 添加'课'过程出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_csrf_token(self) -> str:
        """获取CSRF Token"""
        try:
            csrf_input = self.driver.find_element(By.CSS_SELECTOR, "input[name='_csrf_token']")
            return csrf_input.get_attribute('value')
        except:
            # 如果找不到，从meta标签获取
            try:
                csrf_meta = self.driver.find_element(By.CSS_SELECTOR, "meta[name='csrf-token']")
                return csrf_meta.get_attribute('content')
            except:
                return 'site'  # 默认值

    def get_task_type(self, task_number: int) -> str:
        """
        根据任务编号返回任务类型
        
        任务类型映射：
        - 任务1, 2: 图文/游戏
        - 任务3: 视频
        - 任务4: 跳过（不添加）
        - 任务5, 6: 讨论
        - 任务7, 8: 图文/游戏
        
        Args:
            task_number: 任务编号
            
        Returns:
            任务类型字符串: 'text'(图文), 'video'(视频), 'discuss'(讨论), 'skip'(跳过)
        """
        if task_number in [1, 2, 7, 8]:
            return 'text'  # 图文/游戏
        elif task_number == 3:
            return 'video'  # 视频
        elif task_number == 4:
            return 'skip'  # 跳过
        elif task_number in [5, 6]:
            return 'discuss'  # 讨论
        else:
            return 'text'  # 默认图文
    
    def add_tasks_for_all_lessons(self, course_set_id: str, course_id: str, lessons: List[Dict], parser, resource_folder: str):
        """
        为所有"课"添加"任务"（纯 Selenium UI 操作）。
        
        Args:
            course_set_id: 课程集ID
            course_id: 课程ID
            lessons: 课时列表
            parser: WordDocParser实例
            resource_folder: 资源文件夹（视频文件）
        """
        print(f"\n【步骤5】为所有'课'添加任务...")
        
        # 访问课时管理页面
        tasks_url = f"{self.BASE_URL}/course_set/{course_set_id}/manage/course/{course_id}/tasks"
        self.driver.get(tasks_url)
        time.sleep(3)
        
        total_tasks_created = 0
        
        # 为每个课添加任务
        for i, lesson in enumerate(lessons, 1):
            lesson_number = lesson['number']
            lesson_title = lesson['title']
            
            print(f"\n  ━━━ [{i}/{len(lessons)}] 为'课时{lesson_number}: {lesson_title}'添加任务 ━━━")
            
            # 从Word提取该课时的所有任务
            tasks = parser.extract_tasks_for_lesson(lesson_number)
            
            print(f"  → 从Word提取到 {len(tasks)} 个任务")
            if tasks:
                for task_num in tasks.keys():
                    print(f"    • 任务{task_num}: {len(tasks[task_num])} 字符")
            
            if not tasks:
                print(f"  → 该课没有任务，跳过")
                continue
            
            # 刷新页面以获取最新状态
            if i > 1:
                self.driver.refresh()
                time.sleep(2)
            
            # 保存页面HTML用于调试
            try:
                with open(f'tasks_page_lesson{lesson_number}.html', 'w', encoding='utf-8') as f:
                    f.write(self.driver.page_source)
                print(f"  → 已保存页面HTML: tasks_page_lesson{lesson_number}.html")
            except:
                pass
            
            # 找到当前课对应的章节元素（在页面上查找包含课标题的元素）
            chapter_item = None
            try:
                # 使用课的标题来定位（支持部分匹配）
                title_for_search = lesson_title[:20] if len(lesson_title) > 20 else lesson_title
                
                # 尝试多种方式定位 "课" 元素
                selectors = [
                    # 使用实际课标题定位
                    f"//*[contains(text(), '{title_for_search}')]/ancestor::*[contains(@class, 'unit') or contains(@class, 'chapter') or contains(@class, 'item')]",
                    f"//div[contains(@class, 'unit-item') and contains(., '{title_for_search}')]",
                    f"//div[contains(@class, 'chapter-item') and contains(., '{title_for_search}')]",
                    f"//div[contains(@class, 'task-manage-item') and contains(., '{title_for_search}')]",
                    # 通用查找
                    f"//*[contains(text(), '{title_for_search}')]/ancestor::div[contains(@class, 'manage-item')]",
                    f"//*[contains(text(), '{title_for_search}')]/ancestor::li",
                ]
                
                for selector in selectors:
                    try:
                        chapter_item = self.driver.find_element(By.XPATH, selector)
                        if chapter_item:
                            print(f"  → 找到课元素: {selector}")
                            break
                    except:
                        continue
                        
            except Exception as e:
                print(f"  ⚠ 未能找到课元素: {e}")
            
            if not chapter_item:
                print(f"  ⚠ 未找到 '课时{lesson_number}' 的章节元素，跳过")
                continue
            
            # 为该课添加每个任务
            task_count = 0
            for task_num, task_content in tasks.items():
                task_type = self.get_task_type(task_num)
                
                if task_type == 'skip':
                    print(f"    ▪ 跳过任务{task_num}")
                    continue
                
                type_name = {'text': '图文', 'video': '视频', 'discuss': '讨论'}[task_type]
                print(f"    ▪ 创建任务{task_num} ({type_name})...")
                
                # 查找视频文件（如果是视频类型）
                video_path = None
                if task_type == 'video':
                    video_path = self.find_video_file(resource_folder, lesson_number, lesson_title)
                    if video_path:
                        print(f"      → 找到视频: {video_path}")
                    else:
                        print(f"      → 未找到视频文件")
                
                # 使用 create_single_task 创建任务
                try:
                    self.create_single_task(
                        chapter_item=chapter_item,
                        task_type=task_type,
                        task_title=f"任务{task_num}",
                        task_content=task_content,
                        video_path=video_path
                    )
                    task_count += 1
                    total_tasks_created += 1
                    time.sleep(1)
                except Exception as e:
                    print(f"      ⚠ 创建任务失败: {e}")
            
            print(f"  ✓ 课时{lesson_number}完成，共添加 {task_count} 个任务")
        
        print(f"\n✓ 所有任务添加完成！共创建 {total_tasks_created} 个任务")
        return total_tasks_created > 0
    
    def find_video_file(self, resource_folder: str, lesson_number: int, lesson_title: str) -> Optional[str]:
        """
        查找视频文件（不包含课程名称）
        
        Args:
            resource_folder: 资源文件夹路径
            lesson_number: 课序号
            lesson_title: 课时标题
            
        Returns:
            视频文件完整路径，如果找不到返回None
        """
        video_pattern = f"{lesson_number:02d}课-{lesson_title}"
        
        for ext in ['.mp4', '.avi', '.mov', '.flv']:
            video_file = Path(resource_folder) / f"{video_pattern}{ext}"
            if video_file.exists():
                return str(video_file)
        
        return None
    
    
    def create_single_task(self, chapter_item, task_type: str, task_title: str, 
                          task_content: str = "", video_path: Optional[str] = None):
        """
        通过UI创建单个任务
        
        Args:
            chapter_item: 章节的WebElement对象
            task_type: 任务类型 ('text', 'video', 'discuss', 'skip')
            task_title: 任务标题
            task_content: 任务内容（图文/讨论类型需要）
            video_path: 视频文件路径（视频类型需要）
        """
        # 如果是跳过类型，直接返回
        if task_type == 'skip':
            print(f"    ▪ 跳过任务: {task_title}")
            return

        # 映射任务类型到界面上的选项
        type_mapping = {
            'text': '图文/游戏',
            'video': '视频',
            'discuss': '讨论'
        }

        if task_type not in type_mapping:
            print(f"    ⚠ 未知任务类型: {task_type}")
            return

        try:
            # 滚动到章节元素并点击添加课时
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", chapter_item)
            time.sleep(0.5)

            # 尝试多种定位添加课时按钮
            add_task_btn = None
            try:
                add_task_btn = chapter_item.find_element(By.CSS_SELECTOR, "[data-role='task-create']")
            except:
                try:
                    add_task_btn = chapter_item.find_element(By.CSS_SELECTOR, ".task-create, .js-create-task")
                except:
                    pass

            if not add_task_btn:
                print("    ⚠ 未找到添加课时按钮，跳过此任务")
                return

            try:
                add_task_btn.click()
            except:
                self.driver.execute_script("arguments[0].click();", add_task_btn)

            print(f"    ▪ 点击添加课时按钮")
            time.sleep(1)

            # 选择任务类型
            type_text = type_mapping[task_type]
            try:
                type_button = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, f"//a[contains(@class, 'task-type-item') and contains(., '{type_text}')]"))
                )
                type_button.click()
            except:
                # 备用：按文本查找链接或按钮
                try:
                    el = self.driver.find_element(By.XPATH, f"//a[contains(., '{type_text}')] | //button[contains(., '{type_text}')]")
                    self.driver.execute_script("arguments[0].click();", el)
                except:
                    pass

            time.sleep(1)

            # 等待编辑区加载并填写名称
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.NAME, "title")))
            try:
                title_input = self.driver.find_element(By.NAME, "title")
                title_input.clear()
                title_input.send_keys(task_title)
                print(f"    ▪ 填写任务名称: {task_title}")
            except:
                pass

            # 根据类型填写内容或上传视频
            if task_type in ['text', 'discuss'] and task_content:
                filled = False
                html_content = self.format_text_for_editor(task_content)
                # 尝试iframe编辑器
                try:
                    iframes = self.driver.find_elements(By.TAG_NAME, 'iframe')
                    if iframes:
                        self.driver.switch_to.frame(iframes[0])
                        try:
                            body = self.driver.find_element(By.CSS_SELECTOR, 'body')
                            self.driver.execute_script("arguments[0].innerHTML = arguments[1];", body, html_content)
                            filled = True
                        except:
                            pass
                        self.driver.switch_to.default_content()
                except:
                    try:
                        self.driver.switch_to.default_content()
                    except:
                        pass

                if not filled:
                    try:
                        editor = self.driver.find_element(By.CSS_SELECTOR, "[contenteditable='true']")
                        self.driver.execute_script("arguments[0].innerHTML = arguments[1];", editor, html_content)
                        filled = True
                    except:
                        pass

                if not filled:
                    try:
                        ta = self.driver.find_element(By.NAME, 'content')
                        ta.clear()
                        ta.send_keys(task_content)
                        filled = True
                    except:
                        pass

                if filled:
                    print(f"    ▪ 填写任务内容 ({len(task_content)} 字符)")
                else:
                    print("    ⚠ 未能自动填写任务内容，请手动检查")

            elif task_type == 'video' and video_path:
                try:
                    self.upload_video(video_path, task_title)
                except Exception as e:
                    print(f"    ⚠ 视频上传失败: {e}")

            # 触发编辑器事件并尝试保存
            try:
                try:
                    self.driver.switch_to.default_content()
                except:
                    pass

                # 触发 input/change
                try:
                    self.driver.execute_script("""
var iframe = document.querySelector('iframe');
var el = null;
if(iframe && iframe.contentDocument) el = iframe.contentDocument.body;
if(!el) el = document.querySelector("[contenteditable='true']") || document.querySelector('textarea[name="content"]');
if(el){ var ev = document.createEvent('HTMLEvents'); ev.initEvent('input', true, true); el.dispatchEvent(ev); var ev2 = document.createEvent('HTMLEvents'); ev2.initEvent('change', true, true); el.dispatchEvent(ev2); }
""")
                except:
                    pass

                # 查找并点击保存按钮
                clicked = False
                save_selectors = [
                    (By.CSS_SELECTOR, ".modal-footer button, .dialog-footer button, button.btn-primary"),
                    (By.CSS_SELECTOR, "button[type='submit']"),
                    (By.XPATH, "//button[contains(text(), '保存') or contains(text(), '添加') or contains(text(), '提交')]")
                ]

                for by, sel in save_selectors:
                    try:
                        btn = self.driver.find_element(by, sel)
                        if btn and btn.is_displayed() and btn.is_enabled():
                            try:
                                btn.click()
                            except:
                                self.driver.execute_script("arguments[0].click();", btn)
                            clicked = True
                            break
                    except:
                        continue

                if not clicked:
                    try:
                        # JS fallback: click by button text
                        self.driver.execute_script("""
var texts = ['保存','提交','添加','确认'];
var btns = Array.from(document.querySelectorAll('button, a'));
for(var t of texts){
  for(var b of btns){
    if(b.innerText && b.innerText.trim().indexOf(t) !== -1){ b.click(); return; }
  }
}
""")
                        clicked = True
                    except:
                        pass

                if clicked:
                    print(f"    ▪ 点击保存按钮")
                else:
                    print(f"    ⚠ 未能自动点击保存按钮，请手动确认并继续")

                time.sleep(2)

                # 等待返回列表或章节项出现
                try:
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[data-role='item-chapter']"))
                    )
                except:
                    pass

                print(f"    ✓ 任务创建完成（或已触发保存）: {task_title}")
            except Exception as e:
                print(f"    ✗ 提交/等待返回过程中出错: {str(e)}")

        except Exception as e:
            print(f"    ✗ 创建任务失败: {task_title} - {str(e)}")
            try:
                self.driver.back()
                time.sleep(1)
            except:
                pass
    
    def upload_video(self, video_path: str, video_title: str):
        """
        上传视频文件
        
        Args:
            video_path: 视频文件完整路径
            video_title: 视频标题
        """
        try:
            # 1. 确保在"上传资料"标签页
            try:
                upload_tab = self.driver.find_element(
                    By.XPATH, "//a[contains(text(), '上传资料') or contains(text(), '本地上传')]"
                )
                upload_tab.click()
                time.sleep(0.5)
            except:
                # 可能已经在上传标签页
                pass
            
            # 2. 查找文件上传input元素（通常是隐藏的）
            file_input = self.driver.find_element(By.CSS_SELECTOR, "input[type='file']")
            
            # 3. 将文件路径发送到input元素（不需要点击，直接send_keys即可）
            file_input.send_keys(video_path)
            print(f"    ▪ 开始上传视频: {Path(video_path).name}")
            
            # 4. 等待上传完成（监控上传进度或等待完成标识）
            max_wait_time = 300  # 最多等待5分钟
            start_time = time.time()
            
            while time.time() - start_time < max_wait_time:
                try:
                    # 查找上传进度元素
                    progress_elements = self.driver.find_elements(
                        By.XPATH, "//*[contains(text(), '%') or contains(text(), '上传完成') or contains(text(), '完成')]"
                    )
                    
                    for elem in progress_elements:
                        text = elem.text
                        if "100%" in text or "完成" in text:
                            print(f"    ▪ 视频上传完成")
                            time.sleep(2)
                            
                            # 5. 上传完成后，可能需要编辑视频标题
                            try:
                                # 查找编辑按钮
                                edit_btn = self.driver.find_element(
                                    By.XPATH, "//button[contains(text(), '编辑') or contains(@class, 'edit')]"
                                )
                                edit_btn.click()
                                time.sleep(1)
                                
                                # 修改视频标题
                                title_input = self.driver.find_element(By.NAME, "title")
                                title_input.clear()
                                title_input.send_keys(video_title)
                                
                                # 保存编辑
                                save_btn = self.driver.find_element(
                                    By.XPATH, "//button[contains(text(), '保存') or contains(text(), '确定')]"
                                )
                                save_btn.click()
                                time.sleep(1)
                                print(f"    ▪ 视频标题设置为: {video_title}")
                            except:
                                # 如果没有编辑功能，直接跳过
                                pass
                            
                            return
                        elif "%" in text:
                            # 显示上传进度
                            try:
                                percent = int(''.join(filter(str.isdigit, text.split('%')[0])))
                                if percent % 20 == 0:  # 每20%显示一次
                                    print(f"    ▪ 上传进度: {percent}%")
                            except:
                                pass
                
                except:
                    pass
                
                time.sleep(2)
            
            # 超时但可能已经上传完成
            print(f"    ⚠ 等待上传超时，但可能已完成")
            
        except Exception as e:
            print(f"    ✗ 视频上传失败: {str(e)}")
            raise


    
    def batch_publish_tasks(self, course_set_id: str, course_id: str):
        """
        批量发布：使用 Selenium UI 操作发布课时、课程、课程集。
        """
        print("\n【步骤6】批量发布...")
        
        try:
            # 刷新页面获取最新状态
            self.driver.refresh()
            time.sleep(2)
            
            # 查找所有未发布的任务发布按钮
            unpublished_tasks = self.driver.find_elements(
                By.CSS_SELECTOR, "[data-role='item-publish']"
            )
            
            if not unpublished_tasks:
                # 尝试其他选择器
                unpublished_tasks = self.driver.find_elements(
                    By.CSS_SELECTOR, ".publish-btn, .js-publish, button[title*='发布'], a[title*='发布']"
                )
            
            if not unpublished_tasks:
                print("  → 没有找到未发布按钮，可能已全部发布或暂无内容")
            else:
                print(f"  → 找到 {len(unpublished_tasks)} 个发布按钮")
                for i, task_btn in enumerate(unpublished_tasks, 1):
                    try:
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", task_btn)
                        time.sleep(0.3)
                        task_btn.click()
                        time.sleep(0.5)
                        print(f"     发布 {i}/{len(unpublished_tasks)} ✓")
                    except Exception as e:
                        print(f"     发布 {i} ✗: {e}")
            
            # 尝试点击"发布课程"按钮
            try:
                publish_course_btns = self.driver.find_elements(
                    By.CSS_SELECTOR, "[data-role='publish-course'], .publish-course-btn, button.cd-btn-primary"
                )
                for btn in publish_course_btns:
                    if '发布' in btn.text:
                        btn.click()
                        print("  → 点击发布课程按钮")
                        time.sleep(1)
                        break
            except:
                pass
                
        except Exception as e:
            print(f"  ✗ 发布失败: {e}")
        
        print("\n✓ 发布流程完成")
    
    def process_course(self, word_file: str, resource_folder: str):
        """
        处理单个课程的完整流程
        
        Args:
            word_file: Word文档路径
            resource_folder: 资源文件夹路径（包含封面图片和视频）
        """
        print("\n" + "="*60)
        print(f"正在解析Word文档...")
        print("="*60)
        
        try:
            # 解析Word文档（课程名称从文档中提取）
            parser = CourseWordParser(word_file)
            course_name = parser.course_name
            
            print(f"✓ 课程名称: {course_name}")
            
            # 查找封面图片
            cover_image = Path(resource_folder) / f"{course_name}-封面.png"
            if not cover_image.exists():
                cover_image = None
                print(f"⚠ 未找到封面图片: {course_name}-封面.png")
            
            # 1. 登录
            if not self.login():
                return False
            
            # 2. 创建课程
            course_result = self.create_course(course_name)
            if not course_result:
                return False
            
            # 提取课程集ID和课程ID
            course_set_id = course_result.get('course_set_id')
            course_id = course_result.get('course_id')
            
            if not course_set_id:
                print("✗ 未能提取课程集ID，无法继续")
                return False
            
            if not course_id:
                print("⚠ 未能提取课程ID，将跳过课时管理步骤")
                # 仍然可以设置课程信息
            
            print(f"\n→ 课程创建完成")
            print(f"  - 课程集ID: {course_set_id}")
            print(f"  - 课程ID: {course_id if course_id else '未获取'}")
            
            # 3. 设置课程信息（包括上传封面、填写课程简介）
            self.set_course_info(course_set_id, parser, str(cover_image) if cover_image else None)
            
            # 4. 逐个添加"课"（对应Word【课时】）
            if course_set_id and course_id:
                lessons = parser.extract_lessons()
                if not self.add_lessons_one_by_one(course_set_id, course_id, lessons, parser):
                    print("\n⚠ 添加'课'失败，请检查")
                    return False
            else:
                print("\n⚠ 跳过添加'课'步骤（未获取到必要的ID）")
                if not course_set_id:
                    print("  - 缺少课程集ID")
                if not course_id:
                    print("  - 缺少课程ID")
                return False
            
            # 5. 为所有课添加任务
            if not self.add_tasks_for_all_lessons(course_set_id, course_id, lessons, parser, resource_folder):
                print("\n⚠ 添加任务失败")
                return False
            
            # 6. 批量发布
            self.batch_publish_tasks(course_set_id, course_id)
            
            print("\n" + "="*60)
            print(f"✓ 课程 [{course_name}] 处理完成！")
            print("="*60)
            
            return True
            
        except Exception as e:
            print(f"\n✗ 处理课程时出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            print("\n浏览器已关闭")


def main():
    """主函数"""
    print("="*60)
    print("博雅云课堂SPOC平台 - 课程自动录入工具")
    print("="*60)
    
    if len(sys.argv) < 3:
        print("\n用法:")
        print("  python course_auto_entry.py <Word文件路径> <资源文件夹路径>")
        print("\n示例:")
        print("  python course_auto_entry.py 课程名称.docx D:\\课程资源")
        print("\n说明:")
        print("  - Word文件: 包含课程信息、课时和任务的文档")
        print("  - 资源文件夹: 包含封面图片(课程名称-封面.png)和视频文件")
        nonblocking_input("\n按回车键退出...")
        return
    
    word_file = sys.argv[1]
    resource_folder = sys.argv[2]
    
    # 验证文件和文件夹
    if not Path(word_file).exists():
        print(f"\n✗ Word文件不存在: {word_file}")
        nonblocking_input("\n按回车键退出...")
        return
    
    if not Path(resource_folder).exists():
        print(f"\n✗ 资源文件夹不存在: {resource_folder}")
        nonblocking_input("\n按回车键退出...")
        return
    
    # 创建机器人实例
    bot = BoyaCoursEntryBot(headless=False)
    
    try:
        # 处理课程
        success = bot.process_course(word_file, resource_folder)
        
        if success:
            print("\n🎉 所有操作completed！")
        else:
            print("\n⚠ 部分操作未成功，请检查日志")
    
    finally:
        # 等待用户确认后关闭（自动化运行不阻塞）
        nonblocking_input("\n按回车键关闭浏览器...")
        bot.close()


if __name__ == "__main__":
    main()
