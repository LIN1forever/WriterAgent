import re
from pathlib import Path


def _extract_props_from_lines(lines):
    """从子卡的纯文本行中解析出属性列表（pair、heading、item 等）"""
    props = []
    current = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            # 空行：保留给当前属性的换行
            if current:
                current['value'] += '\n'
            continue

        if stripped.startswith('### '):
            continue

        if stripped.startswith('- '):
            # 遇到新的列表项，先把之前的属性存起来
            if current and current['key'] != '':
                current['value'] = current['value'].strip()
            if current and (current['value'].strip() or current.get('type') != 'heading'):
                props.append(current)
            text = stripped[2:]
            # 尝试匹配 **key**：value 格式
            m = re.match(r'\*\*(.+?)\*\*[：:]?\s*(.*)', text)
            key = m.group(1).strip() if m else ''
            val = m.group(2).strip() if m else text
            current = {'key': key, 'value': val, 'type': 'pair' if key else 'item'}

        elif stripped.startswith('####') or stripped.startswith('#####'):
            # heading 类型：#### 标题
            if current:
                current['value'] = current['value'].strip()
                if current['value'] or current.get('type') in ('heading', 'pair', 'item'):
                    props.append(current)
            heading = stripped.lstrip('#').strip()
            current = {'key': heading, 'value': '', 'type': 'heading'}

        else:
            # 检测独立粗体行（如 **聚气**），视为 heading
            bold_match = re.match(r'^\*\*(.+?)\*\*\s*$', stripped)
            if bold_match:
                if current:
                    current['value'] = current['value'].strip()
                    if current['value'] or current.get('type') in ('heading', 'pair', 'item'):
                        props.append(current)
                heading = bold_match.group(1).strip()
                current = {'key': heading, 'value': '', 'type': 'heading'}
            elif current is None:
                current = {'key': '', 'value': stripped, 'type': 'text'}
            else:
                current['value'] += '\n' + stripped

    if current:
        current['value'] = current['value'].strip()
        if current['value'] or current.get('type') in ('heading', 'pair', 'item'):
            props.append(current)

    return props


def parse_markdown_cards(filepath):
    """解析 Markdown 文件，返回卡片列表
    
    格式：## 标题 = 卡片，### 副标题 = 子卡，- **key**：value = 属性
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    cards = []
    current_card = None
    current_sub = None
    sub_lines = []

    def flush_sub():
        nonlocal current_sub, sub_lines
        if current_sub is not None and sub_lines:
            current_sub['properties'] = _extract_props_from_lines(sub_lines)

    def flush_card():
        nonlocal current_card
        if current_card is not None:
            cards.append(current_card)

    for line in lines:
        stripped = line.rstrip()
        if stripped.startswith('## ') and not stripped.startswith('### '):
            # 遇到新的卡片（##），把前一个卡片收尾
            flush_sub()
            if current_sub and sub_lines and current_card:
                current_card.setdefault('children', []).append(current_sub)
            flush_card()
            current_card = {'title': stripped.replace('## ', '').strip(), 'children': []}
            current_sub = None
            sub_lines = []
        elif stripped.startswith('### ') and current_card is not None:
            # 遇到新的子卡（###），把前一个子卡收尾
            flush_sub()
            if current_sub and sub_lines:
                current_card['children'].append(current_sub)
            current_sub = {'sub_title': stripped.replace('### ', '').strip(), 'properties': []}
            sub_lines = []
        elif current_sub is not None:
            # 子卡内的内容行，暂存起来等待解析
            sub_lines.append(stripped)

    flush_sub()
    if current_sub and sub_lines and current_card:
        current_card['children'].append(current_sub)
    flush_card()

    return cards


def _assign_ids(cards, prefix):
    """为所有卡片、子卡、属性分配唯一 ID（按序递增）"""
    card_id = 0
    sub_id = 0
    prop_id = 0
    for card in cards:
        card['id'] = f'{prefix}_card_{card_id}'
        card_id += 1
        for sub in card.get('children', []):
            sub['id'] = f'{prefix}_sub_{sub_id}'
            sub_id += 1
            for prop in sub.get('properties', []):
                prop['id'] = f'{prefix}_prop_{prop_id}'
                prop_id += 1
    return cards


def cards_to_markdown(cards):
    """将卡片数据序列化为 Markdown 字符串

    与 parse_markdown_cards 互为逆操作，保证 round-trip 一致性
    """
    lines = []
    for card_idx, card in enumerate(cards):
        if card_idx > 0:
            lines.append('')
        lines.append(f'## {card["title"]}')
        lines.append('')
        children = card.get('children', [])
        for sub_idx, sub in enumerate(children):
            if sub_idx > 0:
                lines.append('')
            lines.append(f'### {sub["sub_title"]}')
            for prop in sub.get('properties', []):
                ptype = prop.get('type', '')
                key = prop.get('key', '')
                value = prop.get('value', '')
                if ptype == 'heading':
                    lines.append(f'#### {key}')
                    if value:
                        for v in value.split('\n'):
                            lines.append(v)
                elif key:
                    parts = value.split('\n')
                    lines.append(f'- **{key}**：{parts[0]}')
                    for v in parts[1:]:
                        if v:
                            lines.append(f'  {v}')
                else:
                    full = value.split('\n')
                    lines.append(f'- {full[0]}')
                    for v in full[1:]:
                        if v:
                            lines.append(f'  {v}')
    return '\n'.join(lines) + '\n'
