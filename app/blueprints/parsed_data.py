from flask import Blueprint, jsonify, request
from app.services.data_manager import get_data, save_data
from app.services.bg_settings import add_card, add_subcard, update_subcard, delete_subcard, add_property, update_property, delete_property, update_card, delete_card, replace_subcard_content, sync_cards_to_markdown

# 通用 CRUD API 蓝图，支持 bg（背景）、ch（角色）、st（脉络）三种类型
parsed_bp = Blueprint('parsed', __name__)

# 类型 → 内存数据 key 的映射
DATA_KEY_MAP = {
    'bg': '_parsed_bg',
    'ch': '_parsed_char',
    'st': '_parsed_story'
}


def _get_cards(data_type):
    """获取指定类型的卡片列表
    
    优先使用内存缓存（避免 _assign_ids 导致的 ID 漂移），
    缓存不存在时再从 markdown 文件实时解析
    """
    key = DATA_KEY_MAP.get(data_type)
    if key and key in get_data():
        return get_data()[key]
    from app.services.bg_settings import load_story_cards, load_character_cards, load_background_cards
    loaders = {'st': load_story_cards, 'ch': load_character_cards, 'bg': load_background_cards}
    loader = loaders.get(data_type)
    if loader:
        cards = loader()
        if key:
            get_data()[key] = cards
        return cards
    return []


def _save_cards(data_type, cards):
    """保存卡片数据到 markdown 文件"""
    key = DATA_KEY_MAP.get(data_type, '_parsed_bg')
    get_data()[key] = cards
    save_data()
    sync_cards_to_markdown(data_type)


@parsed_bp.route('/api/parsed/<data_type>/cards', methods=['POST'])
def api_add_card(data_type):
    """新增一张卡片（H2 标题）"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    req = request.get_json() or {}
    title = req.get('title', '').strip()
    if not title:
        return jsonify({'error': 'title required'}), 400
    cards = _get_cards(data_type)
    card = add_card(cards, title, prefix=data_type)
    _save_cards(data_type, cards)
    return jsonify(card), 201


@parsed_bp.route('/api/parsed/<data_type>/cards/<card_id>', methods=['PUT', 'DELETE'])
def api_card(data_type, card_id):
    """更新或删除一张卡片"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    cards = _get_cards(data_type)

    if request.method == 'DELETE':
        ok = delete_card(cards, card_id)
        if not ok:
            return jsonify({'error': 'card not found'}), 404
        _save_cards(data_type, cards)
        return jsonify({'success': True})

    req = request.get_json() or {}
    title = req.get('title', '').strip()
    if not title:
        return jsonify({'error': 'title required'}), 400
    ok = update_card(cards, card_id, title)
    if not ok:
        return jsonify({'error': 'card not found'}), 404
    _save_cards(data_type, cards)
    return jsonify({'success': True})


@parsed_bp.route('/api/parsed/<data_type>/subcards', methods=['POST'])
def api_add_subcard(data_type):
    """在指定卡片下新增一个子卡（H3 标题）"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    req = request.get_json() or {}
    card_id = req.get('card_id')
    sub_title = req.get('sub_title', '').strip()
    if not card_id or not sub_title:
        return jsonify({'error': 'card_id and sub_title required'}), 400
    cards = _get_cards(data_type)
    sub = add_subcard(cards, card_id, sub_title)
    if not sub:
        return jsonify({'error': 'card not found'}), 404
    _save_cards(data_type, cards)
    return jsonify(sub), 201


@parsed_bp.route('/api/parsed/<data_type>/subcards/<sub_id>', methods=['PUT', 'DELETE'])
def api_subcard(data_type, sub_id):
    """更新或删除一个子卡"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    cards = _get_cards(data_type)

    if request.method == 'DELETE':
        delete_subcard(cards, sub_id)
        _save_cards(data_type, cards)
        return jsonify({'success': True})

    req = request.get_json() or {}
    sub_title = req.get('sub_title', '').strip()
    if not sub_title:
        return jsonify({'error': 'sub_title required'}), 400
    ok = update_subcard(cards, sub_id, sub_title)
    if not ok:
        return jsonify({'error': 'subcard not found'}), 404
    _save_cards(data_type, cards)
    return jsonify({'success': True})


@parsed_bp.route('/api/parsed/<data_type>/subcards/<sub_id>/bulk', methods=['PUT'])
def api_subcard_bulk(data_type, sub_id):
    """批量替换子卡内容（标题 + 所有属性），含 ID 重新分配"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    req = request.get_json() or {}
    sub_title = req.get('sub_title', '').strip()
    properties = req.get('properties', [])

    prefix_map = {'bg': 'bg', 'ch': 'ch', 'st': 'st'}
    pfx = prefix_map.get(data_type, 'bg')
    prop_counter = 0
    for p in properties:
        p['id'] = f'{pfx}_prop_{prop_counter}'
        p.setdefault('type', 'pair' if p.get('key') else 'item')
        prop_counter += 1

    cards = _get_cards(data_type)
    ok = replace_subcard_content(cards, sub_id, sub_title, properties)
    if not ok:
        return jsonify({'error': 'subcard not found'}), 404
    _save_cards(data_type, cards)
    return jsonify({'success': True})


@parsed_bp.route('/api/parsed/<data_type>/properties', methods=['POST'])
def api_add_property(data_type):
    """在指定子卡下新增一个属性（- **key**：value）"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    req = request.get_json() or {}
    sub_id = req.get('sub_id')
    prop_key = req.get('key', '')
    prop_value = req.get('value', '')
    if not sub_id:
        return jsonify({'error': 'sub_id required'}), 400
    cards = _get_cards(data_type)
    prop = add_property(cards, sub_id, prop_key, prop_value)
    if not prop:
        return jsonify({'error': 'subcard not found'}), 404
    _save_cards(data_type, cards)
    return jsonify(prop), 201


@parsed_bp.route('/api/parsed/<data_type>/properties/<prop_id>', methods=['PUT', 'DELETE'])
def api_property(data_type, prop_id):
    """更新或删除一个属性"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    cards = _get_cards(data_type)

    if request.method == 'DELETE':
        delete_property(cards, prop_id)
        _save_cards(data_type, cards)
        return jsonify({'success': True})

    req = request.get_json() or {}
    prop_key = req.get('key', '')
    prop_value = req.get('value', '')
    ok = update_property(cards, prop_id, prop_key, prop_value)
    if not ok:
        return jsonify({'error': 'property not found'}), 404
    _save_cards(data_type, cards)
    return jsonify({'success': True})


@parsed_bp.route('/api/parsed/<data_type>/reset', methods=['POST'])
def api_reset_parsed(data_type):
    """清除指定类型的内存缓存（调试用），下次访问自动重新解析 markdown"""
    if data_type not in DATA_KEY_MAP:
        return jsonify({'error': 'invalid type'}), 400
    key = DATA_KEY_MAP[data_type]
    if key in get_data():
        del get_data()[key]
        save_data()
    return jsonify({'success': True})


# ===== 侧边栏设置 API =====

@parsed_bp.route('/api/sidebar', methods=['GET'])
def api_get_sidebar():
    """获取侧边栏设置"""
    from app.services.data_manager import get_sidebar
    return jsonify(get_sidebar())


@parsed_bp.route('/api/sidebar', methods=['PUT'])
def api_update_sidebar():
    """更新侧边栏设置"""
    from app.services.data_manager import update_sidebar
    req = request.get_json() or {}
    allowed = {'title', 'subtitle', 'author', 'style', 'description', 'word_count', 'creation_days', 'fans', 'readers'}
    settings = {k: v for k, v in req.items() if k in allowed}
    if not settings:
        return jsonify({'error': 'no valid fields provided'}), 400
    update_sidebar(settings)
    return jsonify(settings)
