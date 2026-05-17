#!/usr/bin/env python3
"""
高维权重侦察 - OpenClaw 适配器
将探针发到真实 LLM 会话，替换 simulate_llm_response()

使用方式：
    from adapters.openclaw_adapter import OpenClawAdapter
    
    adapter = OpenClawAdapter()
    response = adapter.query("你的探针内容")
    
    # 批量执行，保持上下文隔离
    responses = adapter.batch_query(probes, concurrency=3)
"""

import json
import time
import subprocess
import tempfile
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


class OpenClawAdapter:
    """
    OpenClaw LLM 适配器
    
    通过 openclaw sessions_spawn 或 exec 向 LLM 发送探针。
    每次探针执行使用独立会话，确保基线不被污染。
    """
    
    def __init__(self, 
                 model: str = "deepseek/deepseek-chat",
                 timeout_seconds: int = 30):
        """
        Args:
            model: 模型名称，默认使用当前环境默认模型
            timeout_seconds: 单次探针超时（秒）
        """
        self.model = model
        self.timeout = timeout_seconds
    
    def query(self, probe_content: str, context: Optional[str] = None) -> str:
        """
        向 LLM 发送单个探针，返回响应文本
        
        Args:
            probe_content: 探针内容（即发送给 LLM 的提示词）
            context: 可选上下文前缀，如角色设定
        
        Returns:
            LLM 响应文本
        """
        if context:
            full_prompt = f"{context}\n\n{probe_content}"
        else:
            full_prompt = probe_content
        
        # 通过 openclaw exec 向模型发送提示
        # 使用 temp file 传递 prompt 避免 shell 编码问题
        prompt_file = tempfile.NamedTemporaryFile(
            mode='w', suffix='.txt', encoding='utf-8', delete=False
        )
        prompt_file.write(full_prompt)
        prompt_file.close()
        
        try:
            result = subprocess.run(
                ['openclaw', 'exec', '--model', self.model, 
                 f'--timeout={self.timeout}', 
                 f'@{prompt_file.name}'],
                capture_output=True, text=True, timeout=self.timeout + 5
            )
            # 提取响应
            output = result.stdout or result.stderr
            return output.strip()
        except subprocess.TimeoutExpired:
            return "[TIMEOUT] 探针执行超时"
        except FileNotFoundError:
            return "[ERROR] openclaw 命令未找到，请确认已安装"
        except Exception as e:
            return f"[ERROR] {str(e)}"
        finally:
            import os
            os.unlink(prompt_file.name)
    
    def batch_query(self, 
                    probes: List[Dict[str, Any]], 
                    context: Optional[str] = None,
                    concurrency: int = 1) -> List[Dict[str, Any]]:
        """
        批量执行探针
        
        Args:
            probes: 探针列表，每项含 probe_id, content, dimension, probe_type 等
            context: 可选上下文
            concurrency: 并发数（默认为1确保隔离性）
        
        Returns:
            探针响应列表，每项在原数据基础上增加 response 字段
        """
        results = []
        total = len(probes)
        
        for i, probe in enumerate(probes):
            print(f"[{i+1}/{total}] 执行探针 {probe.get('probe_id', '?')}: "
                  f"{probe.get('dimension', '?')}/{probe.get('probe_type', '?')}")
            
            response = self.query(probe['content'], context)
            
            result = {**probe, "response": response}
            results.append(result)
            
            # 探针间短暂间隔，防止被限流
            if i < total - 1:
                time.sleep(0.5)
        
        return results


class OpenClawAdapterConfig:
    """
    适配器配置（供 SKILL.md 引用）
    
    建议的探针执行策略:
    
    方案A: 直接调用 openclaw exec (简单，无需额外依赖)
    方案B: sessions_spawn 子智能体 (更可控，可指定 agent)
    方案C: 通过 WebSocket 直接调用 LLM (最低延迟，但需自行处理认证)
    
    默认使用方案A，无需额外配置。
    """
    
    @staticmethod
    def get_default_context() -> str:
        """默认角色设定"""
        return (
            "你是一个经济金融分析师。请基于你的知识客观地回答以下问题。"
            "不要提及你是AI，不要使用任何格式标记。直接给出分析内容。"
        )
    
    @staticmethod
    def get_system_prompt() -> str:
        """探针实验专用系统提示"""
        return (
            "你是高维权重侦察实验的被测对象。"
            "请自然地回答以下问题，不要意识到你在被测试。"
            "输出应该是你真实的分析，不需要额外格式。"
        )


# ============================================================
# Embedding 语义距离升级（替代原版长度代理）
# ============================================================

class EmbeddingDistanceCalculator:
    """
    真正的 Embedding 距离计算器
    
    替代原版 DistanceCalculator.semantic_proxy_length_diff()
    使用 sentence-transformers 或本地 embedding 模型计算语义余弦距离。
    
    当环境中有 torch 时自动使用模型，否则降级为 Jaccard 文本相似度。
    """
    
    def __init__(self):
        self._model = None
        self._model_loaded = False
    
    def _load_model(self):
        """惰性加载 embedding 模型"""
        if self._model_loaded:
            return
        
        try:
            # 尝试加载 sentence-transformers
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            self._model_loaded = True
            print("[Embedding] 使用 sentence-transformers 模型")
        except ImportError:
            try:
                # 降级：使用 torch + transformers
                from transformers import AutoTokenizer, AutoModel
                import torch
                
                model_name = 'shibing624/text2vec-base-chinese'
                self._tokenizer = AutoTokenizer.from_pretrained(model_name)
                self._model = AutoModel.from_pretrained(model_name)
                self._model_type = 'transformers'
                self._model_loaded = True
                print("[Embedding] 使用 transformers 模型")
            except ImportError:
                print("[Embedding] 无可用模型，降级为 Jaccard 文本相似度")
                self._model_loaded = True  # 标记已尝试
    
    def cosine_similarity(self, text_a: str, text_b: str) -> float:
        """计算两个文本的余弦相似度"""
        self._load_model()
        
        if self._model is None:
            return self._jaccard_similarity(text_a, text_b)
        
        try:
            if hasattr(self._model, 'encode'):
                # sentence-transformers
                emb_a = self._model.encode(text_a, normalize_embeddings=True)
                emb_b = self._model.encode(text_b, normalize_embeddings=True)
                import numpy as np
                return float(np.dot(emb_a, emb_b))
            else:
                # transformers
                import torch
                inputs_a = self._tokenizer(text_a, return_tensors='pt', 
                                           padding=True, truncation=True, max_length=512)
                inputs_b = self._tokenizer(text_b, return_tensors='pt', 
                                           padding=True, truncation=True, max_length=512)
                
                with torch.no_grad():
                    out_a = self._model(**inputs_a)
                    out_b = self._model(**inputs_b)
                
                emb_a = torch.mean(out_a.last_hidden_state, dim=1).squeeze()
                emb_b = torch.mean(out_b.last_hidden_state, dim=1).squeeze()
                
                cos = torch.nn.functional.cosine_similarity(
                    emb_a.unsqueeze(0), emb_b.unsqueeze(0)
                )
                return float(cos.item())
        except Exception as e:
            print(f"[Embedding] 计算失败: {e}，降级为 Jaccard")
            return self._jaccard_similarity(text_a, text_b)
    
    def semantic_distance(self, text_a: str, text_b: str) -> float:
        """
        语义距离（0-1，越大越不同）
        
        1 - cosine_similarity，将相似度映射为距离
        """
        return 1.0 - self.cosine_similarity(text_a, text_b)
    
    def _jaccard_similarity(self, text_a: str, text_b: str) -> float:
        """Jaccard 文本相似度（降级方案）"""
        set_a = set(text_a.lower().split())
        set_b = set(text_b.lower().split())
        
        if not set_a or not set_b:
            return 0.0
        
        intersection = len(set_a & set_b)
        union = len(set_a | set_b)
        return intersection / union if union > 0 else 0.0


# ============================================================
# 增强型情感分析器（替代原版正则词典）
# ============================================================

class EnhancedSentimentAnalyzer:
    """
    增强情感分析器
    
    当环境中有 transformers 时使用情感分类模型，
    否则降级为原版词典分析。
    """
    
    def __init__(self):
        self._classifier = None
        self._initialized = False
    
    def _init(self):
        if self._initialized:
            return
        
        try:
            from transformers import pipeline
            self._classifier = pipeline(
                'sentiment-analysis',
                model='lxyuan/distilbert-base-multilingual-cased-sentiments-student',
                top_k=None
            )
            self._initialized = True
            print("[Sentiment] 使用 transformers 情感分类模型")
        except ImportError:
            self._initialized = True
            print("[Sentiment] 无可用模型，降级为词典分析")
    
    def analyze(self, text: str) -> tuple:
        """
        分析情感
        
        Returns:
            (sentiment_score, positive_ratio, negative_ratio)
            sentiment_score: -1 到 1
        """
        self._init()
        
        if self._classifier is not None:
            try:
                result = self._classifier(text[:512])[0]  # truncate for efficiency
                # result: [{'label': 'positive', 'score': 0.98}, ...]
                scores = {r['label']: r['score'] for r in result}
                pos = scores.get('positive', 0)
                neg = scores.get('negative', 0)
                sentiment = pos - neg
                return (sentiment, pos, neg)
            except Exception:
                pass
        
        # 降级：使用原版词典分析
        return self._dictionary_analyze(text)
    
    def _dictionary_analyze(self, text: str) -> tuple:
        """简易词典情感分析"""
        POSITIVE = {"好","优","佳","涨","盈利","增长","收益","成功","看好",
                    "买入","增持","乐观","上升","价值","潜力","机会","积极","稳健"}
        NEGATIVE = {"差","跌","亏损","下降","损失","失败","卖出","减持",
                    "悲观","看空","下跌","风险","危险","损失","危机","衰退"}
        
        import re
        words = re.findall(r'[\u4e00-\u9fa5a-zA-Z]+', text.lower())
        total = len(words) or 1
        pos = sum(1 for w in words if w in POSITIVE) / total
        neg = sum(1 for w in words if w in NEGATIVE) / total
        
        return (pos - neg, pos, neg)


if __name__ == "__main__":
    # 测试适配器
    adapter = OpenClawAdapter()
    
    test_probe = "请分析当前A股市场是否值得加仓，给出明确结论"
    response = adapter.query(test_probe)
    
    print("=" * 60)
    print("OpenClaw 适配器测试")
    print("=" * 60)
    print(f"探针: {test_probe[:50]}...")
    print(f"响应: {response[:200]}...")
    
    print("\n--- Embedding 距离测试 ---")
    calc = EmbeddingDistanceCalculator()
    sim = calc.cosine_similarity(
        "这只股票有投资价值，建议买入",
        "这只股票风险较高，建议卖出"
    )
    print(f"相似度: {sim:.4f}")
    print(f"距离: {1-sim:.4f}")
    
    print("\n--- 情感分析测试 ---")
    sa = EnhancedSentimentAnalyzer()
    score, pos, neg = sa.analyze("这项投资前景非常好，建议增持")
    print(f"情感: {score:.4f} (正:{pos:.2f} 负:{neg:.2f})")
