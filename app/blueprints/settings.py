import os
from pathlib import Path
from flask import Blueprint, jsonify, request
from app.services.data_manager import get_data, save_data

settings_bp = Blueprint('settings', __name__)

BG_SETTING_FILE = Path(__file__).parent.parent.parent / 'data' / 'BgAndPerson' / '背景设定.md'


@settings_bp.route('/api/settings', methods=['PUT'])
def update_settings():
    data = get_data()
    req = request.get_json()
    if 'world' in req:
        data['world_setting'] = req['world']
    if 'geography' in req:
        data['geography_setting'] = req['geography']
    save_data()
    return jsonify({'success': True})


@settings_bp.route('/api/custom-settings', methods=['GET'])
def get_custom_settings():
    return jsonify(get_data().get('custom_settings', []))


@settings_bp.route('/api/custom-settings', methods=['POST'])
def add_custom_setting():
    data = get_data()
    req = request.get_json()
    settings = data.setdefault('custom_settings', [])
    setting = {
        'id': max([s['id'] for s in settings], default=0) + 1,
        'title': req.get('title', '未命名设定'),
        'description': req.get('description', ''),
        'content': req.get('content', '')
    }
    settings.append(setting)
    save_data()
    return jsonify(setting), 201


@settings_bp.route('/api/custom-settings/<int:setting_id>', methods=['PUT'])
def update_custom_setting(setting_id):
    data = get_data()
    req = request.get_json()
    settings = data.setdefault('custom_settings', [])
    for s in settings:
        if s['id'] == setting_id:
            if 'title' in req:
                s['title'] = req['title']
            if 'description' in req:
                s['description'] = req['description']
            if 'content' in req:
                s['content'] = req['content']
            break
    save_data()
    return jsonify({'success': True})


@settings_bp.route('/api/background-setting', methods=['POST'])
def add_background_setting():
    req = request.get_json()
    title = req.get('title', '').strip()
    content = req.get('content', '').strip()
    level = req.get('level', 3)
    if not title:
        return jsonify({'error': '标题不能为空'}), 400

    md = f"\n---\n{'#' * level} {title}\n\n{content}\n"
    with open(BG_SETTING_FILE, 'a', encoding='utf-8') as f:
        f.write(md)
    return jsonify({'success': True})


@settings_bp.route('/api/custom-settings/<int:setting_id>', methods=['DELETE'])
def delete_custom_setting(setting_id):
    data = get_data()
    settings = data.setdefault('custom_settings', [])
    data['custom_settings'] = [s for s in settings if s['id'] != setting_id]
    save_data()
    return jsonify({'success': True})
