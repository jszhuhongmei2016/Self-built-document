"""
快速测试脚本 - 测试批量创建课程章节功能

使用方法：
1. 确保已经登录博雅云课堂并创建了一个测试课程
2. 修改下面的 course_set_id 和 course_id
3. 运行此脚本
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import requests
import time

# ========== 配置区域 ==========
BASE_URL = "https://study.edu-by.com"
USERNAME = "博雅梅老师"
PASSWORD = "Byykt6445"

# 测试参数（需要修改）
TEST_COURSE_SET_ID = "44185"  # 替换为你的课程集ID
TEST_COURSE_ID = "51457"      # 替换为你的课程ID
TEST_CHAPTER_COUNT = 3        # 要创建的课程数量
# ==============================


def get_csrf_token(driver):
    """获取CSRF Token"""
    try:
        csrf_input = driver.find_element(By.CSS_SELECTOR, "input[name='_csrf_token']")
        return csrf_input.get_attribute('value')
    except:
        try:
            csrf_meta = driver.find_element(By.CSS_SELECTOR, "meta[name='csrf-token']")
            return csrf_meta.get_attribute('content')
        except:
            return 'site'


def test_batch_create():
    """测试批量创建功能"""
    
    print("="*60)
    print("批量创建课程章节 - 测试脚本")
    print("="*60)
    
    # 1. 初始化浏览器
    print("\n【步骤1】初始化浏览器...")
    chrome_options = Options()
    chrome_options.add_argument('--start-maximized')
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    try:
        # 2. 登录
        print("\n【步骤2】登录系统...")
        login_url = f"{BASE_URL}/login"
        driver.get(login_url)
        time.sleep(3)
        
        print("  → 请手动登录...")
        input("  → 登录完成后按回车继续...")
        
        # 3. 访问课时管理页面
        print("\n【步骤3】访问课时管理页面...")
        tasks_url = f"{BASE_URL}/course_set/{TEST_COURSE_SET_ID}/manage/course/{TEST_COURSE_ID}/tasks"
        print(f"  URL: {tasks_url}")
        driver.get(tasks_url)
        time.sleep(3)
        
        # 4. 准备批量创建数据
        print("\n【步骤4】准备批量创建数据...")
        batch_url = f"{BASE_URL}/course_set/{TEST_COURSE_SET_ID}/manage/course/{TEST_COURSE_ID}/chapter/batch_create"
        
        form_data = {
            'chapterNum': '0',  # 不创建讲
            'chapterType': '1',
            'unitNum0': str(TEST_CHAPTER_COUNT),  # 创建N个课
            'unitType': '1',
            'orgId': '1',
            'orgCode': '1.',
            '_csrf_token': get_csrf_token(driver)
        }
        
        print(f"  → 将创建 {TEST_CHAPTER_COUNT} 个课程")
        print(f"  → CSRF Token: {form_data['_csrf_token'][:20]}...")
        
        # 5. 发送批量创建请求
        print("\n【步骤5】发送批量创建请求...")
        cookies = {cookie['name']: cookie['value'] for cookie in driver.get_cookies()}
        
        print(f"  → URL: {batch_url}")
        print(f"  → 数据: {form_data}")
        
        response = requests.post(batch_url, data=form_data, cookies=cookies, timeout=30)
        
        print(f"\n  → HTTP状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                print(f"  → 响应: {result}")
                
                if result.get('code') == 200:
                    print("\n✅ 批量创建成功！")
                    print("\n  → 刷新页面查看结果...")
                    driver.refresh()
                    time.sleep(3)
                    
                    # 检查是否成功创建
                    chapter_items = driver.find_elements(By.CSS_SELECTOR, "#sortable-list > li[data-type='unit']")
                    print(f"  → 页面上共有 {len(chapter_items)} 个课程")
                    
                else:
                    print("\n❌ 批量创建失败！")
                    print(f"  错误信息: {result}")
            except Exception as e:
                print(f"\n❌ 解析响应失败: {e}")
                print(f"  原始响应: {response.text[:500]}")
        else:
            print(f"\n❌ HTTP请求失败: {response.status_code}")
            print(f"  响应内容: {response.text[:500]}")
        
        # 6. 等待用户查看结果
        print("\n" + "="*60)
        input("测试完成！按回车关闭浏览器...")
        
    except Exception as e:
        print(f"\n❌ 测试出错: {str(e)}")
        import traceback
        traceback.print_exc()
        input("\n按回车关闭浏览器...")
    
    finally:
        driver.quit()


if __name__ == "__main__":
    print("\n⚠️  注意事项：")
    print("  1. 请先在网站上手动创建一个测试课程")
    print("  2. 修改本脚本开头的 TEST_COURSE_SET_ID 和 TEST_COURSE_ID")
    print("  3. 确保测试课程中没有重要数据（此脚本会添加测试章节）\n")
    
    confirm = input("是否继续？(y/n): ")
    if confirm.lower() == 'y':
        test_batch_create()
    else:
        print("已取消测试")
