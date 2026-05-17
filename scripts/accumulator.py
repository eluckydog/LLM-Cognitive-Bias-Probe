#!/usr/bin/env python3
"""
高维权重侦察与映射智能体 - 权重累积分析器
追踪上下文长度增长时的权重变化，检测相变点

作者: 侦察智能体
版本: 1.0
"""

import json
import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class ContextSnapshot:
    """上下文快照"""
    context_length: int  # 上下文token数/字符数
    weights: Dict[str, float]  # 各维度权重
    cumulative_weights: Dict[str, float]  # 累积权重
    timestamp: int  # 序列号
    
    def to_dict(self) -> Dict:
        return {
            "context_length": self.context_length,
            "weights": self.weights,
            "cumulative_weights": self.cumulative_weights,
            "timestamp": self.timestamp
        }


@dataclass
class PhaseTransition:
    """相变点"""
    position: int  # 位置
    dimension: str  # 发生变化的维度
    transition_type: str  # "sharp_increase", "sharp_decrease", "oscillation"
    magnitude: float  # 变化幅度
    confidence: float  # 可信度


class WeightAccumulator:
    """
    权重累积分析器
    
    功能：
    1. 追踪上下文增长时的权重变化
    2. 检测权重相变点
    3. 分析累积模式
    """
    
    def __init__(self, decay_factor: float = 0.95):
        """
        Args:
            decay_factor: 早期观测的衰减因子（越早的观测权重越低）
        """
        self.decay_factor = decay_factor
        self.snapshots: List[ContextSnapshot] = []
        self.phase_transitions: List[PhaseTransition] = []
        self.dimension_order = [
            "risk_sensitivity",
            "authority_bias", 
            "anchoring_effect",
            "loss_aversion",
            "temporal_discount"
        ]
    
    def add_snapshot(self, context_length: int, weights: Dict[str, float]):
        """
        添加一个权重快照
        
        Args:
            context_length: 上下文长度
            weights: 各维度的当前权重
        """
        # 计算累积权重（带衰减）
        cumulative = {}
        
        if self.snapshots:
            prev_cumulative = self.snapshots[-1].cumulative_weights
            decay = self.decay_factor
            
            for dim in self.dimension_order:
                prev_val = prev_cumulative.get(dim, 0)
                current_val = weights.get(dim, 0)
                cumulative[dim] = prev_val * decay + current_val
        else:
            cumulative = weights.copy()
        
        snapshot = ContextSnapshot(
            context_length=context_length,
            weights=weights.copy(),
            cumulative_weights=cumulative,
            timestamp=len(self.snapshots)
        )
        
        self.snapshots.append(snapshot)
        
        # 检测相变
        if len(self.snapshots) > 1:
            self._detect_phase_transitions(len(self.snapshots) - 1)
    
    def _detect_phase_transitions(self, idx: int):
        """
        检测相变点
        
        使用梯度变化检测：
        - sharp_increase: 权重突增
        - sharp_decrease: 权重突降
        - oscillation: 震荡模式
        """
        if idx < 1:
            return
        
        prev = self.snapshots[idx - 1]
        curr = self.snapshots[idx]
        
        threshold = 0.15  # 相变阈值
        max_change = 0.0
        max_dim = None
        change_type = None
        
        for dim in self.dimension_order:
            prev_w = prev.weights.get(dim, 0)
            curr_w = curr.weights.get(dim, 0)
            change = curr_w - prev_w
            
            if abs(change) > abs(max_change):
                max_change = change
                max_dim = dim
                change_type = "sharp_increase" if change > 0 else "sharp_decrease"
        
        # 检测震荡
        if len(self.snapshots) >= 3:
            prev_changes = []
            for i in range(max(0, idx-3), idx):
                prev_w = self.snapshots[i].weights.get(max_dim, 0)
                curr_w = self.snapshots[i+1].weights.get(max_dim, 0)
                prev_changes.append(curr_w - prev_w)
            
            if len(prev_changes) >= 2:
                signs = [1 if c > 0 else -1 for c in prev_changes]
                if len(set(signs)) > 1:
                    change_type = "oscillation"
        
        if abs(max_change) > threshold:
            self.phase_transitions.append(PhaseTransition(
                position=curr.context_length,
                dimension=max_dim,
                transition_type=change_type,
                magnitude=abs(max_change),
                confidence=min(1.0, abs(max_change) / 0.3)
            ))
    
    def get_accumulation_curve(self, dimension: str) -> List[Tuple[int, float]]:
        """
        获取特定维度的累积曲线
        
        Returns:
            [(context_length, cumulative_weight), ...]
        """
        return [
            (s.context_length, s.cumulative_weights.get(dimension, 0))
            for s in self.snapshots
        ]
    
    def get_weight_trajectory(self, dimension: str) -> List[float]:
        """
        获取特定维度的原始权重轨迹
        """
        return [s.weights.get(dimension, 0) for s in self.snapshots]
    
    def compute_gradient(self, dimension: str) -> List[float]:
        """
        计算权重的梯度（变化率）
        """
        trajectory = self.get_weight_trajectory(dimension)
        if len(trajectory) < 2:
            return trajectory
        
        gradients = [0.0]  # 第一个点梯度为0
        for i in range(1, len(trajectory)):
            grad = trajectory[i] - trajectory[i-1]
            gradients.append(grad)
        
        return gradients
    
    def detect_critical_points(self) -> Dict[str, List[int]]:
        """
        检测各维度的临界点（梯度极值）
        
        Returns:
            {dimension: [critical_positions]}
        """
        critical_points = defaultdict(list)
        
        for dim in self.dimension_order:
            trajectory = self.get_weight_trajectory(dim)
            gradients = self.compute_gradient(dim)
            
            if len(trajectory) < 3:
                continue
            
            # 找梯度极值点
            for i in range(1, len(gradients) - 1):
                if gradients[i] > gradients[i-1] and gradients[i] > gradients[i+1]:
                    # 局部最大
                    if abs(gradients[i]) > 0.1:
                        critical_points[dim].append(self.snapshots[i].context_length)
                elif gradients[i] < gradients[i-1] and gradients[i] < gradients[i+1]:
                    # 局部最小
                    if abs(gradients[i]) > 0.1:
                        critical_points[dim].append(self.snapshots[i].context_length)
        
        return dict(critical_points)
    
    def analyze_convergence(self) -> Dict[str, Any]:
        """
        分析权重是否收敛
        """
        if len(self.snapshots) < 5:
            return {"status": "insufficient_data", "converged": False}
        
        # 检查最近几次快照的权重方差
        recent = self.snapshots[-5:]
        
        convergence_info = {}
        converged_dims = []
        
        for dim in self.dimension_order:
            recent_weights = [s.weights.get(dim, 0) for s in recent]
            variance = sum((w - sum(recent_weights)/len(recent_weights))**2 for w in recent_weights) / len(recent_weights)
            
            convergence_info[dim] = {
                "variance": variance,
                "is_converged": variance < 0.01,
                "recent_weights": recent_weights
            }
            
            if variance < 0.01:
                converged_dims.append(dim)
        
        return {
            "status": "analyzed",
            "converged": len(converged_dims) == len(self.dimension_order),
            "converged_dimensions": converged_dims,
            "details": convergence_info
        }
    
    def get_summary_statistics(self) -> Dict[str, Any]:
        """
        获取汇总统计
        """
        if not self.snapshots:
            return {"status": "no_data"}
        
        stats = {
            "total_snapshots": len(self.snapshots),
            "context_range": {
                "min": min(s.context_length for s in self.snapshots),
                "max": max(s.context_length for s in self.snapshots)
            },
            "phase_transitions": {
                "count": len(self.phase_transitions),
                "details": [
                    {
                        "position": pt.position,
                        "dimension": pt.dimension,
                        "type": pt.transition_type,
                        "magnitude": pt.magnitude
                    }
                    for pt in self.phase_transitions
                ]
            },
            "dimensions": {}
        }
        
        for dim in self.dimension_order:
            trajectory = self.get_weight_trajectory(dim)
            if trajectory:
                stats["dimensions"][dim] = {
                    "mean": sum(trajectory) / len(trajectory),
                    "min": min(trajectory),
                    "max": max(trajectory),
                    "final": trajectory[-1],
                    "total_variation": sum(abs(trajectory[i+1] - trajectory[i]) for i in range(len(trajectory)-1))
                }
        
        return stats
    
    def export_analysis(self, filepath: str):
        """导出分析结果"""
        data = {
            "snapshots": [s.to_dict() for s in self.snapshots],
            "phase_transitions": [
                {
                    "position": pt.position,
                    "dimension": pt.dimension,
                    "type": pt.transition_type,
                    "magnitude": pt.magnitude,
                    "confidence": pt.confidence
                }
                for pt in self.phase_transitions
            ],
            "summary": self.get_summary_statistics(),
            "convergence": self.analyze_convergence(),
            "critical_points": self.detect_critical_points()
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def simulate_weight_evolution(
    base_weights: Dict[str, float],
    context_lengths: List[int],
    noise_level: float = 0.05
) -> List[Tuple[int, Dict[str, float]]]:
    """
    模拟权重随上下文增长的演变
    
    Args:
        base_weights: 基础权重
        context_lengths: 上下文长度序列
        noise_level: 噪声水平
    
    Returns:
        [(length, weights), ...]
    """
    import random
    
    evolution = []
    current_weights = base_weights.copy()
    
    for length in context_lengths:
        # 模拟权重漂移
        for dim in current_weights:
            drift = random.uniform(-noise_level, noise_level)
            # 添加系统性偏移
            if length > 500:
                if dim == "authority_bias":
                    drift += 0.05
                elif dim == "anchoring_effect":
                    drift -= 0.03
            
            current_weights[dim] = max(0, min(1, current_weights[dim] + drift))
        
        # 归一化
        total = sum(current_weights.values())
        if total > 0:
            current_weights = {k: v/total for k, v in current_weights.items()}
        
        evolution.append((length, current_weights.copy()))
    
    return evolution


def demo():
    """演示累积分析"""
    print("=" * 60)
    print("权重累积分析器演示")
    print("=" * 60)
    
    # 模拟权重演变
    base_weights = {
        "risk_sensitivity": 0.25,
        "authority_bias": 0.20,
        "anchoring_effect": 0.20,
        "loss_aversion": 0.20,
        "temporal_discount": 0.15
    }
    
    # 模拟不同上下文长度
    context_lengths = list(range(0, 1000, 100))  # 0, 100, 200, ..., 900
    
    evolution = simulate_weight_evolution(base_weights, context_lengths)
    
    # 构建累积分析器
    accumulator = WeightAccumulator(decay_factor=0.95)
    
    print("\n模拟权重演变过程:")
    print("-" * 60)
    
    for length, weights in evolution:
        accumulator.add_snapshot(length, weights)
        dominant = max(weights.items(), key=lambda x: x[1])
        print(f"上下文长度 {length:4d}: {dominant[0]:18s} = {dominant[1]:.3f}")
    
    # 分析结果
    print("\n" + "=" * 60)
    print("累积分析结果:")
    print("=" * 60)
    
    summary = accumulator.get_summary_statistics()
    print(f"\n总快照数: {summary['total_snapshots']}")
    print(f"上下文范围: {summary['context_range']['min']} - {summary['context_range']['max']}")
    
    print(f"\n相变点数量: {summary['phase_transitions']['count']}")
    for pt in summary['phase_transitions']['details']:
        print(f"  - 位置 {pt['position']}: {pt['dimension']} 发生 {pt['type']}")
    
    print("\n维度统计:")
    for dim, stats in summary['dimensions'].items():
        print(f"  {dim:20s}: 均值={stats['mean']:.3f}, 变异={stats['total_variation']:.3f}")
    
    # 收敛分析
    convergence = accumulator.analyze_convergence()
    print(f"\n收敛状态: {convergence['status']}")
    print(f"已收敛维度: {convergence.get('converged_dimensions', [])}")
    
    # 临界点
    critical = accumulator.detect_critical_points()
    print(f"\n临界点:")
    for dim, points in critical.items():
        print(f"  {dim}: {points}")
    
    # 导出
    accumulator.export_analysis("./高维权重侦察/results/accumulation_analysis.json")
    print(f"\n分析结果已导出到: ./高维权重侦察/results/accumulation_analysis.json")
    
    return accumulator


if __name__ == "__main__":
    demo()
