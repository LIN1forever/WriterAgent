import os
import re
from pathlib import Path
from typing import Optional

SKILLS_DIR = Path(__file__).parent.parent / 'skills'


def _load_skill_files():
    """Scan skills/ dir, return (primary_skills, style_presets)."""
    primary = []
    styles = []
    if not SKILLS_DIR.exists():
        return primary, styles
    for fp in sorted(SKILLS_DIR.iterdir()):
        if not fp.name.endswith('.md'):
            continue
        content = fp.read_text(encoding='utf-8').strip()
        title, _, body = content.partition('\n')
        title = title.lstrip('#').strip()
        # Determine description: first non-empty line after title
        desc = ''
        for line in body.strip().split('\n'):
            line = line.strip()
            if line and not line.startswith('#'):
                desc = line
                break
        entry = {
            'id': fp.stem,
            'title': title or fp.stem,
            'description': desc,
            'content': content,
        }
        if fp.stem.startswith('style-'):
            styles.append(entry)
        else:
            primary.append(entry)
    return primary, styles


def list_skills():
    pri, _ = _load_skill_files()
    return pri


def list_styles():
    _, sty = _load_skill_files()
    return sty


def get_skill_by_id(skill_id: str) -> Optional[dict]:
    for s in list_skills():
        if s['id'] == skill_id:
            return s
    return None


def get_style_by_id(style_id: str) -> Optional[dict]:
    for s in list_styles():
        if s['id'] == style_id:
            return s
    return None


def build_combined_prompt(skill_ids: list[str] = None, style_id: str = None) -> str:
    parts = []
    if skill_ids:
        for sid in (skill_ids or []):
            sk = get_skill_by_id(sid)
            if sk:
                parts.append(sk['content'])
    if style_id:
        st = get_style_by_id(style_id)
        if st:
            parts.append(st['content'])
    if not parts:
        return ''
    return '\n\n---\n'.join(parts)


def build_world_context() -> str:
    """Build a shared world context from sidebar + novel_data.json."""
    from app.services.data_manager import get_data
    d = get_data()
    parts = []
    side = d.get('sidebar', {})
    if side.get('title'):
        parts.append(f'【小说名称】{side["title"]}')
    if side.get('author'):
        parts.append(f'【作者】{side["author"]}')
    if side.get('description'):
        parts.append(f'【简介】{side["description"]}')
    if d.get('world_setting'):
        parts.append(f'【世界观设定】\n{d["world_setting"]}')
    if d.get('geography_setting'):
        parts.append(f'【地理设定】\n{d["geography_setting"]}')
    chars = d.get('characters', {})
    if chars:
        char_lines = []
        for cid, c in chars.items():
            line = f'- {c.get("name","?")}（{c.get("age","?")}）：{c.get("personality","?")} | 修为：{c.get("realm","?")} | {c.get("ability","?")} | {c.get("background","?")}'
            char_lines.append(line)
        parts.append(f'【角色设定】\n' + '\n'.join(char_lines))
    return '\n\n'.join(parts) if parts else '暂无作品设定'
