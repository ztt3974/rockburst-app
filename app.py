# -*- coding: utf-8 -*-
"""
深部工程岩爆风险等级智能预测与评估系统 V1.0.0 —— 主入口
================================================================
运行方式：streamlit run app.py
页面结构（侧边栏导航）：
  ⓪ 主界面   —— 软件首页：功能总览卡片 + 快速入口 + 使用流程指引（用户打开软件的默认页）
  ① 开始预测   —— Tab1 手动输入预测 / Tab2 Excel 批量预测
  ② 结果分析   —— 批量结果的等级分布图、真实对比图、置信度直方图与下载
  ③ 历史记录   —— 手动预测历史表格（导出 / 清空 / 单条删除）
  ④ 参数说明   —— 六参数含义卡片 + 常见问题 + 免责声明
"""
import streamlit as st
import pandas as pd

import predict_core as pc
import excel_io as xio
import charts
import history_store as hs
import pages_text as pt_txt

# ---------------------------------------------------------------- 全局页面配置
st.set_page_config(
    page_title=f"{pc.SOFTWARE_NAME} {pc.SOFTWARE_VERSION}",
    page_icon="⛏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------- 侧边栏
with st.sidebar:
    st.title(f"⛏ {pc.SOFTWARE_NAME}")
    st.caption(f"{pc.SOFTWARE_VERSION} · {pc.SOFTWARE_NAME_EN}")
    page = st.radio("功能导航", ["⓪ 主界面", "① 开始预测", "② 结果分析", "③ 历史记录", "④ 参数说明"],
                    label_visibility="collapsed", index=0, key="nav")

    def _goto(target: str):
        """首页功能卡片的跳转回调：写入导航状态（回调先于脚本体执行，安全修改组件状态）。"""
        st.session_state.nav = target
    st.divider()
    st.caption(pt_txt.FOOTER_NOTE)

# 批量预测结果存入会话，供「结果分析」页复用
if "batch_result" not in st.session_state:
    st.session_state.batch_result = None
if "batch_has_true" not in st.session_state:
    st.session_state.batch_has_true = False


def _header(title: str, sub: str):
    """各页面统一页眉。"""
    st.markdown(f"## {title}")
    st.caption(sub)
    st.divider()


# ======================================================================
# 页面 ⓪ 主界面（用户打开软件的默认首页）
# ======================================================================
if page == "⓪ 主界面":
    # 首页横幅
    st.markdown(
        f"""
        <div style="text-align:center;padding:38px 20px;border-radius:16px;
                    background:linear-gradient(135deg,#1B4965 0%,#2E6E8E 55%,#3A8FB7 100%);
                    margin-bottom:8px">
            <div style="font-size:15px;color:#BFE3F5;letter-spacing:2px">
                {pc.SOFTWARE_NAME_EN}</div>
            <div style="font-size:42px;font-weight:bold;color:white;margin-top:6px">
                ⛏ {pc.SOFTWARE_NAME}</div>
            <div style="font-size:16px;color:#DCF0FA;margin-top:10px">
                基于随机森林的岩爆等级四分类智能预测 &nbsp;·&nbsp; {pc.SOFTWARE_VERSION}</div>
        </div>
        """, unsafe_allow_html=True)

    # 四大功能入口卡片
    st.markdown("### 功能导航")
    c1, c2, c3, c4 = st.columns(4)
    card_style = ("padding:20px 16px;border-radius:12px;background:white;"
                  "border:1.5px solid #D8E3EC;height:150px")
    with c1:
        st.markdown(f"""<div style="{card_style}">
            <div style="font-size:30px">🚀</div>
            <div style="font-size:17px;font-weight:bold;margin-top:6px">开始预测</div>
            <div style="font-size:12.5px;color:#5A6B7A;margin-top:6px">
            手动输入 6 个参数单条预测，或导入 Excel 批量预测</div></div>""",
            unsafe_allow_html=True)
        st.button("进入预测", key="go_predict", use_container_width=True,
                  on_click=_goto, args=("① 开始预测",))
    with c2:
        st.markdown(f"""<div style="{card_style}">
            <div style="font-size:30px">📊</div>
            <div style="font-size:17px;font-weight:bold;margin-top:6px">结果分析</div>
            <div style="font-size:12.5px;color:#5A6B7A;margin-top:6px">
            等级分布、真实对比、置信度直方图等可下载图表</div></div>""",
            unsafe_allow_html=True)
        st.button("查看分析", key="go_analysis", use_container_width=True,
                  on_click=_goto, args=("② 结果分析",))
    with c3:
        st.markdown(f"""<div style="{card_style}">
            <div style="font-size:30px">🕒</div>
            <div style="font-size:17px;font-weight:bold;margin-top:6px">历史记录</div>
            <div style="font-size:12.5px;color:#5A6B7A;margin-top:6px">
            手动预测历史一览，支持导出与清空</div></div>""",
            unsafe_allow_html=True)
        st.button("查看历史", key="go_history", use_container_width=True,
                  on_click=_goto, args=("③ 历史记录",))
    with c4:
        st.markdown(f"""<div style="{card_style}">
            <div style="font-size:30px">📖</div>
            <div style="font-size:17px;font-weight:bold;margin-top:6px">参数说明</div>
            <div style="font-size:12.5px;color:#5A6B7A;margin-top:6px">
            六个预测参数的物理含义与填写指引，新手必读</div></div>""",
            unsafe_allow_html=True)
        st.button("阅读说明", key="go_params", use_container_width=True,
                  on_click=_goto, args=("④ 参数说明",))

    # 使用流程指引
    st.divider()
    st.markdown("### 快速上手 · 三步完成预测")
    s1, s2, s3 = st.columns(3)
    step_style = ("padding:18px;border-radius:12px;background:#EEF5FA;"
                  "border-left:4px solid #2E6E8E")
    with s1:
        st.markdown(f"""<div style="{step_style}">
            <div style="font-size:16px;font-weight:bold">STEP 1 · 准备参数</div>
            <div style="font-size:13px;color:#41576B;margin-top:8px">
            收集工况的 σθ、σc、σt、SCF、B、Wet 六项指标；
            不清楚含义可在「参数说明」页查看图解</div></div>""",
            unsafe_allow_html=True)
    with s2:
        st.markdown(f"""<div style="{step_style}">
            <div style="font-size:16px;font-weight:bold">STEP 2 · 执行预测</div>
            <div style="font-size:13px;color:#41576B;margin-top:8px">
            单条工况在「开始预测」页手动输入；多条数据下载模板、
            填好后 Excel 批量导入</div></div>""",
            unsafe_allow_html=True)
    with s3:
        st.markdown(f"""<div style="{step_style}">
            <div style="font-size:16px;font-weight:bold">STEP 3 · 解读结果</div>
            <div style="font-size:13px;color:#41576B;margin-top:8px">
            查看预测等级（I 无 / II 轻微 / III 中等 / IV 强烈）与置信度；
            批量结果在「结果分析」页生成图表并下载</div></div>""",
            unsafe_allow_html=True)

    # 四类岩爆等级说明（现象 + 危险性）
    st.divider()
    st.markdown("### 岩爆等级说明")
    st.caption("四类岩爆等级的典型现象与危险性程度（预测输出即按此四级划分）")
    LEVEL_INTRO = [
        ("I", "无岩爆", "#33A653", "☆☆☆☆", "低危",
         "开挖过程中围岩无动力破坏现象，无弹射、剥落与声响，"
         "围岩保持稳定，不需要专门的防岩爆支护措施。"),
        ("II", "轻微岩爆", "#4FA8E8", "★☆☆☆", "较低",
         "围岩局部轻微弹射或剥落，伴有微弱声响，碎片尺寸小、弹射距离近，"
         "对施工影响轻微，一般不影响正常作业循环。"),
        ("III", "中等岩爆", "#E9A23B", "★★★☆", "中危",
         "围岩较大范围的弹射、片帮与剥落，声响明显，"
         "可损坏施工设备，需采取超前应力释放、加强支护等措施后方可继续掘进。"),
        ("IV", "强烈岩爆", "#E17CA8", "★★★★", "高危",
         "围岩剧烈弹射、大面积崩落并伴强烈声响，抛掷距离远、破坏规模大，"
         "严重威胁人员与设备安全，可能导致施工中断，须专项防治设计。"),
    ]
    lv_rows = [st.columns(2), st.columns(2)]
    for i, (roman, name, color, stars, risk, desc) in enumerate(LEVEL_INTRO):
        row, col = divmod(i, 2)
        with lv_rows[row][col]:
            st.markdown(
                f"""<div style="padding:18px 20px;border-radius:12px;background:white;
                            border:1.5px solid {color}66;border-left:6px solid {color}">
                    <div style="display:flex;justify-content:space-between;align-items:center;
                                flex-wrap:wrap;gap:4px">
                        <div style="font-size:19px;font-weight:bold;color:{color};
                                    white-space:nowrap">{roman} · {name}</div>
                        <div style="font-size:14px;color:{color};font-weight:bold;
                                    white-space:nowrap">危险性 {stars}（{risk}）</div>
                    </div>
                    <div style="font-size:13.5px;color:#41576B;margin-top:10px;line-height:1.7">
                        {desc}</div>
                </div>""", unsafe_allow_html=True)

    st.divider()
    st.info(f"ℹ {pt_txt.FOOTER_NOTE}")

# ======================================================================
# 页面 ① 开始预测
# ======================================================================
elif page == "① 开始预测":
    _header("开始预测", "手动输入六个岩爆预测参数进行单条预测，或导入 Excel 数据进行批量预测")

    tab_manual, tab_batch = st.tabs(["🖊 手动输入预测", "📂 Excel 批量预测"])

    # ---------------------- 手动输入预测 ----------------------
    with tab_manual:
        st.markdown("请在下方输入六个预测参数（鼠标悬停输入框可查看参数含义）：")
        c1, c2, c3 = st.columns(3)
        c4, c5, c6 = st.columns(3)
        boxes = {}
        with c1:
            boxes["sigma_theta"] = st.number_input(
                "σθ 切向应力 (MPa)", 0.0, 500.0, 30.0, 0.1,
                help=pc.PARAM_LABELS["sigma_theta"])
        with c2:
            boxes["sigma_c"] = st.number_input(
                "σc 单轴抗压强度 (MPa)", 0.0, 500.0, 120.0, 0.1,
                help=pc.PARAM_LABELS["sigma_c"])
        with c3:
            boxes["sigma_t"] = st.number_input(
                "σt 抗拉强度 (MPa)", 0.0, 100.0, 7.0, 0.1,
                help=pc.PARAM_LABELS["sigma_t"])
        with c4:
            boxes["scf"] = st.number_input(
                "SCF (σθ/σc)", 0.0, 5.0, 0.3, 0.01,
                help=pc.PARAM_LABELS["scf"])
        with c5:
            boxes["b"] = st.number_input(
                "B (σc/σt)", 0.0, 100.0, 18.0, 0.01,
                help=pc.PARAM_LABELS["b"])
        with c6:
            boxes["wet"] = st.number_input(
                "Wet 弹性应变指数", 0.0, 50.0, 1.0, 0.01,
                help=pc.PARAM_LABELS["wet"])

        if st.button("🚀 开始预测", type="primary", use_container_width=True):
            params = {k: float(v) for k, v in boxes.items()}
            try:
                result = pc.predict_one(params)
            except Exception as e:
                st.error(f"预测失败：{e}")
            else:
                # 范围软校验提示
                for w in pc.check_params(params):
                    st.warning(w)
                # 结果卡片
                st.markdown("### 预测结果")
                lv_card = st.columns([2, 3])
                with lv_card[0]:
                    st.markdown(
                        f"<div style='text-align:center;padding:24px;border-radius:12px;"
                        f"background:{result['color']}22;border:2px solid {result['color']}'>"
                        f"<div style='font-size:56px;font-weight:bold;color:{result['color']}'>"
                        f"{result['roman']}</div>"
                        f"<div style='font-size:22px;margin-top:6px'>{result['level_name']}</div>"
                        f"<div style='font-size:14px;color:#666;margin-top:4px'>"
                        f"置信度 {result['confidence']:.1%}</div></div>",
                        unsafe_allow_html=True)
                with lv_card[1]:
                    st.plotly_chart(charts.fig_prob_bar(result["probs"]),
                                    use_container_width=True)
                if result["confidence"] < 0.5:
                    st.info("⚠ 该工况处于等级边界区（最高概率 < 0.5），建议结合现场实际判断。")
                # 写入历史记录
                hs.add_record(params, result["level"], result["roman"],
                              result["confidence"])
                st.caption("✅ 本条预测已记入「历史记录」。")

    # ---------------------- Excel 批量预测 ----------------------
    with tab_batch:
        col_t1, col_t2 = st.columns([1, 3])
        with col_t1:
            st.download_button("📥 下载输入模板", xio.make_template(),
                               "岩爆批量预测输入模板.xlsx",
                               mime="application/vnd.openxmlformats-officedocument"
                                    ".spreadsheetml.sheet")
        with col_t2:
            st.caption("模板含 7 列：No.（可留空自动编号）+ 6 个参数列；"
                       "如需评估准确率可在第 8 列填写真实等级（0=无 1=轻微 2=中等 3=强烈）。")

        up = st.file_uploader("上传 Excel/CSV 数据文件", type=["xlsx", "xls", "csv"])
        if up is not None:
            df, errors, has_true = xio.read_uploaded(up)
            for e in errors:
                st.warning(e)
            if df is not None and len(df) > 0:
                st.markdown(f"**已识别 {len(df)} 条有效数据**（前 5 行预览）：")
                st.dataframe(df.head(5), use_container_width=True)
                if st.button("🚀 开始批量预测", type="primary"):
                    with st.spinner("批量预测中……"):
                        try:
                            result = pc.predict_batch(df, has_true_label=has_true)
                        except Exception as e:
                            st.error(f"批量预测失败：{e}")
                        else:
                            st.session_state.batch_result = result
                            st.session_state.batch_has_true = has_true
                            st.session_state.batch_name = up.name
                            st.success(f"批量预测完成：{len(result)} 条结果已生成，"
                                       f"可前往「② 结果分析」查看图表，或直接下载结果文件。")
            elif df is not None:
                st.error("没有可预测的有效数据行，请检查输入文件。")

        # 批量结果展示与下载
        if st.session_state.batch_result is not None:
            res = st.session_state.batch_result
            st.divider()
            st.markdown(f"### 批量预测结果（{len(res)} 条）")
            st.dataframe(res, use_container_width=True, height=360)
            st.download_button("📥 下载预测结果 Excel",
                               xio.export_results(res),
                               "岩爆批量预测结果.xlsx",
                               mime="application/vnd.openxmlformats-officedocument"
                                    ".spreadsheetml.sheet")
            st.info("更多分析图表请前往「② 结果分析」页面。")

# ======================================================================
# 页面 ② 结果分析
# ======================================================================
elif page == "② 结果分析":
    _header("结果分析", "批量预测结果的统计图表（每张图右上角均可下载 PNG）")

    if st.session_state.batch_result is None:
        st.info("尚无批量预测结果。请先在「① 开始预测 → Excel 批量预测」中上传数据并完成预测。")
    else:
        res = st.session_state.batch_result
        has_true = st.session_state.batch_has_true
        st.caption(f"数据来源：{st.session_state.get('batch_name', '—')}，共 {len(res)} 条")

        # 等级分布环形图
        st.plotly_chart(charts.fig_level_pie(res), use_container_width=True)
        # 真实 vs 预测对比（有真实标签才显示）
        if has_true:
            acc = (res["真实等级"].astype(int) == res["预测等级"].astype(int)).mean()
            st.markdown(f"**预测精确一致率：{acc:.1%}**（{int(round(acc * len(res)))}/{len(res)} 条）")
            st.plotly_chart(charts.fig_true_vs_pred(res), use_container_width=True)
        # 置信度直方图
        st.plotly_chart(charts.fig_confidence_hist(res), use_container_width=True)

# ======================================================================
# 页面 ③ 历史记录
# ======================================================================
elif page == "③ 历史记录":
    _header("历史记录", "手动输入预测的历史（会话内有效，关闭页面后自动清空）")

    if hs.count() == 0:
        st.info("暂无历史记录。请前往「① 开始预测 → 手动输入预测」完成一次预测。")
    else:
        his = hs.get_dataframe()
        st.dataframe(his, use_container_width=True, height=400)
        c1, c2, c3 = st.columns([1, 1, 2])
        with c1:
            st.download_button("📥 导出历史记录", hs.export_excel(),
                               "岩爆预测历史记录.xlsx",
                               mime="application/vnd.openxmlformats-officedocument"
                                    ".spreadsheetml.sheet",
                               use_container_width=True)
        with c2:
            with st.popover("🗑 清空记录"):
                st.warning("确定要清空全部历史记录吗？该操作不可恢复。")
                if st.button("确认清空", type="primary"):
                    hs.clear_all()
                    st.rerun()
        with c3:
            del_idx = st.number_input("删除指定记录（第 n 条，n 为表格中的行号）",
                                      1, max(hs.count(), 1), 1)
            if st.button("删除该条"):
                hs.delete_record(del_idx - 1)
                st.rerun()

# ======================================================================
# 页面 ④ 参数说明
# ======================================================================
else:
    _header("参数说明", "六个预测参数的物理含义、工程意义与填写要点")
    st.markdown(pt_txt.PARAM_PAGE_INTRO)

    key_map = {"sigma_theta": 1, "sigma_c": 2, "sigma_t": 3,
               "scf": 4, "b": 5, "wet": 6}
    for k in pc.PARAM_ORDER:
        card = pt_txt.PARAM_CARDS[k]
        with st.expander(f"{'🔧' if k != 'wet' else '💧'} {card['title']}", expanded=False):
            st.markdown(f"**物理含义**：{card['meaning']}")
            st.markdown(f"**工程意义**：{card['engineering']}")
            st.markdown(f"**典型范围**：{card['typical']}")
            st.markdown(f"**在模型中的作用**：{card['role']}")

    st.divider()
    st.markdown("### 常见问题")
    for q, a in pt_txt.FAQ_ITEMS:
        with st.expander(f"❓ {q}"):
            st.markdown(a)

    st.divider()
    st.info(f"ℹ {pt_txt.FOOTER_NOTE}")
    st.caption(f"{pc.SOFTWARE_NAME} {pc.SOFTWARE_VERSION} · {pc.SOFTWARE_NAME_EN}")
