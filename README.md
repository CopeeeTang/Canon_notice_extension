# 佳能G7X III 库存监控系统

> 自动监控佳能香港官网 PowerShot G7X Mark III 相机库存，有货时立即邮件通知你 📧

---

## 📖 Part 1: 用户使用指南

### 一、快速上手（3步启动）

#### Step 1: 安装依赖

```bash
# 安装Python包
pip install -r requirements.txt

# 安装浏览器驱动
playwright install chromium
```

⏱️ 预计耗时：2-3分钟

---

#### Step 2: 配置邮箱

打开 `config/config.yaml`，填写你的邮箱信息：

```yaml
email:
  sender_email: "your_email@gmail.com"      # 你的邮箱
  sender_password: "xxxx xxxx xxxx xxxx"    # 应用专用密码
  receiver_email: "your_email@gmail.com"    # 接收通知的邮箱
```

**📧 如何获取应用专用密码？**

<details>
<summary><b>Gmail 用户（点击展开）</b></summary>

1. 访问 [Google 账号设置](https://myaccount.google.com/apppasswords)
2. 确保已启用"两步验证"
3. 在"应用专用密码"页面生成新密码
4. 复制生成的16位密码（格式：xxxx xxxx xxxx xxxx）
5. 粘贴到 `config.yaml` 的 `sender_password` 字段

**SMTP配置：**
- `smtp_server`: `smtp.gmail.com`
- `smtp_port`: `587`
</details>

<details>
<summary><b>QQ 邮箱用户（点击展开）</b></summary>

1. 登录 [QQ 邮箱](https://mail.qq.com/)
2. 进入"设置" → "账户" → "POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务"
3. 开启"POP3/SMTP服务"或"IMAP/SMTP服务"
4. 按照提示发送短信，获取授权码
5. 复制授权码到 `config.yaml`

**SMTP配置：**
- `smtp_server`: `smtp.qq.com`
- `smtp_port`: `587` 或 `465`
</details>

<details>
<summary><b>163 邮箱用户（点击展开）</b></summary>

1. 登录 [163 邮箱](https://mail.163.com/)
2. 进入"设置" → "POP3/SMTP/IMAP"
3. 开启"IMAP/SMTP服务"
4. 设置客户端授权密码
5. 复制授权码到 `config.yaml`

**SMTP配置：**
- `smtp_server`: `smtp.163.com`
- `smtp_port`: `587` 或 `465`
</details>

---

#### Step 3: 测试并启动

```bash
# ① 测试邮件是否配置正确
python3 main.py --test-email

# ② 测试监控功能是否正常
python3 main.py --test-monitor

# ③ 启动监控（前台运行）
python3 main.py
```

✅ 看到 `✅ 邮件发送成功` 和 `✅ 监控测试成功` 说明配置正确！

---

### 二、使用方式

#### 前台运行（测试推荐）

```bash
python3 main.py
```

- 实时看到监控日志
- 按 `Ctrl+C` 停止监控

#### 后台运行（长期监控推荐）

**方式1：使用 nohup（所有系统）**

```bash
nohup python3 main.py > output.log 2>&1 &
```

查看运行状态：
```bash
tail -f output.log          # 查看实时日志
ps aux | grep main.py       # 查看进程
kill <PID>                  # 停止监控
```

**方式2：使用 screen（macOS/Linux）**

```bash
# 创建会话
screen -S canon-monitor

# 启动监控
python3 main.py

# 按 Ctrl+A 再按 D 分离会话
# 此时可以关闭终端，程序继续运行

# 重新连接会话查看状态
screen -r canon-monitor

# 停止监控并删除会话
# 在会话内按 Ctrl+C，然后输入 exit
```

---

### 三、配置说明

#### 监控频率调整

编辑 `config/config.yaml`：

```yaml
monitor:
  check_interval: 30  # 检查间隔（秒），建议30-60秒
  timeout: 60         # 页面加载超时（秒）
```

⚠️ **注意**：不建议设置低于30秒，可能被识别为爬虫

#### 日志级别调整

```yaml
logging:
  level: "INFO"  # 可选：DEBUG（详细）, INFO（标准）, WARNING（警告）, ERROR（错误）
```

---

### 四、常见问题

<details>
<summary><b>❌ 邮件发送失败：认证错误</b></summary>

**原因**：
- 使用了登录密码而非应用专用密码
- 未开启邮箱SMTP服务

**解决**：
1. 确认使用的是**应用专用密码/授权码**
2. Gmail需启用"两步验证"
3. QQ/163需在邮箱设置中开启SMTP服务
</details>

<details>
<summary><b>❌ 浏览器启动失败</b></summary>

**解决**：
```bash
playwright install chromium
```
</details>

<details>
<summary><b>⚠️ 无法定位库存信息</b></summary>

**可能原因**：
- 网络连接问题
- 佳能官网更新了页面结构

**调试方法**：
```bash
# 运行调试模式查看详细信息
python3 main.py --debug
```
</details>

<details>
<summary><b>📊 如何查看历史记录？</b></summary>

```bash
# 查看最近10次检查记录
sqlite3 data/stock_history.db "SELECT datetime(check_time), stock_status, is_available FROM stock_history ORDER BY check_time DESC LIMIT 10;"

# 查看所有有货的记录
sqlite3 data/stock_history.db "SELECT * FROM stock_history WHERE is_available = 1;"

# 查看统计信息
sqlite3 data/stock_history.db "SELECT COUNT(*) as total_checks, SUM(is_available) as available_count, SUM(notification_sent) as notifications FROM stock_history;"
```
</details>

---

### 五、命令速查表

| 命令 | 说明 |
|------|------|
| `python3 main.py` | 启动监控（前台） |
| `python3 main.py --test-email` | 测试邮件配置 |
| `python3 main.py --test-monitor` | 测试监控功能 |
| `python3 main.py --debug` | 调试页面结构 |
| `python3 main.py --once` | 执行单次检查 |
| `nohup python3 main.py &` | 后台运行 |
| `tail -f logs/monitor.log` | 查看日志 |
| `ps aux \| grep main.py` | 查看运行状态 |

---

### 六、部署到云服务器（可选）

<details>
<summary><b>使用 systemd（Linux 推荐）</b></summary>

创建服务文件 `/etc/systemd/system/canon-monitor.service`：

```ini
[Unit]
Description=Canon G7X III Stock Monitor
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/camera_extension
ExecStart=/usr/bin/python3 main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl enable canon-monitor
sudo systemctl start canon-monitor
sudo systemctl status canon-monitor
```

管理服务：
```bash
sudo systemctl stop canon-monitor     # 停止
sudo systemctl restart canon-monitor  # 重启
sudo journalctl -u canon-monitor -f   # 查看日志
```
</details>

---

## 🛡️ 安全提示

1. ⚠️ **不要将 `config/config.yaml` 上传到Git**（已添加到 `.gitignore`）
2. 🔐 **使用应用专用密码**，不要使用邮箱登录密码
3. 📝 **定期检查日志**：`tail -f logs/monitor.log`

---

## 🎯 预期效果

- ✅ 每30秒自动检查一次佳能官网库存
- ✅ 当检测到"缺货" → "有货"时，立即发送邮件
- ✅ 邮件包含产品链接和检测时间
- ✅ 所有检查历史保存到数据库

**示例邮件：**

```
📷 佳能 PowerShot G7X Mark III 库存提醒

库存状态：有貨 - 可加入購物車 ✅
检测时间：2025-10-03 00:56:47

[立即前往购买 →]
```

---

## 🔧 Part 2: 技术实现概况

### 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    Main Program (main.py)                │
│                   启动入口 & 调度协调                     │
└──────────────┬──────────────────────────────────────────┘
               │
       ┌───────┴────────┐
       │                │
       ▼                ▼
┌─────────────┐  ┌─────────────┐
│  Scheduler  │  │   Storage   │
│  (调度器)    │  │  (数据层)    │
│  APScheduler│  │   SQLite    │
└──────┬──────┘  └──────▲──────┘
       │                │
       ▼                │
┌─────────────┐         │
│   Monitor   │─────────┤
│  (监控引擎)  │         │
│  Playwright │         │
└──────┬──────┘         │
       │                │
       ▼                │
┌─────────────┐         │
│  Notifier   │─────────┘
│  (通知器)    │
│   SMTP      │
└─────────────┘
```

### 核心模块

#### 1. **监控引擎** ([src/monitor.py](src/monitor.py))

**技术栈：** Playwright (Python)

**核心功能：**
- 启动真实Chromium浏览器（Headless模式）
- 访问佳能官网产品页面
- 智能定位"加入購物車"按钮
- 检测按钮状态（启用/禁用）判断库存
- 自动处理页面加载、动态内容

**反爬虫策略：**
```python
# 隐藏webdriver特征
context.add_init_script("""
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined
    });
""")

# 真实User-Agent
user_agent = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...'

# 随机延迟（2-4秒）
time.sleep(random.uniform(2, 4))
```

**库存检测逻辑：**
```python
# 定位加购按钮
button = page.locator('button.tocart').first

# 判断是否有货
if button.inner_text() == '加入購物車' and not button.is_disabled():
    return True  # 有货
else:
    return False  # 缺货
```

---

#### 2. **通知系统** ([src/notifier.py](src/notifier.py))

**技术栈：** Python `smtplib` + `email`

**支持邮件服务：**
- Gmail (smtp.gmail.com:587)
- QQ邮箱 (smtp.qq.com:587/465)
- 163邮箱 (smtp.163.com:587/465)

**邮件特性：**
- HTML格式，美观易读
- 包含产品链接、库存状态、检测时间
- TLS/SSL加密传输
- 失败自动重试

**发送流程：**
```python
1. 创建SMTP连接（TLS加密）
2. 认证登录（应用专用密码）
3. 构造HTML邮件
4. 发送到收件人
5. 记录发送状态到数据库
```

---

#### 3. **数据存储** ([src/storage.py](src/storage.py))

**技术栈：** SQLite3

**数据库表结构：**
```sql
CREATE TABLE stock_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    check_time TIMESTAMP NOT NULL,           -- 检查时间
    stock_status TEXT NOT NULL,              -- 库存状态文字
    is_available INTEGER NOT NULL,           -- 是否有货 (0/1)
    notification_sent INTEGER DEFAULT 0,     -- 是否已发送通知
    raw_html TEXT,                          -- 原始HTML（可选）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_check_time ON stock_history(check_time);
```

**核心方法：**
- `save_check_result()`: 保存每次检查结果
- `get_last_status()`: 获取上次状态（用于比对）
- `get_status_change_history()`: 获取状态变化历史
- `get_statistics()`: 统计检查次数、有货次数等

---

#### 4. **定时调度** ([src/scheduler.py](src/scheduler.py))

**技术栈：** APScheduler

**调度策略：**
```python
# 固定间隔触发（默认30秒）
scheduler.add_job(
    func=check_stock_task,
    trigger=IntervalTrigger(seconds=30),
    max_instances=1  # 防止任务重叠
)
```

**异常处理：**
- 任务执行失败自动记录日志
- 不影响下次调度
- 支持优雅停止（Ctrl+C）

---

### 技术亮点

#### 1. **智能状态检测**

传统方法通过文字匹配（如搜索"缺货"），容易失效。本系统：

```python
# ✅ 直接检测按钮状态（更可靠）
button.is_disabled()  # True=缺货, False=有货

# ✅ 多层fallback机制
1. 按钮状态检测
2. 文字内容搜索
3. 页面标题备用
```

#### 2. **变化通知机制**

只在状态**改变**时发送通知，避免重复：

```python
last_status = database.get_last_status()

if current.is_available and not last_status.is_available:
    # 从缺货 → 有货，发送通知
    send_email()
```

#### 3. **日志系统**

多级日志 + 文件轮转：

```python
# 控制台：简洁格式
"00:56:32 - INFO - ✅ 库存检查完成: 有貨"

# 文件：详细格式（带日期、模块名）
"2025-10-03 00:56:32 - src.monitor - INFO - ..."

# 自动轮转（单文件最大10MB，保留5个备份）
RotatingFileHandler(maxBytes=10MB, backupCount=5)
```

---

### 项目文件说明

```
camera_extension/
├── main.py                     # 主程序入口，命令行参数解析
├── requirements.txt            # Python依赖列表
├── README.md                   # 本文档
├── .gitignore                  # Git忽略规则（保护敏感信息）
│
├── config/
│   ├── config.yaml             # 用户配置文件（包含邮箱密码）
│   └── config.yaml.example     # 配置模板
│
├── src/
│   ├── monitor.py              # 监控引擎（Playwright）
│   ├── notifier.py             # 邮件通知（SMTP）
│   ├── storage.py              # 数据存储（SQLite）
│   └── scheduler.py            # 定时调度（APScheduler）
│
├── data/
│   └── stock_history.db        # SQLite数据库（自动生成）
│
└── logs/
    └── monitor.log             # 运行日志（自动生成）
```

---

### 依赖说明

| 包名 | 版本 | 用途 |
|------|------|------|
| `playwright` | >=1.47.0 | 浏览器自动化，模拟真实用户 |
| `apscheduler` | 3.10.4 | 定时任务调度 |
| `pyyaml` | >=6.0.1 | 配置文件解析 |

---

### 扩展性设计

#### 添加新通知渠道

编辑 `src/notifier.py`，参考 `EmailNotifier` 实现新的通知类：

```python
class TelegramNotifier:
    def __init__(self, config):
        self.bot_token = config['bot_token']
        self.chat_id = config['chat_id']

    def send_alert(self, message):
        # 调用Telegram Bot API
        ...
```

#### 监控其他商品

修改 `config/config.yaml` 中的 `url` 字段，调整 `monitor.py` 中的选择器逻辑。

---

### 性能指标

- **启动时间**: ~2秒（浏览器启动）
- **单次检查耗时**: ~10秒（页面加载+状态提取）
- **内存占用**: ~150MB（Chromium浏览器）
- **CPU占用**: 检查时 5-10%，空闲时 <1%
- **网络流量**: ~500KB/次（加载页面）

---

## 📄 许可与免责

- 本项目仅供**个人学习和便利使用**
- 请遵守目标网站的 `robots.txt` 和使用条款
- 合理控制访问频率，避免对服务器造成负担
- 使用本工具产生的任何后果由使用者自行承担

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

- **Bug报告**: 描述问题、错误日志、复现步骤
- **功能建议**: 说明需求场景、预期效果
- **代码贡献**: 遵循现有代码风格，添加必要注释

---

**祝你成功抢到相机！📷**
