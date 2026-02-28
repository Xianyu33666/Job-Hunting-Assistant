# Job Hunting Assistant - 找工作小助手

帮助求职者全面了解目标企业，做出更明智的职业决策。

## 功能特性

- 🔍 **企业信息聚合**: 自动搜索并整合企业官网、招聘平台、社交媒体等多源信息
- 💰 **薪资福利分析**: 分析各岗位薪资范围、福利待遇、学历要求
- ⚠️ **风险评估**: 识别劳务纠纷、债务问题、负面舆情等风险信号
- 📊 **智能报告**: 基于AI生成结构化的企业调研报告，支持下载(PDF/Markdown/Word)
- 🌐 **多模型支持**: 支持OpenAI、Claude、DeepSeek、Qwen、本地Ollama等多种LLM
- 🤖 **AI浏览器**: 使用Browser-Use自动抓取招聘平台动态内容
- 📄 **文档解析**: 使用Docling和MarkItDown解析PDF、Word等文档
- 🔌 **MCP扩展**: 支持MCP协议，可连接各种外部工具和服务

## 技术栈

- **Backend**: Python + FastAPI
- **AI框架**: LangGraph (有状态Agent编排)
- **数据存储**: PostgreSQL + Redis + ChromaDB
- **搜索**: Tavily + Serper + Playwright
- **第三方集成**:
  - **MarkItDown** (Microsoft): 文档转换 PDF/Word/Excel → Markdown
  - **GPT-Researcher**: 深度企业调研和报告生成
  - **Browser-Use**: AI驱动的浏览器自动化
  - **Docling** (IBM): 高级文档解析和结构化提取
  - **MCP Servers**: 可扩展的工具生态系统

## 🚀 快速开始（5种部署方式）

### 方式一：Python 智能安装（推荐）
```bash
# 全自动安装配置，交互式引导
python setup.py    # 安装
python start.py    # 启动
```

### 方式二：无 Python 自动安装
```bash
# Linux/macOS - 自动下载安装 Python
chmod +x bootstrap.sh && ./bootstrap.sh

# Windows - 自动下载安装 Python
bootstrap.bat
```

### 方式三：Docker 部署（无需 Python）
```bash
# 一键部署，包含数据库和缓存
./deploy-without-python.sh
# 或
docker-compose up -d
```

### 方式四：独立可执行文件（最简单）
```bash
# 下载预编译版本，零依赖运行
wget [releases]/JobHuntingAssistant-v1.0-linux.zip
unzip JobHuntingAssistant-v1.0-linux.zip && ./start.sh
```

### 方式五：手动安装
```bash
# 1. 克隆项目
git clone https://github.com/yourusername/Job-Hunting-Assistant.git
cd Job-Hunting-Assistant

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的API密钥

# 5. 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 6. 访问API文档
open http://localhost:8000/docs
```

**📖 详细部署文档：**
- [快速开始指南](QUICKSTART.md) - 5分钟上手
- [详细部署文档](DEPLOY.md) - 完整部署说明
- [部署方案总览](DEPLOY_OVERVIEW.md) - 选择适合您的方案

**💡 没有 Python？** 没问题！使用方式二/三/四，无需 Python 环境也能部署。

### Docker部署

```bash
# 一键启动所有服务
docker-compose up -d
```

## 配置说明

### 必需配置

在 `.env` 文件中配置至少一个LLM提供商：

```env
# OpenAI (推荐)
OPENAI_API_KEY=your_openai_key

# 或 Anthropic Claude
ANTHROPIC_API_KEY=your_claude_key

# 或 DeepSeek (国内推荐)
DEEPSEEK_API_KEY=your_deepseek_key
```

### 搜索API配置 (可选但推荐)

```env
# Tavily AI搜索 (推荐)
TAVILY_API_KEY=your_tavily_key

# Serper Google搜索
SERPER_API_KEY=your_serper_key
```

## API使用示例

### 搜索企业信息

```bash
curl -X POST "http://localhost:8000/api/v1/company/search" \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "字节跳动",
    "include_news": true,
    "include_reviews": true,
    "include_risks": true
  }'
```

### 获取搜索结果

```bash
curl "http://localhost:8000/api/v1/company/search/{task_id}"
```

### 生成详细报告

```bash
curl -X POST "http://localhost:8000/api/v1/report/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "字节跳动",
    "focus_areas": ["salary", "work_life_balance", "growth"]
  }'
```

## 项目结构

```
job-hunting-assistant/
├── app/                    # 主应用目录
│   ├── api/               # API路由
│   ├── services/          # 业务服务
│   ├── agents/            # LangGraph Agents
│   ├── tools/             # 工具集
│   └── core/              # 核心配置
├── tests/                 # 测试用例
├── docker/                # Docker配置
├── docs/                  # 文档
└── scripts/               # 工具脚本
```

## 第三方集成详情

### MarkItDown (Microsoft)
文档格式转换工具，支持PDF、Word、Excel、PPT、图片等格式转换为Markdown。

```python
from app.integrations import markitdown_integration

# 转换PDF
result = markitdown_integration.convert_document("report.pdf")
print(result["content"])

# 生成PDF报告
markitdown_integration.convert_to_pdf(
    markdown_content="# 报告内容",
    output_path="output.pdf"
)
```

### GPT-Researcher
深度企业调研Agent，自动生成研究报告。

```python
from app.integrations import gpt_researcher_integration

# 深度调研企业
result = await gpt_researcher_integration.research_company(
    company_name="字节跳动",
    focus_areas=["薪资", "工作环境", "发展前景"]
)
print(result["report"])
```

### Browser-Use
AI驱动的浏览器自动化，可抓取招聘平台动态内容。

```python
from app.integrations import browser_use_integration

# 抓取BOSS直聘
result = await browser_use_integration.scrape_job_platform(
    company_name="字节跳动",
    platform="boss"
)
```

### Docling (IBM)
高级文档解析，支持复杂PDF结构、表格提取。

```python
from app.integrations import docling_integration

# 解析职位描述
result = docling_integration.parse_job_description("job_description.pdf")
print(result["data"]["raw_content"])
```

### MCP Servers
MCP (Model Context Protocol) 扩展模块，支持连接各种工具。

```python
from app.integrations.mcp_servers import mcp_manager, get_preset_server

# 连接Fetch服务器
config = get_preset_server("fetch")
await mcp_manager.connect_server(
    server_name="fetch",
    command=config["command"],
    args=config["args"]
)

# 调用工具获取网页
result = await mcp_manager.call_tool(
    server_name="fetch",
    tool_name="fetch_url",
    arguments={"url": "https://example.com"}
)
```

## 开发计划

- [x] 项目架构设计
- [x] Phase 1: 基础架构搭建
- [x] Phase 2: 第三方工具集成 (MarkItDown, GPT-Researcher, Browser-Use, Docling, MCP)
- [ ] Phase 3: 核心搜索功能增强
- [ ] Phase 4: 前端界面
- [ ] Phase 5: 高级分析和可视化

## 贡献指南

欢迎提交Issue和PR！

## 许可证

MIT License

## 免责声明

本项目仅整合公开网络信息，不对信息的准确性和完整性负责。使用者应自行判断信息可靠性。
