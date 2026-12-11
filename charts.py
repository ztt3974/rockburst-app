# -*- coding: utf-8 -*-
"""
深部工程岩爆风险等级智能预测与评估系统 V1.0.0 —— 结果图表模块（学术期刊风格）
================================================================
职责：绘制结果图表，全部返回 plotly Figure（界面右上角自带 PNG 下载）。
风格约定（与论文图统一）：
  Times New Roman 字体、白底、黑色坐标轴线 + 外向短刻度线、
  浅灰虚线横向网格、柱形黑描边、等级配色与软件全局一致。
图表清单：
  1. fig_prob_bar        —— 单条预测的四类概率条形图
  2. fig_level_pie       —— 批量预测的等级分布环形图（中心标注总样本数）
  3. fig_true_vs_pred    —— 批量预测的 真实vs预测 对比柱状图（含真实标签时）
  4. fig_feature_box     —— 按预测等级分组的特征箱线图（白底黑描边学术样式）
  5. fig_confidence_hist —— 批量预测置信度分布直方图（含均值线）
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from predict_core import LEVEL_NAMES, LEVEL_ROMAN, LEVEL_COLORS

# ----------------------------------------------------------------------
# 统一版式常量（学术风格）
# ----------------------------------------------------------------------
AXIS_LINE = dict(linecolor="black", linewidth=1.0,       # 黑色轴线
                 ticks="outside", tickcolor="black", tickwidth=1.0,
                 ticklen=5, showline=True, mirror=False)
GRID_Y = dict(showgrid=True, gridcolor="#D9D9D9", gridwidth=0.7,
              griddash="dash", zeroline=False)           # 浅灰虚线网格
_FONT = dict(family="Times New Roman, SimSun, serif", size=15, color="black")
_LAYOUT_BASE = dict(
    font=_FONT,
    plot_bgcolor="white", paper_bgcolor="white",
    margin=dict(l=60, r=40, t=70, b=55),
    title=dict(font=dict(size=17, color="black"), x=0.5, xanchor="center"),
    legend=dict(bordercolor="black", borderwidth=0.8, bgcolor="white"),
)


def _apply_style(fig, height=430, showlegend=False):
    """统一套用学术版式 + 黑轴。"""
    fig.update_layout(height=height, **_LAYOUT_BASE, showlegend=showlegend)
    fig.update_xaxes(**AXIS_LINE, **GRID_Y)
    fig.update_yaxes(**AXIS_LINE, **GRID_Y)
    return fig


def fig_prob_bar(probs: list):
    """单条预测四类概率横向条形图（probs 为长度 4 的概率列表）。"""
    labels = [f"{r} {n}" for r, n in zip(LEVEL_ROMAN, LEVEL_NAMES)]
    vals = [p * 100 for p in probs]
    fig = go.Figure(go.Bar(
        x=vals, y=labels, orientation="h",
        marker_color=LEVEL_COLORS, marker_line_color="black",
        marker_line_width=1.0, width=0.55,
        text=[f"{p:.1%}" for p in probs],
        textposition="outside", textfont=dict(size=14, color="black"),
        hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
    ))
    fig.update_layout(title="四类岩爆等级预测概率", height=330)
    fig.update_xaxes(range=[0, max(vals) * 1.25 + 5], title_text="概率 (%)")
    fig.update_yaxes(autorange="reversed", **GRID_Y)
    return _apply_style(fig)


def fig_level_pie(result_df: pd.DataFrame):
    """批量预测等级分布环形图（中心标注总样本数，外部引线标签，0 样本等级不挤占图面）。"""
    counts = result_df["等级名称"].value_counts().reindex(LEVEL_NAMES, fill_value=0)
    total = int(counts.sum())
    # 值为 0 的等级不出现在饼图扇区/标签中（避免 0% 标签堆叠），但仍以自定义图例保留
    show_idx = [i for i, v in enumerate(counts.values) if v > 0]
    fig = go.Figure(go.Pie(
        labels=[f"{r} {n}" for r, n in zip(LEVEL_ROMAN, LEVEL_NAMES)],
        values=counts.values, hole=0.52, sort=False,
        marker_colors=LEVEL_COLORS, marker_line_color="black",
        marker_line_width=1.0,
        text=[f"{counts.values[i] / total * 100:.1f}%" if i in show_idx else ""
              for i in range(len(counts))],
        textinfo="text", textfont=dict(size=14, color="black"),
        textposition="outside",
        hovertemplate="%{label}: %{value} 条（%{percent}）<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="批量预测岩爆等级分布", font=dict(size=17, color="black"),
                   x=0.5, xanchor="center"),
        height=440,
        annotations=[dict(text=f"<b>共 {total} 条</b>", x=0.5, y=0.5,
                          font=dict(size=16, color="black"),
                          showarrow=False)])
    # 图例统一按 I~IV 顺序渲染：饼图自身图例关闭，用哑 scatter trace 补齐全部四个等级
    # （混入 scatter 后需显式隐藏笛卡尔轴与灰背景）
    fig.update_layout(xaxis_visible=False, yaxis_visible=False,
                      plot_bgcolor="white")
    fig.update_traces(showlegend=False)
    for i in range(len(counts)):
        fig.add_trace(go.Scatter(
            x=[None], y=[None], mode="markers",
            name=f"{LEVEL_ROMAN[i]} {LEVEL_NAMES[i]}" + (" (0 条)" if i not in show_idx else ""),
            marker=dict(color=LEVEL_COLORS[i], size=10, symbol="square",
                        line=dict(color="black", width=1))))
    return fig


def fig_true_vs_pred(result_df: pd.DataFrame):
    """批量预测 真实vs预测 分组柱状图（需结果表含「真实等级」列）。"""
    labels = sorted(result_df["真实等级"].astype(int).unique())
    tick = [f"{LEVEL_ROMAN[i]} {LEVEL_NAMES[i]}" for i in labels]
    true_cnt = [int((result_df["真实等级"].astype(int) == i).sum()) for i in labels]
    pred_cnt = [int((result_df["预测等级"].astype(int) == i).sum()) for i in labels]
    fig = go.Figure()
    # 真实等级：白底黑边（参照）；预测等级：等级色黑边（结果）
    fig.add_bar(name="真实等级", x=tick, y=true_cnt, width=0.36,
                marker_color="#EDEDED", marker_line_color="black",
                marker_line_width=1.0,
                text=true_cnt, textposition="outside",
                textfont=dict(size=14, color="black"))
    fig.add_bar(name="预测等级", x=tick, y=pred_cnt, width=0.36,
                marker_color=LEVEL_COLORS, marker_line_color="black",
                marker_line_width=1.0,
                text=pred_cnt, textposition="outside",
                textfont=dict(size=14, color="black"))
    fig.update_layout(
        barmode="group", bargap=0.35, bargroupgap=0.12,
        title="真实等级与预测等级样本数对比",
        yaxis_title="样本数（条）", height=440,
        legend=dict(x=0.01, y=1.0, yanchor="top"))
    ymax = max(true_cnt + pred_cnt)
    fig.update_yaxes(range=[0, ymax * 1.25 + 1])
    return _apply_style(fig, showlegend=True)


def fig_feature_box(result_df: pd.DataFrame, feat_col: str, feat_label: str):
    """按预测等级分组的特征箱线图（白底 + 等级色描边的学术样式，含均值标记）。"""
    groups = []
    for lv in range(4):
        sub = result_df[result_df["预测等级"] == lv][feat_col].astype(float)
        if len(sub) > 0:
            groups.append(go.Box(
                y=sub, name=f"{LEVEL_ROMAN[lv]} {LEVEL_NAMES[lv]}",
                marker_color=LEVEL_COLORS[lv],          # 离群点/均值用等级色
                fillcolor="rgba(255,255,255,0.85)",     # 箱体近白
                line_color=LEVEL_COLORS[lv], line_width=1.5,
                median=["black"],                        # 黑色中位数线
                boxmean=True, boxpoints="outliers",
                jitter=0.25, pointpos=-1.6,             # 离群点外置避免遮挡
                whiskerwidth=0.6,
                hovertemplate="%{y:.3f}<extra></extra>"))
    fig = go.Figure(groups)
    fig.update_layout(
        title=f"各预测等级的 {feat_label} 分布箱线图",
        yaxis_title=feat_label, height=440)
    return _apply_style(fig)


def fig_confidence_hist(result_df: pd.DataFrame):
    """批量预测置信度分布直方图（自动分箱 + 均值虚线标注）。"""
    vals = (result_df["最高概率"] * 100).astype(float)
    mean_v = float(vals.mean())
    fig = go.Figure(go.Histogram(
        x=vals, nbinsx=min(12, max(6, int(np.ceil(len(vals) / 3)))),
        marker_color="#5887A6", marker_line_color="black",
        marker_line_width=1.0,
        hovertemplate="区间 %{x}<br>样本 %{y} 条<extra></extra>"))
    fig.add_vline(x=mean_v, line_dash="dash", line_color="#C0392B", line_width=1.5,
                  annotation_text=f"均值 {mean_v:.1f}%",
                  annotation_position="top",
                  annotation_font=dict(size=13, color="#C0392B"))
    fig.update_layout(
        title="预测置信度（最高概率）分布",
        xaxis_title="最高概率 (%)", yaxis_title="样本数（条）", height=440)
    return _apply_style(fig)
