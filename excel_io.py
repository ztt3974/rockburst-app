# -*- coding: utf-8 -*-
"""
深部工程岩爆风险等级智能预测与评估系统 V1.0.0 —— Excel 读写模块
================================================================
职责：
  1. 批量预测输入模板的生成与下载
  2. 用户上传 Excel 的解析与校验（列名齐全性、数值合法性、缺失值定位）
  3. 预测结果 DataFrame 导出为 Excel（供下载）
"""
import io
import pandas as pd

# 模板列名（与训练特征一一对应；No. 为案例编号可留空自动编号）
TEMPLATE_COLUMNS = ["No.", "σθ(MPa)", "σc(MPa)", "σt(MPa)", "SCF(σθ/σc)", "B(σc/σt)", "Wet"]
# 结果导出时在输入列后追加的列
RESULT_COLUMNS = ["预测等级", "等级名称", "罗马等级", "最高概率"]


def make_template() -> bytes:
    """生成批量预测输入模板 xlsx 的字节流（含 3 行示例数据）。"""
    sample = pd.DataFrame({
        "No.": [1, 2, 3],
        "σθ(MPa)": [18.70, 34.50, 72.30],
        "σc(MPa)": [158.90, 176.00, 132.50],
        "σt(MPa)": [8.30, 9.10, 7.60],
        "SCF(σθ/σc)": [0.12, 0.20, 0.55],
        "B(σc/σt)": [19.14, 19.34, 17.43],
        "Wet": [0.37, 0.42, 2.15],
    })
    buf = io.BytesIO()
    sample.to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()


def read_uploaded(file) -> tuple:
    """
    解析用户上传的 Excel/CSV 文件。
    返回 (df, errors, has_true_label)：
        df             —— 规范化后的 DataFrame（列序固定为 No.+6特征[+真实等级]）
        errors         —— 错误/警告信息列表（空列表=校验全部通过）
        has_true_label —— 输入是否含真实等级列（第8列）
    """
    errors = []
    # 统一读取
    try:
        if str(file.name).lower().endswith((".xlsx", ".xls")):
            raw = pd.read_excel(file, header=None)
        else:
            raw = pd.read_csv(file, header=None)
    except Exception as e:
        return None, [f"文件读取失败：{e}"], False

    # 识别表头行：首行含非数值文本即视为表头
    has_header = raw.iloc[0].apply(lambda v: isinstance(v, str)).any()
    df = pd.read_excel(file, header=0 if has_header else None) \
        if str(file.name).lower().endswith((".xlsx", ".xls")) \
        else pd.read_csv(file, header=0 if has_header else None)

    if has_header:
        df.columns = [str(c).strip() for c in df.columns]
    else:
        df.columns = TEMPLATE_COLUMNS + (["真实等级"] if df.shape[1] >= 8 else [])

    # 列数校验
    if df.shape[1] < 7:
        return None, [f"列数不足：需 7 列（{', '.join(TEMPLATE_COLUMNS)}），"
                      f"实际仅 {df.shape[1]} 列。请下载模板后按模板填写。"], False

    # 取前 7 列 + 可选第 8 列真实等级
    df = df.iloc[:, :8 if df.shape[1] >= 8 else 7].copy()
    df.columns = TEMPLATE_COLUMNS + (["真实等级"] if df.shape[1] == 8 else [])
    has_true_label = df.shape[1] == 8

    # No. 列处理：缺失则自动编号
    if df["No."].isna().all():
        df["No."] = range(1, len(df) + 1)

    # 六特征 + 真实等级逐列数值化，定位非法行
    num_cols = TEMPLATE_COLUMNS[1:] + (["真实等级"] if has_true_label else [])
    for c in num_cols:
        converted = pd.to_numeric(df[c], errors="coerce")
        bad = converted.isna() & df[c].notna()
        for i in df.index[bad]:
            errors.append(f"第 {i + 2} 行「{c}」列的值「{df.loc[i, c]}」不是合法数值，已按缺失处理")
        df[c] = converted

    # 缺失值定位
    for c in num_cols:
        miss = df.index[df[c].isna()].tolist()
        if miss:
            errors.append(f"「{c}」列存在缺失值的行号：{[i + 2 for i in miss]}（这些行将被跳过预测）")

    # 按特征完整性过滤行
    ok = df[TEMPLATE_COLUMNS[1:]].notna().all(axis=1)
    if not ok.any():
        errors.append("没有一行数据是完整的（6 个特征均非空），无法执行预测")
    dropped = len(df) - int(ok.sum())
    if dropped > 0:
        errors.append(f"已跳过 {dropped} 条不完整数据，仅对完整行执行预测")
    df = df[ok].reset_index(drop=True)

    # 真实等级取整
    if has_true_label:
        df["真实等级"] = df["真实等级"].astype(int)
    return df, errors, has_true_label


def export_results(result_df: pd.DataFrame) -> bytes:
    """把预测结果 DataFrame 导出为 xlsx 字节流。"""
    buf = io.BytesIO()
    result_df.to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()
