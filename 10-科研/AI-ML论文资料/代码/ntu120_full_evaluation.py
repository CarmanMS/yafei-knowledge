"""
NTU RGB+D 120 完整数据集评估 - 120个动作
使用官方 Cross-Subject 协议

数据集：NTU RGB+D 120
动作数量：120个动作
受试者：106人（训练53人，测试53人）
协议：官方 Cross-Subject 划分
"""

import numpy as np
import os
from scipy.spatial.distance import euclidean
from scipy.special import expit
from sklearn.cluster import KMeans
import pickle
from collections import deque
import time
import glob


# ===================== NTU RGB+D 120 官方 Cross-Subject 协议 =====================

# 官方 Cross-Subject 训练集受试者（53人）
# 来源：NTU RGB+D 120 官方 GitHub 和论文
TRAIN_SUBJECTS_OFFICIAL = [
    1, 2, 4, 5, 8, 9, 13, 14, 15, 16, 17, 18, 19, 25, 27, 28, 31, 34, 35, 38,
    45, 46, 47, 49, 50, 52, 53, 54, 55, 56, 57, 58, 59, 70, 74, 78, 80, 81, 82,
    83, 84, 85, 86, 89, 91, 92, 93, 94, 95, 97, 98, 100, 103
]

# 官方 Cross-Subject 测试集受试者（53人）
TEST_SUBJECTS_OFFICIAL = [
    3, 6, 7, 10, 11, 12, 20, 21, 22, 23, 24, 26, 29, 30, 32, 33, 36, 37, 39,
    40, 41, 42, 43, 44, 48, 51, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 71,
    72, 73, 75, 76, 77, 79, 87, 88, 90, 96, 99, 101, 102, 104, 105, 106
]

# NTU RGB+D 120 所有120个动作
ALL_120_ACTIONS = list(range(1, 121))  # A1 到 A120


# ===================== 数据加载器 =====================

class NTU120SkeletonLoader:
    """
    NTU RGB+D 120 数据集加载器
    
    支持：
    - 多个数据集目录
    - 120个动作
    - 官方 Cross-Subject 协议
    """
    
    def __init__(self, dataset_paths):
        """
        参数：
        - dataset_paths: list，数据集目录列表
        """
        if isinstance(dataset_paths, str):
            dataset_paths = [dataset_paths]
        
        self.dataset_paths = dataset_paths
        self.num_joints = 25
        
        # NTU RGB+D 25个关节点名称
        self.joint_names = [
            'SpineBase', 'SpineMid', 'Neck', 'Head',
            'ShoulderLeft', 'ElbowLeft', 'WristLeft', 'HandLeft',
            'ShoulderRight', 'ElbowRight', 'WristRight', 'HandRight',
            'HipLeft', 'KneeLeft', 'AnkleLeft', 'FootLeft',
            'HipRight', 'KneeRight', 'AnkleRight', 'FootRight',
            'SpineShoulder', 'HandTipLeft', 'ThumbLeft',
            'HandTipRight', 'ThumbRight'
        ]
    
    def parse_filename(self, filename):
        """
        解析NTU RGB+D文件名
        格式：SsssCcccPpppRrrrAaaa.skeleton
        
        返回：
        - setup_id, camera_id, subject_id, replication_id, action_id
        """
        basename = os.path.basename(filename)
        if not basename.endswith('.skeleton'):
            return None
        
        try:
            # 去掉扩展名
            name = basename[:-9]  # 去掉 .skeleton
            
            # 解析各部分
            setup_id = int(name[1:4])       # Ssss
            camera_id = int(name[5:8])      # Cccc
            subject_id = int(name[9:12])    # Pppp
            replication_id = int(name[13:16])  # Rrrr
            action_id = int(name[17:20])    # Aaaa
            
            return setup_id, camera_id, subject_id, replication_id, action_id
        except:
            return None
    
    def read_skeleton_file(self, filename):
        """
        读取单个.skeleton文件
        
        返回：
        - frames: list of numpy arrays
        - metadata: dict with setup_id, camera_id, subject_id, replication_id, action_id
        """
        # 解析文件名
        parsed = self.parse_filename(filename)
        if parsed is None:
            return None, None
        
        setup_id, camera_id, subject_id, replication_id, action_id = parsed
        
        try:
            with open(filename, 'r') as f:
                num_frames = int(f.readline().strip())
                
                frames = []
                for frame_idx in range(num_frames):
                    num_bodies = int(f.readline().strip())
                    
                    frame_data = []
                    for body_idx in range(num_bodies):
                        # 读取body信息
                        body_info = f.readline().strip()
                        
                        # 读取关节点数量
                        num_joints = int(f.readline().strip())
                        
                        # 读取25个关节点
                        joints = np.zeros((num_joints, 3))
                        for joint_idx in range(num_joints):
                            joint_line = f.readline().strip().split()
                            joints[joint_idx] = [float(joint_line[0]), 
                                                float(joint_line[1]), 
                                                float(joint_line[2])]
                        
                        frame_data.append(joints)
                    
                    if frame_data:
                        frames.append(np.array(frame_data))
            
            metadata = {
                'setup_id': setup_id,
                'camera_id': camera_id,
                'subject_id': subject_id,
                'replication_id': replication_id,
                'action_id': action_id
            }
            
            return frames, metadata
            
        except Exception as e:
            print(f"读取文件出错 {filename}: {e}")
            return None, None
    
    def load_dataset(self, action_ids=None, train_subjects=None, test_subjects=None, 
                     max_files_per_action=None, verbose=True):
        """
        加载数据集
        
        参数：
        - action_ids: 要加载的动作ID列表（None=全部120个）
        - train_subjects: 训练集受试者ID列表
        - test_subjects: 测试集受试者ID列表
        - max_files_per_action: 每个动作最多加载的文件数（用于快速测试）
        - verbose: 是否显示详细信息
        
        返回：
        - train_data: {action_id: [(frames, metadata), ...]}
        - test_data: {action_id: [(frames, metadata), ...]}
        """
        if action_ids is None:
            action_ids = ALL_120_ACTIONS
        
        if train_subjects is None:
            train_subjects = TRAIN_SUBJECTS_OFFICIAL
        
        if test_subjects is None:
            test_subjects = TEST_SUBJECTS_OFFICIAL
        
        # 收集所有skeleton文件
        all_files = []
        for dataset_path in self.dataset_paths:
            if os.path.exists(dataset_path):
                # 递归查找所有.skeleton文件
                pattern = os.path.join(dataset_path, '**', '*.skeleton')
                files = glob.glob(pattern, recursive=True)
                all_files.extend(files)
                if verbose:
                    print(f"从 {dataset_path} 找到 {len(files)} 个文件")
        
        if verbose:
            print(f"\n总共找到 {len(all_files)} 个skeleton文件")
        
        # 按动作和受试者组织数据
        train_data = {action_id: [] for action_id in action_ids}
        test_data = {action_id: [] for action_id in action_ids}
        
        action_file_count = {action_id: 0 for action_id in action_ids}
        
        loaded_count = 0
        skipped_count = 0
        
        if verbose:
            print("\n开始加载数据...")
        
        for idx, filepath in enumerate(all_files):
            if verbose and idx % 1000 == 0:
                print(f"已处理 {idx}/{len(all_files)} 个文件... "
                      f"(已加载: {loaded_count}, 跳过: {skipped_count})")
            
            # 解析文件名
            parsed = self.parse_filename(filepath)
            if parsed is None:
                skipped_count += 1
                continue
            
            _, _, subject_id, _, action_id = parsed
            
            # 检查是否是我们需要的动作
            if action_id not in action_ids:
                skipped_count += 1
                continue
            
            # 检查是否达到该动作的文件数上限
            if max_files_per_action is not None:
                if action_file_count[action_id] >= max_files_per_action:
                    skipped_count += 1
                    continue
            
            # 读取文件
            frames, metadata = self.read_skeleton_file(filepath)
            
            if frames is None or len(frames) == 0:
                skipped_count += 1
                continue
            
            # 根据受试者ID分配到训练集或测试集
            if subject_id in train_subjects:
                train_data[action_id].append((frames, metadata))
                action_file_count[action_id] += 1
                loaded_count += 1
            elif subject_id in test_subjects:
                test_data[action_id].append((frames, metadata))
                loaded_count += 1
            else:
                # 受试者ID不在官方列表中
                skipped_count += 1
        
        if verbose:
            print(f"\n数据加载完成！")
            print(f"成功加载: {loaded_count} 个样本")
            print(f"跳过: {skipped_count} 个样本")
            
            # 统计每个动作的样本数
            train_total = sum(len(v) for v in train_data.values())
            test_total = sum(len(v) for v in test_data.values())
            
            print(f"\n训练集: {train_total} 个样本")
            print(f"测试集: {test_total} 个样本")
            
            # 显示每个动作的样本数（只显示有数据的动作）
            print(f"\n各动作样本数统计（前20个动作）：")
            for i, action_id in enumerate(action_ids[:20]):
                train_count = len(train_data[action_id])
                test_count = len(test_data[action_id])
                if train_count > 0 or test_count > 0:
                    print(f"  动作 {action_id:3d}: 训练={train_count:4d}, 测试={test_count:4d}")
            
            if len(action_ids) > 20:
                print(f"  ... (还有 {len(action_ids)-20} 个动作)")
        
        return train_data, test_data


# ===================== 导入其他组件 =====================

# 从原始文件导入其他组件
from online_action_recognition import (
    BehavioralContextExtractor,
    HybridLinUCB,
    AttentionStrategy,
    ATTENTION_STRATEGIES,
    WeightedDTW,
    TemplateBuilder,
    OnlineActionRecognitionSystem
)


# ===================== 完整评估函数 =====================

def evaluate_ntu120_full(dataset_paths, action_ids=None, 
                         max_train_per_action=None, max_test_samples=None,
                         K=12, alpha=1.0, verbose=True):
    """
    在NTU RGB+D 120完整数据集上评估
    
    参数：
    - dataset_paths: 数据集路径列表
    - action_ids: 要评估的动作ID列表（None=全部120个）
    - max_train_per_action: 每个动作最多使用的训练样本数（用于加速）
    - max_test_samples: 最多测试的样本数
    - K: 每个动作的模板数量
    - alpha: LinUCB探索参数
    - verbose: 是否显示详细信息
    
    返回：
    - system: 训练好的识别系统
    - results: 评估结果列表
    """
    
    print("="*70)
    print("NTU RGB+D 120 完整数据集评估")
    print("="*70)
    
    if action_ids is None:
        action_ids = ALL_120_ACTIONS
        print(f"\n使用全部 {len(action_ids)} 个动作")
    else:
        print(f"\n使用 {len(action_ids)} 个动作")
    
    print(f"训练受试者: {len(TRAIN_SUBJECTS_OFFICIAL)} 人")
    print(f"测试受试者: {len(TEST_SUBJECTS_OFFICIAL)} 人")
    
    # 步骤1：加载数据
    print("\n" + "="*70)
    print("步骤 1: 加载数据集")
    print("="*70)
    
    loader = NTU120SkeletonLoader(dataset_paths)
    train_data, test_data = loader.load_dataset(
        action_ids=action_ids,
        train_subjects=TRAIN_SUBJECTS_OFFICIAL,
        test_subjects=TEST_SUBJECTS_OFFICIAL,
        max_files_per_action=max_train_per_action,
        verbose=verbose
    )
    
    # 检查数据
    train_total = sum(len(v) for v in train_data.values())
    test_total = sum(len(v) for v in test_data.values())
    
    if train_total == 0:
        print("\n错误：没有加载到训练数据！")
        return None, None
    
    if test_total == 0:
        print("\n错误：没有加载到测试数据！")
        return None, None
    
    # 步骤2：构建模板
    print("\n" + "="*70)
    print("步骤 2: 构建动作模板")
    print("="*70)
    print(f"为每个动作构建 {K} 个模板...")
    
    context_extractor = BehavioralContextExtractor(window_size=30)
    template_builder = TemplateBuilder(context_extractor, K=K)
    
    # 只为有训练数据的动作构建模板
    actions_with_data = [aid for aid in action_ids if len(train_data[aid]) > 0]
    print(f"有训练数据的动作: {len(actions_with_data)} 个")
    
    template_builder.build_templates(train_data, actions_with_data)
    
    # 保存模板
    template_filename = 'ntu120_templates_full.pkl'
    template_builder.save_templates(template_filename)
    print(f"\n模板已保存到: {template_filename}")
    
    # 步骤3：初始化在线识别系统
    print("\n" + "="*70)
    print("步骤 3: 初始化在线识别系统")
    print("="*70)
    
    system = OnlineActionRecognitionSystem(
        template_builder.templates, 
        alpha=alpha
    )
    
    print(f"LinUCB 探索参数 α = {alpha}")
    print(f"注意力策略数量: {len(ATTENTION_STRATEGIES)}")
    
    # 步骤4：在线评估
    print("\n" + "="*70)
    print("步骤 4: 在线评估（模拟新用户场景）")
    print("="*70)
    
    all_results = []
    test_count = 0
    max_test = max_test_samples if max_test_samples else float('inf')
    
    # 按动作ID顺序评估
    for action_id in actions_with_data:
        if test_count >= max_test:
            break
        
        test_samples = test_data[action_id]
        
        if len(test_samples) == 0:
            continue
        
        if verbose:
            print(f"\n评估动作 {action_id} (测试样本: {len(test_samples)})...")
        
        for frames, metadata in test_samples:
            if test_count >= max_test:
                break
            
            # 在线处理序列
            result = system.process_sequence(frames, true_label=action_id)
            
            if result is not None:
                all_results.append(result)
                test_count += 1
                
                # 每100个样本显示一次进度
                if test_count % 100 == 0:
                    current_accuracy = system.get_accuracy()
                    print(f"  已测试 {test_count} 个样本, "
                          f"当前准确率: {current_accuracy:.2%}")
        
        if test_count >= max_test:
            break
    
    # 步骤5：输出结果
    print("\n" + "="*70)
    print("评估结果")
    print("="*70)
    
    stats = system.get_statistics()
    
    print(f"\n总测试样本: {stats['total_predictions']}")
    print(f"正确预测: {stats['correct_predictions']}")
    print(f"准确率: {stats['accuracy']:.2%}")
    
    print(f"\nLinUCB 统计:")
    print(f"  总轮数: {stats['linucb_stats']['total_rounds']}")
    print(f"  累积奖励: {stats['linucb_stats']['cumulative_reward']:.2f}")
    print(f"  平均奖励: {stats['linucb_stats']['average_reward']:.4f}")
    
    print(f"\n策略选择次数:")
    for idx, count in enumerate(stats['linucb_stats']['arm_selection_counts']):
        strategy = ATTENTION_STRATEGIES[idx]
        percentage = count / max(stats['total_predictions'], 1) * 100
        print(f"  {strategy.name:20s}: {int(count):5d} 次 ({percentage:.1f}%)")
    
    # 统计各动作准确率
    print(f"\n各动作准确率（显示前20个）:")
    action_correct = {}
    action_total = {}
    
    for result in all_results:
        action_id = result['true_label']
        if action_id not in action_correct:
            action_correct[action_id] = 0
            action_total[action_id] = 0
        
        action_total[action_id] += 1
        if result['prediction'] == action_id:
            action_correct[action_id] += 1
    
    # 按动作ID排序
    sorted_actions = sorted(action_correct.keys())
    
    for i, action_id in enumerate(sorted_actions[:20]):
        acc = action_correct[action_id] / action_total[action_id]
        print(f"  动作 {action_id:3d}: {acc:.2%} "
              f"({action_correct[action_id]}/{action_total[action_id]})")
    
    if len(sorted_actions) > 20:
        print(f"  ... (还有 {len(sorted_actions)-20} 个动作)")
    
    # 保存结果
    results_filename = 'ntu120_results_full.pkl'
    with open(results_filename, 'wb') as f:
        pickle.dump({
            'results': all_results,
            'stats': stats,
            'action_correct': action_correct,
            'action_total': action_total
        }, f)
    print(f"\n结果已保存到: {results_filename}")
    
    print("\n" + "="*70)
    print("评估完成！")
    print("="*70)
    
    return system, all_results


# ===================== 主程序 =====================

if __name__ == "__main__":
    # 配置参数
    DATASET_PATHS = [
        r"d:\数据集\nturgbd_skeletons_s001_to_s017",
        r"d:\数据集\nturgbd_skeletons_s018_to_s032"
    ]
    
    # 选择评估模式
    print("="*70)
    print("NTU RGB+D 120 评估模式选择")
    print("="*70)
    print("\n1. 快速测试（3个动作，每动作最多10个训练样本，测试50个）")
    print("2. 小规模测试（20个动作，每动作最多50个训练样本，测试500个）")
    print("3. 中等规模（60个动作，每动作最多100个训练样本，测试2000个）")
    print("4. 完整评估（120个动作，全部训练样本，全部测试样本）")
    
    mode = input("\n请选择模式 (1/2/3/4) [默认: 2]: ").strip() or "2"
    
    if mode == "1":
        # 快速测试模式
        print("\n=== 快速测试模式 ===")
        ACTION_IDS = [1, 8, 10]  # 3个动作
        MAX_TRAIN_PER_ACTION = 10
        MAX_TEST_SAMPLES = 50
        K = 3
        ALPHA = 1.0
        
    elif mode == "2":
        # 小规模测试模式（默认）
        print("\n=== 小规模测试模式 ===")
        # 论文中使用的20个动作
        ACTION_IDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 
                      23, 26, 27, 34, 35, 36, 40, 80, 97, 101]
        MAX_TRAIN_PER_ACTION = 50
        MAX_TEST_SAMPLES = 500
        K = 12
        ALPHA = 1.0
        
    elif mode == "3":
        # 中等规模模式
        print("\n=== 中等规模模式 ===")
        ACTION_IDS = list(range(1, 61))  # 前60个动作
        MAX_TRAIN_PER_ACTION = 100
        MAX_TEST_SAMPLES = 2000
        K = 12
        ALPHA = 1.0
        
    else:  # mode == "4"
        # 完整评估模式
        print("\n=== 完整评估模式 ===")
        ACTION_IDS = None  # 全部120个动作
        MAX_TRAIN_PER_ACTION = None  # 使用全部训练数据
        MAX_TEST_SAMPLES = None  # 测试全部数据
        K = 12
        ALPHA = 1.0
    
    print(f"\n配置:")
    print(f"  动作数: {'全部120个' if ACTION_IDS is None else len(ACTION_IDS)}")
    print(f"  每动作最大训练样本: {'全部' if MAX_TRAIN_PER_ACTION is None else MAX_TRAIN_PER_ACTION}")
    print(f"  最大测试样本: {'全部' if MAX_TEST_SAMPLES is None else MAX_TEST_SAMPLES}")
    print(f"  模板数量 K: {K}")
    print(f"  LinUCB α: {ALPHA}")
    
    confirm = input("\n确认开始评估? (y/n) [默认: y]: ").strip().lower() or "y"
    
    if confirm == "y":
        start_time = time.time()
        
        try:
            system, results = evaluate_ntu120_full(
                dataset_paths=DATASET_PATHS,
                action_ids=ACTION_IDS,
                max_train_per_action=MAX_TRAIN_PER_ACTION,
                max_test_samples=MAX_TEST_SAMPLES,
                K=K,
                alpha=ALPHA,
                verbose=True
            )
            
            elapsed_time = time.time() - start_time
            
            print(f"\n总运行时间: {elapsed_time:.1f} 秒 ({elapsed_time/60:.1f} 分钟)")
            
        except Exception as e:
            print(f"\n错误: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("\n已取消")

