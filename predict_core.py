# -*- coding: utf-8 -*-
"""
深部工程岩爆风险等级智能预测与评估系统 V1.0.0 —— 推理核心模块
================================================================
职责：加载模型三件套（RF 本体 / Yeo-Johnson 变换器 / 多项式扩展器），
按训练时固化的推理链执行单条预测与批量预测。

推理链（顺序不可变，与训练流程严格一致）：
    原始 6 特征 -> Yeo-Johnson 变换 -> 多项式扩展(6->27维) -> RF 预测 -> 等级 + 四类概率

特征顺序（与训练数据列序一致，严禁调整）：
    [σθ 切向应力, σc 单轴抗压强度, σt 抗拉强度, SCF(σθ/σc), Wet 弹性应变指数, B(σc/σt)]
注意：训练数据列序中 Wet 在 B 之前，软件输入界面按用户习惯展示为 SCF、B、Wet，
     predict_one/predict_batch 内部已做列序重排，界面层无需关心。
"""
import os
import joblib
import numpy as np
import pandas as pd

# 软件信息
SOFTWARE_NAME = "深部工程岩爆风险等级智能预测与评估系统"
SOFTWARE_VERSION = "V1.0.0"
SOFTWARE_NAME_EN = "Intelligent Prediction and Evaluation System for Rockburst Risk Grades in Deep Engineering"

# 模型三件套路径（与本文件同目录）
_BASE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(_BASE, "rockburst_rf_thesisflow430_pipeline.joblib")
PT_PATH = os.path.join(_BASE, "rockburst_rf_thesisflow430_yeojohnson.joblib")
POLY_PATH = os.path.join(_BASE, "rockburst_rf_thesisflow430_poly.joblib")

# 四类岩爆等级映射（与训练标签严格一致）
LEVEL_NAMES = ["无岩爆", "轻微岩爆", "中等岩爆", "强烈岩爆"]
LEVEL_ROMAN = ["I", "II", "III", "IV"]
LEVEL_COLORS = ["#33A653", "#4FA8E8", "#E9A23B", "#E17CA8"]

# 六个参数的界面顺序、中文名、单位、说明键（pages_text.py 中的说明键名）
PARAM_ORDER = ["sigma_theta", "sigma_c", "sigma_t", "scf", "b", "wet"]
PARAM_LABELS = {
    "sigma_theta": "σθ 切向应力",
    "sigma_c": "σc 单轴抗压强度",
    "sigma_t": "σt 抗拉强度",
    "scf": "SCF (σθ/σc)",
    "b": "B (σc/σt)",
    "wet": "Wet 弹性应变指数",
}
PARAM_UNITS = {
    "sigma_theta": "MPa", "sigma_c": "MPa", "sigma_t": "MPa",
    "scf": "无量纲", "b": "无量纲", "wet": "无量纲",
}

# 训练数据的特征取值范围（min/max，用于输入校验提示；允许超出但给出提醒）
PARAM_RANGES = {
    "sigma_theta": (5.0, 120.0),
    "sigma_c": (30.0, 250.0),
    "sigma_t": (1.0, 25.0),
    "scf": (0.05, 1.2),
    "b": (5.0, 50.0),
    "wet": (0.1, 15.0),
}

# 模型级缓存（模块级单例，避免 Streamlit 每次交互重复读盘）
_CACHE = {"model": None, "pt": None, "poly": None}


def load_models():
    """加载模型三件套（带模块级缓存；加载失败抛出带说明的异常供界面展示）。"""
    if _CACHE["model"] is not None:
        return _CACHE["model"], _CACHE["pt"], _CACHE["poly"]
    if not (os.path.exists(MODEL_PATH) and os.path.exists(PT_PATH) and os.path.exists(POLY_PATH)):
        raise FileNotFoundError(
            "模型文件缺失：请确认以下三个文件与本程序位于同一目录：\n"
            f"  {os.path.basename(MODEL_PATH)}\n"
            f"  {os.path.basename(PT_PATH)}\n"
            f"  {os.path.basename(POLY_PATH)}")
    _CACHE["model"] = joblib.load(MODEL_PATH)
    _CACHE["pt"] = joblib.load(PT_PATH)
    _CACHE["poly"] = joblib.load(POLY_PATH)
    return _CACHE["model"], _CACHE["pt"], _CACHE["poly"]


def _to_feature_row(params: dict) -> list:
    """把界面参数字典转为训练列序的特征行 [σθ, σc, σt, SCF, Wet, B]。"""
    return [params["sigma_theta"], params["sigma_c"], params["sigma_t"],
            params["scf"], params["wet"], params["b"]]


def predict_one(params: dict):
    """
    单条预测。
    参数：params 为 {sigma_theta, sigma_c, sigma_t, scf, b, wet} 数值字典
    返回：dict(level, level_name, roman, probs(4项), confidence, color)
    """
    model, pt, poly = load_models()
    row = np.array([_to_feature_row(params)], dtype=float)
    X = poly.transform(pt.transform(row))          # 推理链：Yeo-Johnson -> 多项式
    probs = model.predict_proba(X)[0]              # 四类概率
    level = int(np.argmax(probs))
    return {
        "level": level,
        "level_name": LEVEL_NAMES[level],
        "roman": LEVEL_ROMAN[level],
        "probs": [float(p) for p in probs],
        "confidence": float(probs[level]),
        "color": LEVEL_COLORS[level],
    }


def predict_batch(df: pd.DataFrame, has_true_label: bool = False):
    """
    批量预测。
    参数：
        df             —— 已校验的输入 DataFrame，列序 [No., σθ, σc, σt, SCF, B, Wet]，
                          若 has_true_label=True 则末尾多一列真实等级(int)
        has_true_label —— 输入是否含真实标签列（决定输出表是否计算对错）
    返回：结果 DataFrame（原列 + 预测等级/名称/最高概率/[是否正确]）
    """
    model, pt, poly = load_models()
    X = df.iloc[:, 1:7].values.astype(float)       # 跳过 No. 列，取 6 特征
    # 输入列序为 [σθ, σc, σt, SCF, B, Wet]，训练列序需交换 Wet/B（第4、5列）
    X = X[:, [0, 1, 2, 3, 5, 4]]
    Xt = poly.transform(pt.transform(X))
    probs = model.predict_proba(Xt)
    levels = np.argmax(probs, axis=1)

    out = df.copy().reset_index(drop=True)
    out["预测等级"] = [int(v) for v in levels]
    out["等级名称"] = [LEVEL_NAMES[int(v)] for v in levels]
    out["罗马等级"] = [LEVEL_ROMAN[int(v)] for v in levels]
    out["最高概率"] = [round(float(p.max()), 4) for p in probs]
    if has_true_label:
        out["是否正确"] = ["√" if int(t) == int(p) else "×"
                          for t, p in zip(out.iloc[:, 7], out["预测等级"])]
    return out


def check_params(params: dict):
    """输入范围软校验：返回提示列表（空列表=全部在建议范围内）。"""
    warns = []
    for k in PARAM_ORDER:
        v = params.get(k)
        lo, hi = PARAM_RANGES[k]
        if v is None or not (lo <= v <= hi):
            warns.append(f"{PARAM_LABELS[k]} = {v} 超出建议范围 [{lo}, {hi}] {PARAM_UNITS[k]}，"
                         f"预测结果可信度可能降低")
    return warns
