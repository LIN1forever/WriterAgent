# NovelForge — AI 辅助小说创作系统

基于 Python + LangGraph + Flask 的多 Agent 小说创作辅助工具。

## 架构总览

```
浏览器 ──▶ Flask Web (web/app.py)
                │
                ├─ Dashboard (/)         文件浏览、统计、工作台
                ├─ 编辑器 (/view/*/*)     可视化树视图 + Markdown 双模式
                ├─ 写作页 (/write)        专注创作界面
                └─ API 层 ──▶ ManagerAgent ──▶ WorldBuildingAgent
                                                   ├─ PlotGenerationAgent
                                                   └─ NovelWritingAgent
                                                              │
                                                              ▼
                                                      data/*.md (文件存储)
```

## 目录结构

```
NovelAgentSystem/
├── web/                       # Flask 前端
│   ├── app.py                 # 路由与后端逻辑
│   ├── markdown_parser.py     # Markdown → 可视化树解析器
│   ├── templates/             # Jinja2 模板
│   │   ├── index.html         # 首页（侧栏 + Tab + 卡片 + 工作台）
│   │   ├── editor.html        # 编辑器（树视图 / Markdown 双模式）
│   │   └── writer.html        # 创作页（对话 + 输出预览）
│   └── static/
│       ├── css/               # 样式（style.css, editor.css, writer.css, tree.css）
│       └── js/
│           ├── main.js        # 首页逻辑（Tab 切换、弹窗、工作台、侧栏、toast）
│           └── chat.js        # 全局对话助手（localStorage 持久化）
│
├── agent/                     # AI Agent 后端
│   ├── LLMprovider.py         # 统一 LLM 接口（4 个 Tier）
│   ├── .env.example           # 模型配置模板（复制为 .env 并填入密钥）
│   ├── AgentNode/
│   │   ├── ManagerAgent/      # 总调度 Agent
│   │   │   ├── graph.py       # 分析→分发（2 节点）
│   │   │   ├── nodes.py       # analysis_node + dispatch_node
│   │   │   └── prompts/       # 意图解析提示词
│   │   ├── WorldBuildingAgent/ # 世界观生成（6 方向）
│   │   │   ├── graph.py       # 分析→创作→路由→呈现→修改
│   │   │   ├── nodes.py       # 世界观各节点逻辑
│   │   │   └── prompts/       # 6 方向生成提示词
│   │   ├── PlotGenerationAgent/ # 情节大纲生成
│   │   │   ├── graph.py       # 方向→分析→输出→修改
│   │   │   ├── nodes.py
│   │   │   └── prompts/
│   │   └── NovelWritingAgent/  # 小说章节写作
│   │       ├── graph.py       # 加载→写作→修改
│   │       ├── nodes.py       # load_node 读取 data/ 文件
│   │       └── prompts/
│   └── tools/                 # Markdown 文件 I/O 工具
│
├── data/                      # 用户创作数据（.gitignore，首次运行自动创建）
│   ├── world_building/        # 世界观设定 .md
│   ├── plot_outline/          # 情节梗概 .md
│   ├── chapters/              # 章节 .md
│   └── person/                # 人物设定 .md
│
├── requirements.txt
└── .gitignore
```

## 快速开始

### 前置要求

- Python 3.12+
- 至少一个 LLM API Key（推荐 DeepSeek）

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 LLM API

复制环境变量模板并填入密钥：

```bash
cp agent/.env.example agent/.env
```

编辑 `agent/.env`，至少需要配置 **HIGH** 层才能正常运行章节写作：

```ini
# .env 文件（已从 .env.example 复制）
# 至少配置 HIGH 层的 API Key

# LOW — 轻量模型（可选）
LLM_API_KEY_LOW=your_key_here
LLM_BASE_URL_LOW=https://api.zenmux.com/v1
LLM_MODEL_NAME_LOW=step-3.7-flash-free

# MID — 世界观、情节生成（可选）
LLM_API_KEY_MID=your_key_here
LLM_BASE_URL_MID=https://api.siliconflow.cn/v1
LLM_MODEL_NAME_MID=Qwen/Qwen2.5-7B-Instruct

# HIGH — 意图解析、章节写作（推荐 DeepSeek，强烈建议配置）
LLM_API_KEY_HIGH=sk-your_deepseek_key_here
LLM_BASE_URL_HIGH=https://api.deepseek.com/v1
LLM_MODEL_NAME_HIGH=deepseek-chat

# BEM — 嵌入模型（当前未使用）
LLM_API_KEY_BEM=your_key_here
LLM_BASE_URL_BEM=https://api.siliconflow.cn/v1
LLM_MODEL_NAME_BEM=BAAI/bge-m3
```

> ⚠️ **安全提醒**：`.env` 文件包含 API Key，已加入 `.gitignore`，不会提交到仓库。
> 在推送代码前，请确保没有通过 `git add --force` 意外添加了 `.env`。

### 3. 运行

```bash
python web/app.py
```

访问 `http://127.0.0.1:5000` 即可使用。

## 核心技术

### LLM 分层（4 Tier）

| Tier | 推荐模型 | 用途 | 是否需要配置 |
|------|---------|------|-------------|
| LOW | step-3.7-flash-free (zenmux) | 简单任务（速率受限） | 可选 |
| MID | Qwen2.5-7B-Instruct (SiliconFlow) | 世界观、情节生成 | 可选 |
| **HIGH** | **DeepSeek Chat** | **意图解析、章节写作** | **强烈建议** |
| BEM | bge-m3 | RAG 向量化（未启用） | 可选 |

### Agent 流程

1. **ManagerAgent** 接收用户输入 → HIGH-LLM 解析意图 → 分发到子 Agent
2. **WorldBuildingAgent** 分 6 个方向逐步构建世界观（地理/历史/势力/文化/超自然/科技）
3. **PlotGenerationAgent** 结合世界观生成情节大纲
4. **NovelWritingAgent** 读取世界观+情节，生成章节正文

### 前端特性

- **Dashboard**: 侧栏作品信息 + 四分类 Tab + 卡片网格 + 工作台
- **编辑器**: 可视化树视图（可编辑标题/段落/表格/列表）+ Markdown 双栏编辑
- **写作页**: 专注创作对话界面
- **全局对话助手**: 所有页面常驻，localStorage 持久化聊天记录
- **异步创作**: POST /api/chat_index 异步 + 轮询，不阻塞 UI

### 存储策略

零数据库，全部存为 Markdown 文件：
- `data/{world_building,plot_outline,chapters,person}/*.md`
- 前端即时编辑、保存
- 文件名自动从 H1 标题推断

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 首页仪表盘 |
| GET | `/api/project` | 获取作品信息 |
| POST | `/api/project` | 更新作品信息 |
| GET | `/api/files/<category>` | 获取分类文件列表（JSON） |
| GET | `/api/file/<category>/<filename>` | 读取文件内容（JSON） |
| PUT | `/api/file/<category>/<filename>` | 更新文件内容（JSON） |
| POST | `/api/new/<category>` | 新建空白文件 |
| POST | `/api/rename/<category>` | 重命名文件 |
| POST | `/api/delete/<category>/<filename>` | 删除文件 |
| DELETE | `/api/delete/<category>/<filename>` | 删除文件（REST） |
| POST | `/api/create` | AI 创作（异步+轮询） |
| POST | `/api/chat_index` | 首页对话助手（异步+轮询） |
| POST | `/api/chat` | 写作页创作（同步） |
| GET | `/api/task/<id>` | 轮询任务状态 |
| GET | `/view/<category>/<filename>` | 打开编辑器 |
| POST | `/save/<category>/<filename>` | 保存文件（表单） |
| GET | `/write` | 写作页 |

## .gitignore 说明

项目已配置完善的 `.gitignore`，以下内容不会被推送：

| 路径 | 原因 |
|------|------|
| `.venv/` | Python 虚拟环境 |
| `__pycache__/`, `*.pyc` | Python 编译缓存 |
| `.env` | LLM API Key 等敏感凭据 |
| `.idea/`, `.vscode/` | IDE 个人配置 |
| `.opencode/` | AI 助手个人配置 |
| `data/` | 用户创作数据（不通用） |
| `*.egg-info/`, `dist/`, `build/` | Python 打包产物 |
