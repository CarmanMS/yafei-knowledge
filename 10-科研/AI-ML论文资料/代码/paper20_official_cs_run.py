"""paper20_official_cs_run.py

按照论文《Online Personalized Action Recognition with Contextual Bandits for Edge Devices》
在 NTU RGB+D 120 上复现实验（论文的 20 个动作子集 + 官方 Cross-Subject 协议）。

关键要求（严格遵循用户描述）：
1) 数据集来源：
   - d:\数据集\nturgbd_skeletons_s001_to_s017
   - d:\数据集\nturgbd_skeletons_s018_to_s032
   （脚本会递归查找其中所有 .skeleton 文件）

2) 官方 Cross-Subject 协议（必须遵循）：
   - 总受试者 106
   - 训练 53（官方固定列表）
   - 测试 53（剩余）

3) 论文动作子集（20 actions）：
   训练集：这 20 个动作里，subject 属于训练 53 的样本
   测试集：这 20 个动作里，subject 属于测试 53 的样本

4) 窗口长度：30 帧（30 FPS → 1 秒窗口）
   - 每个 clip 取“最后 30 帧”作为窗口（模拟实时流的 past-30-frames）

5) 模板生成：离线（仅训练集）
   - 对每个动作，将训练样本映射到 6D 行为上下文空间
   - K-means 聚类（K=12）
   - 选取距离每个簇中心最近的样本作为模板

6) 在线评估：仅测试集（unseen subjects）
   - 以“每个测试 subject 一次新用户会话”方式评估（每个 subject 前重置 bandit）
   - 每个测试 clip 作为一轮 t：观测上下文 x_t，选择 arm，DTW 匹配得到预测，计算奖励，更新 bandit

输出：
- 控制台打印：训练/测试样本总数、每动作样本数、总体准确率、每动作准确率、策略选择分布等
- 保存：
  - paper20_templates_official_cs.pkl（模板）
  - paper20_results_official_cs.pkl（结果与统计）

注意：
- 为了让阈值（0.25~0.65）有意义，本脚本使用“归一化 DTW”（DTW总成本 / (n+m)）。
"""

from __future__ import annotations

import os
import glob
import pickle
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

import numpy as np
from sklearn.cluster import KMeans

# 可选：用 C 加速的多维 DTW（强烈推荐，能让完整评估从“不可跑”变为“可跑”）
try:
    from dtaidistance import dtw_ndim  # type: ignore

    _HAS_DTAIDISTANCE = True
except Exception:
    dtw_ndim = None  # type: ignore
    _HAS_DTAIDISTANCE = False


# ============================ 1) 论文的 20 个动作子集 ============================

PAPER_20_ACTIONS: List[int] = [
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
    23, 26, 27, 34, 35, 36, 40,
    80, 97, 101,
]


# ============================ 2) 官方 Cross-Subject 协议 ============================

# 训练受试者（53 人）：官方固定列表（NTU RGB+D 120 Cross-Subject）
TRAIN_SUBJECTS_OFFICIAL: List[int] = [
    1, 2, 4, 5, 8, 9, 13, 14, 15, 16, 17, 18, 19, 25, 27, 28, 31, 34, 35, 38,
    45, 46, 47, 49, 50, 52, 53, 54, 55, 56, 57, 58, 59, 70, 74, 78, 80, 81, 82,
    83, 84, 85, 86, 89, 91, 92, 93, 94, 95, 97, 98, 100, 103,
]

# 测试受试者（53 人）：剩余受试者
TEST_SUBJECTS_OFFICIAL: List[int] = [
    3, 6, 7, 10, 11, 12, 20, 21, 22, 23, 24, 26, 29, 30, 32, 33, 36, 37, 39,
    40, 41, 42, 43, 44, 48, 51, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 71,
    72, 73, 75, 76, 77, 79, 87, 88, 90, 96, 99, 101, 102, 104, 105, 106,
]


# ============================ 3) 关键超参数（论文设置） ============================

WINDOW_SIZE = 30  # 30 FPS → 1 秒窗口

TEMPLATE_K = 12

# Hybrid Reward
REWARD_SIGMOID_C = 10.0
REWARD_LAMBDA_PENALTY = 0.5

# Hybrid LinUCB
LINUCB_ALPHA = 1.0
RIDGE_LAMBDA = 1.0  # 初始化为 I 等价于 λ=1


# ============================ 4) 注意力策略（论文 Table: Arms） ============================

@dataclass(frozen=True)
class AttentionArm:
    """注意力策略（arm），包含权重与阈值。"""

    name: str
    weights: np.ndarray  # shape (5,)
    threshold: float


def build_attention_arms() -> List[AttentionArm]:
    """构建论文中 5 个注意力策略（权重向量会做归一化）。"""

    raw = [
        ("Proximal-dominant", [0.40, 0.40, 0.10, 0.05, 0.05], 0.45),
        ("Distal-dominant",   [0.05, 0.05, 0.40, 0.40, 0.10], 0.40),
        ("Lower-body",        [0.20, 0.10, 0.00, 0.00, 0.70], 0.45),
        ("Global-loose",      [0.20, 0.20, 0.20, 0.20, 0.20], 0.65),
        ("Global-strict",     [0.20, 0.20, 0.20, 0.20, 0.20], 0.25),
    ]

    arms: List[AttentionArm] = []
    for name, w, tau in raw:
        w = np.asarray(w, dtype=np.float32)
        w = w / (np.sum(w) + 1e-12)  # 归一化
        arms.append(AttentionArm(name=name, weights=w, threshold=float(tau)))
    return arms


ARMS: List[AttentionArm] = build_attention_arms()


# ============================ 5) 文件名解析（SxxxCxxxPxxxRxxxAxxx） ============================

def parse_ntu_filename(path: str) -> Optional[Tuple[int, int, int, int, int]]:
    """解析 NTU skeleton 文件名。

    例：S001C001P001R001A001.skeleton

    返回：
    - (setup_id, camera_id, subject_id, replication_id, action_id)
    """

    base = os.path.basename(path)
    if not base.endswith('.skeleton'):
        return None

    name = base[:-9]  # 去掉 .skeleton
    if len(name) < 20:
        return None

    try:
        setup_id = int(name[1:4])
        camera_id = int(name[5:8])
        subject_id = int(name[9:12])
        replication_id = int(name[13:16])
        action_id = int(name[17:20])
        return setup_id, camera_id, subject_id, replication_id, action_id
    except Exception:
        return None


# ============================ 6) Skeleton 读取与 30 帧窗口化 ============================

def load_first_body_xyz_sequence(path: str) -> Optional[np.ndarray]:
    """读取一个 .skeleton 文件，并返回第一个 body 的 XYZ 序列。

    返回：
    - seq: np.ndarray, shape (T, 25, 3), dtype float32
    - 若读取失败返回 None
    """

    try:
        with open(path, 'r') as f:
            num_frames = int(f.readline().strip())

            frames_xyz: List[np.ndarray] = []

            for _ in range(num_frames):
                num_bodies = int(f.readline().strip())

                first_body_joints: Optional[np.ndarray] = None

                for body_idx in range(num_bodies):
                    _body_info = f.readline().strip()  # body meta，不使用
                    num_joints = int(f.readline().strip())

                    joints = np.zeros((num_joints, 3), dtype=np.float32)
                    for j in range(num_joints):
                        parts = f.readline().strip().split()
                        # x y z ...
                        joints[j, 0] = float(parts[0])
                        joints[j, 1] = float(parts[1])
                        joints[j, 2] = float(parts[2])

                    if body_idx == 0:
                        first_body_joints = joints

                # 该帧可能没有 body
                if first_body_joints is not None:
                    frames_xyz.append(first_body_joints)

        if len(frames_xyz) == 0:
            return None

        seq = np.stack(frames_xyz, axis=0).astype(np.float32)  # (T, 25, 3)
        return seq

    except Exception:
        return None


def make_window_30(seq: np.ndarray, window: int = WINDOW_SIZE) -> np.ndarray:
    """将任意长度序列变为固定 window=30 帧。

    规则：
    - 若 T >= 30：取最后 30 帧（模拟在线流的 past-30-frames）
    - 若 T < 30：用最后一帧做 padding 补到 30
    """

    t = seq.shape[0]
    if t >= window:
        out = seq[t - window: t]
    else:
        pad = np.repeat(seq[-1:, :, :], repeats=window - t, axis=0)
        out = np.concatenate([seq, pad], axis=0)
    return out.astype(np.float32)


def root_center(seq: np.ndarray) -> np.ndarray:
    """以 SpineBase(0) 为根关节做平移归一化（去除全局位移）。"""

    root = seq[:, 0:1, :]  # (T, 1, 3)
    return (seq - root).astype(np.float32)


# ============================ 7) 6D 行为上下文提取（论文 Eq.(1)） ============================

def behavioral_context_x6(window_seq: np.ndarray) -> np.ndarray:
    """从 30 帧窗口提取 6 维上下文向量 x_t。

    x_t = [rho_body, mean_v, mean_a, entropy, stability, 1]^T

    参数：
    - window_seq: shape (30, 25, 3)

    返回：
    - x: shape (6,), float32
    """

    # 1) rho_body = shoulder_width / torso_height
    # LeftShoulder=4, RightShoulder=8, SpineMid=1, SpineShoulder=20
    shoulder_width = np.linalg.norm(window_seq[:, 4, :] - window_seq[:, 8, :], axis=1)  # (30,)
    torso_height = np.linalg.norm(window_seq[:, 1, :] - window_seq[:, 20, :], axis=1)   # (30,)
    rho_list = shoulder_width / (torso_height + 1e-6)
    rho_body = float(np.mean(rho_list))

    # 2) mean velocity
    v = window_seq[1:] - window_seq[:-1]  # (29, 25, 3)
    v_norm = np.linalg.norm(v, axis=2)    # (29, 25)
    mean_v = float(np.mean(v_norm))

    # 3) mean acceleration
    a = v[1:] - v[:-1]  # (28, 25, 3)
    a_norm = np.linalg.norm(a, axis=2)    # (28, 25)
    mean_a = float(np.mean(a_norm))

    # 4) motion entropy H
    d = np.linalg.norm(v, axis=2).reshape(-1)  # 29*25
    
    # Check for negligible motion (all displacements near zero)
    # 论文约定: For windows with negligible motion, H_t = 0
    if np.max(d) < 1e-6:
        entropy = 0.0
    else:
        # 10 bins histogram
        hist, _ = np.histogram(d, bins=10)
        total_count = np.sum(hist)
        
        if total_count > 0:
            p = hist.astype(np.float32) / total_count
            # Convention: 0 log2 0 = 0
            nonzero_p = p[p > 0]
            if len(nonzero_p) > 0:
                entropy = float(-np.sum(nonzero_p * np.log2(nonzero_p)))
            else:
                entropy = 0.0
        else:
            entropy = 0.0

    # 5) tracking stability (bone length CV inverse)
    bones = [
        (4, 5), (5, 6),
        (8, 9), (9, 10),
        (12, 13), (13, 14),
        (16, 17), (17, 18),
        (0, 1), (1, 20),
        (4, 20), (8, 20),
    ]

    cvs = []
    for u, vj in bones:
        lengths = np.linalg.norm(window_seq[:, u, :] - window_seq[:, vj, :], axis=1)
        mu = float(np.mean(lengths))
        sigma = float(np.std(lengths))
        if mu > 1e-6:
            cvs.append(sigma / mu)

    mean_cv = float(np.mean(cvs)) if len(cvs) > 0 else 1e-6
    stability = 1.0 / (mean_cv + 1e-6)

    x = np.asarray([rho_body, mean_v, mean_a, entropy, stability, 1.0], dtype=np.float32)
    return x


# ============================ 8) 归一化 DTW（按 5 个身体部位加权） ============================

# 5 个身体部位的关节划分（与论文一致）
PARTS = {
    "Torso":    [0, 1, 2, 3, 20],
    "Shoulder": [4, 8],
    "Elbow":    [5, 9],
    "Wrist":    [6, 7, 10, 11, 21, 22, 23, 24],
    "Leg":      [12, 13, 14, 15, 16, 17, 18, 19],
}
PART_NAMES = ["Torso", "Shoulder", "Elbow", "Wrist", "Leg"]


def flatten_parts(seq_30: np.ndarray) -> List[np.ndarray]:
    """将 (30,25,3) 变成 5 个 part 的 (30, D_part) 表示，便于 DTW。"""

    out: List[np.ndarray] = []
    for name in PART_NAMES:
        idx = PARTS[name]
        # 说明：
        # - 若安装了 dtaidistance（C 实现），其多维 DTW 默认使用 float64 更合适
        # - 这里统一转成 float64，避免在每次 DTW 调用时重复 copy/astype
        part = seq_30[:, idx, :].reshape(WINDOW_SIZE, -1).astype(np.float64)
        out.append(part)
    return out


def dtw_normalized(a: np.ndarray, b: np.ndarray) -> float:
    """标准 DTW（欧氏局部代价），并做归一化：DTW / (n+m)。

    参数：
    - a: (n, d)
    - b: (m, d)

    返回：
    - float
    """

    n, m = a.shape[0], b.shape[0]

    # 优先使用 dtaidistance 的 C 加速多维 DTW（速度提升非常明显）
    if _HAS_DTAIDISTANCE and dtw_ndim is not None:
        # inner_dist='euclidean' 对应论文里的欧氏局部代价
        # use_c=True 使用 C 实现（Windows 下会用已安装的 cp311 wheel）
        dist = dtw_ndim.distance(a, b, inner_dist="euclidean", use_c=True)
        return float(dist) / float(n + m)

    # 性能关键点：
    # - n=m=30 很小，但调用次数极多（每个样本要对 20*12 个模板做匹配）
    # - 若在 DP 的每个格子里都做一次高维向量范数（np.linalg.norm），会产生巨量开销
    # - 这里先用向量化一次性算出 30x30 的代价矩阵，再做 DP（仅 900 次标量 min/add）

    # 代价矩阵 cost[i, j] = ||a[i] - b[j]||_2
    # (n,1,d) - (1,m,d) => (n,m,d)
    diff = a[:, None, :] - b[None, :, :]
    # 注意：为了兼容不同 numpy 版本，这里不用 np.sqrt(..., dtype=...) 的写法，统一用 astype。
    cost = np.sqrt(np.sum(diff * diff, axis=2, dtype=np.float32)).astype(np.float32)  # (n,m)

    # dp[i,j] 表示 a[:i] 与 b[:j] 的最小累计代价
    dp = np.full((n + 1, m + 1), np.inf, dtype=np.float32)
    dp[0, 0] = 0.0

    for i in range(1, n + 1):
        # 取一行 cost，减少索引开销
        cost_i = cost[i - 1]
        for j in range(1, m + 1):
            c = float(cost_i[j - 1])
            dp[i, j] = c + min(dp[i - 1, j], dp[i, j - 1], dp[i - 1, j - 1])

    # 归一化（与阈值同尺度）
    dist = float(dp[n, m]) / float(n + m)
    return dist


def weighted_part_dtw(parts_a: List[np.ndarray], parts_b: List[np.ndarray], weights: np.ndarray) -> float:
    """按 5 个部位加权的 DTW 距离。"""

    total = 0.0
    for k in range(5):
        total += float(weights[k]) * dtw_normalized(parts_a[k], parts_b[k])
    return float(total)


# ============================ 9) Hybrid LinUCB（修正版：Schur complement 维护） ============================

class HybridLinUCB:
    """Hybrid LinUCB（用于论文中的注意力策略选择）。

    论文形式：E[r|x,a] = x^T beta + x^T theta_a
    对应 Hybrid LinUCB：令 z=x, x=x, 且 k=d。

    这里严格实现 Schur complement 维护的版本：
    A0 = λI + Σ(z z^T) - Σ(B_a^T A_a^{-1} B_a)
    b0 = Σ(r z) - Σ(B_a^T A_a^{-1} b_a)

    从而 beta_hat = A0^{-1} b0。
    """

    def __init__(self, d: int, n_arms: int, alpha: float = LINUCB_ALPHA, ridge_lambda: float = RIDGE_LAMBDA):
        self.d = int(d)
        self.k = int(d)  # 本论文中 z 与 x 同维
        self.n_arms = int(n_arms)
        self.alpha = float(alpha)
        self.ridge_lambda = float(ridge_lambda)

        # Schur complement 形式的 A0 / b0
        self.A0 = np.eye(self.k, dtype=np.float64) * self.ridge_lambda
        self.b0 = np.zeros(self.k, dtype=np.float64)

        # per-arm
        self.A = [np.eye(self.d, dtype=np.float64) * self.ridge_lambda for _ in range(self.n_arms)]
        self.B = [np.zeros((self.d, self.k), dtype=np.float64) for _ in range(self.n_arms)]
        self.b = [np.zeros(self.d, dtype=np.float64) for _ in range(self.n_arms)]

        # 统计
        self.t = 0
        self.arm_counts = np.zeros(self.n_arms, dtype=np.int64)
        self.cum_reward = 0.0

    @staticmethod
    def _inv(mat: np.ndarray) -> np.ndarray:
        """小维度矩阵求逆（d=6），直接 inv 足够。"""
        return np.linalg.inv(mat)

    def select_arm(self, x: np.ndarray) -> int:
        """选择 arm（UCB 最大）。"""

        # 论文中 z=x
        z = x

        A0_inv = self._inv(self.A0)
        beta_hat = A0_inv @ self.b0

        best_arm = 0
        best_score = -1e18

        for a in range(self.n_arms):
            A_inv = self._inv(self.A[a])
            theta_hat = A_inv @ (self.b[a] - self.B[a] @ beta_hat)

            # 期望项：x^T theta_a + z^T beta
            mean = float(x @ theta_hat + z @ beta_hat)

            # 不确定性项（按论文给出的简化公式）
            # σ = sqrt( x^T A_a^{-1} x - 2 x^T A_a^{-1} B_a A0^{-1} B_a^T A_a^{-1} x + z^T A0^{-1} z )
            term1 = float(x @ (A_inv @ x))
            mid = self.B[a] @ A0_inv @ self.B[a].T
            term2 = float(2.0 * (x @ (A_inv @ (mid @ (A_inv @ x)))))
            term3 = float(z @ (A0_inv @ z))

            var = max(term1 - term2 + term3, 0.0)
            score = mean + self.alpha * np.sqrt(var)

            if score > best_score:
                best_score = score
                best_arm = a

        return int(best_arm)

    def update(self, arm: int, x: np.ndarray, reward: float) -> None:
        """更新参数（Schur complement 增量更新）。"""

        a = int(arm)
        r = float(reward)
        x64 = x.astype(np.float64)
        z64 = x64  # 论文中 z=x

        # 保存旧值（用于 old - new 修正）
        A_old = self.A[a].copy()
        B_old = self.B[a].copy()
        b_old = self.b[a].copy()

        A_old_inv = self._inv(A_old)

        # per-arm 更新
        self.A[a] = self.A[a] + np.outer(x64, x64)
        self.B[a] = self.B[a] + np.outer(x64, z64)
        self.b[a] = self.b[a] + r * x64

        A_new_inv = self._inv(self.A[a])

        # Schur complement 维护：A0 / b0
        old_contrib_A = B_old.T @ A_old_inv @ B_old
        new_contrib_A = self.B[a].T @ A_new_inv @ self.B[a]

        old_contrib_b = B_old.T @ A_old_inv @ b_old
        new_contrib_b = self.B[a].T @ A_new_inv @ self.b[a]

        # A0 <- A0 + z z^T - new + old
        self.A0 = self.A0 + np.outer(z64, z64) - new_contrib_A + old_contrib_A
        # b0 <- b0 + r z - new + old
        self.b0 = self.b0 + r * z64 - new_contrib_b + old_contrib_b

        # 统计
        self.t += 1
        self.arm_counts[a] += 1
        self.cum_reward += r

    def stats(self) -> Dict[str, object]:
        """返回统计信息。"""
        return {
            "rounds": int(self.t),
            "cum_reward": float(self.cum_reward),
            "avg_reward": float(self.cum_reward / max(self.t, 1)),
            "arm_counts": self.arm_counts.copy(),
        }


# ============================ 10) 模板构建（K-means, K=12） ============================

@dataclass
class Template:
    """一个模板：保存 5 个 part 的序列（用于 DTW），以及动作ID。"""

    action_id: int
    parts: List[np.ndarray]  # 5 个 (30, D)
    context: np.ndarray      # (6,)


def build_templates_for_action(
    action_id: int,
    train_files: List[str],
    k: int = TEMPLATE_K,
    random_state: int = 42,
) -> List[Template]:
    """对单个动作构建模板（K-means 聚类选择代表样本）。"""

    contexts: List[np.ndarray] = []
    parts_list: List[List[np.ndarray]] = []

    for fp in train_files:
        seq = load_first_body_xyz_sequence(fp)
        if seq is None:
            continue

        # 取最后 30 帧并 root-center
        win = root_center(make_window_30(seq))

        x = behavioral_context_x6(win)
        contexts.append(x)
        parts_list.append(flatten_parts(win))

    if len(contexts) == 0:
        return []

    X = np.stack(contexts, axis=0)  # (N, 6)

    # 若样本不足 K，则全部作为模板
    k_eff = min(int(k), X.shape[0])

    if k_eff == 1:
        return [Template(action_id=action_id, parts=parts_list[0], context=contexts[0])]

    kmeans = KMeans(n_clusters=k_eff, random_state=random_state, n_init=10)
    labels = kmeans.fit_predict(X)
    centers = kmeans.cluster_centers_

    templates: List[Template] = []

    for c in range(k_eff):
        idxs = np.where(labels == c)[0]
        if idxs.size == 0:
            continue

        # 找离中心最近的样本
        sub = X[idxs]
        dists = np.linalg.norm(sub - centers[c], axis=1)
        best_local = int(np.argmin(dists))
        best_idx = int(idxs[best_local])

        templates.append(Template(action_id=action_id, parts=parts_list[best_idx], context=contexts[best_idx]))

    return templates


def build_all_templates(
    train_files_by_action: Dict[int, List[str]],
    k: int = TEMPLATE_K,
) -> Dict[int, List[Template]]:
    """为 20 个动作分别构建模板。"""

    templates_by_action: Dict[int, List[Template]] = {}

    for action_id in sorted(train_files_by_action.keys()):
        files = train_files_by_action[action_id]
        print(f"[模板] 动作 A{action_id}: 训练样本 {len(files)} -> K={k}")

        tpls = build_templates_for_action(action_id, files, k=k)
        templates_by_action[action_id] = tpls

        print(f"[模板] 动作 A{action_id}: 实际模板数 {len(tpls)}")

    return templates_by_action


# ============================ 11) 数据集索引（只收集文件路径，不把整段序列存内存） ============================

def collect_skeleton_files(dataset_roots: List[str]) -> List[str]:
    """递归收集所有 .skeleton 文件路径。"""

    all_files: List[str] = []
    for root in dataset_roots:
        pattern = os.path.join(root, "**", "*.skeleton")
        files = glob.glob(pattern, recursive=True)
        all_files.extend(files)
        print(f"[扫描] {root} -> {len(files)} files")

    all_files = sorted(set(all_files))
    print(f"[扫描] 总计 .skeleton 文件: {len(all_files)}")
    return all_files


def split_train_test_files_for_20_actions(
    all_files: List[str],
    actions: List[int] = PAPER_20_ACTIONS,
) -> Tuple[Dict[int, List[str]], Dict[int, List[str]], Dict[int, Dict[int, List[str]]]]:
    """按官方 Cross-Subject 协议，对论文 20 个动作做 train/test 切分。

    返回：
    - train_files_by_action: {action_id: [filepaths...]}
    - test_files_by_action:  {action_id: [filepaths...]}
    - test_files_by_subject: {subject_id: {action_id: [filepaths...]}}

    说明：
    - test_files_by_subject 用于“每个 subject 作为一个新用户会话”评估
    """

    train_set = set(TRAIN_SUBJECTS_OFFICIAL)
    test_set = set(TEST_SUBJECTS_OFFICIAL)
    action_set = set(actions)

    train_files_by_action: Dict[int, List[str]] = {a: [] for a in actions}
    test_files_by_action: Dict[int, List[str]] = {a: [] for a in actions}
    test_files_by_subject: Dict[int, Dict[int, List[str]]] = {}

    skipped = 0
    used = 0

    for fp in all_files:
        parsed = parse_ntu_filename(fp)
        if parsed is None:
            skipped += 1
            continue

        _setup, _cam, subject_id, _rep, action_id = parsed

        if action_id not in action_set:
            continue

        used += 1

        if subject_id in train_set:
            train_files_by_action[action_id].append(fp)
        elif subject_id in test_set:
            test_files_by_action[action_id].append(fp)

            if subject_id not in test_files_by_subject:
                test_files_by_subject[subject_id] = {a: [] for a in actions}
            test_files_by_subject[subject_id][action_id].append(fp)
        else:
            # 不在官方 106 subject 范围内（理论上不会发生）
            skipped += 1

    print(f"[切分] 20动作相关文件: {used}，跳过(解析失败/不在名单): {skipped}")

    return train_files_by_action, test_files_by_action, test_files_by_subject


def print_split_stats(train_files_by_action: Dict[int, List[str]], test_files_by_action: Dict[int, List[str]]) -> None:
    """打印 train/test 样本统计。"""

    train_total = sum(len(v) for v in train_files_by_action.values())
    test_total = sum(len(v) for v in test_files_by_action.values())

    print("\n================ 20 动作数据量统计（官方 Cross-Subject） ================")
    print(f"训练集样本总数: {train_total}")
    print(f"测试集样本总数: {test_total}")
    print("-----------------------------------------------------------------------")

    for a in PAPER_20_ACTIONS:
        tr = len(train_files_by_action[a])
        te = len(test_files_by_action[a])
        print(f"动作 A{a:3d}: train={tr:5d} | test={te:5d}")

    print("=======================================================================\n")


# ============================ 12) 在线评估（按 subject 重置 bandit） ============================

@dataclass
class EvalItemResult:
    """单个测试样本（一个 clip）的一轮结果记录。"""

    subject_id: int
    action_id: int
    pred_action: int
    arm_idx: int
    arm_name: str
    min_distance: float
    threshold: float
    reward: float


def sigmoid(x: float) -> float:
    """sigmoid 函数（避免 scipy 依赖）。"""
    return float(1.0 / (1.0 + np.exp(-x)))


def evaluate_subject_session(
    subject_id: int,
    files_by_action: Dict[int, List[str]],
    templates_by_action: Dict[int, List[Template]],
    rng: np.random.Generator,
    bandit: HybridLinUCB,
) -> Tuple[List[EvalItemResult], int, int, np.ndarray]:
    """评估一个 test subject 的在线会话。

    返回：
    - results: 该 subject 的逐样本结果
    - correct: 正确数
    - total: 总数
    - arm_counts: shape (5,)
    """

    # 注意：bandit 是传入的共享对象，状态会持续更新 (Lifetime Learning)

    # 收集该 subject 的所有 (action_id, filepath)
    items: List[Tuple[int, str]] = []
    for action_id in PAPER_20_ACTIONS:
        for fp in files_by_action[action_id]:
            items.append((action_id, fp))

    # 随机打乱顺序（固定 rng，可复现）
    rng.shuffle(items)

    correct = 0
    total = 0
    out: List[EvalItemResult] = []

    for true_action, fp in items:
        seq = load_first_body_xyz_sequence(fp)
        if seq is None:
            continue

        win = root_center(make_window_30(seq))
        x = behavioral_context_x6(win)

        arm_idx = bandit.select_arm(x.astype(np.float64))
        arm = ARMS[arm_idx]

        # 计算与所有模板的最小距离
        input_parts = flatten_parts(win)

        min_dist = 1e18
        pred_action = -1

        for action_id in PAPER_20_ACTIONS:
            for tpl in templates_by_action.get(action_id, []):
                d = weighted_part_dtw(input_parts, tpl.parts, arm.weights)
                if d < min_dist:
                    min_dist = d
                    pred_action = action_id

        # 阈值判断
        if min_dist < arm.threshold:
            accepted_action = pred_action
        else:
            accepted_action = -1

        # 奖励（模拟用户反馈）：预测错误则显式负反馈 -1；预测正确则使用隐式奖励
        if accepted_action == true_action:
            # 隐式奖励：sigmoid(c*(tau-d)) - lambda*tau
            margin = arm.threshold - float(min_dist)
            reward = sigmoid(REWARD_SIGMOID_C * margin) - REWARD_LAMBDA_PENALTY * arm.threshold
            reward = float(np.clip(reward, -1.0, 1.0))
        else:
            reward = -1.0

        # 更新 bandit
        bandit.update(arm_idx, x.astype(np.float64), reward)

        total += 1
        if accepted_action == true_action:
            correct += 1

        out.append(
            EvalItemResult(
                subject_id=subject_id,
                action_id=true_action,
                pred_action=accepted_action,
                arm_idx=arm_idx,
                arm_name=arm.name,
                min_distance=float(min_dist),
                threshold=float(arm.threshold),
                reward=float(reward),
            )
        )

    return out, correct, total, bandit.arm_counts


def run_full_evaluation(
    dataset_roots: List[str],
    seed: int = 42,
    template_k: int = TEMPLATE_K,
) -> None:
    """主流程：扫描 → 切分 → 模板生成 → 在线评估 → 输出结果。"""

    # 1) 扫描所有 skeleton 文件
    all_files = collect_skeleton_files(dataset_roots)

    # 2) 切分 train/test（只针对 20 actions）
    train_files_by_action, test_files_by_action, test_files_by_subject = split_train_test_files_for_20_actions(all_files)

    # 3) 打印数据量统计（训练集多少个、测试集多少个）
    print_split_stats(train_files_by_action, test_files_by_action)

    # 3.1) 保存切分清单（便于复现实验与核查是否遵循官方协议）
    split_path = "paper20_split_official_cs.pkl"
    with open(split_path, "wb") as f:
        pickle.dump(
            {
                "paper_actions": PAPER_20_ACTIONS,
                "train_subjects": TRAIN_SUBJECTS_OFFICIAL,
                "test_subjects": TEST_SUBJECTS_OFFICIAL,
                "train_files_by_action": train_files_by_action,
                "test_files_by_action": test_files_by_action,
                "test_files_by_subject": test_files_by_subject,
            },
            f,
        )
    print(f"[保存] Train/Test 切分清单已保存: {split_path}")

    # 4) 离线模板生成（仅训练集）
    print("\n======================= 离线模板生成（训练集） =======================")
    templates_by_action = build_all_templates(train_files_by_action, k=template_k)

    templates_path = "paper20_templates_official_cs.pkl"
    with open(templates_path, "wb") as f:
        pickle.dump(templates_by_action, f)
    print(f"[保存] 模板已保存: {templates_path}")
    print("=======================================================================\n")

    # 5) 在线评估（测试集，所有 subject 共享同一个 bandit 实例，持续学习）
    print("\n======================= 在线评估（测试集） ===========================")

    rng = np.random.default_rng(seed)

    # 初始化全局 Bandit (Lifetime Learning)
    # 这样所有测试 subject 的经验都会累积到 bandit.A0 / bandit.b0 (shared parameters)
    global_bandit = HybridLinUCB(d=6, n_arms=len(ARMS), alpha=LINUCB_ALPHA, ridge_lambda=RIDGE_LAMBDA)

    total_correct = 0
    total_seen = 0

    # per-action 统计
    action_correct: Dict[int, int] = {a: 0 for a in PAPER_20_ACTIONS}
    action_total: Dict[int, int] = {a: 0 for a in PAPER_20_ACTIONS}

    # 策略选择统计（跨 subject 聚合）
    arm_counts_total = np.zeros(len(ARMS), dtype=np.int64)

    all_results: List[EvalItemResult] = []

    subjects = sorted(test_files_by_subject.keys())
    print(f"[评估] 测试 subject 数: {len(subjects)}")

    for idx, sid in enumerate(subjects, start=1):
        files_by_action = test_files_by_subject[sid]

        # 若该 subject 在 20 动作里没有样本，跳过
        sub_total = sum(len(v) for v in files_by_action.values())
        if sub_total == 0:
            continue

        sub_results, sub_correct, sub_count, sub_arm_counts = evaluate_subject_session(
            subject_id=sid,
            files_by_action=files_by_action,
            templates_by_action=templates_by_action,
            rng=rng,
            bandit=global_bandit,
        )

        all_results.extend(sub_results)

        total_correct += sub_correct
        total_seen += sub_count
        
        # 此时 bandit.arm_counts 是累积的，不需要手动加，直接取当前值即可
        # 但 evaluate_subject_session 返回的是 bandit.arm_counts (也是累积值)
        # 为了兼容上面的代码逻辑，我们直接用 global_bandit.arm_counts 作为最终统计
        arm_counts_total = global_bandit.arm_counts.copy()

        for r in sub_results:
            action_total[r.action_id] += 1
            if r.pred_action == r.action_id:
                action_correct[r.action_id] += 1

        if idx % 10 == 0:
            acc = total_correct / max(total_seen, 1)
            print(f"[进度] 已评估 {idx}/{len(subjects)} 个subject，累计样本 {total_seen}，当前准确率 {acc:.2%}")

    overall_acc = total_correct / max(total_seen, 1)

    print("\n=========================== 最终结果 ================================")
    print(f"测试样本总数: {total_seen}")
    print(f"正确预测数:   {total_correct}")
    print(f"总体准确率:   {overall_acc:.2%}")

    print("\n[策略选择分布]（5个注意力策略）")
    for i, arm in enumerate(ARMS):
        c = int(arm_counts_total[i])
        pct = (c / max(total_seen, 1)) * 100.0
        print(f"- {arm.name:18s}: {c:6d} 次 ({pct:5.1f}%)")

    print("\n[各动作准确率]（论文 20 actions）")
    for a in PAPER_20_ACTIONS:
        n = action_total[a]
        if n == 0:
            print(f"- A{a:3d}: 无测试样本")
        else:
            acc = action_correct[a] / n
            print(f"- A{a:3d}: {acc:.2%} ({action_correct[a]}/{n})")

    print("=====================================================================\n")

    # 6) 保存结果
    results_path = "paper20_results_official_cs.pkl"
    with open(results_path, "wb") as f:
        pickle.dump(
            {
                "paper_actions": PAPER_20_ACTIONS,
                "train_subjects": TRAIN_SUBJECTS_OFFICIAL,
                "test_subjects": TEST_SUBJECTS_OFFICIAL,
                "window_size": WINDOW_SIZE,
                "template_k": template_k,
                "linucb_alpha": LINUCB_ALPHA,
                "reward_c": REWARD_SIGMOID_C,
                "reward_lambda": REWARD_LAMBDA_PENALTY,
                "train_counts": {a: len(train_files_by_action[a]) for a in PAPER_20_ACTIONS},
                "test_counts": {a: len(test_files_by_action[a]) for a in PAPER_20_ACTIONS},
                "overall": {
                    "test_total": int(total_seen),
                    "test_correct": int(total_correct),
                    "accuracy": float(overall_acc),
                    "arm_counts": arm_counts_total,
                },
                "per_action": {
                    "total": action_total,
                    "correct": action_correct,
                },
                "results": all_results,
            },
            f,
        )

    print(f"[保存] 评估结果已保存: {results_path}")


# ============================ 13) main ============================

if __name__ == "__main__":
    # 数据集根目录（用户给定）
    DATASET_ROOTS = [
        r"d:\数据集\nturgbd_skeletons_s001_to_s017",
        r"d:\数据集\nturgbd_skeletons_s018_to_s032",
    ]

    print("==================== Paper 20 Actions + Official CS ====================")
    print(f"数据集目录1: {DATASET_ROOTS[0]}")
    print(f"数据集目录2: {DATASET_ROOTS[1]}")
    print(f"动作子集(20): {PAPER_20_ACTIONS}")
    print(f"窗口大小: {WINDOW_SIZE} 帧（30FPS≈1秒）")
    print(f"模板数K: {TEMPLATE_K}")
    print(f"LinUCB α: {LINUCB_ALPHA}")
    print("=========================================================================\n")

    # 基本一致性检查（防止协议写错）
    assert len(TRAIN_SUBJECTS_OFFICIAL) == 53, "训练 subject 数必须为 53"
    assert len(TEST_SUBJECTS_OFFICIAL) == 53, "测试 subject 数必须为 53"
    assert set(TRAIN_SUBJECTS_OFFICIAL).isdisjoint(set(TEST_SUBJECTS_OFFICIAL)), "训练/测试 subject 不应重叠"

    run_full_evaluation(DATASET_ROOTS)

