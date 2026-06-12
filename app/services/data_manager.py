import json
import os
from pathlib import Path

# 数据文件路径：项目根目录 /data/novel_data.json
DATA_FILE = Path(__file__).parent.parent.parent / 'data' / 'novel_data.json'

# 初始默认数据（首次启动时使用）
INITIAL_DATA = {
    "sidebar": {
        "title": "九天揽月",
        "subtitle": "Novel Management System",
        "author": "林辞修丶",
        "style": "玄幻·仙侠",
        "description": "身负神秘血脉的少年陆尘，在极北荒原意外获得上古神剑，从此踏上逆天修行之路。",
        "word_count": 0,
        "creation_days": 0,
        "fans": 0,
        "readers": 0
    },
    "chapters": [
        {"id": 1, "title": "第一卷：大荒初醒", "content": "陆尘在极北荒原发现断剑，击败追杀而来的陆家执法队，开启复仇之路。最终离开荒原，前往中州。"},
        {"id": 2, "title": "第二卷：潜龙入海", "content": "陆尘隐姓埋名加入二流宗门\u201c青云宗\u201d，在宗门大比中一鸣惊人，结识女主苏清雪。发现青云宗背后的圣地阴谋。"}
    ],
    "world_setting": "\u3010力量体系\u3011分为感灵\u3001铸体\u3001通幽\u3001化神\u3001破虚五大境界，每一境界分九重天。另有传说中的\u201c月华\u201d之力，为上古神族专属修炼体系。\n\n\u3010核心法则\u3011\n1. 能量守恒：天地灵气总量恒定，强者吸收越多，弱者修行越难。\n2. 禁忌之地：上古战场遗落的规则碎片形成绝地，蕴藏机遇与危险。\n3. 血脉觉醒：远古神族血脉可突破常规境界限制，获得特殊能力。\n4. 因果律：修为越高，越受天道因果约束，不得随意干涉凡尘。",
    "geography_setting": "\u3010中州神域\u3011大陆中心，灵气最浓郁之地。圣地、天机阁等顶级势力盘踞于此。\n\n\u3010极北荒原\u3011北部苦寒之地，灵气稀薄但隐含上古遗迹。陆尘的起点，埋藏神族古剑之地。\n\n\u3010东海归墟\u3011东部无尽海域中的神秘地带，传说为月华之力源头。有归墟秘境，每百年开启一次。\n\n\u3010西漠佛国\u3011西部沙漠中的佛修圣地，以苦修渡厄闻名。\n\n\u3010南疆万妖山\u3011南部十万大山，妖族领地，人妖共存。",
    "characters": {
        "lu_chen": {
            "name": "陆尘",
            "age": "18岁",
            "personality": "坚毅隐忍，重情重义，行事果决",
            "ability": "古剑残魂指导，掌握《九转玄功》",
            "realm": "通幽境中期",
            "background": "陆家庶子，幼年被欺凌，意外觉醒神秘血脉，获得古剑残魂认可。为寻母亲下落踏上修行之路。"
        },
        "shen_cangsheng": {
            "name": "沈苍生",
            "age": "25岁",
            "personality": "城府极深，心狠手辣，野心勃勃",
            "ability": "天机阁秘传《天机算》，精通阵法与推演",
            "realm": "通幽境巅峰",
            "background": "天机阁少阁主，表面温文尔雅，实则谋划颠覆圣地统治。与陆尘亦敌亦友。"
        },
        "jian_lao": {
            "name": "剑老",
            "age": "未知（上古残魂）",
            "personality": "亦正亦邪，幽默风趣，见识广博",
            "ability": "全盛时期为剑道至尊，可传授剑道心得",
            "realm": "未知（残魂状态）",
            "background": "上古时期剑道至尊，因遭暗算仅剩残魂寄居古剑之中。被陆尘意外唤醒，成为其导师与守护者。"
        }
    },
    "custom_settings": []
}

# 全局内存数据（首次导入时从文件加载，后续直接操作此变量）
the_data = json.loads(json.dumps(INITIAL_DATA))


def load_data():
    """从 novel_data.json 文件加载数据到内存"""
    global the_data
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                the_data = json.load(f)
        except Exception:
            pass


def save_data():
    """将内存数据持久化到 novel_data.json 文件"""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(the_data, f, ensure_ascii=False, indent=2)


def get_data():
    """获取内存数据对象的引用（直接操作此对象，无需回写）"""
    return the_data


def get_sidebar():
    """获取侧边栏设置，缺失字段自动补默认值"""
    sidebar = get_data().get('sidebar', {})
    defaults = INITIAL_DATA['sidebar']
    merged = {}
    for k in defaults:
        merged[k] = sidebar.get(k, defaults[k])
    return merged


def update_sidebar(settings):
    """更新侧边栏设置（合并模式，不传的字段保持不变）"""
    data = get_data()
    old = data.get('sidebar', {})
    merged = {**old, **settings}
    data['sidebar'] = merged
    save_data()


# 模块导入时自动加载已有数据文件
load_data()
