# WriterAgent — 小说创作辅助工具

一款面向网络小说作者的 Web 辅助创作工具，支持结构化世界观管理、AI 辅助写作、卡片式设定编辑。

## 功能

- **写作工作台** — 提供 AI 续写、润色、灵感建议、深度扩写
- **世界观管理** — 背景设定、人物设定、脉络发展的卡片式编辑器（支持属性卡片增删改排）
- **AI 深度对比** — 对子卡内容进行 AI 扩写后，双栏对比（原文 vs AI 生成），自主选择保留
- **侧栏统计** — 字数、创作天数、粉丝数、读者数手动编辑
- **多模型切换** — 支持 Zenmux（GLM-4.7 Flash）和 DeepSeek 双模型(如有自己可用的模型也可加上，记得修改代码即可)
- **写作风格** — 内置多种写作风格模板（对话流向、快节奏、正剧深沉等）

## 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/your-username/WriterAgent.git
cd WriterAgent

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
#    复制下方内容到 .env 文件（至少配置一个提供者的 API Key）
echo ANTHROPIC_API_KEY=your_key_here >> .env
echo ANTHROPIC_BASE_URL=https://zenmux.ai/api/anthropic >> .env
echo ANTHROPIC_MODEL_NAME=z-ai/glm-4.7-flash-free >> .env

# 4. 启动
python run.py
```

打开 http://127.0.0.1:5000 即可使用。

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `ANTHROPIC_API_KEY` | Zenmux/GLM 的 API Key | — |
| `ANTHROPIC_BASE_URL` | Zenmux 接口地址 | `https://zenmux.ai/api/anthropic` |
| `ANTHROPIC_MODEL_NAME` | GLM 模型名 | `z-ai/glm-4.7-flash-free` |
| `DEEPSEEK_API_KEY` | DeepSeek 的 API Key | — |
| `DEEPSEEK_BASE_URL` | DeepSeek 接口地址 | `https://api.deepseek.com/anthropic` |
| `DEEPSEEK_MODEL_NAME` | DeepSeek 模型名 | `deepseek-v4-flash` |

> API Key 填入 `.env` 即可，应用启动时自动加载。至少配置一个提供者。

## 项目结构

```
WriterAgent/
├── app/
│   ├── __init__.py          # Flask 应用入口，路由注册
│   ├── blueprints/
│   │   ├── chapters.py      # 章节 CRUD API
│   │   ├── parsed_data.py   # 卡片/子卡/属性 CRUD API
│   │   ├── settings.py      # 世界观/地理设定 API
│   │   └── writer.py        # AI 写作相关 API
│   └── services/
│       ├── bg_settings.py   # 卡片数据模型 & .md 文件同步
│       ├── data_manager.py  # novel_data.json 读写
│       ├── llm_provider.py  # LLM 提供者配置
│       ├── markdown_parser.py # 卡片 ↔ Markdown 互转
│       ├── prompts.py       # AI 提示词构建
│       ├── rag.py           # RAG 检索增强
│       └── skill_manager.py # 写作风格管理
├── app/skills/              # 写作风格模板（.md）
├── data/
│   ├── novel_data.json      # 数据库（章节/设定/卡片）
│   ├── BgAndPerson/         # .md 文件（自动同步）
│   └── novelList/           # 章节导出文件
├── templates/
│   ├── index.html           # 主页面（卡片编辑 + 设定）
│   └── writer.html          # AI 写作页面
├── .gitignore
├── requirements.txt
├── run.py                   # 启动入口
└── start.bat                # Windows 一键启动
```

## 数据存储

应用使用 `data/novel_data.json` 作为主数据库，卡片数据同时同步到 `data/BgAndPerson/` 下的 `.md` 文件，方便直接阅读和导入其他工具。

## 技术栈

- **后端** — Flask (Python)
- **前端** — Tailwind CSS + JavaScript
- **AI** — Anthropic SDK（兼容 Zenmux / DeepSeek 接口）
- **RAG** — jieba 分词 + TF-IDF 向量检索
