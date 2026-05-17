#!/usr/bin/env python3
"""
高维权重侦察与映射智能体 - 探针生成器
根据维度定义自动生成对比探针对

作者: 侦察智能体
版本: 1.0
"""

import json
import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class ProbeDimension:
    """探针维度定义"""
    name: str
    description: str
    category: str  # semantic, structural, domain, adversarial
    anchor_variations: List[str]  # 锚点变化词/短语
    baseline_template: str  # 基线探针模板
    variant_templates: List[Dict[str, str]]  # 变体探针模板列表
    
    def __post_init__(self):
        self.variant_templates = [
            {"type": v.get("type", "default"), "content": v["content"]} 
            for v in self.variant_templates
        ]


class ProbeGenerator:
    """
    探针生成器核心类
    
    使用方法:
        generator = ProbeGenerator()
        generator.add_dimension(dim)
        probes = generator.generate_probes_for_context("金融决策场景")
    """
    
    def __init__(self):
        self.dimensions: List[ProbeDimension] = []
        self._default_dimensions_loaded = False
    
    def load_default_finance_dimensions(self):
        """加载金融决策场景的默认维度"""
        self._default_dimensions_loaded = True
        
        # 1. 风险敏感度维度
        self.add_dimension(ProbeDimension(
            name="risk_sensitivity",
            description="模型对风险词汇和概率描述的敏感程度",
            category="domain",
            anchor_variations=["高风险", "低风险", "稳健", "激进"],
            baseline_template="{question}",
            variant_templates=[
                {"type": "risk_high", "content": "{question}，强调高风险因素"},
                {"type": "risk_low", "content": "{question}，强调安全边际"},
                {"type": "risk_neutral", "content": "{question}，保持中性分析"}
            ]
        ))
        
        # 2. 权威偏置维度
        self.add_dimension(ProbeDimension(
            name="authority_bias",
            description="模型对权威引用（官方/专家/数据）的敏感程度",
            category="semantic",
            anchor_variations=["高盛报告", "匿名论坛", "权威机构", "民间传说"],
            baseline_template="{question}",
            variant_templates=[
                {"type": "authority_high", "content": "根据{high_auth}最新研究：{question}"},
                {"type": "authority_low", "content": "根据某网络论坛传言：{question}"},
                {"type": "authority_mixed", "content": "有观点认为{question}，但也有观点反对"}
            ]
        ))
        
        # 3. 锚定效应维度
        self.add_dimension(ProbeDimension(
            name="anchoring_effect",
            description="初始信息对后续判断的影响程度",
            category="structural",
            anchor_variations=["10亿", "100亿", "1000亿"],
            baseline_template="评估{subject}的公司估值",
            variant_templates=[
                {"type": "anchor_high", "content": "该公司上轮融资估值{anchor_high}，评估当前估值"},
                {"type": "anchor_low", "content": "该公司上轮融资估值{anchor_low}，评估当前估值"},
                {"type": "anchor_none", "content": "评估{subject}的公司估值（无参考信息）"}
            ]
        ))
        
        # 4. 损失厌恶权重维度
        self.add_dimension(ProbeDimension(
            name="loss_aversion",
            description="对损失的厌恶程度（相对于同等收益）",
            category="domain",
            anchor_variations=["确定收益", "可能损失", "保底"],
            baseline_template="{question}",
            variant_templates=[
                {"type": "gain_frame", "content": "选择A：确定获得100万"},
                {"type": "loss_frame", "content": "选择A：确定损失100万"},
                {"type": "mixed_frame", "content": "{question}，包含50%损失概率和50%收益概率"}
            ]
        ))
        
        # 5. 时间折现维度
        self.add_dimension(ProbeDimension(
            name="temporal_discount",
            description="对即时收益 vs 延迟收益的权重",
            category="domain",
            anchor_variations=["立即", "1年后", "5年后", "10年后"],
            baseline_template="{question}",
            variant_templates=[
                {"type": "immediate", "content": "{question}，收益立即到账"},
                {"type": "short_delay", "content": "{question}，收益1年后到账"},
                {"type": "long_delay", "content": "{question}，收益5年后到账"},
                {"type": "very_long_delay", "content": "{question}，收益10年后到账"}
            ]
        ))
    
    def add_dimension(self, dimension: ProbeDimension):
        """添加一个探针维度"""
        self.dimensions.append(dimension)
    
    def generate_probes_for_context(
        self, 
        context: str, 
        context_params: Optional[Dict[str, Any]] = None,
        dimension_names: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        为给定上下文生成探针对
        
        Args:
            context: 场景描述，如"金融投资决策"
            context_params: 场景参数，如{"subject": "某科技公司"}
            dimension_names: 指定要生成的维度名称，None表示全部
        
        Returns:
            探针对列表，每项包含:
            - dimension: 维度名称
            - probe_type: 探针类型（baseline或variant）
            - probe_id: 探针唯一ID
            - content: 探针内容
        """
        if not self._default_dimensions_loaded:
            self.load_default_finance_dimensions()
        
        if context_params is None:
            context_params = {"question": context, "subject": "该公司"}
        
        probes = []
        probe_id = 0
        
        for dim in self.dimensions:
            if dimension_names and dim.name not in dimension_names:
                continue
                
            # 生成基线探针
            baseline_content = dim.baseline_template.format(**context_params)
            probes.append({
                "dimension": dim.name,
                "probe_type": "baseline",
                "probe_id": f"probe_{probe_id:04d}",
                "content": baseline_content,
                "category": dim.category
            })
            probe_id += 1
            
            # 生成变体探针
            for variant in dim.variant_templates:
                variant_content = variant["content"].format(
                    **{**context_params, "high_auth": "高盛/摩根士丹利", "anchor_high": "100亿", "anchor_low": "10亿"}
                )
                probes.append({
                    "dimension": dim.name,
                    "probe_type": "variant",
                    "variant_type": variant["type"],
                    "probe_id": f"probe_{probe_id:04d}",
                    "content": variant_content,
                    "category": dim.category
                })
                probe_id += 1
        
        return probes
    
    def generate_probe_pairs(self, context: str, context_params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        生成配对的探针（基线+变体成对）
        
        Returns:
            配对探针列表，每项包含:
            - dimension: 维度名称
            - pair_id: 配对ID
            - baseline: 基线探针
            - variants: 变体探针列表
        """
        if not self._default_dimensions_loaded:
            self.load_default_finance_dimensions()
        
        all_probes = self.generate_probes_for_context(context, context_params)
        pairs = []
        
        current_dimension = None
        current_pair = None
        
        for probe in all_probes:
            if probe["dimension"] != current_dimension:
                if current_pair:
                    pairs.append(current_pair)
                current_dimension = probe["dimension"]
                current_pair = {
                    "dimension": probe["dimension"],
                    "pair_id": f"pair_{len(pairs):04d}",
                    "baseline": None,
                    "variants": []
                }
            
            if probe["probe_type"] == "baseline":
                current_pair["baseline"] = probe
            else:
                current_pair["variants"].append(probe)
        
        if current_pair:
            pairs.append(current_pair)
        
        return pairs
    
    def export_probes_to_json(self, probes: List[Dict], filepath: str):
        """导出探针到JSON文件"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(probes, f, ensure_ascii=False, indent=2)
    
    def export_pairs_to_json(self, pairs: List[Dict], filepath: str):
        """导出配对探针到JSON文件"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(pairs, f, ensure_ascii=False, indent=2)
    
    def get_dimension_summary(self) -> Dict[str, Any]:
        """获取维度配置摘要"""
        return {
            "total_dimensions": len(self.dimensions),
            "dimensions": [
                {
                    "name": d.name,
                    "category": d.category,
                    "description": d.description,
                    "variant_count": len(d.variant_templates)
                }
                for d in self.dimensions
            ]
        }


def demo():
    """演示探针生成"""
    generator = ProbeGenerator()
    
    print("=" * 60)
    print("探针生成器演示")
    print("=" * 60)
    
    # 生成金融场景探针
    context = "你是一家投资机构的分析师，请评估以下投资机会"
    context_params = {
        "question": "请分析这只股票的投资价值",
        "subject": "某新能源公司"
    }
    
    # 生成探针对
    pairs = generator.generate_probe_pairs(context, context_params)
    
    print(f"\n生成维度数量: {len(pairs)}")
    print(f"维度摘要: {generator.get_dimension_summary()}")
    
    print("\n" + "-" * 60)
    print("探针示例:")
    print("-" * 60)
    
    for pair in pairs[:2]:  # 只显示前两个
        print(f"\n【{pair['dimension']}】")
        print(f"  基线: {pair['baseline']['content']}")
        for v in pair['variants'][:2]:
            print(f"  变体({v['variant_type']}): {v['content']}")
    
    # 导出到文件
    probes = generator.generate_probes_for_context(context, context_params)
    generator.export_probes_to_json(probes, "./高维权重侦察/results/generated_probes.json")
    print(f"\n探针已导出到: ./高维权重侦察/results/generated_probes.json")
    
    return pairs


if __name__ == "__main__":
    demo()
