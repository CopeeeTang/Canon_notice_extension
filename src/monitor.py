"""
核心监控模块 - 使用Playwright监控佳能官网库存
"""
import logging
import random
import time
from typing import Optional, Dict
from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError as PlaywrightTimeout

logger = logging.getLogger(__name__)


class StockMonitor:
    """库存监控类"""

    def __init__(self, config: Dict):
        """
        初始化监控器

        Args:
            config: 监控配置字典
        """
        self.url = config.get('url')
        self.timeout = config.get('timeout', 30) * 1000  # 转换为毫秒
        self.browser: Optional[Browser] = None
        self.playwright = None

        # 可能的库存状态选择器列表（按优先级）
        self.stock_selectors = [
            'button#product-addtocart-button',  # 加购按钮
            '.product-info-main button.tocart',
            '.box-tocart button',
            '.product-add-form button[type="submit"]',
            'button[title*="加入"]',
            'button[title*="購物"]',
            '.stock-status',
            '.availability',
            '[class*="stock"]',
            'button[type="submit"]',
        ]

    def start(self):
        """启动浏览器"""
        try:
            logger.info("启动Playwright浏览器...")
            self.playwright = sync_playwright().start()

            # 启动Chromium浏览器（headless模式）
            self.browser = self.playwright.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',  # 禁用自动化特征
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                ]
            )

            logger.info("✅ 浏览器启动成功")

        except Exception as e:
            logger.error(f"❌ 浏览器启动失败: {e}")
            raise

    def stop(self):
        """关闭浏览器"""
        try:
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
            logger.info("浏览器已关闭")
        except Exception as e:
            logger.error(f"关闭浏览器时出错: {e}")

    def _create_page(self) -> Page:
        """
        创建新的页面并设置反爬虫参数

        Returns:
            配置好的Page对象
        """
        context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=(
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            ),
            locale='zh-CN',
            timezone_id='Asia/Hong_Kong',
        )

        # 隐藏webdriver特征
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = context.new_page()
        return page

    def _random_delay(self, min_sec: float = 1, max_sec: float = 3):
        """
        随机延迟，模拟人类行为

        Args:
            min_sec: 最小延迟秒数
            max_sec: 最大延迟秒数
        """
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)

    def _extract_stock_status(self, page: Page) -> Optional[Dict]:
        """
        从页面中提取库存状态

        Args:
            page: Playwright页面对象

        Returns:
            包含stock_text和is_available的字典，失败返回None
        """
        try:
            # 等待页面加载（使用load状态而不是networkidle，更快）
            try:
                page.wait_for_load_state('load', timeout=self.timeout)
            except Exception:
                logger.warning("页面加载超时，尝试继续...")

            self._random_delay(2, 4)

            # 优先查找"加入購物車"按钮
            stock_text = None
            is_available = False

            try:
                # 查找加购按钮
                add_to_cart_btn = page.locator('button.tocart').first
                if add_to_cart_btn.count() > 0:
                    btn_text = add_to_cart_btn.inner_text(timeout=3000).strip()
                    is_disabled = add_to_cart_btn.is_disabled(timeout=3000)

                    if btn_text == '加入購物車' and not is_disabled:
                        stock_text = '有貨 - 可加入購物車'
                        is_available = True
                        logger.debug("找到加购按钮，状态：可用")
                    elif is_disabled:
                        stock_text = '缺貨 - 按鈕被禁用'
                        is_available = False
                        logger.debug("找到加购按钮，状态：禁用（缺货）")
                    else:
                        stock_text = f'未知狀態 - 按鈕文字: {btn_text}'
                        is_available = False
                        logger.debug(f"按钮文字异常: {btn_text}")
            except Exception as e:
                logger.debug(f"查找加购按钮失败: {e}")

            # 如果没找到加购按钮，尝试其他选择器
            if not stock_text:
                logger.debug("未找到加购按钮，尝试其他选择器...")
                for selector in self.stock_selectors:
                    try:
                        element = page.locator(selector).first
                        if element.count() > 0:
                            stock_text = element.inner_text(timeout=3000).strip()
                            if stock_text:
                                logger.debug(f"使用选择器 '{selector}' 找到: {stock_text}")
                                break
                    except Exception as e:
                        logger.debug(f"选择器 '{selector}' 失败: {e}")
                        continue

            # 最后尝试文本搜索
            if not stock_text:
                logger.warning("尝试文本搜索...")
                try:
                    out_of_stock = page.get_by_text('缺货', exact=False).first
                    if out_of_stock.count() > 0:
                        stock_text = out_of_stock.inner_text(timeout=3000).strip()
                        logger.debug(f"通过文本搜索找到: {stock_text}")
                except Exception:
                    pass

            # Fallback
            if not stock_text:
                stock_text = '無法獲取庫存信息'
                logger.warning(f"无法获取库存信息，使用默认状态")

            # 判断是否有货
            if not is_available:  # 如果按钮检查没有确定有货
                is_available = '缺货' not in stock_text and '缺貨' not in stock_text and 'Out of Stock' not in stock_text

            return {
                'stock_text': stock_text,
                'is_available': is_available,
                'page_title': page.title(),
                'url': page.url
            }

        except Exception as e:
            logger.error(f"提取库存状态失败: {e}")
            return None

    def check_stock(self) -> Optional[Dict]:
        """
        检查库存状态

        Returns:
            包含库存信息的字典，失败返回None
        """
        page = None
        try:
            # 确保浏览器已启动
            if not self.browser:
                self.start()

            logger.info(f"开始检查库存: {self.url}")

            # 创建新页面
            page = self._create_page()

            # 访问目标网页
            logger.debug("正在访问目标网页...")
            response = page.goto(self.url, timeout=self.timeout, wait_until='domcontentloaded')

            if not response or not response.ok:
                logger.error(f"页面访问失败，状态码: {response.status if response else 'None'}")
                return None

            # 提取库存信息
            stock_info = self._extract_stock_status(page)

            if stock_info:
                logger.info(
                    f"✅ 库存检查完成: {stock_info['stock_text']} "
                    f"({'有货' if stock_info['is_available'] else '缺货'})"
                )
            else:
                logger.error("❌ 未能提取到库存信息")

            return stock_info

        except PlaywrightTimeout:
            logger.error(f"页面加载超时 ({self.timeout/1000}秒)")
            return None

        except Exception as e:
            logger.error(f"检查库存时发生错误: {e}", exc_info=True)
            return None

        finally:
            # 关闭页面和context
            if page:
                try:
                    page.context.close()
                except Exception:
                    pass

    def debug_page_structure(self) -> Dict:
        """
        调试页面结构，输出所有可能包含库存信息的元素

        Returns:
            包含调试信息的字典
        """
        page = None
        try:
            if not self.browser:
                self.start()

            page = self._create_page()
            page.goto(self.url, timeout=self.timeout, wait_until='load')
            page.wait_for_timeout(3000)

            debug_info = {
                'page_title': page.title(),
                'buttons': [],
                'stock_elements': []
            }

            # 查找所有按钮
            buttons = page.locator('button').all()
            for btn in buttons[:10]:  # 只取前10个
                try:
                    text = btn.inner_text(timeout=1000)
                    title = btn.get_attribute('title', timeout=1000) or ''
                    class_name = btn.get_attribute('class', timeout=1000) or ''
                    debug_info['buttons'].append({
                        'text': text,
                        'title': title,
                        'class': class_name
                    })
                except Exception:
                    pass

            # 查找包含"缺货"或"stock"的元素
            for keyword in ['缺货', 'stock', 'availability', '加入購物車']:
                try:
                    elements = page.get_by_text(keyword, exact=False).all()
                    for elem in elements[:3]:
                        try:
                            text = elem.inner_text(timeout=1000)
                            debug_info['stock_elements'].append({
                                'keyword': keyword,
                                'text': text
                            })
                        except Exception:
                            pass
                except Exception:
                    pass

            logger.info(f"调试信息: {debug_info}")
            return debug_info

        except Exception as e:
            logger.error(f"调试失败: {e}")
            return {}

        finally:
            if page:
                try:
                    page.context.close()
                except Exception:
                    pass

    def take_screenshot(self, filepath: str) -> bool:
        """
        截图保存（用于调试）

        Args:
            filepath: 保存路径

        Returns:
            是否成功
        """
        page = None
        try:
            if not self.browser:
                self.start()

            page = self._create_page()
            page.goto(self.url, timeout=self.timeout, wait_until='load')
            page.wait_for_timeout(2000)
            page.screenshot(path=filepath, full_page=True)
            logger.info(f"截图已保存到: {filepath}")
            return True

        except Exception as e:
            logger.error(f"截图失败: {e}")
            return False

        finally:
            if page:
                try:
                    page.context.close()
                except Exception:
                    pass
