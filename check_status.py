#!/usr/bin/env python3
"""检查实际库存状态"""
import sys
sys.path.insert(0, 'src')

from playwright.sync_api import sync_playwright
import time

def check():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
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
            disabled_attr = button.get_attribute('disabled')
            class_name = button.get_attribute('class')

            print(f"\n=== 按钮状态 ===")
            print(f"文字: {text}")
            print(f"is_disabled(): {is_disabled}")
            print(f"is_visible(): {is_visible}")
            print(f"disabled属性: {disabled_attr}")
            print(f"class: {class_name}")

            # 判断逻辑
            if text == '加入購物車':
                if is_disabled or disabled_attr is not None:
                    print(f"\n结论: 缺货（按钮被禁用）")
                else:
                    print(f"\n结论: 有货（按钮可用）")
            else:
                print(f"\n结论: 未知状态")

        else:
            print("未找到按钮！")

        browser.close()

if __name__ == '__main__':
    check()
