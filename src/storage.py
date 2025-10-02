"""
数据存储模块 - 使用SQLite记录库存变化历史
"""
import sqlite3
import logging
from datetime import datetime
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)


class StockStorage:
    """库存数据存储类"""

    def __init__(self, db_path: str):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """初始化数据库表结构"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 创建库存历史记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    check_time TIMESTAMP NOT NULL,
                    stock_status TEXT NOT NULL,
                    is_available INTEGER NOT NULL,
                    notification_sent INTEGER DEFAULT 0,
                    raw_html TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 创建索引
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_check_time
                ON stock_history(check_time)
            ''')

            conn.commit()
            conn.close()
            logger.info(f"数据库初始化成功: {self.db_path}")

        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            raise

    def save_check_result(self, stock_status: str, is_available: bool,
                         notification_sent: bool = False, raw_html: str = None) -> int:
        """
        保存检查结果

        Args:
            stock_status: 库存状态文字
            is_available: 是否有货
            notification_sent: 是否已发送通知
            raw_html: 原始HTML片段（可选）

        Returns:
            记录ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO stock_history
                (check_time, stock_status, is_available, notification_sent, raw_html)
                VALUES (?, ?, ?, ?, ?)
            ''', (datetime.now(), stock_status, int(is_available),
                  int(notification_sent), raw_html))

            record_id = cursor.lastrowid
            conn.commit()
            conn.close()

            logger.debug(f"保存检查结果: status={stock_status}, available={is_available}")
            return record_id

        except Exception as e:
            logger.error(f"保存检查结果失败: {e}")
            raise

    def get_last_status(self) -> Optional[Dict]:
        """
        获取最后一次的库存状态

        Returns:
            最后一次记录的字典，如果没有记录则返回None
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute('''
                SELECT * FROM stock_history
                ORDER BY check_time DESC
                LIMIT 1
            ''')

            row = cursor.fetchone()
            conn.close()

            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"获取最后状态失败: {e}")
            return None

    def get_status_change_history(self, limit: int = 100) -> List[Dict]:
        """
        获取库存状态变化历史（只包含状态改变的记录）

        Args:
            limit: 返回记录数量限制

        Returns:
            状态变化记录列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # 查询状态发生变化的记录
            cursor.execute('''
                SELECT h1.*
                FROM stock_history h1
                LEFT JOIN stock_history h2
                    ON h1.id = h2.id + 1
                WHERE h1.stock_status != h2.stock_status
                   OR h2.id IS NULL
                ORDER BY h1.check_time DESC
                LIMIT ?
            ''', (limit,))

            rows = cursor.fetchall()
            conn.close()

            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"获取状态变化历史失败: {e}")
            return []

    def update_notification_status(self, record_id: int):
        """
        更新通知发送状态

        Args:
            record_id: 记录ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE stock_history
                SET notification_sent = 1
                WHERE id = ?
            ''', (record_id,))

            conn.commit()
            conn.close()

            logger.debug(f"更新通知状态: record_id={record_id}")

        except Exception as e:
            logger.error(f"更新通知状态失败: {e}")

    def get_statistics(self) -> Dict:
        """
        获取统计信息

        Returns:
            统计信息字典
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 总检查次数
            cursor.execute('SELECT COUNT(*) FROM stock_history')
            total_checks = cursor.fetchone()[0]

            # 有货次数
            cursor.execute('SELECT COUNT(*) FROM stock_history WHERE is_available = 1')
            available_count = cursor.fetchone()[0]

            # 最后检查时间
            cursor.execute('SELECT MAX(check_time) FROM stock_history')
            last_check = cursor.fetchone()[0]

            # 通知发送次数
            cursor.execute('SELECT COUNT(*) FROM stock_history WHERE notification_sent = 1')
            notification_count = cursor.fetchone()[0]

            conn.close()

            return {
                'total_checks': total_checks,
                'available_count': available_count,
                'last_check_time': last_check,
                'notification_count': notification_count
            }

        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {}
