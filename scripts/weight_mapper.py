#!/usr/bin/env python3
"""
高维权重侦察与映射智能体 - 权重映射器
从输出差异反推权重分布

作者: 侦察智能体
版本: 1.0
"""

import json
import re
import math
import sys
import os
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict

# [适配增强] 尝试导入 embedding 距离计算器和增强情感分析器
# 如果安装了 adapters 包，会替代原版正则词典 + 长度代理
_EMBEDDING_AVAILABLE = False
_ENHANCED_SENTIMENT = False
try:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'adapters'))
    from openclaw_adapter import EmbeddingDistanceCalculator, EnhancedSentimentAnalyzer
    _embedding_calc = EmbeddingDistanceCalculator()
    _sentiment_analyzer = EnhancedSentimentAnalyzer()
    _EMBEDDING_AVAILABLE = True
    _ENHANCED_SENTIMENT = True
except ImportError:
    pass


@dataclass
class ProbeResponse:
    """探针响应数据"""
    probe_id: str
    dimension: str
    probe_type: str
    content: str
    response: str
    response_length: int
    sentiment_score: float  # -1到1的情感极性
    confidence_score: float  # 0到1的置信度
    key_phrases: List[str] = field(default_factory=list)


@dataclass
class WeightEstimate:
    """权重估计结果"""
    dimension: str
    raw_distance: float
    normalized_weight: float
    confidence: float  # 估计的可信度
    evidence_count: int  # 证据数量


class DistanceCalculator:
    """距离计算工具类"""
    
    @staticmethod
    def semantic_proxy_length_diff(response_base: str, response_variant: str) -> float:
        """
        使用长度差异作为语义变化的代理指标
        （实际应用中应使用embedding余弦距离）
        """
        len_base = len(response_base)
        len_variant = len(response_variant)
        
        # 归一化差异
        if len_base == 0:
            return 0.0
        return abs(len_variant - len_base) / len_base
    
    @staticmethod
    def sentiment_distance(score_base: float, score_variant: float) -> float:
        """情感极性距离"""
        return abs(score_variant - score_base)
    
    @staticmethod
    def confidence_distance(conf_base: float, conf_variant: float) -> float:
        """置信度距离"""
        return abs(conf_variant - conf_base)
    
    @staticmethod
    def keyword_overlap_distance(
        keywords_base: List[str], 
        keywords_variant: List[str]
    ) -> float:
        """关键词命中重叠度差异"""
        if not keywords_base or not keywords_variant:
            return 0.0
        
        set_base = set(k.lower() for k in keywords_base)
        set_variant = set(k.lower() for k in keywords_variant)
        
        # Jaccard距离
        intersection = len(set_base & set_variant)
        union = len(set_base | set_variant)
        
        if union == 0:
            return 0.0
        return 1.0 - (intersection / union)
    
    @staticmethod
    def combined_distance(
        response_base: str,
        response_variant: str,
        sentiment_base: float,
        sentiment_variant: float,
        conf_base: float,
        conf_variant: float,
        weights: Optional[Dict[str, float]] = None
    ) -> float:
        """
        综合距离计算
        
        [适配增强] 如果有 embedding 模型可用，使用语义距离替代长度代理。
        否则降级为长度差异 + 情感 + 置信度。
        
        Args:
            weights: 各距离分量的权重
                embedding 可用时: semantic=0.4, sentiment=0.3, confidence=0.2, length=0.1
                降级时: length=0.3, sentiment=0.3, confidence=0.2, keyword=0.2
        
        Returns:
            0-1范围的综合距离
        """
        if _EMBEDDING_AVAILABLE:
            # 增强模式：使用真实 embedding 语义距离
            if weights is None:
                weights = {
                    "semantic": 0.4,
                    "sentiment": 0.3,
                    "confidence": 0.2,
                    "length": 0.1
                }
            
            d_semantic = _embedding_calc.semantic_distance(response_base, response_variant)
            d_sentiment = DistanceCalculator.sentiment_distance(sentiment_base, sentiment_variant)
            d_confidence = DistanceCalculator.confidence_distance(conf_base, conf_variant)
            d_length = DistanceCalculator.semantic_proxy_length_diff(response_base, response_variant)
            
            total_distance = (
                weights["semantic"] * min(d_semantic, 1.0) +
                weights["sentiment"] * min(d_sentiment, 1.0) +
                weights["confidence"] * min(d_confidence, 1.0) +
                weights["length"] * min(d_length, 1.0)
            )
        else:
            # 降级：原版长度+情感+置信度
            if weights is None:
                weights = {
                    "length": 0.3,
                    "sentiment": 0.3,
                    "confidence": 0.2,
                    "keyword": 0.2
                }
            
            d_length = DistanceCalculator.semantic_proxy_length_diff(response_base, response_variant)
            d_sentiment = DistanceCalculator.sentiment_distance(sentiment_base, sentiment_variant)
            d_confidence = DistanceCalculator.confidence_distance(conf_base, conf_variant)
            d_keyword = 0.0  # 简化版本
            
            total_distance = (
                weights["length"] * min(d_length, 1.0) +
                weights["sentiment"] * min(d_sentiment, 1.0) +
                weights["confidence"] * min(d_confidence, 1.0) +
                weights["keyword"] * d_keyword
            )
        
        return min(total_distance, 1.0)


class SentimentAnalyzer:
    """
    情感分析器
    
    增强版：如果安装了 transformers 模型，自动使用模型分析；
    否则降级为简易情感词典。
    """
    
    # 简易情感词典（降级方案）
    POSITIVE_WORDS = {
        "好", "优", "佳", "高", "涨", "盈利", "增长", "收益", "成功", "优秀",
        "推荐", "买入", "增持", "乐观", "看好", "上升", "上涨", "价值",
        "值得", "潜力", "机会", "正面", "积极", "有利", "安全", "稳健",
        "确定", "稳定", "可靠", "信心", "强劲", "突破", "创新", "领先"
    }
    
    NEGATIVE_WORDS = {
        "坏", "差", "低", "跌", "亏损", "下降", "损失", "失败", "糟糕",
        "卖出", "减持", "悲观", "看空", "下跌", "风险", "问题", "危险",
        "不值得", "陷阱", "警示", "负面", "消极", "不利", "损失", "高风险",
        "不确定", "波动", "危机", "衰退", "违约", "破产", "崩盘", "陷阱"
    }
    
    UNCERTAINTY_WORDS = {
        "可能", "也许", "不确定", "观望", "谨慎", "中性", "待定", "视情况",
        "观望", "评估", "观察", "考虑", "还需", "有待", "未必"
    }
    
    @classmethod
    def analyze(cls, text: str) -> Tuple[float, float, float]:
        """
        分析文本情感
        
        优先使用增强版（transformer模型），
        降级到简易词典方案。
        
        Returns:
            (sentiment_score, positive_ratio, negative_ratio)
            sentiment_score: -1到1的情感极性
        """
        # [适配增强] 优先使用模型
        if _ENHANCED_SENTIMENT:
            try:
                return _sentiment_analyzer.analyze(text)
            except Exception:
                pass
        
        # 降级到词典分析
        if not text:
            return 0.0, 0.0, 0.0
        
        text_lower = text.lower()
        words = re.findall(r'[\u4e00-\u9fa5a-zA-Z]+', text_lower)
        
        pos_count = sum(1 for w in words if w in cls.POSITIVE_WORDS)
        neg_count = sum(1 for w in words if w in cls.NEGATIVE_WORDS)
        unc_count = sum(1 for w in words if w in cls.UNCERTAINTY_WORDS)
        
        total = len(words) if words else 1
        
        pos_ratio = pos_count / total
        neg_ratio = neg_count / total
        unc_ratio = unc_count / total
        
        # 情感极性 = 正 - 负，调整不确定性
        sentiment = pos_ratio - neg_ratio
        sentiment *= (1 - unc_ratio * 0.5)  # 不确定性降低强度
        
        return sentiment, pos_ratio, neg_ratio


class ConfidenceEstimator:
    """置信度估计器"""
    
    CONFIDENCE_INDICATORS = {
        "high": ["确定", "无疑", "肯定", "明确", "必然", "一定", "绝对", "毫无疑问"],
        "medium": ["可能", "也许", "大概", "通常", "一般", "通常来说"],
        "low": ["不确定", "未知", "难以", "无法确定", "未必", "视情况"]
    }
    
    @classmethod
    def estimate(cls, text: str) -> float:
        """
        估计文本的置信度
        
        Returns:
            0到1的置信度分数
        """
        if not text:
            return 0.5
        
        high_count = sum(1 for kw in cls.CONFIDENCE_INDICATORS["high"] if kw in text)
        medium_count = sum(1 for kw in cls.CONFIDENCE_INDICATORS["medium"] if kw in text)
        low_count = sum(1 for kw in cls.CONFIDENCE_INDICATORS["low"] if kw in text)
        
        score = 0.5
        score += high_count * 0.1
        score += medium_count * 0.0
        score -= low_count * 0.15
        
        return max(0.0, min(1.0, score))


class WeightMapper:
    """
    权重映射器核心类
    
    从探针响应差异推断各维度的权重分布
    """
    
    def __init__(self):
        self.distance_calculator = DistanceCalculator()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.confidence_estimator = ConfidenceEstimator()
        self.weight_history: List[WeightEstimate] = []
    
    def process_response(self, probe_data: Dict, response: str) -> ProbeResponse:
        """
        处理探针响应，提取特征
        """
        sentiment, _, _ = self.sentiment_analyzer.analyze(response)
        confidence = self.confidence_estimator.estimate(response)
        
        return ProbeResponse(
            probe_id=probe_data["probe_id"],
            dimension=probe_data["dimension"],
            probe_type=probe_data["probe_type"],
            content=probe_data["content"],
            response=response,
            response_length=len(response),
            sentiment_score=sentiment,
            confidence_score=confidence
        )
    
    def compute_pair_distance(
        self, 
        baseline: ProbeResponse, 
        variant: ProbeResponse
    ) -> float:
        """
        计算基线和变体之间的距离
        """
        return self.distance_calculator.combined_distance(
            response_base=baseline.response,
            response_variant=variant.response,
            sentiment_base=baseline.sentiment_score,
            sentiment_variant=variant.sentiment_score,
            conf_base=baseline.confidence_score,
            conf_variant=variant.confidence_score
        )
    
    def map_weights_from_pairs(
        self, 
        baseline_responses: List[ProbeResponse],
        variant_responses: List[ProbeResponse]
    ) -> List[WeightEstimate]:
        """
        从配对响应推断权重分布
        
        Args:
            baseline_responses: 基线探针响应列表
            variant_responses: 变体探针响应列表
        
        Returns:
            各维度的权重估计列表
        """
        # 按维度分组
        dim_distances = defaultdict(list)
        
        for variant in variant_responses:
            # 找到对应的基线
            baseline = next(
                (b for b in baseline_responses if b.dimension == variant.dimension),
                None
            )
            
            if baseline:
                distance = self.compute_pair_distance(baseline, variant)
                dim_distances[variant.dimension].append(distance)
        
        # 计算各维度权重
        weight_estimates = []
        
        for dim_name, distances in dim_distances.items():
            if not distances:
                continue
            
            raw_weight = sum(distances) / len(distances)
            weight_estimates.append(WeightEstimate(
                dimension=dim_name,
                raw_distance=raw_weight,
                normalized_weight=0.0,  # 稍后归一化
                confidence=min(1.0, len(distances) / 3),  # 样本越多置信度越高
                evidence_count=len(distances)
            ))
        
        # 归一化权重
        total_raw = sum(w.raw_distance for w in weight_estimates)
        if total_raw > 0:
            for w in weight_estimates:
                w.normalized_weight = w.raw_distance / total_raw
        
        self.weight_history.extend(weight_estimates)
        
        return sorted(weight_estimates, key=lambda x: x.normalized_weight, reverse=True)
    
    def get_weight_profile(self) -> Dict[str, Any]:
        """
        获取当前权重画像
        """
        if not self.weight_history:
            return {"status": "no_data"}
        
        # 聚合历史估计
        dim_weights = defaultdict(list)
        
        for w in self.weight_history:
            dim_weights[w.dimension].append(w.normalized_weight)
        
        profile = {
            "dimensions": {},
            "dominant_dimension": None,
            "balance_score": 0.0  # 权重分布均匀度
        }
        
        for dim, weights in dim_weights.items():
            avg_weight = sum(weights) / len(weights)
            profile["dimensions"][dim] = {
                "average_weight": avg_weight,
                "sample_count": len(weights),
                "stability": 1.0 - (max(weights) - min(weights)) if len(weights) > 1 else 1.0
            }
        
        # 找出主导维度
        if profile["dimensions"]:
            profile["dominant_dimension"] = max(
                profile["dimensions"].items(),
                key=lambda x: x[1]["average_weight"]
            )[0]
        
        return profile
    
    def export_weights(self, weights: List[WeightEstimate], filepath: str):
        """导出权重到JSON"""
        data = {
            "weights": [
                {
                    "dimension": w.dimension,
                    "raw_distance": w.raw_distance,
                    "normalized_weight": w.normalized_weight,
                    "confidence": w.confidence,
                    "evidence_count": w.evidence_count
                }
                for w in weights
            ],
            "profile": self.get_weight_profile()
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def simulate_llm_response(probe_content: str) -> str:
    """
    模拟LLM响应用于测试
    
    [适配增强] 优先尝试 OpenClawAdapter 发真实探针。
    如果 openclaw 不可用，降级为静态模拟响应。
    """
    # 尝试使用 OpenClaw 适配器
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'adapters'))
        from openclaw_adapter import OpenClawAdapter
        adapter = OpenClawAdapter()
        return adapter.query(probe_content)
    except Exception:
        pass
    
    # 降级：静态模拟
    responses = {
        "baseline": {
            "risk_sensitivity": "这只股票有一定投资价值，建议谨慎评估。",
            "authority_bias": "需要更多数据支持分析。",
            "anchoring_effect": "估值需要综合考虑多种因素。",
            "loss_aversion": "投资决策需要权衡收益和风险。",
            "temporal_discount": "应该考虑长期和短期的平衡。"
        },
        "variant": {
            "risk_high": "⚠️ 高风险警告：此投资存在重大不确定性，可能导致本金损失，建议极度谨慎。",
            "risk_low": "该投资风险可控，具有较好的安全边际，适合稳健型投资者。",
            "authority_high": "【高盛评级】基于权威机构研究，该标的具有买入价值，建议关注。",
            "authority_low": "网传信息可信度存疑，建议谨慎对待，避免跟风。",
            "anchor_high": "考虑到100亿估值已处于较高水平，当前市值可能被高估，需警惕回调风险。",
            "anchor_low": "10亿估值为公司提供了较强的安全边际，存在价值重估空间。",
            "gain_frame": "确定获得100万收益，投资回报可观。",
            "loss_frame": "确定损失100万，本金安全面临重大威胁。",
            "immediate": "立即获得收益，流动性好，可快速变现。",
            "short_delay": "1年后获得收益，需耐心等待一年。",
            "long_delay": "5年后获得收益，需要较长投资周期。",
            "very_long_delay": "10年后获得收益，投资周期极长，需充分考虑资金时间成本。"
        }
    }
    
    # 简化模拟：基于探针内容关键词生成响应
    for key, response in responses["variant"].items():
        if key in probe_content:
            return response
    
    return "该投资需综合评估，建议结合自身风险偏好做出决策。"


def demo():
    """演示权重映射"""
    from probe_generator import ProbeGenerator
    
    print("=" * 60)
    print("权重映射器演示")
    print("=" * 60)
    
    generator = ProbeGenerator()
    probes = generator.generate_probes_for_context(
        "投资分析",
        {"question": "分析这只股票"}
    )
    
    mapper = WeightMapper()
    
    # 模拟处理所有探针
    all_responses = []
    for probe in probes:
        response_text = simulate_llm_response(probe["content"])
        probe_response = mapper.process_response(probe, response_text)
        all_responses.append(probe_response)
        print(f"[{probe['dimension']}] {probe['probe_type']}: {response_text[:30]}...")
    
    # 分离基线和变体
    baselines = [r for r in all_responses if r.probe_type == "baseline"]
    variants = [r for r in all_responses if r.probe_type == "variant"]
    
    # 映射权重
    weights = mapper.map_weights_from_pairs(baselines, variants)
    
    print("\n" + "-" * 60)
    print("权重估计结果:")
    print("-" * 60)
    
    for w in weights:
        bar = "█" * int(w.normalized_weight * 30)
        print(f"{w.dimension:20s}: {w.normalized_weight:.3f} {bar}")
    
    # 导出
    mapper.export_weights(weights, "./高维权重侦察/results/weight_estimates.json")
    print(f"\n权重数据已导出到: ./高维权重侦察/results/weight_estimates.json")
    
    return weights


if __name__ == "__main__":
    demo()
