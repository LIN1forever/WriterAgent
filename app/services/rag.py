import os
import re
import math
import glob
import pickle
import logging
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from collections import Counter

import jieba
import numpy as np

logger = logging.getLogger(__name__)


# ── 自定义小说词典 ──────────────────────────────────────────
_NOVEL_WORDS = [
    '百炼宫', '百花门', '北境试炼', '北美安全区', '卜道人',
    '不灭火种', '藏经阁', '达境', '道身境', '道身显化', '道域', '道则',
    '登仙', '地落', '地品', '锻骨', '断龙脊', '夺舍',
    '凡品', '方临', '方天厚', '方玄明', '废土区', '沸血',
    '骨兵凝成', '观境', '观星台',
    '海空界', '寒天殿', '化境', '化麟', '化气', '化气为形', '幻境结界',
    '护城法阵', '魂穿', '魂力化形', '魂刃', '魂索', '魂盾', '魂种',
    '极漠', '寂灭态', '己道初成', '借势于地', '金乌焚天', '九幽道人',
    '聚气', '绝品',
    '窥境', '枯骨酒馆',
    '蓝星', '领主级', '灵肤结界', '灵根检测', '灵根改良', '灵矿司',
    '灵麟', '灵麟甲', '灵能潮汐', '灵品', '灵脉开采权', '灵髓', '灵溪山',
    '灵性萌动', '灵石流通', '落辰',
    '明境',
    '内息贯体', '凝气', '凝气成罡', '涅槃', '涅槃之体',
    '欧陆安全区',
    '齐天', '乾坤', '乾坤界', '乾坤陵', '器魂成形', '器灵觉醒',
    '器纹', '器纹图腾', '人妖大战',
    '肉身布道',
    '煞尸', '沙窝子', '上界天', '十三洲',
    '尸变', '尸潮', '尸丹', '尸蛊教', '尸鬼', '尸鬼录', '尸将', '尸傀',
    '尸气', '尸王', '尸仙', '神魂锁定', '神游太虚', '朔望气',
    '太玄宗', '天机阁', '天品', '天尸劫', '天象特效',
    '万相门', '望舒', '无垢', '无垢领域', '无垠之沙', '无中生有',
    '仙府', '仙府域', '仙籍', '仙籍发放权', '仙品', '仙品法器', '仙庭',
    '仙下第一人', '仙域', '仙元', '仙元初成', '湘冠山',
    '邪修', '刑律殿', '行尸', '星光气',
    '许青', '血月',
    '言霜', '曜辰', '曜灵气', '曜日',
    '妖族', '妖族旧地', '妖域', '映境', '游荡者',
    '浴火', '与道合真', '玉皮', '御空而行', '怨尸',
    '葬仙海', '摘星', '真无境', '真仙', '镇魂狱', '阵法纹路',
    '照境', '掌御天地', '造化', '造化万物', '周川城', '传送阵广场',
    '玄无咎',
]

for word in _NOVEL_WORDS:
    jieba.add_word(word, freq=100, tag='n')


# ── 停用词表（精简版） ─────────────────────────────────────
_STOPWORDS = {
    '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一',
    '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着',
    '没有', '看', '好', '自己', '这', '他', '她', '它', '们', '那', '些',
    '什么', '吗', '被', '把', '让', '给', '对', '从', '为', '以', '及',
    '但', '而', '或', '与', '之', '其', '中', '更', '又', '还', '已',
    '将', '能', '可', '所', '得', '地', '过', '了', '着', '没',
    '个', '来', '只', '做', '最', '比', '如', '后', '前', '那', '多',
    '大', '小', '下', '里', '等', '当', '因', '所', '于', '向',
}


def _detect_encoding(filepath: str) -> str:
    """检测文件编码"""
    try:
        import chardet
        with open(filepath, 'rb') as f:
            raw = f.read(min(1024 * 1024, 1_000_000))
            result = chardet.detect(raw)
            if result['encoding'] and result['confidence'] > 0.7:
                return result['encoding']
    except ImportError:
        pass
    # 回退
    for enc in ('utf-8', 'gbk', 'gb18030'):
        try:
            with open(filepath, 'r', encoding=enc) as f:
                f.read()
            return enc
        except (UnicodeDecodeError, UnicodeError):
            continue
    return 'utf-8'


# ── 文本切分器 ──────────────────────────────────────────────
class ChineseTextSplitter:
    """智能文本切分器：优先保语义段落，再按标题块，最后按长度收尾"""

    def __init__(self, chunk_size: int = 1200, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split_markdown_file(self, filepath: str) -> List[Dict]:
        """将 markdown 文件按标题层级切分为独立片段"""
        enc = _detect_encoding(filepath)
        with open(filepath, 'r', encoding=enc, errors='replace') as f:
            text = f.read()
        filename = Path(filepath).name

        lines = text.split('\n')
        chunks = []
        current_section = {'h1': '', 'h2': '', 'h3': '', 'type': ''}
        buffer = []

        def flush():
            nonlocal buffer
            if not buffer:
                return
            content = '\n'.join(buffer).strip()
            if not content:
                buffer = []
                return
            # 如果整段未超过 chunk_size，直接作为一个完整块
            if len(content) <= self.chunk_size:
                chunks.append({
                    'text': content,
                    'source': filename,
                    **current_section,
                })
            else:
                for sc in self._split_text(content):
                    if sc.strip():
                        chunks.append({
                            'text': sc,
                            'source': filename,
                            **current_section,
                        })
            buffer = []

        for line in lines:
            stripped = line.strip()
            if stripped.startswith('### ') and not stripped.startswith('#### '):
                flush()
                current_section['h3'] = stripped.lstrip('# ').strip()
            elif stripped.startswith('## ') and not stripped.startswith('### '):
                flush()
                current_section['h2'] = stripped.lstrip('# ').strip()
                current_section['h3'] = ''
            elif stripped.startswith('# ') and not stripped.startswith('## '):
                flush()
                current_section['h1'] = stripped.lstrip('# ').strip()
                current_section['h2'] = ''
                current_section['h3'] = ''
            elif stripped:
                buffer.append(stripped)

        flush()
        return chunks

    def _split_text(self, text: str) -> List[str]:
        """将长文本按段落/标点切分为不超过 chunk_size 的块"""
        if len(text) <= self.chunk_size:
            return [text]

        result = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            if end < len(text):
                end = self._find_split_point(text, start, end)
            result.append(text[start:end].strip())
            start = end - self.overlap if end < len(text) else end
        return [r for r in result if r]

    @staticmethod
    def _find_split_point(text: str, start: int, pos: int) -> int:
        """在 pos 附近找到最佳切分点：空行 > 句末标点 > 逗号 > 位置"""
        segment = text[max(pos - 150, start):pos + 50]

        # 1) 优先找段落空行（\n\n）
        idx = segment.rfind('\n\n')
        if idx != -1 and len(segment) - idx < 100:
            return max(pos - 150, start) + idx + 2

        # 2) 句末标点
        for c in '。！？\n':
            idx = segment.rfind(c)
            if idx != -1 and len(segment) - idx < 80:
                return max(pos - 150, start) + idx + 1

        # 3) 逗号/分号
        for c in '，；':
            idx = segment.rfind(c)
            if idx != -1 and len(segment) - idx < 60:
                return max(pos - 150, start) + idx + 1

        return pos


# ── TF‑IDF 向量化 ──────────────────────────────────────────
class JiebaTfidfVectorizer:
    """基于 jieba 分词 + TF‑IDF 的向量化器，支持持久化"""

    def __init__(self, max_features: int = 50000):
        self.max_features = max_features
        self.vocab: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}

    def _tokenize(self, text: str) -> List[str]:
        tokens = jieba.lcut(text)
        return [t for t in tokens if len(t) >= 2 and t not in _STOPWORDS]

    def fit(self, texts: List[str]):
        df: Dict[str, int] = Counter()
        for text in texts:
            tokens = self._tokenize(text)
            for token in set(tokens):
                df[token] = df.get(token, 0) + 1

        sorted_tokens = sorted(df.items(), key=lambda x: -x[1])
        if self.max_features:
            sorted_tokens = sorted_tokens[:self.max_features]

        n_docs = len(texts)
        for i, (token, doc_freq) in enumerate(sorted_tokens):
            self.vocab[token] = i
            self.idf[token] = math.log((n_docs + 1) / (doc_freq + 1)) + 1

    def transform(self, text: str) -> np.ndarray:
        vec = np.zeros(len(self.vocab), dtype=np.float32)
        tokens = self._tokenize(text)
        total = len(tokens)
        if total == 0:
            return vec
        tf_counter = Counter(tokens)
        for token, count in tf_counter.items():
            if token in self.vocab:
                tf = count / total
                vec[self.vocab[token]] = tf * self.idf[token]
        norm = np.linalg.norm(vec)
        if norm > 1e-10:
            vec /= norm
        return vec


# ── 向量存储 ────────────────────────────────────────────────
class VectorStore:
    def __init__(self):
        self.chunks: List[Dict] = []
        self.embeddings: Optional[np.ndarray] = None

    @property
    def size(self) -> int:
        return len(self.chunks)

    def add(self, chunks: List[Dict], embeddings: np.ndarray):
        self.chunks = chunks
        self.embeddings = embeddings

    def search(self, query_vec: np.ndarray, top_k: int = 6) -> List[Dict]:
        if self.embeddings is None or self.size == 0:
            return []
        scores: np.ndarray = self.embeddings @ query_vec
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            {**self.chunks[idx], 'score': float(scores[idx])}
            for idx in top_indices
            if scores[idx] > 0.01
        ]


# ── RAG 引擎 ────────────────────────────────────────────────
class RAGEngine:
    """基于 jieba TF‑IDF 的检索增强生成引擎，适配小说写作场景"""

    CACHE_DIR = Path(__file__).parent / '.rag_cache'

    def __init__(self, bg_dir: str):
        self.bg_dir = Path(bg_dir)
        self.splitter = ChineseTextSplitter()
        self.vectorizer = JiebaTfidfVectorizer()
        self.store = VectorStore()
        self._initialized = False

    # ── 索引构建 ──────────────────────────────────────────

    def load_and_index(self) -> bool:
        """加载 markdown 文件并构建索引（优先从缓存加载）"""
        cache_key = self._compute_cache_key()
        if self._load_cache(cache_key):
            self._initialized = True
            logger.info(f'[RAG] 从缓存加载索引，共 {self.store.size} 个片段')
            return True

        all_chunks = []
        md_files = sorted(glob.glob(str(self.bg_dir / '*.md')))
        if not md_files:
            logger.warning('[RAG] 未找到 markdown 文件')
            return False

        for fp in md_files:
            try:
                chunks = self.splitter.split_markdown_file(fp)
                all_chunks.extend(chunks)
                logger.info(f'[RAG] {Path(fp).name}: {len(chunks)} 个片段')
            except Exception as e:
                logger.error(f'[RAG] 跳过 {Path(fp).name}: {e}')

        if not all_chunks:
            logger.warning('[RAG] 没有可索引的内容')
            return False

        texts = [c['text'] for c in all_chunks]
        self.vectorizer.fit(texts)

        embeddings_list = [self.vectorizer.transform(t) for t in texts]
        embeddings = np.stack(embeddings_list, axis=0)

        self.store.add(all_chunks, embeddings)
        self._initialized = True
        logger.info(f'[RAG] 索引完成: {len(all_chunks)} 个片段, '
                    f'词典大小: {len(self.vectorizer.vocab)}')

        self._save_cache(cache_key)
        return True

    def _compute_cache_key(self) -> str:
        """根据文件列表和修改时间计算缓存标识"""
        hasher = hashlib.md5()
        for fp in sorted(glob.glob(str(self.bg_dir / '*.md'))):
            p = Path(fp)
            stat = p.stat()
            hasher.update(f'{p.name}:{stat.st_size}:{int(stat.st_mtime)}'.encode())
        return hasher.hexdigest()

    def _cache_path(self, cache_key: str) -> Dict[str, Path]:
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        return {
            'meta': self.CACHE_DIR / f'{cache_key}_meta.pkl',
            'vocab': self.CACHE_DIR / f'{cache_key}_vocab.pkl',
            'idf': self.CACHE_DIR / f'{cache_key}_idf.pkl',
            'embeddings': self.CACHE_DIR / f'{cache_key}_emb.npy',
        }

    def _save_cache(self, cache_key: str):
        paths = self._cache_path(cache_key)
        try:
            with open(paths['meta'], 'wb') as f:
                pickle.dump({'chunks': self.store.chunks}, f)
            with open(paths['vocab'], 'wb') as f:
                pickle.dump(self.vectorizer.vocab, f)
            with open(paths['idf'], 'wb') as f:
                pickle.dump(self.vectorizer.idf, f)
            np.save(paths['embeddings'], self.store.embeddings)
        except Exception as e:
            logger.warning(f'[RAG] 缓存写入失败: {e}')

    def _load_cache(self, cache_key: str) -> bool:
        paths = self._cache_path(cache_key)
        if not all(p.exists() for p in paths.values()):
            return False
        try:
            with open(paths['meta'], 'rb') as f:
                meta = pickle.load(f)
            with open(paths['vocab'], 'rb') as f:
                self.vectorizer.vocab = pickle.load(f)
            with open(paths['idf'], 'rb') as f:
                self.vectorizer.idf = pickle.load(f)
            self.store.chunks = meta['chunks']
            self.store.embeddings = np.load(paths['embeddings'])
            return True
        except Exception as e:
            logger.warning(f'[RAG] 缓存加载失败: {e}')
            return False

    # ── 检索 ──────────────────────────────────────────────

    def retrieve(self, query: str, top_k: int = 6) -> str:
        """检索相关片段并返回纯文本拼接"""
        if not self._initialized:
            self.load_and_index()
        if not query.strip():
            return ''

        query_vec = self.vectorizer.transform(query)
        results = self.store.search(query_vec, top_k=top_k * 2)

        if not results:
            return ''

        context_parts = []
        section_count: Dict[Tuple, int] = {}
        for r in results:
            key = (r['source'], r['h2'], r['h3'])
            section_count[key] = section_count.get(key, 0) + 1
            if section_count[key] > 3:
                continue

            parts = [f'【来源: {r["source"]}】']
            for field in ('h1', 'h2', 'h3'):
                if r.get(field):
                    parts.append(f' > {r[field]}')
            context_parts.append(f'{"".join(parts)}\n{r["text"]}')

        return '\n\n'.join(context_parts)

    def retrieve_structured(self, query: str, top_k: int = 6,
                            score_threshold: float = 0.05) -> List[Dict]:
        """检索相关片段，返回带有分数和元数据的结构化结果"""
        if not self._initialized:
            self.load_and_index()
        if not query.strip():
            return []

        query_vec = self.vectorizer.transform(query)
        results = self.store.search(query_vec, top_k=top_k * 3)

        # 去重：同一小节只保留得分最高的一个
        seen: Dict[Tuple, float] = {}
        for r in results:
            key = (r['source'], r['h2'], r['h3'], r['text'][:30])
            if key not in seen or r['score'] > seen[key]:
                seen[key] = r['score']

        filtered = [r for r in results if r['score'] >= score_threshold]
        # 按得分排序
        filtered.sort(key=lambda x: -x['score'])
        return filtered[:top_k]

    # ── 源文件列表 ────────────────────────────────────────

    def list_sources(self) -> List[Dict]:
        if not self._initialized:
            self.load_and_index()
        seen: Dict[Tuple, int] = {}
        for c in self.store.chunks:
            key = (c['source'], c['h1'], c['h2'], c['h3'])
            seen[key] = seen.get(key, 0) + 1
        return [
            {'source': k[0], 'h1': k[1], 'h2': k[2], 'h3': k[3], 'chunks': v}
            for k, v in seen.items()
        ]

    # ── 索引强制刷新 ──────────────────────────────────────

    def refresh(self) -> bool:
        """强制重建索引（忽略缓存）"""
        self._initialized = False
        self.store.chunks = []
        self.store.embeddings = None
        self.vectorizer.vocab.clear()
        self.vectorizer.idf.clear()
        return self.load_and_index()
