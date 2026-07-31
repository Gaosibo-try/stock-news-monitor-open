# Stock News Monitor

一个自动化股票研究流水线：从 Alpha Vantage 获取新闻和日线数据，进行相关新闻筛选、情绪与技术指标分析，生成 Markdown 报告，并可选推送到 Telegram。

> **免责声明：** 本项目仅用于学习、研究和信息展示，不构成投资、交易、税务或法律建议。数据可能延迟、不完整或错误。任何投资决定及其风险均由使用者自行承担。

## 功能

- 按自定义股票列表抓取最新新闻
- 过滤低相关度内容，分析类别、情绪和影响
- 计算 SMA、RSI 和 MACD 等技术指标
- 生成 A/B/C/D 关注优先级
- 输出 Markdown 日报
- 可选 Telegram 推送
- 支持本地运行和 GitHub Actions 定时运行

## 环境要求

- Python 3.11 或更高版本
- Alpha Vantage API Key
- Telegram Bot Token 和 Chat ID（仅推送时需要）

## 快速开始

```bash
git clone https://github.com/Gaosibo-try/stock-news-monitor-open.git
cd stock-news-monitor-open
python -m venv .venv
```

激活虚拟环境后安装依赖：

```bash
python -m pip install -r requirements.txt
```

复制示例配置：

```bash
cp .env.example .env
```

Windows PowerShell 可使用：

```powershell
Copy-Item .env.example .env
```

编辑 `.env`，至少填写：

```env
ALPHAVANTAGE_API_KEY=your_alpha_vantage_api_key
```

然后按需修改 `watchlist.yaml` 中的示例股票。

## 运行

完整运行并推送 Telegram：

```bash
python scripts/run_pipeline.py
```

首次测试建议启用 dry-run，生成报告但不发送 Telegram：

```bash
DRY_RUN=1 python scripts/run_pipeline.py
```

PowerShell：

```powershell
$env:DRY_RUN="1"; python scripts/run_pipeline.py
```

报告生成在 `reports/daily_report.md`。原始 API 响应和处理中间数据保存在 `data/`，这些运行产物默认不会提交到 Git。

## 分步运行

```bash
python scripts/fetch_news.py
python scripts/analysis_agent.py
python scripts/technical_agent.py
python scripts/decision_layer.py
python scripts/build_report.py
python scripts/notify_telegram.py
```

每个脚本缺少所需配置或前置数据时，都会给出可操作的错误提示。

## GitHub Actions

仓库包含 `.github/workflows/daily_stock_agent.yml`，默认在工作日日本时间 07:30 运行，也支持手动触发。

在仓库的 **Settings → Secrets and variables → Actions** 中添加：

- `ALPHAVANTAGE_API_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

如不希望发送 Telegram，可修改 workflow，将 `DRY_RUN` 设置为 `1`，并移除两个 Telegram secrets。

## 安全说明

- 不要提交 `.env`、Token、Cookie、数据库连接信息或真实运行日志。
- 如果凭据曾经被提交到任何 Git 历史，请立即在对应服务中撤销并重新生成；仅删除当前文件并不能清除历史。
- 请使用全新的空白 Public Repository 上传本项目，不要复制私人仓库的 `.git` 目录或旧提交历史。
- 公共仓库启用 GitHub secret scanning 后，仍应在发布前自行检查代码和图片。

## 项目结构

```text
.
├── .github/workflows/daily_stock_agent.yml
├── reports/
├── scripts/
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── requirements.txt
└── watchlist.yaml
```

## License

[MIT](LICENSE)

