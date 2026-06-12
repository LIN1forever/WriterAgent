import os
import glob
import re
from datetime import datetime
from pathlib import Path
from flask import Blueprint, jsonify, request
from anthropic import Anthropic
from app.services.prompts import build_write_prompt
from app.services.rag import RAGEngine
from app.services.skill_manager import list_skills, list_styles, build_combined_prompt, build_world_context

writer_bp = Blueprint('writer', __name__)

ROOT_DIR = Path(__file__).parent.parent.parent
BG_DIR = ROOT_DIR / 'data' / 'BgAndPerson'
NOVEL_DIR = ROOT_DIR / 'data' / 'novelList'
NOVEL_DIR.mkdir(exist_ok=True)


def _get_llm():
    from app.services.llm_provider import get_provider_config
    cfg = get_provider_config()
    return {
        'client': Anthropic(
            api_key=cfg['api_key'],
            base_url=cfg['base_url'],
        ),
        'model': cfg['model'],
    }


def _load_all_background():
    parts = []
    for fp in sorted(glob.glob(str(BG_DIR / '*'))):
        p = Path(fp)
        if not p.is_file():
            continue
        name = p.name
        if name == '故事发展.md':
            continue
        try:
            content = p.read_text(encoding='utf-8').strip()
            if content:
                parts.append(f'【{name}】\n{content}')
        except Exception:
            pass
    background = '\n\n'.join(parts)
    return background


def _load_recent_history(max_chapters=5):
    """读取故事发展.md，返回最近 max_chapters 章的内容"""
    from app.services.bg_settings import _ensure_md_file
    filepath = Path(_ensure_md_file('故事发展.md'))
    try:
        text = filepath.read_text(encoding='utf-8')
    except Exception:
        return ''
    # 按 ### 第N章 切分，取最后 max_chapters 段
    chapters = re.split(r'(?=^###\s+第\d+章)', text, flags=re.MULTILINE)
    # 过滤掉非章节部分（如开头的标题）
    chapters = [c.strip() for c in chapters if re.match(r'^###\s+第\d+章', c.strip())]
    selected = chapters[-max_chapters:]
    if not selected:
        return ''
    return '\n\n'.join(selected)


@writer_bp.route('/api/writer/providers', methods=['GET'])
def list_llm_providers():
    from app.services.llm_provider import list_providers, get_current_provider, get_provider_config
    current = get_current_provider()
    cfg = get_provider_config()
    return jsonify({
        'providers': dict(list_providers()),
        'current': current,
        'current_label': cfg['label'] if cfg else '',
    })


@writer_bp.route('/api/writer/provider', methods=['POST'])
def switch_llm_provider():
    from app.services.llm_provider import set_current_provider, get_provider_label
    req = request.get_json() or {}
    name = req.get('provider', '')
    if not set_current_provider(name):
        return jsonify({'error': '未知提供者'}), 400
    return jsonify({'current': name, 'label': get_provider_label(name)})


@writer_bp.route('/api/writer/generate', methods=['POST'])
def generate():
    req = request.get_json() or {}
    feedback = req.get('feedback', '').strip()
    original = req.get('original', '').strip()
    user_query = req.get('query', '').strip() or '请根据以上设定，创作下一章内容。'
    skill_ids = req.get('skills', [])
    style_id = req.get('style', '')

    rag = RAGEngine(str(BG_DIR))
    rag_context = rag.retrieve(user_query, top_k=6)
    if rag_context:
        print(f'[Web Writer] RAG retrieved: {len(rag_context)} chars')

    background = _load_all_background()

    if rag_context:
        merged_context = f'{rag_context}\n\n---\n\n## 完整背景设定（补充参考）\n\n{background}'
    else:
        merged_context = background

    history = _load_recent_history(5)

    # Build skill-based system prompt prefix
    skill_text = build_combined_prompt(skill_ids, style_id)
    system_prefix = ''
    if skill_text:
        system_prefix = f'## 创作风格指导\n\n{skill_text}\n\n---\n\n'

    if feedback and original:
        from app.services.prompts import build_revision_prompt
        base_msg = build_revision_prompt(
            original=original,
            feedback=feedback,
            context=merged_context,
            history=history,
        )
        user_msg = system_prefix + base_msg if system_prefix else base_msg
    else:
        base_msg = build_write_prompt(
            query=user_query,
            context=merged_context,
            history=history,
        )
        user_msg = system_prefix + base_msg if system_prefix else base_msg

    try:
        llm = _get_llm()
        response = llm['client'].messages.create(
            model=llm['model'],
            max_tokens=4096,
            temperature=0.8,
            messages=[{'role': 'user', 'content': user_msg}]
        )
        parts = []
        for block in response.content:
            if block.type == 'text':
                parts.append(block.text)
        content = ''.join(parts) if parts else ''
        title = ''
        m = re.search(r'^#{1,3}\s+(.+)', content, re.MULTILINE)
        if m:
            title = m.group(1).strip()
        return jsonify({'content': content, 'title': title})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@writer_bp.route('/api/writer/skills', methods=['GET'])
def list_all_skills():
    return jsonify({
        'skills': list_skills(),
        'styles': list_styles(),
    })


@writer_bp.route('/api/writer/polish', methods=['POST'])
def polish_world():
    """润色世界观概念"""
    req = request.get_json() or {}
    concept = req.get('concept', '').strip()
    skill_ids = req.get('skills', [])
    style_id = req.get('style', '')

    if not concept:
        return jsonify({'error': '请输入世界观概念'}), 400

    # Build system-level skill prompt
    skill_prompt = build_combined_prompt(skill_ids, style_id)
    # Build shared world context
    world_ctx = build_world_context()

    sys_parts = ['你是一位资深的小说世界观架构师，擅长帮作者润色和深化世界观设定。']
    if skill_prompt:
        sys_parts.append(skill_prompt)
    sys_prompt = '\n\n'.join(sys_parts)

    user_msg = f"""{sys_prompt}

【当前作品世界观上下文】
{world_ctx}

【需要润色的世界观概念】
{concept}

请完成以下任务：
1. **润色优化**：保持原概念的核心创意，优化表达，让设定更清晰、更有吸引力。
2. **深化扩展**：在原有概念基础上，补充合理的新维度（如力量体系、矛盾冲突、隐藏设定等）。
3. **一致性检查**：确保润色后的设定与「作品世界观上下文」不矛盾。如果有矛盾，明确指出来。

## 输出格式

## 润色后版本
（润色和扩展后的世界观设定文字）

## 补充建议
（1-3条进一步深化的建议）

## 一致性提示
（如果与现有设定有冲突，在此说明；若无冲突则写"与现有设定一致"）"""

    try:
        llm = _get_llm()
        response = llm['client'].messages.create(
            model=llm['model'],
            max_tokens=4096,
            temperature=0.7,
            messages=[{'role': 'user', 'content': user_msg}]
        )
        parts = []
        for block in response.content:
            if block.type == 'text':
                parts.append(block.text)
        content = ''.join(parts) if parts else ''
        return jsonify({'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@writer_bp.route('/api/writer/suggest', methods=['POST'])
def suggest():
    """AI 建议补充：分析已生成的内容，给出优化建议"""
    req = request.get_json() or {}
    content = req.get('content', '').strip()
    skill_ids = req.get('skills', [])
    style_id = req.get('style', '')

    if not content:
        return jsonify({'error': '请先生成内容'}), 400

    skill_prompt = build_combined_prompt(skill_ids, style_id)
    world_ctx = build_world_context()

    sys_parts = ['你是一位资深的小说编辑，擅长审读书稿并提出建设性意见。']
    if skill_prompt:
        sys_parts.append(skill_prompt)
    sys_prompt = '\n\n'.join(sys_parts)

    user_msg = f"""{sys_prompt}

【当前作品世界观上下文】
{world_ctx}

【待审阅的章节内容】
{content}

请作为专业编辑审阅以上章节，从以下维度给出建议：

## 节奏与结构
（评价章节节奏是否合理、结构是否完整）

## 人物一致性
（检查角色言行是否符合其设定，指出任何OOC之处）

## 情节合理性
（分析情节推进是否合理，是否有逻辑漏洞）

## 文笔与细节
（指出描写、对话、措辞方面可优化的地方）

## 亮点
（指出本章写得好的地方，鼓励作者继续保持）

每个维度控制在3-4句话以内，简洁具体，不要空泛。"""

    try:
        llm = _get_llm()
        response = llm['client'].messages.create(
            model=llm['model'],
            max_tokens=2048,
            temperature=0.5,
            messages=[{'role': 'user', 'content': user_msg}]
        )
        parts = []
        for block in response.content:
            if block.type == 'text':
                parts.append(block.text)
        return jsonify({'content': ''.join(parts) if parts else ''})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@writer_bp.route('/api/writer/deepen-card', methods=['POST'])
def deepen_card():
    """AI 深化子卡内容（用于卡片编辑弹窗）"""
    req = request.get_json() or {}
    content = req.get('content', '').strip()
    skills = req.get('skills', [])
    style = req.get('style', '')

    if not content:
        return jsonify({'error': '内容为空'}), 400

    skill_prompt = build_combined_prompt(skills, style)
    world_ctx = build_world_context()

    sys_parts = ['你是一位资深的小说世界观架构师，擅长深化和扩展世界观设定。']
    if skill_prompt:
        sys_parts.append(skill_prompt)
    sys_prompt = '\n\n'.join(sys_parts)

    user_msg = f"""{sys_prompt}

【当前作品世界观上下文】
{world_ctx}

【需要深化的设定内容】
{content}

请完成以下任务：
1. **深化扩展**：在原有设定的基础上，补充更多细节、层次和可能性，让设定更丰富
2. **保持核心**：保留原内容的核心创意和已有信息，不要删减
3. **格式一致**：输出使用与原内容相同的格式

## 输出格式
（直接输出深化后的完整内容，不要额外说明）
"""

    try:
        llm = _get_llm()
        response = llm['client'].messages.create(
            model=llm['model'],
            max_tokens=4096,
            temperature=0.7,
            messages=[{'role': 'user', 'content': user_msg}]
        )
        parts = []
        for block in response.content:
            if block.type == 'text':
                parts.append(block.text)
        return jsonify({'content': ''.join(parts) if parts else ''})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@writer_bp.route('/api/writer/save', methods=['POST'])
def save():
    req = request.get_json() or {}
    content = req.get('content', '').strip()
    if not content:
        return jsonify({'error': '内容为空'}), 400

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    file_name = f'novel_{timestamp}.md'
    file_path = NOVEL_DIR / file_name
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

    # 提取本章概要并追加到故事发展.md
    summary_section = ''
    m = re.search(r'##\s*本章概要\s*\n(.*?)(?:\n##\s|\Z)', content, re.DOTALL)
    if m:
        summary_section = m.group(1).strip()

    if summary_section:
        # 提取章节标题
        title_match = re.search(r'#\s*(.+?)\n', content)
        chapter_title = title_match.group(1).strip() if title_match else file_name

        # 计算章节编号
        story_path = BG_DIR / '故事发展.md'
        chapter_num = 0
        if story_path.exists():
            with open(story_path, 'r', encoding='utf-8') as f:
                story_content = f.read()
            existing = re.findall(r'^###\s+第(\d+)章', story_content, re.MULTILINE)
            if existing:
                chapter_num = max(int(n) for n in existing)
        chapter_num += 1

        entry = f'\n\n### 第{chapter_num}章：{chapter_title}\n\n{summary_section}'
        with open(story_path, 'a', encoding='utf-8') as f:
            f.write(entry)

    return jsonify({'path': str(file_path), 'filename': file_name})
