"""
NTU RGB+D 120 结果可视化工具

用于可视化完整120个动作的评估结果
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib
import pickle
import os

# 设置中文字体
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
matplotlib.rcParams['axes.unicode_minus'] = False


def load_results(filename='ntu120_results_full.pkl'):
    """加载评估结果"""
    if not os.path.exists(filename):
        print(f"错误：找不到结果文件 {filename}")
        print("请先运行 ntu120_full_evaluation.py")
        return None
    
    with open(filename, 'rb') as f:
        data = pickle.load(f)
    
    return data


def plot_accuracy_over_time(results, window_size=50, save_path='ntu120_accuracy.png'):
    """绘制准确率随时间变化"""
    plt.figure(figsize=(12, 6))
    
    accuracies = []
    for i in range(len(results)):
        start_idx = max(0, i - window_size + 1)
        window_results = results[start_idx:i+1]
        
        correct = sum(1 for r in window_results if r['prediction'] == r['true_label'])
        accuracy = correct / len(window_results)
        accuracies.append(accuracy)
    
    plt.plot(range(1, len(accuracies) + 1), 
             [acc * 100 for acc in accuracies], 
             linewidth=2, label=f'滑动窗口准确率 (窗口={window_size})', color='#2E86AB')
    
    # 总体准确率线
    total_correct = sum(1 for r in results if r['prediction'] == r['true_label'])
    total_accuracy = total_correct / len(results) * 100
    plt.axhline(y=total_accuracy, color='r', linestyle='--', linewidth=2,
                label=f'总体准确率 ({total_accuracy:.2f}%)')
    
    plt.xlabel('测试样本数量', fontsize=14, fontweight='bold')
    plt.ylabel('准确率 (%)', fontsize=14, fontweight='bold')
    plt.title('NTU RGB+D 120: 在线学习准确率变化', fontsize=16, fontweight='bold')
    plt.legend(fontsize=12, loc='lower right')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"✓ 已保存: {save_path}")
    plt.close()


def plot_per_action_accuracy(action_correct, action_total, save_path='ntu120_per_action.png'):
    """绘制各动作准确率"""
    actions = sorted(action_correct.keys())
    accuracies = [action_correct[a] / action_total[a] * 100 for a in actions]
    
    # 如果动作太多，分多个图
    if len(actions) <= 30:
        # 单个图
        fig, ax = plt.subplots(figsize=(16, 8))
        
        colors = plt.cm.viridis(np.linspace(0, 1, len(actions)))
        bars = ax.bar(range(len(actions)), accuracies, color=colors, alpha=0.8, edgecolor='black')
        
        # 添加数值标签
        for i, (bar, acc, action) in enumerate(zip(bars, accuracies, actions)):
            height = bar.get_height()
            if i % 3 == 0:  # 每3个标注一次，避免拥挤
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{acc:.1f}%',
                       ha='center', va='bottom', fontsize=8)
        
        ax.set_xlabel('动作ID', fontsize=14, fontweight='bold')
        ax.set_ylabel('准确率 (%)', fontsize=14, fontweight='bold')
        ax.set_title(f'NTU RGB+D 120: 各动作识别准确率 ({len(actions)}个动作)', 
                     fontsize=16, fontweight='bold')
        ax.set_xticks(range(len(actions)))
        ax.set_xticklabels([f'A{a}' for a in actions], rotation=45, ha='right', fontsize=8)
        ax.set_ylim(0, 105)
        ax.grid(True, alpha=0.3, axis='y')
        
        # 添加平均线
        mean_acc = np.mean(accuracies)
        ax.axhline(y=mean_acc, color='r', linestyle='--', linewidth=2,
                  label=f'平均准确率 ({mean_acc:.2f}%)')
        ax.legend(fontsize=12)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ 已保存: {save_path}")
        plt.close()
        
    else:
        # 多个图（每40个动作一个图）
        num_plots = (len(actions) + 39) // 40
        
        for plot_idx in range(num_plots):
            start_idx = plot_idx * 40
            end_idx = min(start_idx + 40, len(actions))
            
            plot_actions = actions[start_idx:end_idx]
            plot_accuracies = accuracies[start_idx:end_idx]
            
            fig, ax = plt.subplots(figsize=(16, 8))
            
            colors = plt.cm.viridis(np.linspace(0, 1, len(plot_actions)))
            bars = ax.bar(range(len(plot_actions)), plot_accuracies, 
                         color=colors, alpha=0.8, edgecolor='black')
            
            # 添加数值标签
            for i, (bar, acc) in enumerate(zip(bars, plot_accuracies)):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{acc:.1f}%',
                       ha='center', va='bottom', fontsize=9)
            
            ax.set_xlabel('动作ID', fontsize=14, fontweight='bold')
            ax.set_ylabel('准确率 (%)', fontsize=14, fontweight='bold')
            ax.set_title(f'NTU RGB+D 120: 各动作识别准确率 (A{plot_actions[0]}-A{plot_actions[-1]})', 
                        fontsize=16, fontweight='bold')
            ax.set_xticks(range(len(plot_actions)))
            ax.set_xticklabels([f'A{a}' for a in plot_actions], 
                              rotation=45, ha='right', fontsize=10)
            ax.set_ylim(0, 105)
            ax.grid(True, alpha=0.3, axis='y')
            
            # 添加这组的平均线
            mean_acc = np.mean(plot_accuracies)
            ax.axhline(y=mean_acc, color='r', linestyle='--', linewidth=2,
                      label=f'平均准确率 ({mean_acc:.2f}%)')
            ax.legend(fontsize=12)
            
            plt.tight_layout()
            save_path_split = save_path.replace('.png', f'_part{plot_idx+1}.png')
            plt.savefig(save_path_split, dpi=300, bbox_inches='tight')
            print(f"✓ 已保存: {save_path_split}")
            plt.close()


def plot_accuracy_distribution(action_correct, action_total, save_path='ntu120_acc_dist.png'):
    """绘制准确率分布直方图"""
    accuracies = [action_correct[a] / action_total[a] * 100 
                  for a in sorted(action_correct.keys())]
    
    plt.figure(figsize=(10, 6))
    
    plt.hist(accuracies, bins=20, color='#4ECDC4', alpha=0.7, edgecolor='black')
    
    # 添加统计线
    mean_acc = np.mean(accuracies)
    median_acc = np.median(accuracies)
    
    plt.axvline(x=mean_acc, color='r', linestyle='--', linewidth=2,
                label=f'平均值: {mean_acc:.2f}%')
    plt.axvline(x=median_acc, color='g', linestyle='--', linewidth=2,
                label=f'中位数: {median_acc:.2f}%')
    
    plt.xlabel('准确率 (%)', fontsize=14, fontweight='bold')
    plt.ylabel('动作数量', fontsize=14, fontweight='bold')
    plt.title('NTU RGB+D 120: 动作准确率分布', fontsize=16, fontweight='bold')
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"✓ 已保存: {save_path}")
    plt.close()


def plot_top_bottom_actions(action_correct, action_total, top_n=10,
                            save_path='ntu120_top_bottom.png'):
    """绘制表现最好和最差的动作"""
    actions = sorted(action_correct.keys())
    accuracies = {a: action_correct[a] / action_total[a] * 100 for a in actions}
    
    # 排序
    sorted_actions = sorted(accuracies.items(), key=lambda x: x[1], reverse=True)
    
    top_actions = sorted_actions[:top_n]
    bottom_actions = sorted_actions[-top_n:]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # Top N
    actions_top = [f'A{a}' for a, _ in top_actions]
    accs_top = [acc for _, acc in top_actions]
    samples_top = [action_total[a] for a, _ in top_actions]
    
    bars1 = ax1.barh(range(len(actions_top)), accs_top, color='#2E86AB', alpha=0.8)
    
    for i, (bar, acc, samples) in enumerate(zip(bars1, accs_top, samples_top)):
        ax1.text(acc + 1, bar.get_y() + bar.get_height()/2,
                f'{acc:.1f}% (n={samples})',
                va='center', fontsize=10)
    
    ax1.set_yticks(range(len(actions_top)))
    ax1.set_yticklabels(actions_top)
    ax1.set_xlabel('准确率 (%)', fontsize=12, fontweight='bold')
    ax1.set_title(f'Top {top_n} 表现最好的动作', fontsize=14, fontweight='bold')
    ax1.set_xlim(0, 105)
    ax1.grid(True, alpha=0.3, axis='x')
    ax1.invert_yaxis()
    
    # Bottom N
    actions_bottom = [f'A{a}' for a, _ in bottom_actions]
    accs_bottom = [acc for _, acc in bottom_actions]
    samples_bottom = [action_total[a] for a, _ in bottom_actions]
    
    bars2 = ax2.barh(range(len(actions_bottom)), accs_bottom, color='#E63946', alpha=0.8)
    
    for i, (bar, acc, samples) in enumerate(zip(bars2, accs_bottom, samples_bottom)):
        ax2.text(acc + 1, bar.get_y() + bar.get_height()/2,
                f'{acc:.1f}% (n={samples})',
                va='center', fontsize=10)
    
    ax2.set_yticks(range(len(actions_bottom)))
    ax2.set_yticklabels(actions_bottom)
    ax2.set_xlabel('准确率 (%)', fontsize=12, fontweight='bold')
    ax2.set_title(f'Bottom {top_n} 表现最差的动作', fontsize=14, fontweight='bold')
    ax2.set_xlim(0, 105)
    ax2.grid(True, alpha=0.3, axis='x')
    ax2.invert_yaxis()
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"✓ 已保存: {save_path}")
    plt.close()


def plot_strategy_selection(results, save_path='ntu120_strategy.png'):
    """绘制策略选择分布"""
    from online_action_recognition import ATTENTION_STRATEGIES
    
    # 统计策略选择
    strategy_counts = [0] * 5
    for result in results:
        strategy_counts[result['arm_idx']] += 1
    
    strategy_names = [s.name for s in ATTENTION_STRATEGIES]
    
    plt.figure(figsize=(10, 6))
    
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8']
    bars = plt.bar(range(5), strategy_counts, color=colors, alpha=0.8, edgecolor='black')
    
    # 添加标签
    for bar, count in zip(bars, strategy_counts):
        height = bar.get_height()
        percentage = count / len(results) * 100
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}\n({percentage:.1f}%)',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    plt.xlabel('注意力策略', fontsize=14, fontweight='bold')
    plt.ylabel('选择次数', fontsize=14, fontweight='bold')
    plt.title('NTU RGB+D 120: Hybrid LinUCB 策略选择分布', 
              fontsize=16, fontweight='bold')
    plt.xticks(range(5), strategy_names, rotation=30, ha='right', fontsize=11)
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"✓ 已保存: {save_path}")
    plt.close()


def generate_summary_report(data, save_path='ntu120_summary.txt'):
    """生成文字总结报告"""
    results = data['results']
    action_correct = data['action_correct']
    action_total = data['action_total']
    stats = data['stats']
    
    actions = sorted(action_correct.keys())
    accuracies = [action_correct[a] / action_total[a] * 100 for a in actions]
    
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("NTU RGB+D 120 评估结果总结报告\n")
        f.write("="*70 + "\n\n")
        
        # 整体统计
        f.write("【整体性能】\n")
        f.write("-"*70 + "\n")
        f.write(f"总测试样本数: {len(results)}\n")
        f.write(f"正确预测数: {stats['correct_predictions']}\n")
        f.write(f"总体准确率: {stats['accuracy']:.2%}\n")
        f.write(f"评估动作数: {len(actions)} 个\n\n")
        
        # LinUCB统计
        f.write("【LinUCB 学习统计】\n")
        f.write("-"*70 + "\n")
        linucb_stats = stats['linucb_stats']
        f.write(f"总轮数: {linucb_stats['total_rounds']}\n")
        f.write(f"累积奖励: {linucb_stats['cumulative_reward']:.2f}\n")
        f.write(f"平均奖励: {linucb_stats['average_reward']:.4f}\n\n")
        
        # 策略选择
        f.write("【策略选择分布】\n")
        f.write("-"*70 + "\n")
        from online_action_recognition import ATTENTION_STRATEGIES
        for idx, count in enumerate(linucb_stats['arm_selection_counts']):
            strategy = ATTENTION_STRATEGIES[idx]
            percentage = count / len(results) * 100
            f.write(f"{strategy.name:20s}: {int(count):5d} 次 ({percentage:5.2f}%)\n")
        f.write("\n")
        
        # 准确率统计
        f.write("【准确率统计】\n")
        f.write("-"*70 + "\n")
        f.write(f"平均准确率: {np.mean(accuracies):.2f}%\n")
        f.write(f"中位数准确率: {np.median(accuracies):.2f}%\n")
        f.write(f"最高准确率: {np.max(accuracies):.2f}%\n")
        f.write(f"最低准确率: {np.min(accuracies):.2f}%\n")
        f.write(f"标准差: {np.std(accuracies):.2f}%\n\n")
        
        # Top 10 动作
        f.write("【Top 10 表现最好的动作】\n")
        f.write("-"*70 + "\n")
        sorted_actions = sorted([(a, action_correct[a] / action_total[a] * 100) 
                                for a in actions], key=lambda x: x[1], reverse=True)
        for i, (action_id, acc) in enumerate(sorted_actions[:10], 1):
            samples = action_total[action_id]
            f.write(f"{i:2d}. 动作 {action_id:3d}: {acc:6.2f}% ({action_correct[action_id]}/{samples})\n")
        f.write("\n")
        
        # Bottom 10 动作
        f.write("【Bottom 10 表现最差的动作】\n")
        f.write("-"*70 + "\n")
        for i, (action_id, acc) in enumerate(sorted_actions[-10:], 1):
            samples = action_total[action_id]
            f.write(f"{i:2d}. 动作 {action_id:3d}: {acc:6.2f}% ({action_correct[action_id]}/{samples})\n")
        f.write("\n")
        
        # 所有动作详细结果
        f.write("【所有动作详细准确率】\n")
        f.write("-"*70 + "\n")
        for action_id in actions:
            acc = action_correct[action_id] / action_total[action_id] * 100
            samples = action_total[action_id]
            f.write(f"动作 {action_id:3d}: {acc:6.2f}% "
                   f"({action_correct[action_id]:4d}/{samples:4d})\n")
        
        f.write("\n" + "="*70 + "\n")
        f.write("报告生成完成\n")
        f.write("="*70 + "\n")
    
    print(f"✓ 已保存: {save_path}")


def main():
    """主函数"""
    print("="*70)
    print("NTU RGB+D 120 结果可视化")
    print("="*70)
    
    # 加载结果
    print("\n加载结果文件...")
    data = load_results('ntu120_results_full.pkl')
    
    if data is None:
        return
    
    results = data['results']
    action_correct = data['action_correct']
    action_total = data['action_total']
    
    print(f"成功加载 {len(results)} 个测试样本的结果")
    print(f"涉及 {len(action_correct)} 个动作")
    
    # 生成图表
    print("\n生成可视化图表...")
    
    print("\n1. 准确率随时间变化...")
    plot_accuracy_over_time(results)
    
    print("\n2. 各动作准确率...")
    plot_per_action_accuracy(action_correct, action_total)
    
    print("\n3. 准确率分布...")
    plot_accuracy_distribution(action_correct, action_total)
    
    print("\n4. Top/Bottom 动作对比...")
    plot_top_bottom_actions(action_correct, action_total)
    
    print("\n5. 策略选择分布...")
    plot_strategy_selection(results)
    
    print("\n6. 生成文字报告...")
    generate_summary_report(data)
    
    print("\n" + "="*70)
    print("✓ 所有可视化完成！")
    print("="*70)
    print("\n生成的文件：")
    print("  - ntu120_accuracy.png: 准确率随时间变化")
    print("  - ntu120_per_action.png (可能多个): 各动作准确率")
    print("  - ntu120_acc_dist.png: 准确率分布")
    print("  - ntu120_top_bottom.png: Top/Bottom动作对比")
    print("  - ntu120_strategy.png: 策略选择分布")
    print("  - ntu120_summary.txt: 详细文字报告")


if __name__ == "__main__":
    main()

