import os
from pathlib import Path
from app.services.data_manager import get_data, save_data
from app.services.markdown_parser import (
    parse_markdown_cards,
    _assign_ids,
    cards_to_markdown
)

# Markdown 文件存储目录
BG_DIR = Path(__file__).parent.parent.parent / 'data' / 'BgAndPerson'

# 模板内容：首次启动时自动为空目录创建 Markdown 文件
MD_TEMPLATES = {
    '背景设定.md': '# 背景设定\n\n## 示例分类\n### 示例细节\n- **示例属性**：示例值\n',
    '脉络发展.md': '# 脉络发展\n\n## 示例篇\n### 示例事件\n- **事件概要**：未定义\n',
    '人物设定.md': '# 人物设定\n\n## 示例角色\n### 示例时期\n- **姓名**：未定义\n- **性格**：未定义\n- **境界**：未定义\n',
    '故事发展.md': '# 故事发展\n\n（此处将自动记录 AI 生成的故事发展历史）\n',
}


def _get_next_id(prefix, existing_ids):
    """根据已有 ID 列表计算出下一个可用的序号"""
    max_n = -1
    for eid in existing_ids:
        if eid.startswith(prefix):
            try:
                n = int(eid.rsplit('_', 1)[-1])
                if n > max_n:
                    max_n = n
            except ValueError:
                pass
    return max_n + 1


def _ensure_md_file(filename):
    """确保 Markdown 文件存在，不存在则自动创建模板"""
    path = BG_DIR / filename
    if not path.exists():
        BG_DIR.mkdir(parents=True, exist_ok=True)
        template = MD_TEMPLATES.get(filename, '')
        path.write_text(template, encoding='utf-8')
    return str(path)


def load_background_cards():
    """加载背景设定卡片：实时解析 背景设定.md（文件不存在时自动创建）"""
    filepath = _ensure_md_file('背景设定.md')
    cards = parse_markdown_cards(filepath)
    cards = _assign_ids(cards, 'bg')
    return cards


def load_story_cards():
    """加载脉络发展卡片：实时解析 脉络发展.md（文件不存在时自动创建）"""
    filepath = _ensure_md_file('脉络发展.md')
    cards = parse_markdown_cards(filepath)
    cards = _assign_ids(cards, 'st')
    return cards


def load_character_cards():
    """加载角色设定卡片：实时解析 人物设定.md（文件不存在时自动创建）"""
    filepath = _ensure_md_file('人物设定.md')
    cards = parse_markdown_cards(filepath)
    cards = _assign_ids(cards, 'ch')
    return cards


def add_card(cards, title, prefix='bg'):
    """新增一张卡片（H2 级别）"""
    card_ids = [c['id'] for c in cards]
    new_id = f'{prefix}_card_{_get_next_id(f"{prefix}_card", card_ids)}'
    card = {'id': new_id, 'title': title, 'children': []}
    cards.append(card)
    return card


def update_card(cards, card_id, title):
    """更新卡片标题"""
    for card in cards:
        if card['id'] == card_id:
            card['title'] = title
            return True
    return False


def delete_card(cards, card_id):
    """删除一张卡片及其所有子卡"""
    for i, card in enumerate(cards):
        if card['id'] == card_id:
            cards.pop(i)
            return True
    return False


def add_subcard(cards, card_id, sub_title):
    """在指定卡片下新增一个子卡（H3 级别）"""
    for card in cards:
        if card['id'] == card_id:
            sub_ids = [s['id'] for s in card.get('children', [])]
            prefix = card_id.rsplit('_', 1)[0] + '_sub'
            new_id = f'{prefix}_{_get_next_id(prefix, sub_ids)}'
            sub = {'id': new_id, 'sub_title': sub_title, 'properties': []}
            card.setdefault('children', []).append(sub)
            return sub
    return None


def update_subcard(cards, sub_id, sub_title):
    """更新子卡标题"""
    for card in cards:
        for sub in card.get('children', []):
            if sub['id'] == sub_id:
                sub['sub_title'] = sub_title
                return True
    return False


def delete_subcard(cards, sub_id):
    """删除子卡及其所有属性"""
    for card in cards:
        card['children'] = [s for s in card.get('children', []) if s['id'] != sub_id]
    return True


def add_property(cards, sub_id, prop_key, prop_value):
    """在指定子卡下新增一个属性"""
    for card in cards:
        for sub in card.get('children', []):
            if sub['id'] == sub_id:
                prop_ids = [p['id'] for p in sub.get('properties', [])]
                prefix = sub_id.rsplit('_', 1)[0] + '_prop'
                new_id = f'{prefix}_{_get_next_id(prefix, prop_ids)}'
                prop = {'id': new_id, 'key': prop_key, 'value': prop_value, 'type': 'pair' if prop_key else 'item'}
                sub.setdefault('properties', []).append(prop)
                return prop
    return None


def update_property(cards, prop_id, prop_key, prop_value):
    """更新属性的 key 和 value"""
    for card in cards:
        for sub in card.get('children', []):
            for prop in sub.get('properties', []):
                if prop['id'] == prop_id:
                    prop['key'] = prop_key
                    prop['value'] = prop_value
                    return True
    return False


def delete_property(cards, prop_id):
    """删除指定属性"""
    for card in cards:
        for sub in card.get('children', []):
            sub['properties'] = [p for p in sub.get('properties', []) if p['id'] != prop_id]
    return True


def replace_subcard_content(cards, sub_id, sub_title, properties):
    """批量替换子卡的全部内容（标题 + 所有属性）"""
    for card in cards:
        for sub in card.get('children', []):
            if sub['id'] == sub_id:
                sub['sub_title'] = sub_title
                sub['properties'] = properties
                return True
    return False


FILE_MAP = {
    'bg': ('_parsed_bg', '背景设定.md'),
    'ch': ('_parsed_char', '人物设定.md'),
    'st': ('_parsed_story', '脉络发展.md')
}


def sync_cards_to_markdown(data_type):
    """将内存中的卡片数据同步回对应的 Markdown 文件

    CRUD 每次保存后自动调用，保证文件与数据一致
    """
    if data_type not in FILE_MAP:
        return
    key, filename = FILE_MAP[data_type]
    data = get_data()
    cards = data.get(key)
    if cards is None:
        return
    filepath = BG_DIR / filename
    md_content = cards_to_markdown(cards)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(md_content)
