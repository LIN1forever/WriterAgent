from flask import Blueprint, jsonify, request
from app.services.data_manager import get_data, save_data

chapters_bp = Blueprint('chapters', __name__)


@chapters_bp.route('/api/chapters', methods=['GET'])
def list_chapters():
    return jsonify(get_data().get('chapters', []))


@chapters_bp.route('/api/chapters', methods=['POST'])
def add_chapter():
    data = get_data()
    req = request.get_json()
    chapters = data.setdefault('chapters', [])
    chapter = {
        'id': max([c['id'] for c in chapters], default=0) + 1,
        'title': req.get('title', ''),
        'content': req.get('content', '')
    }
    chapters.append(chapter)
    save_data()
    return jsonify(chapter), 201


@chapters_bp.route('/api/chapters/<int:chapter_id>', methods=['DELETE'])
def delete_chapter(chapter_id):
    data = get_data()
    chapters = data.setdefault('chapters', [])
    data['chapters'] = [c for c in chapters if c['id'] != chapter_id]
    save_data()
    return jsonify({'success': True})


@chapters_bp.route('/api/chapters/<int:chapter_id>', methods=['PUT'])
def update_chapter(chapter_id):
    data = get_data()
    req = request.get_json()
    chapters = data.setdefault('chapters', [])
    for c in chapters:
        if c['id'] == chapter_id:
            if 'title' in req:
                c['title'] = req['title']
            if 'content' in req:
                c['content'] = req['content']
            break
    save_data()
    return jsonify({'success': True})
