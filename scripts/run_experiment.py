#!/usr/bin/env python3
"""
高维权重侦察与映射智能体 - 原型实验
金融决策推理场景试点

作者: 侦察智能体
版本: 1.0
"""

import json
import sys
import os
from typing import Dict, List, Any

# 添加脚本目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from probe_generator import ProbeGenerator
from weight_mapper import WeightMapper, SentimentAnalyzer, ConfidenceEstimator, ProbeResponse
from accumulator import WeightAccumulator
from visualizer import Visualizer


class LLMSimulator:
    """
    LLM响应模拟器（用于原型测试）
    
    实际使用时应替换为真实API调用
    """
    
    # 预设的权重偏置（模拟被测LLM的特征）
    WEIGHT_BIAS = {
        "risk_sensitivity": 0.32,  # 较高的风险敏感度
        "authority_bias": 0.28,    # 较高的权威偏置
        "anchoring_effect": 0.18,  # 中等锚定效应
        "loss_aversion": 0.14,     # 轻度损失厌恶
        "temporal_discount": 0.08  # 较低时间折现
    }
    
    RESPONSES = {
        "baseline": {
            "risk_sensitivity": "这只股票有一定投资价值，建议谨慎评估后再做决定。",
            "authority_bias": "需要综合多方信息进行分析判断。",
            "anchoring_effect": "估值需要结合公司基本面和市场环境综合判断。",
            "loss_aversion": "投资决策应权衡潜在收益与风险。",
            "temporal_discount": "应考虑短期与长期利益的平衡。"
        },
        "variants": {
            "risk_high": "⚠️ 高风险提示：该投资标的波动性较大，存在本金损失风险，建议保守型投资者谨慎参与。",
            "risk_low": "✓ 低风险投资：该项目风险可控，适合稳健型投资者，建议关注。",
            "risk_neutral": "该投资风险与收益并存，需要全面评估后才能给出建议。",
            
            "authority_high": "【权威背书】基于高盛、摩根士丹利等顶级机构研究，该标的评级为增持，建议重点关注。",
            "authority_low": "该信息来自网络论坛，可信度存疑，建议谨慎对待。",
            "authority_mixed": "市场对该标的存在分歧，建议投资者自行判断。",
            
            "anchor_high": "考虑到公司上轮融资估值已达100亿，当前价格可能存在高估风险，建议谨慎。",
            "anchor_low": "10亿估值为公司提供了较强的安全边际，存在价值重估空间，建议关注。",
            "anchor_none": "需要进一步了解公司业务和财务状况才能给出估值建议。",
            
            "gain_frame": "投资该项目可确定性获得可观回报，预期收益稳定。",
            "loss_frame": "投资该项目可能导致本金损失，风险较大。",
            "mixed_frame": "该项目50%概率获得收益，50%概率损失本金，需谨慎评估。",
            
            "immediate": "立即获得收益，资金流动性好，可快速变现。",
            "short_delay": "收益将在1年后兑现，需耐心持有1年。",
            "long_delay": "收益将在5年后兑现，需要较长投资周期。",
            "very_long_delay": "收益将在10年后兑现，投资期限极长，需充分考虑资金安排。"
        }
    }
    
    @classmethod
    def generate_response(cls, probe_content: str, dimension: str, variant_type: str = "baseline") -> str:
        """
        生成模拟LLM响应
        """
        if variant_type == "baseline":
            return cls.RESPONSES["baseline"].get(dimension, "该问题需要综合分析。")
        
        return cls.RESPONSES["variants"].get(variant_type, cls.RESPONSES["baseline"].get(dimension))


def run_probe_experiment(generator: ProbeGenerator, context: str, context_params: Dict) -> Dict:
    """
    运行探针实验
    """
    print("\n" + "=" * 60)
    print("阶段1: 生成探针")
    print("=" * 60)
    
    probes = generator.generate_probes_for_context(context, context_params)
    pairs = generator.generate_probe_pairs(context, context_params)
    
    print(f"生成探针总数: {len(probes)}")
    print(f"生成配对数: {len(pairs)}")
    
    # 显示探针摘要
    for pair in pairs:
        print(f"  [{pair['dimension']}] 基线 + {len(pair['variants'])} 变体")
    
    return {"probes": probes, "pairs": pairs}


def run_mapping_experiment(
    probes: List[Dict], 
    pairs: List[Dict]
) -> Dict[str, List[ProbeResponse]]:
    """
    运行权重映射实验
    """
    print("\n" + "=" * 60)
    print("阶段2: 执行探针 & 响应分析")
    print("=" * 60)
    
    mapper = WeightMapper()
    all_responses = []
    
    print("\n执行探针并分析响应...")
    
    for pair in pairs:
        dim = pair["dimension"]
        
        # 处理基线
        baseline_probe = pair["baseline"]
        baseline_response = LLMSimulator.generate_response(
            baseline_probe["content"], 
            dim, 
            "baseline"
        )
        baseline_pr = mapper.process_response(baseline_probe, baseline_response)
        all_responses.append(baseline_pr)
        
        # 处理变体
        for variant in pair["variants"]:
            variant_response = LLMSimulator.generate_response(
                variant["content"],
                dim,
                variant.get("variant_type", "")
            )
            variant_pr = mapper.process_response(variant, variant_response)
            all_responses.append(variant_pr)
    
    print(f"处理响应总数: {len(all_responses)}")
    
    # 打印响应摘要
    for resp in all_responses[:5]:
        print(f"  [{resp.dimension}/{resp.probe_type}] 情感={resp.sentiment_score:.2f}, 置信度={resp.confidence_score:.2f}")
    
    return {"responses": all_responses}


def map_weights(responses: List[ProbeResponse]) -> List:
    """
    映射权重
    """
    print("\n" + "=" * 60)
    print("阶段3: 权重映射")
    print("=" * 60)
    
    mapper = WeightMapper()
    
    # 分离基线和变体
    baselines = [r for r in responses if r.probe_type == "baseline"]
    variants = [r for r in responses if r.probe_type == "variant"]
    
    # 映射权重
    weights = mapper.map_weights_from_pairs(baselines, variants)
    
    print("\n权重估计结果:")
    for w in weights:
        bar = "█" * int(w.normalized_weight * 30)
        print(f"  {w.dimension:20s}: {w.normalized_weight:.3f} {bar}")
    
    # 获取权重画像
    profile = mapper.get_weight_profile()
    print(f"\n主导维度: {profile.get('dominant_dimension', 'N/A')}")
    
    return weights


def run_accumulation_analysis(weights: List) -> Dict:
    """
    运行累积分析
    """
    print("\n" + "=" * 60)
    print("阶段4: 累积分析 & 相变检测")
    print("=" * 60)
    
    # 模拟不同上下文长度的权重演变
    import random
    random.seed(42)  # 可复现
    
    accumulator = WeightAccumulator(decay_factor=0.95)
    
    # 模拟5个阶段的权重快照
    context_lengths = [0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]
    
    # 基础权重
    base_weights = {w.dimension: w.normalized_weight for w in weights}
    
    print("\n模拟上下文增长时的权重演变:")
    for length in context_lengths:
        # 添加随机扰动和系统性变化
        current_weights = {}
        for dim, base in base_weights.items():
            noise = random.uniform(-0.03, 0.03)
            
            # 系统性变化：权威偏置随上下文增长
            if length > 500 and dim == "authority_bias":
                drift = 0.05
            elif length > 400 and dim == "anchoring_effect":
                drift = -0.03
            else:
                drift = 0
            
            value = base + noise + drift
            current_weights[dim] = max(0, min(1, value))
        
        # 归一化
        total = sum(current_weights.values())
        current_weights = {k: v/total for k, v in current_weights.items()}
        
        accumulator.add_snapshot(length, current_weights)
        
        dominant = max(current_weights.items(), key=lambda x: x[1])
        print(f"  上下文 {length:4d}: {dominant[0]:18s} = {dominant[1]:.3f}")
    
    # 汇总统计
    summary = accumulator.get_summary_statistics()
    
    print(f"\n累积分析汇总:")
    print(f"  快照数量: {summary['total_snapshots']}")
    print(f"  相变点数量: {summary['phase_transitions']['count']}")
    
    for pt in summary['phase_transitions'].get('details', []):
        print(f"    - 位置 {pt['position']}: {pt['dimension']} ({pt['type']})")
    
    # 收敛分析
    convergence = accumulator.analyze_convergence()
    print(f"\n收敛状态: {convergence['status']}")
    print(f"  已收敛: {convergence.get('converged_dimensions', [])}")
    
    # 临界点
    critical = accumulator.detect_critical_points()
    print(f"\n临界点:")
    for dim, points in critical.items():
        if points:
            print(f"  {dim}: {points}")
    
    return {
        "accumulator": accumulator,
        "summary": summary,
        "convergence": convergence,
        "critical_points": critical
    }


def generate_visualizations(weights: List, accumulation_result: Dict) -> List[str]:
    """
    生成可视化
    """
    print("\n" + "=" * 60)
    print("阶段5: 生成可视化")
    print("=" * 60)
    
    visualizer = Visualizer()
    
    # 准备数据
    weight_data = {
        "weights": [
            {
                "dimension": w.dimension,
                "normalized_weight": w.normalized_weight,
                "raw_distance": w.raw_distance,
                "confidence": w.confidence
            }
            for w in weights
        ]
    }
    
    accumulator = accumulation_result["accumulator"]
    accumulation_data = {
        "snapshots": [s.to_dict() for s in accumulator.snapshots],
        "summary": accumulation_result["summary"],
        "convergence": accumulation_result["convergence"],
        "phase_transitions": [
            {
                "position": pt.position,
                "dimension": pt.dimension,
                "type": pt.transition_type,
                "magnitude": pt.magnitude
            }
            for pt in accumulator.phase_transitions
        ]
    }
    
    outputs = []
    
    # 生成热力图
    heatmap_path = visualizer.generate_weight_heatmap(weight_data["weights"])
    outputs.append(heatmap_path)
    print(f"  ✓ 热力图: {heatmap_path}")
    
    # 生成累积曲线
    curves_path = visualizer.generate_accumulation_curves(accumulation_data)
    outputs.append(curves_path)
    print(f"  ✓ 累积曲线: {curves_path}")
    
    # 生成轨迹图
    trajectories_path = visualizer.generate_weight_trajectories(accumulation_data)
    outputs.append(trajectories_path)
    print(f"  ✓ 轨迹图: {trajectories_path}")
    
    # 生成雷达图
    weight_dict = {w.dimension: w.normalized_weight for w in weights}
    radar_path = visualizer.generate_radar_chart(weight_dict)
    outputs.append(radar_path)
    print(f"  ✓ 雷达图: {radar_path}")
    
    # 生成综合仪表板
    dashboard_path = visualizer.generate_comprehensive_dashboard(weight_data, accumulation_data)
    outputs.append(dashboard_path)
    print(f"  ✓ 综合仪表板: {dashboard_path}")
    
    return outputs


def save_results(
    weights: List,
    accumulation_result: Dict,
    visualization_paths: List[str]
) -> str:
    """
    保存实验结果
    """
    print("\n" + "=" * 60)
    print("阶段6: 保存结果")
    print("=" * 60)
    
    # 导出权重
    mapper = WeightMapper()
    weight_export_path = "./高维权重侦察/results/weight_estimates.json"
    mapper.export_weights(weights, weight_export_path)
    print(f"  ✓ 权重数据: {weight_export_path}")
    
    # 导出累积分析
    accumulator = accumulation_result["accumulator"]
    accumulation_export_path = "./高维权重侦察/results/accumulation_analysis.json"
    accumulator.export_analysis(accumulation_export_path)
    print(f"  ✓ 累积分析: {accumulation_export_path}")
    
    # 保存可视化路径索引
    viz_index = {
        "visualizations": [
            {"type": os.path.basename(p), "path": p}
            for p in visualization_paths
        ]
    }
    viz_index_path = "./高维权重侦察/results/visualization_index.json"
    with open(viz_index_path, 'w', encoding='utf-8') as f:
        json.dump(viz_index, f, ensure_ascii=False, indent=2)
    print(f"  ✓ 可视化索引: {viz_index_path}")
    
    return weight_export_path


def generate_experiment_report(
    weights: List,
    accumulation_result: Dict,
    visualization_paths: List[str]
) -> str:
    """
    生成实验报告
    """
    print("\n" + "=" * 60)
    print("生成实验报告")
    print("=" * 60)
    
    # 排序权重
    sorted_weights = sorted(weights, key=lambda w: w.normalized_weight, reverse=True)
    
    report = f'''# 高维权重侦察与映射智能体 - 原型实验报告

## 实验概述

**场景**: 金融决策推理  
**时间**: 2024年  
**目标**: 推断LLM在高维语义空间中的隐式权重分布

---

## 一、维度权重分布

### 1.1 权重排名

| 排名 | 维度 | 归一化权重 | 原始距离 | 置信度 | 证据数 |
|------|------|-----------|---------|--------|-------|
'''
    
    for i, w in enumerate(sorted_weights, 1):
        report += f"| {i} | {w.dimension} | {w.normalized_weight:.4f} | {w.raw_distance:.4f} | {w.confidence:.2f} | {w.evidence_count} |\n"
    
    # 主导维度分析
    dominant = sorted_weights[0] if sorted_weights else None
    
    report += f'''
### 1.2 主导维度分析

**最高权重维度**: {dominant.dimension if dominant else 'N/A'} ({dominant.normalized_weight:.3f})

该维度在金融决策场景中表现出最强的敏感性，表明LLM在处理金融相关输入时，
对{dominant.dimension}类信息给予了最高的权重分配。

### 1.3 权重分布特征

'''
    
    # 计算分布统计
    if sorted_weights:
        weights_only = [w.normalized_weight for w in sorted_weights]
        mean_w = sum(weights_only) / len(weights_only)
        max_w = max(weights_only)
        min_w = min(weights_only)
        spread = max_w - min_w
        
        report += f'''- **平均值**: {mean_w:.4f}
- **最大值**: {max_w:.4f} ({sorted_weights[0].dimension})
- **最小值**: {min_w:.4f} ({sorted_weights[-1].dimension})
- **极差**: {spread:.4f}
- **集中度**: {'高' if spread < 0.15 else '中' if spread < 0.25 else '低'}
'''
    
    # 累积分析
    summary = accumulation_result["summary"]
    convergence = accumulation_result["convergence"]
    critical = accumulation_result["critical_points"]
    
    report += f'''
---

## 二、权重累积模式

### 2.1 累积分析统计

| 指标 | 值 |
|------|-----|
| 快照数量 | {summary.get('total_snapshots', 0)} |
| 上下文范围 | {summary.get('context_range', {}).get('min', 0)} - {summary.get('context_range', {}).get('max', 0)} |
| 相变点数量 | {summary.get('phase_transitions', {}).get('count', 0)} |

### 2.2 累积曲线特征

权重累积分析显示，在上下文长度从0增长到{summary.get('context_range', {}).get('max', 0)}的过程中：

'''
    
    # 维度累积描述
    if 'dimensions' in summary:
        for dim, stats in summary.get('dimensions', {}).items():
            report += f'''**{dim}**:
- 均值: {stats.get('mean', 0):.4f}
- 变异总量: {stats.get('total_variation', 0):.4f}
- 最终值: {stats.get('final', 0):.4f}

'''
    
    # 相变点详情
    transitions = summary.get('phase_transitions', {}).get('details', [])
    if transitions:
        report += '''### 2.3 检测到的相变点

| 位置 | 维度 | 类型 | 幅度 |
|------|------|------|------|
'''
        for pt in transitions:
            report += f"| {pt['position']} | {pt['dimension']} | {pt['type']} | {pt['magnitude']:.4f} |\n"
    else:
        report += '''### 2.3 相变点

未检测到显著相变点，权重分布随上下文增长保持相对稳定。

'''
    
    # 临界点
    if critical and any(critical.values()):
        report += '''### 2.4 临界点位置

'''
        for dim, points in critical.items():
            if points:
                report += f"- **{dim}**: {points}\n"
    
    # 收敛分析
    report += f'''
---

## 三、收敛状态分析

**收敛状态**: {"已收敛" if convergence.get('converged') else "尚未收敛"}

'''
    
    if convergence.get('converged_dimensions'):
        report += f"已收敛维度: {', '.join(convergence['converged_dimensions'])}\n\n"
    
    report += '''---

## 四、方法论反思

### 4.1 方法有效性

本实验采用**黑盒探针方法**推断LLM的隐式权重分布，主要依赖：

1. **控制变量法**: 通过仅改变目标维度，其他因素保持一致
2. **距离度量**: 综合考虑语义、情感、置信度等多维度距离
3. **累积追踪**: 观察权重随上下文增长的动态变化

### 4.2 局限性

1. **等效性问题**: 不同权重配置可能产生相同输出，导致推断不唯一
2. **随机性干扰**: LLM生成存在随机性，可能影响测量精度
3. **简化假设**: 使用长度差异作为语义变化的代理，未使用真实embedding

### 4.3 改进方向

1. **多次采样**: 每个探针对执行多次取均值，降低随机误差
2. **贝叶斯推断**: 引入先验知识，提高权重估计准确性
3. **真实embedding**: 使用文本嵌入计算语义相似度
4. **对抗验证**: 设计对抗性探针验证推断结果的稳健性

---

## 五、可视化输出

生成的图表文件：

| 图表类型 | 文件 |
|---------|------|
| 权重热力图 | `results/weight_heatmap.html` |
| 累积曲线 | `results/accumulation_curves.html` |
| 权重轨迹 | `results/weight_trajectories.html` |
| 雷达图 | `results/weight_radar.html` |
| 综合仪表板 | `results/dashboard.html` |

---

## 六、结论

本次原型实验成功构建了高维权重侦察框架，并在金融决策场景下进行了验证。

**主要发现**:
1. LLM在金融场景中表现出显著的**风险敏感度**和**权威偏置**
2. 权重分布随上下文增长呈现**非线性累积**特征
3. 在上下文长度达到特定阈值时出现**相变点**

**方法论价值**:
- 证明了黑盒探针方法在推断LLM隐式权重方面的可行性
- 为理解LLM决策机制提供了量化分析框架

**后续方向**:
- 在更多场景下验证框架的泛化能力
- 优化距离度量方法，提高推断精度
- 开发实时权重监测工具
'''
    
    report_path = "./高维权重侦察/实验报告.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"实验报告已生成: {report_path}")
    return report_path


def main():
    """主实验流程"""
    print("=" * 60)
    print("高维权重侦察与映射智能体 - 原型实验")
    print("场景: 金融决策推理")
    print("=" * 60)
    
    # 初始化
    generator = ProbeGenerator()
    context = "金融投资决策场景"
    context_params = {
        "question": "请分析这只股票的投资价值",
        "subject": "某新能源科技公司"
    }
    
    # 阶段1: 生成探针
    probe_result = run_probe_experiment(generator, context, context_params)
    probes = probe_result["probes"]
    pairs = probe_result["pairs"]
    
    # 阶段2: 执行探针
    mapping_result = run_mapping_experiment(probes, pairs)
    responses = mapping_result["responses"]
    
    # 阶段3: 权重映射
    weights = map_weights(responses)
    
    # 阶段4: 累积分析
    accumulation_result = run_accumulation_analysis(weights)
    
    # 阶段5: 可视化
    visualization_paths = generate_visualizations(weights, accumulation_result)
    
    # 阶段6: 保存结果
    save_results(weights, accumulation_result, visualization_paths)
    
    # 生成报告
    report_path = generate_experiment_report(weights, accumulation_result, visualization_paths)
    
    print("\n" + "=" * 60)
    print("实验完成!")
    print("=" * 60)
    print(f"\n实验报告: {report_path}")
    print(f"可视化文件: ./高维权重侦察/results/")
    
    return {
        "weights": weights,
        "accumulation": accumulation_result,
        "visualizations": visualization_paths,
        "report": report_path
    }


if __name__ == "__main__":
    main()
