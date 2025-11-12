"""
定时调度模块 - 使用APScheduler实现定时监控
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.executors.pool import ThreadPoolExecutor
from typing import Dict, Callable
import time

logger = logging.getLogger(__name__)


class MonitorScheduler:
    """监控调度器类"""

    def __init__(self, config: Dict):
        """
        初始化调度器

        Args:
            config: 配置字典
        """
        self.check_interval = config.get('check_interval', 30)  # 默认30秒

        # 配置执行器，明确使用ThreadPoolExecutor
        executors = {
            'default': ThreadPoolExecutor(max_workers=1)
        }

        # 改用BackgroundScheduler避免asyncio问题
        self.scheduler = BackgroundScheduler(executors=executors)
        self.job = None
        self._running = False

    def add_job(self, job_func: Callable, job_name: str = "stock_check"):
        """
        添加定时任务

        Args:
            job_func: 要执行的函数
            job_name: 任务名称
        """
        try:
            self.job = self.scheduler.add_job(
                func=job_func,
                trigger=IntervalTrigger(seconds=self.check_interval),
                id=job_name,
                name=job_name,
                replace_existing=True,
                max_instances=1,  # 防止任务重叠
            )

            logger.info(
                f"✅ 定时任务已添加: {job_name}, "
                f"间隔 {self.check_interval} 秒"
            )

        except Exception as e:
            logger.error(f"❌ 添加定时任务失败: {e}")
            raise

    def start(self):
        """启动调度器（后台运行，主线程保持）"""
        try:
            if not self.scheduler.get_jobs():
                logger.error("没有添加任何任务，无法启动调度器")
                return

            logger.info("=" * 60)
            logger.info("🚀 监控系统启动")
            logger.info(f"检查间隔: {self.check_interval} 秒")
            logger.info("按 Ctrl+C 停止监控")
            logger.info("=" * 60)

            self.scheduler.start()
            self._running = True

            # 保持主线程运行
            try:
                while self._running:
                    time.sleep(1)
            except (KeyboardInterrupt, SystemExit):
                logger.info("\n⏸️  收到停止信号，正在关闭...")
                self.stop()

        except Exception as e:
            logger.error(f"❌ 调度器运行错误: {e}")
            raise

    def stop(self):
        """停止调度器"""
        try:
            self._running = False
            if self.scheduler.running:
                self.scheduler.shutdown(wait=False)
                logger.info("✅ 调度器已停止")
        except Exception as e:
            logger.error(f"停止调度器时出错: {e}")

    def run_once(self, job_func: Callable):
        """
        立即执行一次任务（用于测试）

        Args:
            job_func: 要执行的函数
        """
        try:
            logger.info("执行单次检查...")
            job_func()
            logger.info("✅ 单次检查完成")
        except Exception as e:
            logger.error(f"❌ 单次检查失败: {e}")
