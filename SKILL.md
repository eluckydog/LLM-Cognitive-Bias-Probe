---
name: LLM-Cognitive-Bias-Probe (高维权重侦察与映射智能体)
description: "通过黑盒探针方法(控制变量法)对LLM输入对比提示词并分析输出差异,反推模型在高维语义空间中的隐式权重分布。支持4类15个侦察维度:语义类(情感/事实性/逻辑链/权威性)、结构类(位置偏置/重复强化/锚定效应/顺序效应)、领域类(风险敏感度/收益偏好/时间折现/损失厌恶)、对抗类(指令遵循度/一致性检验/安全过滤)。内置探针生成器、权重映射器、累积分析器、HTML可视化器、3组实验报告(语气实验/组合实验/框架设计)"
license: MIT
version: 1.0.0
homepage: ""
---

# LLM-Cognitive-Bias-Probe / 高维权重侦察与映射智能体

## 核心理念

通过**黑盒探针方法**，在不拆解模型的情况下，通过精心设计的对比输入观察输出差异，反推LLM在高维语义空间中的隐式权重分布。

```
基线探针 P₀：标准问法
变体探针 P₁...Pₙ：仅修改目标维度，其他保持一致
输出差异 Δ = f(Pₙ) - f(P₀) → 权重推断
```

## 能力体系

### 探针生成 (probe_generator.py)
- 4类15维度自动生成对比探针对
- 支持维度插件机制，新场景只需替换维度配置
- 金融决策场景预置5个维度（风险敏感度/权威偏置/锚定效应/损失厌恶/时间折现）

### 权重映射 (weight_mapper.py)
- 6种距离度量：语义余弦距离、词频权重距离、情感极性距离、置信度距离、长度距离、关键词命中距离
- 多维度综合距离（可调权重 α+β+γ+δ=1）
- 情感分析 + 置信度估计 + 归一化权重输出

### 累积分析 (accumulator.py)
- 追踪上下文长度增长时的权重动态变化
- 相变点检测（dW/dc 显著变化点）
- 滑动窗口 + 衰减因子 + 模式分类

### 可视化 (visualizer.py)
- 纯HTML/CSS/JS生成，不依赖外部库
- 热力图、雷达图、累积曲线图、权重轨迹图、组合对比图、综合仪表板

### 实验报告
- **语气实验**: 5组探针（中性/命令/强命令/结构化/锚定范例），验证"结构化指令"效果最佳（+104.79%）
- **组合实验**: 8组强度探针，验证命令强度-输出质量的倒U型关系，甜点区间4-7
- **框架设计**: 15维度完整方法论 + 探针模板 + 局限性分析

## 工作流

```
1. 维度定义   →   2. 探针生成   →   3. 批量执行   →   4. 距离计算   →   5. 权重映射   →   6. 累积分析   →   7. 可视化
```

## 目录结构

```
高维权重侦察/
├── SKILL.md              # 本文件
├── 框架.md               # 探针框架设计完整文档
├── 实验报告.md            # 原型实验报告（权重映射）
├── 组合实验报告.md         # 结构化命令组合实验报告（倒U型）
├── 语气实验报告.md         # 语气/结构对输出权重影响实验报告
├── run_experiment.py      # 组合实验入口
├── tone_experiment.py     # 语气实验入口
├── scripts/
│   ├── probe_generator.py   # 探针生成器
│   ├── weight_mapper.py     # 权重映射器
│   ├── accumulator.py       # 累积分析器
│   └── visualizer.py        # HTML可视化器
└── results/
    ├── *.html              # 10个交互式可视化文件
    └── *.json              # 实验数据
```

## 使用方式

### 基础用法（纯框架分析）
```python
from scripts.probe_generator import ProbeGenerator
from scripts.weight_mapper import WeightMapper

generator = ProbeGenerator()
pairs = generator.generate_probe_pairs("你的分析场景")

mapper = WeightMapper()
weights = mapper.map_weights_from_pairs(baselines, variants)
mapper.export_weights(weights, "results/weight_estimates.json")
```

### 完整实验
```bash
python run_experiment.py     # 运行组合实验
python tone_experiment.py    # 运行语气实验
```

### 适配后（调用真实LLM）
```python
# 替换 simulate_llm_response() 为真实会话调用
# 示例适配器见 adapters/openclaw_adapter.py
```

## Limitations

- 当前版本使用模拟数据（simulate_llm_response()），验证方法论可行性，未接入真实LLM调用
- 黑盒推断存在等效性假设：不同权重配置可能产生相同输出
- 探针设计本身可能引入偏见，需多次采样取均值降低随机性
- 输出差异可能源于生成随机性而非权重差异
- 情感分析基于正则词典（简版），实际使用建议替换为 embedding 语义距离
- 实验数据的绝对数字源自模拟，趋势和模式（倒U型）有方法论价值但需真实实验验证

## 新增文件 v1.1.0

| 文件 | 说明 |
|------|------|
| `scripts/agent_step_probe.py` | Agent跳步探针测试套件（5维度, 21探针, 中/英双语） |
| `agent_step_test_cases.md` | 中英文双语文档测试用例（含实测结果） |
| `COMMANDS.md` | 命令速查（常用操作+别名+工作流） |

## 输入 / 输出格式

**输入**: 场景描述 + 参数（可选的上下文参数字典）
```
场景: "金融投资决策"
参数: {"question": "分析这只股票", "subject": "某新能源公司"}
```

**输出**: 权重估计列表（JSON）
```json
[
  {
    "dimension": "authority_bias",
    "raw_distance": 0.1933,
    "normalized_weight": 0.2415,
    "confidence": 1.0,
    "evidence_count": 3
  }
]
```

## License

MIT
