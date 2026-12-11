# -*- coding: utf-8 -*-
"""
深部工程岩爆风险等级智能预测与评估系统 V1.0.0 —— 历史记录模块
================================================================
职责：手动预测历史的增、查、删、清空、导出（基于 st.session_state 会话级存储）。
说明：历史记录在本次浏览器会话内有效，关闭页面或刷新后即清空（V1.0 设计约定）。
"""
import io
import datetime
import streamlit as st
import pandas as pd

# 历史记录表列
HISTORY_COLUMNS = ["时间", "σθ(MPa)", "σc(MPa)", "σt(MPa)", "SCF(σθ/σc)",
                   "B(σc/σt)", "Wet", "预测等级", "罗马等级", "最高概率"]


def _store() -> list:
    """取会话中的历史列表（不存在则初始化）。"""
    if "history" not in st.session_state:
        st.session_state.history = []
    return st.session_state.history


def add_record(params: dict, level: int, roman: str, confidence: float):
    """追加一条手动预测历史（时间戳 + 六参数 + 预测结果）。"""
    _store().append({
        "时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "σθ(MPa)": params["sigma_theta"],
        "σc(MPa)": params["sigma_c"],
        "σt(MPa)": params["sigma_t"],
        "SCF(σθ/σc)": params["scf"],
        "B(σc/σt)": params["b"],
        "Wet": params["wet"],
        "预测等级": level,
        "罗马等级": roman,
        "最高概率": round(confidence, 4),
    })


def get_dataframe() -> pd.DataFrame:
    """历史记录转 DataFrame（按时间倒序，最新在前）。"""
    return pd.DataFrame(reversed(_store()))[HISTORY_COLUMNS] if _store() else pd.DataFrame()


def count() -> int:
    """当前历史记录条数。"""
    return len(_store())


def delete_record(idx: int):
    """按倒序显示索引删除单条记录（idx 为界面展示的行号）。"""
    records = _store()
    if 0 <= idx < len(records):
        records.pop(len(records) - 1 - idx)


def clear_all():
    """清空全部历史记录（界面层已做二次确认）。"""
    st.session_state.history = []


def export_excel() -> bytes:
    """历史记录导出 xlsx 字节流。"""
    buf = io.BytesIO()
    get_dataframe().to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()
