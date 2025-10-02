#!/usr/bin/env python3
"""
佳能G7X III 库存监控系统 - 主程序入口
"""
import sys
import os
import yaml
import logging
import argparse
from pathlib import Path
from logging.handlers import RotatingFileHandler

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from monitor import StockMonitor
from notifier import EmailNotifier
from storage import StockStorage
from scheduler import MonitorScheduler


def setup_logging(config: dict) -> logging.Logger:
    """
    设置日志系统

    Args:
        config: 日志配置

    Returns:
        配置好的logger
    """
    log_config = config.get('logging', {})
    log_level = log_config.get('level', 'INFO')
    log_file = log_config.get('file', 'logs/monitor.log')
    max_bytes = log_config.get('max_bytes', 10485760)  # 10MB
    backup_count = log_config.get('backup_count', 5)

    # 创建日志目录
    log_dir = os.path.dirname(log_file)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    # 配置根logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))

    # 清除已有的处理器
    logger.handlers.clear()

    # 文件处理器（带轮转）
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    return logger


def load_config(config_path: str = 'config/config.yaml') -> dict:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"❌ 配置文件不存在: {config_path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"❌ 配置文件格式错误: {e}")
        sys.exit(1)


class StockMonitorApp:
    """库存监控应用主类"""

    def __init__(self, config: dict):
        """
        初始化应用

        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 初始化各模块
        self.storage = StockStorage(config['database']['path'])
        self.notifier = EmailNotifier(config['email'])
        self.monitor = StockMonitor(config['monitor'])
        self.scheduler = MonitorScheduler(config['monitor'])

    def check_stock_task(self):
        """定时执行的库存检查任务"""
        try:
            # 检查库存
            stock_info = self.monitor.check_stock()

            if not stock_info:
                self.logger.error("库存检查失败")
                return

            # 获取上次的状态
            last_status = self.storage.get_last_status()
            last_available = last_status['is_available'] if last_status else False

            # 保存当前状态
            self.storage.save_check_result(
                stock_status=stock_info['stock_text'],
                is_available=stock_info['is_available'],
                notification_sent=False
            )

            # 检查状态是否改变（从无货到有货）
            if stock_info['is_available'] and not last_available:
                self.logger.info("🎉 检测到库存变化：缺货 → 有货！")

                # 发送通知
                success = self.notifier.send_stock_alert(
                    stock_status=stock_info['stock_text'],
                    product_url=stock_info['url']
                )

                if success:
                    # 更新通知状态
                    self.storage.save_check_result(
                        stock_status=stock_info['stock_text'],
                        is_available=stock_info['is_available'],
                        notification_sent=True
                    )

            # 定期打印统计信息
            stats = self.storage.get_statistics()
            self.logger.info(
                f"📊 统计: 已检查 {stats.get('total_checks', 0)} 次, "
                f"发现有货 {stats.get('available_count', 0)} 次, "
                f"发送通知 {stats.get('notification_count', 0)} 次"
            )

        except Exception as e:
            self.logger.error(f"执行检查任务时出错: {e}", exc_info=True)

    def start(self):
        """启动监控系统"""
        try:
            # 启动浏览器
            self.monitor.start()

            # 添加定时任务
            self.scheduler.add_job(self.check_stock_task)

            # 启动调度器（阻塞）
            self.scheduler.start()

        except KeyboardInterrupt:
            self.logger.info("\n⏸️  收到停止信号")
        except Exception as e:
            self.logger.error(f"启动监控系统时出错: {e}", exc_info=True)
        finally:
            self.cleanup()

    def cleanup(self):
        """清理资源"""
        self.logger.info("正在清理资源...")
        self.monitor.stop()
        self.scheduler.stop()
        self.logger.info("✅ 资源清理完成")

    def test_email(self):
        """测试邮件配置"""
        self.logger.info("开始测试邮件配置...")
        success = self.notifier.send_test_email()
        if success:
            self.logger.info("✅ 邮件测试成功！请检查收件箱")
        else:
            self.logger.error("❌ 邮件测试失败，请检查配置")
        return success

    def test_monitor(self):
        """测试监控功能"""
        self.logger.info("开始测试监控功能...")
        try:
            self.monitor.start()
            stock_info = self.monitor.check_stock()

            if stock_info:
                self.logger.info(f"✅ 监控测试成功！")
                self.logger.info(f"   页面标题: {stock_info['page_title']}")
                self.logger.info(f"   库存状态: {stock_info['stock_text']}")
                self.logger.info(f"   是否有货: {'是' if stock_info['is_available'] else '否'}")
                return True
            else:
                self.logger.error("❌ 监控测试失败")
                return False

        except Exception as e:
            self.logger.error(f"❌ 监控测试失败: {e}")
            return False
        finally:
            self.monitor.stop()

    def debug_page(self):
        """调试页面结构"""
        self.logger.info("开始调试页面结构...")
        try:
            self.monitor.start()
            debug_info = self.monitor.debug_page_structure()

            self.logger.info("=" * 60)
            self.logger.info("页面调试信息:")
            self.logger.info(f"标题: {debug_info.get('page_title')}")
            self.logger.info("\n找到的按钮:")
            for btn in debug_info.get('buttons', []):
                self.logger.info(f"  - 文字: {btn.get('text')}")
                self.logger.info(f"    标题: {btn.get('title')}")
                self.logger.info(f"    类名: {btn.get('class')}\n")

            self.logger.info("库存相关元素:")
            for elem in debug_info.get('stock_elements', []):
                self.logger.info(f"  - 关键词: {elem.get('keyword')}")
                self.logger.info(f"    内容: {elem.get('text')}\n")
            self.logger.info("=" * 60)

        finally:
            self.monitor.stop()

    def run_once(self):
        """执行单次检查"""
        self.logger.info("执行单次检查...")
        try:
            self.monitor.start()
            self.check_stock_task()
        finally:
            self.monitor.stop()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='佳能G7X III 库存监控系统'
    )
    parser.add_argument(
        '--config', '-c',
        default='config/config.yaml',
        help='配置文件路径（默认: config/config.yaml）'
    )
    parser.add_argument(
        '--test-email',
        action='store_true',
        help='测试邮件配置'
    )
    parser.add_argument(
        '--test-monitor',
        action='store_true',
        help='测试监控功能'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='执行单次检查后退出'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='调试页面结构'
    )

    args = parser.parse_args()

    # 加载配置
    config = load_config(args.config)

    # 设置日志
    setup_logging(config)
    logger = logging.getLogger(__name__)

    # 创建应用实例
    app = StockMonitorApp(config)

    # 根据参数执行不同操作
    if args.test_email:
        app.test_email()
    elif args.test_monitor:
        app.test_monitor()
    elif args.debug:
        app.debug_page()
    elif args.once:
        app.run_once()
    else:
        # 正常启动监控
        app.start()


if __name__ == '__main__':
    main()
