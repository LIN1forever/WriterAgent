import os

# 当前选中的 LLM 提供者（内存变量，默认为 'zenmux'）
_current_provider = 'zenmux'

PROVIDERS = {
    'zenmux': {
        'model': os.getenv('ANTHROPIC_MODEL_NAME', 'z-ai/glm-4.7-flash-free'),
        'api_key': os.getenv('ANTHROPIC_API_KEY', ''),
        'base_url': os.getenv('ANTHROPIC_BASE_URL', 'https://zenmux.ai/api/anthropic'),
        'label': 'GLM-4.7 Flash',
    },
    'deepseek': {
        'model': os.getenv('DEEPSEEK_MODEL_NAME', 'deepseek-v4-flash'),
        'api_key': os.getenv('DEEPSEEK_API_KEY', ''),
        'base_url': os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com/anthropic'),
        'label': 'DeepSeek V4 Flash',
    },
}


def get_current_provider():
    return _current_provider


def set_current_provider(name):
    global _current_provider
    if name in PROVIDERS:
        _current_provider = name
        return True
    return False


def get_provider_config(name=None):
    if name is None:
        name = _current_provider
    return PROVIDERS.get(name)


def get_provider_label(name=None):
    cfg = get_provider_config(name)
    return cfg.get('label', name) if cfg else name


def list_providers():
    return [(k, v['label']) for k, v in PROVIDERS.items() if v.get('api_key')]
