# 🏢 大厂日报 v4 - GitHub 部署指南

> 通过 GitHub 仓库部署到 Ubuntu 服务器 / GitHub Pages

---

## 🎯 部署方式选择

| 方式 | 说明 | 适合场景 |
|------|------|----------|
| **自有服务器** | 克隆到服务器 + Cron 定时 | 完全控制，可生成图片 |
| **GitHub Actions** | 自动运行 + GitHub Pages | 零成本，无需服务器 |

---

## 方式一：部署到自有服务器

### 1️⃣ 克隆仓库

```bash
ssh user@your-server
cd ~
git clone https://github.com/你的用户名/dachang-daily.git
cd dachang-daily
chmod +x run.sh scripts/*.sh
```

### 2️⃣ 安装配置

```bash
./run.sh setup

# 配置 API Key
nano .env
```

```env
GOOGLE_API_KEY=你的API密钥
```

### 3️⃣ 测试运行

```bash
./run.sh test
./run.sh run --max-events 3
```

### 4️⃣ 配置 Nginx + 定时任务

详见 [Ubuntu 部署教程](UBUNTU_DEPLOY.md)

---

## 方式二：GitHub Actions 自动化（零成本）

### 1️⃣ Fork/上传仓库

将代码上传到你的 GitHub 仓库

### 2️⃣ 配置 Secrets

在仓库 Settings → Secrets and variables → Actions 添加：

| Name | Value |
|------|-------|
| `GOOGLE_API_KEY` | 你的 Gemini API Key |

### 3️⃣ 启用 GitHub Pages

Settings → Pages → Source 选择 **GitHub Actions**

### 4️⃣ 手动触发测试

Actions → Daily Generate → Run workflow

### 5️⃣ 自动运行

每天北京时间 9:30 自动：
1. 采集新闻
2. 生成内容
3. 提交到仓库
4. 部署到 GitHub Pages

访问：`https://你的用户名.github.io/dachang-daily/`

---

## 🔄 更新部署

当仓库有更新时：

```bash
cd ~/dachang-daily

# 拉取最新代码
git pull origin main

# 如果依赖有变化
./run.sh setup

# 测试
./run.sh test
```

---

## 📁 上传到 GitHub

### 首次上传

```bash
# 在本地项目目录
cd dachang-daily-v4

# 初始化 Git
git init
git add .
git commit -m "Initial commit: 大厂日报 v4"

# 创建 GitHub 仓库后
git remote add origin https://github.com/你的用户名/dachang-daily.git
git branch -M main
git push -u origin main
```

### 注意事项

⚠️ **不要上传的文件**（已在 .gitignore 中配置）：
- `.env` - 包含 API Key
- `logs/` - 日志文件
- `venv/` - 虚拟环境
- `__pycache__/` - Python 缓存

---

## 🏗️ 项目结构

```
dachang-daily/
├── .env.example      # 环境变量模板 ✅ 上传
├── .env              # 实际配置 ❌ 不上传
├── .gitignore        # Git 忽略规则
├── config/           # 配置文件
├── src/              # 源代码
├── public/           # 前端静态文件
├── scripts/          # 运维脚本
├── docs/             # 文档
├── run.sh            # 启动脚本
├── requirements.txt  # Python 依赖
└── README.md
```

---

## 🔧 服务器环境要求

```bash
# 安装 Python 3.11
sudo apt update
sudo apt install software-properties-common -y
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt install python3.11 python3.11-venv -y

# 安装 Nginx
sudo apt install nginx -y

# 安装 Git
sudo apt install git -y
```

---

## 🔐 安全建议

1. **API Key 管理**
   - 不要将 `.env` 提交到 GitHub
   - 服务器上单独创建 `.env` 文件
   - 考虑使用 GitHub Secrets + Actions

2. **服务器安全**
   - 使用 SSH 密钥登录
   - 配置防火墙 (ufw)
   - 启用 SSL (Let's Encrypt)

3. **定期备份**
   ```bash
   # 添加到 crontab
   0 0 * * * ~/dachang-daily/scripts/backup.sh
   ```

---

## 📊 监控

```bash
# 检查今日是否生成
./scripts/health-check.sh

# 查看最近日志
tail -f logs/*.log

# 查看定时任务状态
sudo systemctl status cron
```

---

## 🎉 完成！

部署成功后：

- 访问 `http://your-domain.com` 查看站点
- 每天 9:30 自动生成新报告
- 使用 `git pull` 更新代码

如有问题，查看日志：
```bash
tail -100 ~/dachang-daily/logs/cron.log
```
