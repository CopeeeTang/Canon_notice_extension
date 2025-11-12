#!/usr/bin/env python3
"""测试按钮状态"""
import sys
sys.path.insert(0, 'src')

from playwright.sync_api import sync_playwright
import time

def test_button():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # 可见模式
        page = browser.new_page()

        print("访问页面...")
        page.goto('https://store.hk.canon/chinese/powershot-g7-x-mark-iii.html')

        print("等待页面加载...")
        time.sleep(5)

        # 查找按钮
        button = page.locator('button.tocart').first

        if button.count() > 0:
            text = button.inner_text()
            is_disabled = button.is_disabled()
            is_visible = button.is_visible()

            # 获取HTML属性
            disabled_attr = button.get_attribute('disabled')
            aria_disabled = button.get_attribute('aria-disabled')
            class_name = button.get_attribute('class')

            print(f"\n按钮信息:")
            print(f"  文字: {text}")
            print(f"  is_disabled(): {is_disabled}")
            print(f"  is_visible(): {is_visible}")
            print(f"  disabled属性: {disabled_attr}")
            print(f"  aria-disabled: {aria_disabled}")
            print(f"  class: {class_name}")

            # 截图
            page.screenshot(path='screenshots/debug.png', full_page=True)
            print(f"\n截图已保存: screenshots/debug.png")
        else:
            print("未找到按钮！")

        input("\n按回车键关闭浏览器...")
        browser.close()

if __name__ == '__main__':
    test_button()
