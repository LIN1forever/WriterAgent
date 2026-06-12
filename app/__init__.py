from pathlib import Path
from flask import Flask, render_template, jsonify
from datetime import datetime
from dotenv import load_dotenv


def create_app():
    root = Path(__file__).parent.parent
    load_dotenv(root / '.env')

    app = Flask(__name__,
                template_folder=str(root / 'templates'),
                static_folder=str(root / 'static'))

    # 注册蓝图
    from app.blueprints.chapters import chapters_bp
    from app.blueprints.settings import settings_bp
    from app.blueprints.parsed_data import parsed_bp
    from app.blueprints.writer import writer_bp

    app.register_blueprint(chapters_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(parsed_bp)
    app.register_blueprint(writer_bp)

    from app.services.data_manager import get_data, get_sidebar
    from app.services.bg_settings import load_background_cards, load_character_cards, load_story_cards

    @app.route('/')
    def index():
        """首页：加载三个 tab 的卡片数据并渲染模板，同时同步缓存防止幽灵数据"""
        from app.services.bg_settings import _ensure_md_file
        _ensure_md_file('故事发展.md')
        bg_cards = load_background_cards()
        char_cards = load_character_cards()
        story_cards = load_story_cards()
        # 同步缓存：确保 API 使用的 _parsed_* 与页面渲染一致
        data = get_data()
        data['_parsed_bg'] = bg_cards
        data['_parsed_char'] = char_cards
        data['_parsed_story'] = story_cards
        sidebar = get_sidebar()
        return render_template('index.html', data=get_data(), bg_cards=bg_cards, char_cards=char_cards, story_cards=story_cards, sidebar=sidebar)

    @app.route('/writer')
    def writer_page():
        """创作页面"""
        return render_template('writer.html', data=get_data())

    @app.route('/api/sync-time', methods=['GET'])
    def get_sync_time():
        """返回当前同步时间（用于页面显示）"""
        return jsonify({'sync_time': datetime.now().strftime('%Y-%m-%d %H:%M')})

    @app.route('/api/debug/story')
    def debug_story():
        """调试接口：查看当前脉络发展数据"""
        cards = load_story_cards()
        return jsonify({'count': len(cards), 'cards': cards})

    return app
