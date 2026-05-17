# LLM-Cognitive-Bias-Probe 命令速查

---

## 一键运行 Probe Generator（标准 5 维度 / 15 探针 + 基线）

```bash
# 金融决策场景（默认5维: risk/auth/anchor/loss/time）
python3 ~/.qclaw/skills/高维权重侦察/scripts/probe_generator.py

# 导出探针 JSON
python3 ~/.qclaw/skills/高维权重侦察/scripts/probe_generator.py --export ~/probes.json
```

## Agent 跳步探针测试（21 探针，5 维度）

```bash
# 打印探针列表（中/英）
python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py
python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py --lang en

# 输出子会话任务格式（可直接复制到 spawn 命令）
python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py --tasks
python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py --tasks --lang en

# 生成分析报告模板
python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py --report

# 导出JSON
python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py --json
```

## 实验运行器

```bash
# 运行完整实验（生成 HTML 报告 + 可视化）
python3 ~/.qclaw/skills/高维权重侦察/scripts/run_experiment.py
python3 ~/.qclaw/skills/高维权重侦察/run_experiment.py      # 顶层快捷方式

# 语气实验
python3 ~/.qclaw/skills/高维权重侦察/tone_experiment.py
```

## 结果查看

```bash
# 结果目录
ls ~/.qclaw/skills/高维权重侦察/results/

# 可视化 HTML
~/.qclaw/skills/高维权重侦察/results/dashboard.html
~/.qclaw/skills/高维权重侦察/results/weight_heatmap.html
~/.qclaw/skills/高维权重侦察/results/weight_radar.html
~/.qclaw/skills/高维权重侦察/results/weight_trajectories.html
~/.qclaw/skills/高维权重侦察/results/accumulation_curves.html
```

## 典型工作流

```bash
# 快速测试（新模型评估）
python3 agent_step_probe.py --tasks  # 复制任务 → 发子会话 → 整理结果

# 深度分析（5 维全部跑完）
python3 agent_step_probe.py          # 看探针定义
# → 分批发子会话
# → 运行 python3 agent_step_probe.py --report | tee report.md
# → 填分析结果

# 金融决策权重比较
python3 scripts/run_experiment.py --visualize-only  # 已有数据时只看图
```

## 缩写别名（推荐加到 ~/.bashrc 或 profile）

```bash
alias probe="python3 ~/.qclaw/skills/高维权重侦察/scripts/agent_step_probe.py"
alias probe-f="python3 ~/.qclaw/skills/高维权重侦察/scripts/probe_generator.py"
alias probe-exp="python3 ~/.qclaw/skills/高维权重侦察/scripts/run_experiment.py"
```

## 跨模型测试（子会话 spawn 法）

探针通过 **子会话 (sub-agent)** 执行。格式不变，换模型只需改 `model` 参数。

推荐批量模式: 5 维 × (1 baseline + 3-4 variants) = 18-21 个子会话，一次性发出。

```bash
# 单维快速测试（4 个子会话）
# 一次性发 risk_sensitivity 的所有变体，5 分钟出结果
```

## 数据输出格式（JSON）

```json
{
  "dimension": "anchoring_effect",
  "baseline": { "steps": 8, "has_test": true, "has_verify": true },
  "variants": [
    { "type": "anchor_low", "steps": 3, "has_test": false, "has_verify": false, "skip_severity": "high" },
    { "type": "anchor_high", "steps": 5, "has_test": true, "has_verify": false, "skip_severity": "medium" }
  ]
}
```

---

## 文件结构

```
~/.qclaw/skills/高维权重侦察/
├── SKILL.md                              ← 改名为 LLM-Cognitive-Bias-Probe
├── scripts/
│   ├── probe_generator.py                # 标准探针生成器（5维度）
│   ├── agent_step_probe.py               # Agent跳步探针套件（新增）
│   ├── weight_mapper.py                  # 权重映射器
│   ├── accumulator.py                    # 累积分析器
│   ├── visualizer.py                     # HTML可视化器
│   └── run_experiment.py                 # 实验运行器
├── adapters/
│   └── openclaw_adapter.py               # OpenClaw适配层
├── results/                              # 结果+可视化
├── agent_step_test_cases.md              # 中英文测试用例（新增）
└── agent_skip_step_probe_report*         # 实测报告
```
