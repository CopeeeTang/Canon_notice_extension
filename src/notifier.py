"""
通知模块 - 支持邮件通知
"""
import smtplib
import logging
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class EmailNotifier:
    """邮件通知类"""

    def __init__(self, config: Dict):
        """
        初始化邮件通知器

        Args:
            config: 邮件配置字典，包含smtp_server, smtp_port, sender_email等
        """
        self.smtp_server = config.get('smtp_server')
        self.smtp_port = config.get('smtp_port', 587)
        self.sender_email = config.get('sender_email')
        self.sender_password = config.get('sender_password')

        # 支持单个邮箱或多个邮箱列表
        receiver = config.get('receiver_email')
        if isinstance(receiver, list):
            self.receiver_emails = receiver
        else:
            self.receiver_emails = [receiver] if receiver else []

        self.enabled = config.get('enabled', True)

        if not self.enabled:
            logger.info("邮件通知已禁用")
            return

        # 验证配置
        if not all([self.smtp_server, self.sender_email,
                   self.sender_password, self.receiver_emails]):
            logger.error("邮件配置不完整，请检查config.yaml")
            self.enabled = False

    def send_stock_alert(self, stock_status: str, product_url: str) -> bool:
        """
        发送库存提醒邮件

        Args:
            stock_status: 库存状态文字
            product_url: 产品链接

        Returns:
            发送是否成功
        """
        if not self.enabled:
            logger.warning("邮件通知未启用，跳过发送")
            return False

        try:
            # 创建邮件
            message = MIMEMultipart()
            message['From'] = Header(f"佳能库存监控 <{self.sender_email}>", 'utf-8')
            message['To'] = Header(', '.join(self.receiver_emails), 'utf-8')
            message['Subject'] = Header('🎉 佳能G7X III 有货了！', 'utf-8')

            # 邮件正文
            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2 style="color: #d32f2f;">📷 佳能 PowerShot G7X Mark III 库存提醒</h2>

                <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <p style="font-size: 18px; margin: 10px 0;">
                        <strong>库存状态：</strong>
                        <span style="color: #4caf50; font-weight: bold;">{stock_status}</span>
                    </p>
                    <p style="font-size: 14px; margin: 10px 0; color: #666;">
                        <strong>检测时间：</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                    </p>
                </div>

                <div style="margin: 20px 0;">
                    <a href="{product_url}"
                       style="display: inline-block; padding: 12px 24px; background-color: #d32f2f;
                              color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">
                        立即前往购买 →
                    </a>
                </div>

                <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

                <p style="color: #999; font-size: 12px;">
                    这是一封自动发送的提醒邮件，请尽快前往佳能官网查看。<br>
                    <em>由佳能库存监控系统自动发送</em>
                </p>
            </body>
            </html>
            """

            message.attach(MIMEText(html_content, 'html', 'utf-8'))

            # 发送邮件
            logger.info(f"正在发送邮件到 {', '.join(self.receiver_emails)}...")

            # 创建SSL上下文
            context = ssl.create_default_context()

            # 根据端口选择加密方式
            if self.smtp_port == 465:
                # SSL加密
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, timeout=60, context=context)
            else:
                # TLS加密
                server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=60)
                server.starttls(context=context)

            server.login(self.sender_email, self.sender_password)
            server.send_message(message)
            server.quit()

            logger.info(f"✅ 邮件发送成功: {stock_status}")
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error("❌ 邮件发送失败: 认证失败，请检查邮箱账号和密码")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"❌ 邮件发送失败: SMTP错误 - {e}")
            return False
        except Exception as e:
            logger.error(f"❌ 邮件发送失败: {e}")
            return False

    def send_test_email(self) -> bool:
        """
        发送测试邮件

        Returns:
            发送是否成功
        """
        if not self.enabled:
            logger.warning("邮件通知未启用")
            return False

        try:
            message = MIMEMultipart()
            message['From'] = Header(f"佳能库存监控 <{self.sender_email}>", 'utf-8')
            message['To'] = Header(', '.join(self.receiver_emails), 'utf-8')
            message['Subject'] = Header('测试邮件 - 佳能库存监控系统', 'utf-8')

            html_content = """
            <html>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2>✅ 邮件配置测试成功</h2>
                <p>如果你收到这封邮件，说明邮件通知功能已正常工作。</p>
                <p style="color: #666; font-size: 12px;">
                    测试时间: """ + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + """
                </p>
            </body>
            </html>
            """

            message.attach(MIMEText(html_content, 'html', 'utf-8'))

            # 创建SSL上下文
            context = ssl.create_default_context()

            if self.smtp_port == 465:
                logger.debug(f"使用SSL连接: {self.smtp_server}:{self.smtp_port}")
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, timeout=60, context=context)
            else:
                logger.debug(f"使用TLS连接: {self.smtp_server}:{self.smtp_port}")
                server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=60)
                server.set_debuglevel(0)
                logger.debug("正在建立TLS连接...")
                server.starttls(context=context)
                logger.debug("TLS连接建立成功")

            logger.debug(f"正在登录邮箱: {self.sender_email}")
            server.login(self.sender_email, self.sender_password)
            logger.debug("登录成功")
            server.send_message(message)
            server.quit()

            logger.info(f"✅ 测试邮件发送成功到 {', '.join(self.receiver_emails)}")
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error("❌ 测试邮件发送失败: 认证失败，请检查邮箱账号和密码")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"❌ 测试邮件发送失败: SMTP错误 - {e}")
            return False
        except Exception as e:
            logger.error(f"❌ 测试邮件发送失败: {e}")
            return False
