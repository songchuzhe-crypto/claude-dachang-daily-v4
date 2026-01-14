# 🏢 大厂日报 v4 - Ubuntu 服务器部署教程

> 完整的 Ubuntu 服务器部署指南，包含 Nginx、SSL、定时任务配置

---

## 📋 目录

1. [架构说明](#1-架构说明)
2. [服务器准备](#2-服务器准备)
3. [安装依赖](#3-安装依赖)
4. [部署项目](#4-部署项目)
5. [配置 Nginx](#5-配置-nginx)
6. [配置 SSL](#6-配置-ssl)
7. [定时任务](#7-定时任务)
8. [运维管理](#8-运维管理)

---

## 1. 架构说明

### 1.1 数据源架构

```
┌─────────────────────────────────────────────────────────────┐
│                       数据源说明                             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   📰 主信息源: NewsBot AI科技日报                            │
│      https://newsbot.justinyan.app                          │
│      每天 9:00 更新                                          │
│      提供：科技新闻标题、摘要、全文                           │
│                                                             │
│   🔥 热度信号（仅用于排序加权，不是新闻来源）：               │
│      - 微博热搜：判断哪些话题更热门                          │
│      - X/Twitter：国际热度参考                              │
│                                                             │
│   流程：                                                     │
│   NewsBot新闻 → 大厂过滤 → 热度加权 → 内容生成 → 图片生成     │
│                        → 静态站点输出                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 部署架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Ubuntu 服务器                             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│   │   Nginx     │───▶│   静态站点   │◀───│  Python     │     │
│   │  (反向代理)  │    │   /public   │    │  定时任务    │     │
│   └─────────────┘    └─────────────┘    └─────────────┘     │
│         │                                      │            │
│         ▼                                      ▼            │
│   ┌─────────────┐                      ┌─────────────┐      │
│   │  Let's      │                      │   Cron      │      │
│   │  Encrypt    │                      │  每天9:30    │      │
│   └─────────────┘                      └─────────────┘      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. 服务器准备

### 2.1 推荐配置

| 项目 | 最低配置 | 推荐配置 |
|------|----------|----------|
| CPU | 1核 | 2核 |
| 内存 | 1GB | 2GB |
| 硬盘 | 20GB | 40GB |
| 系统 | Ubuntu 22.04 | Ubuntu 24.04 |

### 2.2 连接服务器

```bash
# SSH连接
ssh root@你的服务器IP

# 或使用密钥
ssh -i ~/.ssh/your_key root@你的服务器IP
```

### 2.3 创建普通用户（推荐）

```bash
# 创建用户
adduser dachang

# 添加sudo权限
usermod -aG sudo dachang

# 切换用户
su - dachang
```

### 2.4 更新系统

```bash
sudo apt update && sudo apt upgrade -y
```

---

## 3. 安装依赖

### 3.1 安装 Python 3.11

```bash
# 添加 deadsnakes PPA
sudo apt install software-properties-common -y
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update

# 安装 Python 3.11
sudo apt install python3.11 python3.11-venv python3.11-dev -y

# 验证
python3.11 --version
```

### 3.2 安装其他工具

```bash
# 基础工具
sudo apt install -y \
    git \
    curl \
    wget \
    unzip \
    vim \
    htop

# Nginx
sudo apt install -y nginx

# Certbot (SSL证书)
sudo apt install -y certbot python3-certbot-nginx
```

---

## 4. 部署项目

### 4.1 上传项目

**方法1: SCP上传**
```bash
# 在本地执行
scp dachang-daily-v4.zip dachang@你的服务器IP:~/
```

**方法2: 直接在服务器下载**（如果你放在某个公开位置）

### 4.2 解压并安装

```bash
# 切换到用户目录
cd ~

# 解压
unzip dachang-daily-v4.zip -d dachang-daily
cd dachang-daily

# 添加执行权限
chmod +x run.sh

# 安装
./run.sh setup
```

### 4.3 配置环境变量

```bash
# 编辑 .env 文件
nano .env
```

内容：
```env
# Google Gemini API Key（必需）
# 获取地址：https://aistudio.google.com/
GOOGLE_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxx

# 代理配置（如果服务器在国内需要代理访问Google）
# HTTP_PROXY=http://127.0.0.1:7890
# HTTPS_PROXY=http://127.0.0.1:7890
```

### 4.4 测试运行

```bash
# 测试API连接
./run.sh test

# 测试生成
./run.sh run --max-events 3
```

### 4.5 查看输出

```bash
# 查看生成的文件
ls -la public/
ls -la public/reports/

# 查看最新报告
cat public/manifest.json
```

---

## 5. 配置 Nginx

### 5.1 创建站点配置

```bash
sudo nano /etc/nginx/sites-available/dachang-daily
```

内容（将 `your-domain.com` 替换为你的域名）：

```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    
    # 静态文件根目录
    root /home/dachang/dachang-daily/public;
    index index.html;
    
    # 日志
    access_log /var/log/nginx/dachang-daily.access.log;
    error_log /var/log/nginx/dachang-daily.error.log;
    
    # 静态文件缓存
    location ~* \.(html|css|js|json|png|jpg|jpeg|gif|ico|svg)$ {
        expires 1h;
        add_header Cache-Control "public, immutable";
    }
    
    # SPA 路由支持
    location / {
        try_files $uri $uri/ $uri.html /index.html;
    }
    
    # 安全头
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Gzip 压缩
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 1000;
}
```

### 5.2 启用站点

```bash
# 创建软链接
sudo ln -s /etc/nginx/sites-available/dachang-daily /etc/nginx/sites-enabled/

# 删除默认站点（可选）
sudo rm /etc/nginx/sites-enabled/default

# 测试配置
sudo nginx -t

# 重载 Nginx
sudo systemctl reload nginx
```

### 5.3 配置目录权限

```bash
# 确保 Nginx 可以访问
sudo chmod 755 /home/dachang
sudo chmod -R 755 /home/dachang/dachang-daily/public
```

### 5.4 测试访问

```bash
# 本地测试
curl http://localhost

# 或在浏览器访问
http://你的服务器IP
```

---

## 6. 配置 SSL

### 6.1 申请证书（需要域名）

```bash
# 确保域名已解析到服务器IP
# 然后运行 Certbot

sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

按提示操作：
1. 输入邮箱
2. 同意条款
3. 选择是否重定向 HTTP 到 HTTPS（推荐选择 2）

### 6.2 自动续期

Certbot 会自动配置续期，验证：

```bash
# 测试续期
sudo certbot renew --dry-run

# 查看定时器
sudo systemctl status certbot.timer
```

### 6.3 手动配置 SSL（如果 Certbot 失败）

```bash
sudo nano /etc/nginx/sites-available/dachang-daily
```

添加 SSL 配置：
```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    # SSL 安全配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers on;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256;
    
    # ... 其他配置同上 ...
}

# HTTP 重定向到 HTTPS
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    return 301 https://$server_name$request_uri;
}
```

---

## 7. 定时任务

### 7.1 使用 Cron

```bash
# 编辑 crontab
crontab -e
```

添加（每天 9:30 运行）：
```cron
# 大厂日报 - 每天9:30生成
30 9 * * * cd /home/dachang/dachang-daily && /home/dachang/dachang-daily/venv/bin/python src/main.py >> /home/dachang/dachang-daily/logs/cron.log 2>&1
```

### 7.2 使用 Systemd Timer（推荐）

创建服务文件：
```bash
sudo nano /etc/systemd/system/dachang-daily.service
```

内容：
```ini
[Unit]
Description=大厂日报 v4 - 生成任务
After=network.target

[Service]
Type=oneshot
User=dachang
Group=dachang
WorkingDirectory=/home/dachang/dachang-daily
Environment="PYTHONPATH=/home/dachang/dachang-daily"
Environment="PATH=/home/dachang/dachang-daily/venv/bin:/usr/bin"
ExecStart=/home/dachang/dachang-daily/venv/bin/python src/main.py
StandardOutput=append:/home/dachang/dachang-daily/logs/systemd.log
StandardError=append:/home/dachang/dachang-daily/logs/systemd.log

[Install]
WantedBy=multi-user.target
```

创建定时器：
```bash
sudo nano /etc/systemd/system/dachang-daily.timer
```

内容：
```ini
[Unit]
Description=大厂日报定时器 - 每天9:30

[Timer]
OnCalendar=*-*-* 09:30:00
Persistent=true
RandomizedDelaySec=300

[Install]
WantedBy=timers.target
```

启用：
```bash
# 重载配置
sudo systemctl daemon-reload

# 启用定时器
sudo systemctl enable dachang-daily.timer
sudo systemctl start dachang-daily.timer

# 查看状态
sudo systemctl status dachang-daily.timer
sudo systemctl list-timers | grep dachang

# 手动运行一次测试
sudo systemctl start dachang-daily.service
```

### 7.3 查看日志

```bash
# 查看最近日志
tail -f ~/dachang-daily/logs/systemd.log

# 或使用 journalctl
sudo journalctl -u dachang-daily.service -f
```

---

## 8. 运维管理

### 8.1 常用命令

```bash
# 切换到项目目录
cd ~/dachang-daily

# 手动运行
./run.sh run

# 查看日志
tail -f logs/*.log

# 查看最新报告
cat public/manifest.json | python3 -m json.tool

# 重启 Nginx
sudo systemctl restart nginx

# 查看 Nginx 状态
sudo systemctl status nginx

# 查看定时器状态
sudo systemctl status dachang-daily.timer
```

### 8.2 监控脚本

创建 `~/dachang-daily/scripts/health-check.sh`：

```bash
#!/bin/bash

# 检查最新报告日期
LATEST_DATE=$(cat ~/dachang-daily/public/manifest.json | python3 -c "
import sys, json
data = json.load(sys.stdin)
reports = data.get('reports', [])
print(reports[0]['date'] if reports else 'none')
")

TODAY=$(date +%Y-%m-%d)

if [ "$LATEST_DATE" != "$TODAY" ]; then
    echo "⚠️ 警告：今日报告未生成"
    echo "最新报告日期: $LATEST_DATE"
    echo "今天日期: $TODAY"
    exit 1
else
    echo "✅ 今日报告已生成: $LATEST_DATE"
    exit 0
fi
```

```bash
chmod +x ~/dachang-daily/scripts/health-check.sh
```

### 8.3 备份

```bash
# 备份报告数据
tar -czf ~/backup/dachang-$(date +%Y%m%d).tar.gz ~/dachang-daily/public/

# 可以添加到 cron 自动备份
0 0 * * * tar -czf ~/backup/dachang-$(date +\%Y\%m\%d).tar.gz ~/dachang-daily/public/
```

### 8.4 更新项目

```bash
cd ~/dachang-daily

# 备份当前版本
cp -r public/ public.backup/

# 上传新版本
# scp new-version.zip ...

# 解压更新（保留 public 和 .env）
# ...

# 重新安装依赖
./run.sh setup
```

---

## 📊 快速检查清单

部署完成后，检查以下项目：

| 检查项 | 命令 | 预期结果 |
|--------|------|----------|
| Python | `python3.11 --version` | 3.11.x |
| Nginx | `sudo systemctl status nginx` | active (running) |
| 站点访问 | `curl http://localhost` | HTML内容 |
| API测试 | `./run.sh test` | ✅ 连接成功 |
| 生成测试 | `./run.sh run --max-events 2` | ✅ 完成 |
| 定时器 | `sudo systemctl status dachang-daily.timer` | active |

---

## 🎉 完成！

你的大厂日报 v4 已部署到 Ubuntu 服务器。

**每日流程**:
- 9:00 - NewsBot 更新新闻
- 9:30 - 系统自动采集、过滤、生成
- 9:35 - 新报告已发布到网站

**访问地址**:
- 无域名: `http://你的服务器IP`
- 有域名: `https://your-domain.com`

如有问题，查看日志：
```bash
tail -f ~/dachang-daily/logs/*.log
```
