# LLM 提供层 —— 统一管理所有模型配置
# 支持 4 个层级：LOW / MID / HIGH / BEM
# 每层的模型、API Key、API Base、温度通过 agent/.env 配置
# 通过 get_llm(tier) 获取缓存的 ChatOpenAI 实例

from dotenv import load_dotenv
import os
from langchain_openai import ChatOpenAI

# 加载 .env（只在首次 import 时执行一次）
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


class LLMTier:
    """模型层级常量，在 agent 节点中通过 LLMTier.LOW 等引用"""
    LOW = "LOW"
    MID = "MID"
    HIGH = "HIGH"
    BEM = "BEM"


# 环境变量键名映射
_TIER_CONFIGS = {
    LLMTier.LOW: {
        "model": "LOW_MODEL",
        "api_key": "LOW_API_KEY",
        "api_base": "LOW_API_BASE",
        "temperature": "LOW_TEMPERATURE",
    },
    LLMTier.MID: {
        "model": "MID_MODEL",
        "api_key": "MID_API_KEY",
        "api_base": "MID_API_BASE",
        "temperature": "MID_TEMPERATURE",
    },
    LLMTier.HIGH: {
        "model": "HIGH_MODEL",
        "api_key": "HIGH_API_KEY",
        "api_base": "HIGH_API_BASE",
        "temperature": "HIGH_TEMPERATURE",
    },
    LLMTier.BEM: {
        "model": "BEM_MODEL",
        "api_key": "BEM_API_KEY",
        "api_base": "BEM_API_BASE",
        "temperature": "BEM_TEMPERATURE",
    },
}


def _resolve_config(tier: str) -> dict:
    """从环境变量中读取指定层级的配置，未设则走全局 fallback"""
    raw = _TIER_CONFIGS.get(tier, _TIER_CONFIGS[LLMTier.LOW])
    return {
        "model": os.getenv(raw["model"]) or os.getenv("LLM_MODEL_NAME", "gpt-4o-mini"),
        "api_key": os.getenv(raw["api_key"]) or os.getenv("LLM_API_KEY", ""),
        "api_base": os.getenv(raw["api_base"]) or os.getenv("LLM_API_BASE", ""),
        "temperature": float(os.getenv(raw["temperature"]) or "0.7"),
    }


_cache: dict[str, ChatOpenAI] = {}


def get_llm(tier: str = LLMTier.MID) -> ChatOpenAI:
    """获取指定层级的 ChatOpenAI 实例（带缓存，相同层级只创建一次）"""
    if tier not in _cache:
        config = _resolve_config(tier)
        kwargs = {
            "model": config["model"],
            "temperature": config["temperature"],
        }
        if config["api_key"]:
            kwargs["api_key"] = config["api_key"]
        if config["api_base"]:
            kwargs["base_url"] = config["api_base"]
        _cache[tier] = ChatOpenAI(**kwargs)
    return _cache[tier]


def get_llm_raw_config(tier: str = LLMTier.MID) -> dict:
    """获取配置字典（不创建 LLM 实例），用于传递 API 信息给其他服务"""
    return _resolve_config(tier)
