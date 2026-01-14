# 🏢 大厂日报 v4 - 完整版

> 中国互联网大厂资讯自动化系统 - 小红书风格内容矩阵

## 📡 数据源说明

| 来源 | 类型 | 作用 | 说明 |
|------|------|------|------|
| **NewsBot** | 📰 主信息源 | 提供新闻内容 | https://newsbot.justinyan.app 每天9:00更新 |
| **微博热搜** | 🔥 热度信号 | 加权排序参考 | 不提供新闻，仅用于判断哪些话题更热门 |
| **X/Twitter** | 🔥 热度信号 | 加权排序参考 | 不提供新闻，仅作为国际热度参考 |

**工作流程**:
```
NewsBot新闻 → 大厂白名单过滤 → 热搜信号加权排序 → Gemini内容生成 → 静态站点输出
```

## ✨ 核心特性

### 🎯 大厂白名单过滤
- 50+ 中国互联网大厂
- 中英文别名体系
- 高管人物追踪
- 话题关键词补齐

### 📡 多信号源聚合
- **NewsBot**: 事实层（每日9点更新）
- **微博热搜**: 热度信号
- **X/Twitter**: 国际视角
- 加权排序得出 Top N 事件

### 📦 事件级聚类去重
- 相似新闻自动聚合
- 多源引用可追溯
- Sources & References 结构化

### ✍️ 矩阵内容输出
- 多账号风格版本：
  - 🍉 八卦视角 (gossip)
  - 💼 求职视角 (job)
  - 📊 商业视角 (biz)
  - 📱 产品视角 (pm)
  - 🛠️ 工具视角 (toolkit)

### 🎨 AI封面图生成
- 使用 **Gemini 3 Pro Image Preview** (Nano Banana Pro) 生成封面图
- 统一的科技新闻风格配色
- 按公司/话题自适应视觉元素
- 深色背景 + 紫蓝渐变 (#667eea → #764ba2)

### 🤖 内容生成
- 使用 **Gemini 3 Flash Preview** 最新语言模型
- 多风格矩阵输出

### 📄 静态站点生成
- `/reports` 历史报告目录
- `/reports/[date]` 详情页
- `manifest.json` 索引
- 一键复制文案功能
- 可部署到 Vercel/Netlify/GitHub Pages

### 🔒 稳定SDK
- 使用 `google-genai` 新SDK
- 使用稳定版模型（非 exp/preview）

## 🚀 快速开始

### 方式一：GitHub 部署（推荐）

```bash
# 服务器上克隆
git clone https://github.com/你的用户名/dachang-daily.git
cd dachang-daily

# 安装
./run.sh setup

# 配置 API Key
nano .env
# GOOGLE_API_KEY=你的密钥

# 测试
./run.sh test

# 运行
./run.sh run
```

### 方式二：ZIP 包部署

```bash
# 解压
unzip dachang-daily-v4.zip -d dachang-daily
cd dachang-daily

# 安装
./run.sh setup

# 配置 API Key
nano .env

# 运行
./run.sh run
```

详细教程：
- [GitHub 部署指南](docs/GITHUB_DEPLOY.md)
- [Ubuntu 服务器部署](docs/UBUNTU_DEPLOY.md)

## 📁 项目结构

```
dachang-daily-v4/
├── config/
│   ├── whitelist.yaml    # 大厂白名单（公司+别名+人物）
│   └── personas.yaml     # 矩阵账号风格配置
├── src/
│   ├── collectors/       # 数据采集
│   │   ├── newsbot.py    # NewsBot采集
│   │   └── hot_signals.py# 热搜信号采集
│   ├── processors/       # 数据处理
│   │   ├── dachang_filter.py  # 大厂过滤
│   │   └── event_cluster.py   # 事件聚类
│   ├── generators/       # 内容生成
│   │   └── content.py    # Gemini生成器
│   ├── exporters/        # 输出导出
│   │   └── site.py       # 静态站点生成
│   └── main.py           # 主程序
├── public/               # 静态站点输出
│   ├── index.html        # 首页
│   ├── manifest.json     # 报告索引
│   └── reports/          # 日报目录
│       ├── index.html    # 报告列表
│       ├── 2026-01-13.html
│       └── 2026-01-13.json
├── logs/                 # 日志
├── run.sh               # 启动脚本
├── requirements.txt
└── README.md
```

## 📊 数据流

```
                    ┌─────────────────┐
                    │   NewsBot       │
                    │  (事实层)        │
                    └────────┬────────┘
                             │
    ┌──────────────┬─────────┴─────────┬──────────────┐
    │              │                   │              │
    ▼              ▼                   ▼              ▼
┌────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐
│微博热搜 │  │  抖音热搜   │  │  X/Twitter │  │   ...      │
│(热度)   │  │  (热度)     │  │   (热度)   │  │            │
└────┬───┘  └──────┬─────┘  └──────┬─────┘  └──────┬─────┘
     │             │               │               │
     └─────────────┴───────┬───────┴───────────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │   大厂白名单过滤     │
                │  (只保留大厂相关)    │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │   事件聚类去重       │
                │  + 热度加权排序      │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │   矩阵内容生成       │
                │  (多风格 × Gemini)   │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │   静态站点输出       │
                │  (HTML + JSON)       │
                └─────────────────────┘
```

## 🔧 命令参考

```bash
# 安装
./run.sh setup

# 运行（默认：最新日期，10个事件）
./run.sh run

# 指定日期
./run.sh run --date 2026-01-12

# 限制事件数
./run.sh run --max-events 5

# 跳过热搜
./run.sh run --skip-hot

# 测试API
./run.sh test

# 本地预览
./run.sh serve
```

## 💰 费用

| 项目 | 费用 |
|------|------|
| NewsBot 数据 | **免费** |
| 微博/X 热搜 | **免费** |
| Gemini API | **免费**（1500次/天） |
| 服务器（可选） | $5-10/月 |

## 📄 License

MIT

## 🙏 致谢

- [NewsBot AI科技日报](https://newsbot.justinyan.app) by Justin Yan
- Google Gemini API
