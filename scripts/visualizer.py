#!/usr/bin/env python3
"""
高维权重侦察与映射智能体 - 可视化器
生成热力图、曲线图、雷达图等可视化输出

作者: 侦察智能体
版本: 1.0
"""

import json
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class ChartConfig:
    """图表配置"""
    title: str
    xlabel: str
    ylabel: str
    width: int = 800
    height: int = 600
    theme: str = "light"  # light or dark


class HTMLChartGenerator:
    """HTML图表生成器（使用纯HTML/CSS/JS，不依赖外部库）"""
    
    @staticmethod
    def generate_heatmap_html(
        data: Dict[str, float],
        title: str = "权重热力图",
        output_path: str = "./高维权重侦察/results/heatmap.html"
    ) -> str:
        """生成热力图HTML"""
        
        # 排序数据
        sorted_data = sorted(data.items(), key=lambda x: x[1], reverse=True)
        dimensions = [d[0] for d in sorted_data]
        values = [d[1] for d in sorted_data]
        
        # 颜色生成函数
        def get_color(value: float) -> str:
            """将0-1的值映射到红-黄-绿渐变"""
            if value < 0.5:
                r = int(255 * (value * 2))
                g = int(200 + 55 * (value * 2))
            else:
                r = int(255 * (1 - (value - 0.5) * 2))
                g = int(200 + 55 * (1 - (value - 0.5) * 2))
            b = 50
            return f"rgb({r},{g},{b})"
        
        html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            padding: 40px;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}
        h1 {{
            color: #fff;
            text-align: center;
            margin-bottom: 30px;
            font-weight: 300;
            letter-spacing: 2px;
        }}
        .heatmap {{
            background: rgba(255,255,255,0.95);
            border-radius: 16px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        .heatmap-row {{
            display: flex;
            align-items: center;
            margin-bottom: 12px;
        }}
        .label {{
            width: 180px;
            color: #333;
            font-size: 14px;
            font-weight: 500;
        }}
        .bar-container {{
            flex: 1;
            height: 36px;
            background: #e0e0e0;
            border-radius: 6px;
            overflow: hidden;
            position: relative;
        }}
        .bar {{
            height: 100%;
            border-radius: 6px;
            transition: width 0.8s ease-out;
            display: flex;
            align-items: center;
            padding-left: 12px;
        }}
        .bar-value {{
            color: #fff;
            font-weight: bold;
            font-size: 14px;
            text-shadow: 0 1px 2px rgba(0,0,0,0.3);
        }}
        .legend {{
            display: flex;
            justify-content: space-between;
            margin-top: 20px;
            padding: 0 10px;
            color: #666;
            font-size: 12px;
        }}
        .legend-bar {{
            width: 200px;
            height: 12px;
            background: linear-gradient(to right, #ff6b6b, #feca57, #1dd1a1);
            border-radius: 6px;
            margin: 5px auto;
        }}
        .stats {{
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #eee;
        }}
        .stat {{
            text-align: center;
        }}
        .stat-value {{
            font-size: 28px;
            font-weight: bold;
            color: #1dd1a1;
        }}
        .stat-label {{
            font-size: 12px;
            color: #888;
            margin-top: 5px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        <div class="heatmap">
'''

        for dim, val in sorted_data:
            color = get_color(val)
            html_content += f'''
            <div class="heatmap-row">
                <div class="label">{dim}</div>
                <div class="bar-container">
                    <div class="bar" style="width: {val*100:.1f}%; background: {color}">
                        <span class="bar-value">{val:.3f}</span>
                    </div>
                </div>
            </div>
'''

        html_content += f'''
            <div class="legend">
                <span>低权重</span>
                <div class="legend-bar"></div>
                <span>高权重</span>
            </div>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{len(dimensions)}</div>
                    <div class="stat-label">维度数量</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{max(values):.3f}</div>
                    <div class="stat-label">最高权重</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{sum(values)/len(values):.3f}</div>
                    <div class="stat-label">平均权重</div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>'''
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    @staticmethod
    def generate_line_chart_html(
        trajectories: Dict[str, List[float]],
        title: str = "权重累积曲线",
        xlabel: str = "上下文长度",
        ylabel: str = "累积权重",
        output_path: str = "./高维权重侦察/results/line_chart.html"
    ) -> str:
        """生成折线图HTML"""
        
        # 颜色方案
        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8']
        
        # 找出最大长度
        max_len = max(len(t) for t in trajectories.values())
        
        html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            padding: 40px;
        }}
        .container {{
            max-width: 1000px;
            margin: 0 auto;
        }}
        h1 {{
            color: #fff;
            text-align: center;
            margin-bottom: 30px;
            font-weight: 300;
            letter-spacing: 2px;
        }}
        .chart {{
            background: rgba(255,255,255,0.95);
            border-radius: 16px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        svg {{
            width: 100%;
            height: 400px;
        }}
        .axis {{
            stroke: #333;
            stroke-width: 1;
        }}
        .axis-label {{
            fill: #333;
            font-size: 12px;
        }}
        .grid {{
            stroke: #e0e0e0;
            stroke-width: 0.5;
        }}
        .legend {{
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 20px;
            margin-top: 20px;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 13px;
            color: #333;
        }}
        .legend-color {{
            width: 20px;
            height: 4px;
            border-radius: 2px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        <div class="chart">
            <svg viewBox="0 0 800 400">
                <!-- 坐标轴 -->
                <line class="axis" x1="60" y1="350" x2="760" y2="350"/>
                <line class="axis" x1="60" y1="350" x2="60" y2="50"/>
                
                <!-- 网格线 -->
'''

        # 添加水平网格
        for i in range(5):
            y = 50 + i * 75
            html_content += f'<line class="grid" x1="60" y1="{y}" x2="760" y2="{y}"/>\n'
            html_content += f'<text class="axis-label" x="45" y="{y+4}" text-anchor="end">{1.0 - i*0.25:.2f}</text>\n'
        
        # X轴标签
        for i in range(6):
            x = 60 + i * 140
            html_content += f'<text class="axis-label" x="{x}" y="370" text-anchor="middle">{i*200}</text>\n'
        
        html_content += f'<text class="axis-label" x="400" y="395" text-anchor="middle">{xlabel}</text>\n'
        html_content += f'<text class="axis-label" x="20" y="200" text-anchor="middle" transform="rotate(-90, 20, 200)">{ylabel}</text>\n'
        
        # 绘制曲线
        for idx, (name, values) in enumerate(trajectories.items()):
            if not values:
                continue
            
            color = colors[idx % len(colors)]
            points = []
            
            for i, v in enumerate(values):
                x = 60 + (i / (max_len - 1)) * 700 if max_len > 1 else 410
                y = 350 - v * 300
                points.append(f"{x},{y}")
            
            points_str = " ".join(points)
            html_content += f'<polyline points="{points_str}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>\n'
            
            # 端点
            if points:
                last_point = points[-1].split(',')
                html_content += f'<circle cx="{last_point[0]}" cy="{last_point[1]}" r="4" fill="{color}"/>\n'
        
        html_content += '''
            </svg>
            <div class="legend">
'''

        for idx, name in enumerate(trajectories.keys()):
            color = colors[idx % len(colors)]
            html_content += f'''
                <div class="legend-item">
                    <div class="legend-color" style="background:{color}"></div>
                    <span>{name}</span>
                </div>
'''

        html_content += '''
            </div>
        </div>
    </div>
</body>
</html>'''
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    @staticmethod
    def generate_radar_chart_html(
        data: Dict[str, float],
        title: str = "权重雷达图",
        output_path: str = "./高维权重侦察/results/radar_chart.html"
    ) -> str:
        """生成雷达图HTML"""
        
        dimensions = list(data.keys())
        values = list(data.values())
        n = len(dimensions)
        
        # 雷达图参数
        center_x, center_y = 250, 200
        radius = 150
        
        # 生成多边形点
        def get_point(value: float, index: int) -> Tuple[float, float]:
            angle = (index / n) * 2 * 3.14159 - 3.14159 / 2
            r = value * radius
            x = center_x + r * math.cos(angle)
            y = center_y + r * math.sin(angle)
            return x, y
        
        # 数据多边形
        data_points = [get_point(v, i) for i, v in enumerate(values)]
        data_points_str = " ".join([f"{x:.1f},{y:.1f}" for x, y in data_points])
        
        # 背景多边形（网格）
        grid_html = ""
        for level in [0.25, 0.5, 0.75, 1.0]:
            grid_points = [get_point(level, i) for i in range(n)]
            grid_str = " ".join([f"{x:.1f},{y:.1f}" for x, y in grid_points])
            grid_html += f'<polygon points="{grid_str}" fill="none" stroke="#ddd" stroke-width="1"/>\n'
        
        # 轴线
        axis_html = ""
        for i in range(n):
            x, y = get_point(1, i)
            axis_html += f'<line x1="{center_x}" y1="{center_y}" x2="{x:.1f}" y2="{y:.1f}" stroke="#ddd" stroke-width="1"/>\n'
        
        # 标签
        label_html = ""
        for i, dim in enumerate(dimensions):
            x, y = get_point(1.15, i)
            label_html += f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" fill="#333" font-size="11">{dim}</text>\n'
        
        html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }}
        .container {{
            background: rgba(255,255,255,0.95);
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        h1 {{
            text-align: center;
            color: #333;
            margin-bottom: 20px;
            font-weight: 300;
        }}
        svg {{
            display: block;
            margin: 0 auto;
        }}
        .data-polygon {{
            fill: rgba(29, 209, 161, 0.3);
            stroke: #1dd1a1;
            stroke-width: 2;
        }}
        .value-point {{
            fill: #1dd1a1;
            stroke: #fff;
            stroke-width: 2;
        }}
        .data-label {{
            fill: #1dd1a1;
            font-size: 10px;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        <svg width="500" height="450" viewBox="0 0 500 450">
            <!-- 网格 -->
            {grid_html}
            
            <!-- 轴线 -->
            {axis_html}
            
            <!-- 数据区域 -->
            <polygon class="data-polygon" points="{data_points_str}"/>
            
            <!-- 数据点 -->
'''

        for i, (x, y) in enumerate(data_points):
            html_content += f'<circle class="value-point" cx="{x:.1f}" cy="{y:.1f}" r="5"/>\n'
            y_label = y - 10
            html_content += f'<text class="data-label" x="{x:.1f}" y="{y_label:.1f}" text-anchor="middle">{values[i]:.2f}</text>\n'
        
        # 标签
        html_content += label_html
        
        html_content += '''
        </svg>
    </div>
</body>
</html>'''
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path


# 导入数学库
import math
from typing import Tuple


class Visualizer:
    """
    可视化器核心类
    
    生成多种图表类型的HTML文件
    """
    
    def __init__(self, output_dir: str = "./高维权重侦察/results"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.chart_generator = HTMLChartGenerator()
    
    def generate_weight_heatmap(
        self, 
        weights: List[Dict[str, Any]],
        output_name: str = "weight_heatmap.html"
    ) -> str:
        """
        生成权重热力图
        
        Args:
            weights: 权重列表，每项包含dimension和normalized_weight
            output_name: 输出文件名
        
        Returns:
            输出文件路径
        """
        # 转换为字典
        weight_dict = {
            w["dimension"]: w["normalized_weight"] 
            for w in weights if "normalized_weight" in w
        }
        
        output_path = os.path.join(self.output_dir, output_name)
        return self.chart_generator.generate_heatmap_html(
            data=weight_dict,
            title="高维权重侦察 - 权重分布热力图",
            output_path=output_path
        )
    
    def generate_accumulation_curves(
        self,
        accumulator_data: Dict,
        output_name: str = "accumulation_curves.html"
    ) -> str:
        """
        生成累积曲线图
        
        Args:
            accumulator_data: 累积分析数据
            output_name: 输出文件名
        
        Returns:
            输出文件路径
        """
        trajectories = {}
        
        snapshots = accumulator_data.get("snapshots", [])
        
        if snapshots:
            dimensions = list(snapshots[0].get("cumulative_weights", {}).keys())
            
            for dim in dimensions:
                trajectory = [s.get("cumulative_weights", {}).get(dim, 0) for s in snapshots]
                trajectories[dim] = trajectory
        
        output_path = os.path.join(self.output_dir, output_name)
        return self.chart_generator.generate_line_chart_html(
            trajectories=trajectories,
            title="权重累积曲线 - 上下文长度增长分析",
            xlabel="上下文长度",
            ylabel="累积权重",
            output_path=output_path
        )
    
    def generate_weight_trajectories(
        self,
        accumulator_data: Dict,
        output_name: str = "weight_trajectories.html"
    ) -> str:
        """
        生成原始权重轨迹图
        
        Args:
            accumulator_data: 累积分析数据
            output_name: 输出文件名
        
        Returns:
            输出文件路径
        """
        trajectories = {}
        
        snapshots = accumulator_data.get("snapshots", [])
        
        if snapshots:
            dimensions = list(snapshots[0].get("weights", {}).keys())
            
            for dim in dimensions:
                trajectory = [s.get("weights", {}).get(dim, 0) for s in snapshots]
                trajectories[dim] = trajectory
        
        output_path = os.path.join(self.output_dir, output_name)
        return self.chart_generator.generate_line_chart_html(
            trajectories=trajectories,
            title="权重轨迹图 - 各维度权重随上下文变化",
            xlabel="探针序列",
            ylabel="权重值",
            output_path=output_path
        )
    
    def generate_radar_chart(
        self,
        weights: Dict[str, float],
        output_name: str = "weight_radar.html"
    ) -> str:
        """
        生成雷达图
        
        Args:
            weights: 权重字典
            output_name: 输出文件名
        
        Returns:
            输出文件路径
        """
        output_path = os.path.join(self.output_dir, output_name)
        return self.chart_generator.generate_radar_chart_html(
            data=weights,
            title="权重分布雷达图",
            output_path=output_path
        )
    
    def generate_comprehensive_dashboard(
        self,
        weight_data: Dict,
        accumulation_data: Dict,
        output_name: str = "dashboard.html"
    ) -> str:
        """
        生成综合仪表板（包含热力图、曲线图、统计信息）
        """
        html_content = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>高维权重侦察 - 综合仪表板</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            padding: 30px;
            color: #fff;
        }
        h1 {
            text-align: center;
            margin-bottom: 30px;
            font-weight: 300;
            letter-spacing: 3px;
        }
        .dashboard {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 25px;
            max-width: 1400px;
            margin: 0 auto;
        }
        .card {
            background: rgba(255,255,255,0.95);
            border-radius: 16px;
            padding: 25px;
            box-shadow: 0 15px 40px rgba(0,0,0,0.2);
        }
        .card h2 {
            color: #333;
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #1dd1a1;
        }
        .heatmap-item {
            display: flex;
            align-items: center;
            margin-bottom: 12px;
        }
        .heatmap-label {
            width: 140px;
            color: #555;
            font-size: 13px;
        }
        .heatmap-bar-bg {
            flex: 1;
            height: 24px;
            background: #e8e8e8;
            border-radius: 4px;
            overflow: hidden;
        }
        .heatmap-bar {
            height: 100%;
            border-radius: 4px;
            transition: width 0.6s ease;
        }
        .heatmap-value {
            width: 50px;
            text-align: right;
            color: #333;
            font-size: 13px;
            font-weight: 500;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
        }
        .stat-item {
            background: #f5f5f5;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        .stat-value {
            font-size: 24px;
            font-weight: bold;
            color: #1dd1a1;
        }
        .stat-label {
            font-size: 11px;
            color: #888;
            margin-top: 5px;
        }
        .transition-item {
            background: #fff3cd;
            padding: 10px 15px;
            border-radius: 8px;
            margin-bottom: 10px;
            color: #333;
            font-size: 13px;
        }
        .convergence-badge {
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 500;
        }
        .converged { background: #d4edda; color: #155724; }
        .not-converged { background: #fff3cd; color: #856404; }
        .full-width { grid-column: 1 / -1; }
        iframe {
            width: 100%;
            height: 300px;
            border: none;
            border-radius: 8px;
        }
    </style>
</head>
<body>
    <h1>高维权重侦察 - 综合仪表板</h1>
    <div class="dashboard">
'''
        
        # 热力图卡片
        weights = weight_data.get("weights", [])
        sorted_weights = sorted(weights, key=lambda x: x.get("normalized_weight", 0), reverse=True)
        
        def get_color(value):
            if value < 0.5:
                r = int(255 * (value * 2))
                g = int(200 + 55 * (value * 2))
            else:
                r = int(255 * (1 - (value - 0.5) * 2))
                g = int(200 + 55 * (1 - (value - 0.5) * 2))
            return f"rgb({r},{g},50)"
        
        html_content += '''
        <div class="card">
            <h2>权重分布热力图</h2>
'''
        for w in sorted_weights:
            color = get_color(w.get("normalized_weight", 0))
            html_content += f'''
            <div class="heatmap-item">
                <div class="heatmap-label">{w["dimension"]}</div>
                <div class="heatmap-bar-bg">
                    <div class="heatmap-bar" style="width: {w.get("normalized_weight", 0)*100:.1f}%; background: {color}"></div>
                </div>
                <div class="heatmap-value">{w.get("normalized_weight", 0):.3f}</div>
            </div>
'''
        html_content += '</div>\n'
        
        # 统计卡片
        summary = accumulation_data.get("summary", {})
        html_content += f'''
        <div class="card">
            <h2>统计摘要</h2>
            <div class="stats-grid">
                <div class="stat-item">
                    <div class="stat-value">{summary.get("total_snapshots", 0)}</div>
                    <div class="stat-label">快照数量</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{summary.get("phase_transitions", {}).get("count", 0)}</div>
                    <div class="stat-label">相变点</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{summary.get("context_range", {}).get("max", 0)}</div>
                    <div class="stat-label">最大上下文</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{len(weights)}</div>
                    <div class="stat-label">维度数量</div>
                </div>
            </div>
        </div>
'''
        
        # 相变点卡片
        transitions = summary.get("phase_transitions", {}).get("details", [])
        html_content += '''
        <div class="card">
            <h2>相变点检测</h2>
'''
        if transitions:
            for pt in transitions:
                html_content += f'''
            <div class="transition-item">
                <strong>位置 {pt["position"]}</strong>: {pt["dimension"]} 发生 {pt["type"]}
                <br><span style="color:#666; font-size:11px">幅度: {pt["magnitude"]:.3f}</span>
            </div>
'''
        else:
            html_content += '<p style="color:#888; text-align:center">未检测到显著相变点</p>\n'
        html_content += '</div>\n'
        
        # 收敛状态
        convergence = accumulation_data.get("convergence", {})
        html_content += '''
        <div class="card">
            <h2>收敛状态</h2>
            <div style="text-align:center; padding: 20px;">
'''
        if convergence.get("converged"):
            html_content += '<span class="convergence-badge converged">✓ 已收敛</span>\n'
        else:
            html_content += '<span class="convergence-badge not-converged">○ 尚未收敛</span>\n'
        
        converged_dims = convergence.get("converged_dimensions", [])
        if converged_dims:
            html_content += f'<p style="margin-top:15px; color:#555">已收敛维度: {", ".join(converged_dims)}</p>\n'
        html_content += '</div></div>\n'
        
        html_content += '''
    </div>
</body>
</html>'''
        
        output_path = os.path.join(self.output_dir, output_name)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path


def demo():
    """演示可视化生成"""
    print("=" * 60)
    print("可视化器演示")
    print("=" * 60)
    
    visualizer = Visualizer()
    
    # 示例权重数据
    sample_weights = [
        {"dimension": "risk_sensitivity", "normalized_weight": 0.32},
        {"dimension": "authority_bias", "normalized_weight": 0.25},
        {"dimension": "anchoring_effect", "normalized_weight": 0.18},
        {"dimension": "loss_aversion", "normalized_weight": 0.15},
        {"dimension": "temporal_discount", "normalized_weight": 0.10}
    ]
    
    # 示例累积数据
    sample_accumulation = {
        "snapshots": [
            {"context_length": 0, "weights": {"risk_sensitivity": 0.30, "authority_bias": 0.25}, "cumulative_weights": {"risk_sensitivity": 0.30, "authority_bias": 0.25}},
            {"context_length": 100, "weights": {"risk_sensitivity": 0.32, "authority_bias": 0.24}, "cumulative_weights": {"risk_sensitivity": 0.58, "authority_bias": 0.47}},
            {"context_length": 200, "weights": {"risk_sensitivity": 0.35, "authority_bias": 0.22}, "cumulative_weights": {"risk_sensitivity": 0.85, "authority_bias": 0.65}},
            {"context_length": 300, "weights": {"risk_sensitivity": 0.33, "authority_bias": 0.23}, "cumulative_weights": {"risk_sensitivity": 1.10, "authority_bias": 0.82}},
        ],
        "summary": {
            "total_snapshots": 4,
            "context_range": {"min": 0, "max": 300},
            "phase_transitions": {"count": 1, "details": [{"position": 100, "dimension": "risk_sensitivity", "type": "sharp_increase", "magnitude": 0.18}]}
        },
        "convergence": {"converged": False, "converged_dimensions": []}
    }
    
    # 生成热力图
    heatmap_path = visualizer.generate_weight_heatmap(sample_weights)
    print(f"✓ 热力图已生成: {heatmap_path}")
    
    # 生成累积曲线
    curves_path = visualizer.generate_accumulation_curves(sample_accumulation)
    print(f"✓ 累积曲线已生成: {curves_path}")
    
    # 生成雷达图
    weight_dict = {w["dimension"]: w["normalized_weight"] for w in sample_weights}
    radar_path = visualizer.generate_radar_chart(weight_dict)
    print(f"✓ 雷达图已生成: {radar_path}")
    
    # 生成综合仪表板
    weight_data = {"weights": sample_weights}
    dashboard_path = visualizer.generate_comprehensive_dashboard(weight_data, sample_accumulation)
    print(f"✓ 综合仪表板已生成: {dashboard_path}")
    
    return visualizer


if __name__ == "__main__":
    demo()
