"""简单测试脚本 - 直接测试核心功能"""

import sys
import numpy as np

print("="*60)
print("开始测试在线动作识别系统")
print("="*60)

# 测试1: 导入模块
print("\n测试1: 导入模块...")
try:
    from online_action_recognition import (
        BehavioralContextExtractor,
        HybridLinUCB,
        WeightedDTW,
        ATTENTION_STRATEGIES
    )
    print("✓ 模块导入成功")
except Exception as e:
    print(f"✗ 导入失败: {e}")
    sys.exit(1)

# 测试2: 上下文提取
print("\n测试2: 上下文提取...")
try:
    extractor = BehavioralContextExtractor(window_size=30)
    frames = [np.random.randn(25, 3) * 0.5 for _ in range(30)]
    context = extractor.extract_context(frames)
    
    if context is not None and len(context) == 6:
        print(f"✓ 成功提取6维上下文: {context[:3]}...")
        print(f"  人体比例={context[0]:.3f}, 速度={context[1]:.3f}, 加速度={context[2]:.3f}")
    else:
        print("✗ 上下文提取失败")
except Exception as e:
    print(f"✗ 错误: {e}")
    import traceback
    traceback.print_exc()

# 测试3: LinUCB
print("\n测试3: Hybrid LinUCB...")
try:
    linucb = HybridLinUCB(d=6, num_arms=5, alpha=1.0)
    
    for i in range(5):
        context = np.random.randn(6)
        context[5] = 1.0
        arm_idx = linucb.select_arm(context)
        reward = np.random.uniform(-1, 1)
        linucb.update(arm_idx, context, reward)
    
    stats = linucb.get_statistics()
    print(f"✓ LinUCB运行正常")
    print(f"  完成{stats['total_rounds']}轮, 平均奖励={stats['average_reward']:.3f}")
except Exception as e:
    print(f"✗ 错误: {e}")
    import traceback
    traceback.print_exc()

# 测试4: 加权DTW
print("\n测试4: 加权DTW...")
try:
    dtw = WeightedDTW()
    seq1 = np.random.randn(15, 25, 3)
    seq2 = np.random.randn(20, 25, 3)
    weights = ATTENTION_STRATEGIES[0].weights
    
    distance = dtw.compute_weighted_dtw(seq1, seq2, weights)
    print(f"✓ DTW计算成功, 距离={distance:.2f}")
except Exception as e:
    print(f"✗ 错误: {e}")
    import traceback
    traceback.print_exc()

# 测试5: 策略定义
print("\n测试5: 注意力策略...")
try:
    print(f"✓ 共定义{len(ATTENTION_STRATEGIES)}个策略:")
    for i, strategy in enumerate(ATTENTION_STRATEGIES):
        print(f"  {i+1}. {strategy.name}: 阈值={strategy.threshold}")
except Exception as e:
    print(f"✗ 错误: {e}")

print("\n" + "="*60)
print("✓ 所有基础功能测试完成！")
print("="*60)
print("\n系统已准备就绪，可以运行完整评估。")
print("运行命令: python online_action_recognition.py")

