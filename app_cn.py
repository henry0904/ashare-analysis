"""
A股支撑阻力分析工具 — 高级版
streamlit run app_cn.py
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time

st.set_page_config(page_title="A股支撑阻力", page_icon="📊", layout="wide",
                   initial_sidebar_state="collapsed")
from volume_engine_cn import full_analysis

# ═══════════════════════════════════════════════════════════════════
#  开场动画（仅首次加载）
# ═══════════════════════════════════════════════════════════════════
if "loaded" not in st.session_state:
    splash = st.empty()
    splash.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;500;600;700;900&family=IBM+Plex+Mono:wght@400;500;600&display=swap');
    @keyframes logoIn{0%{opacity:0;transform:scale(.6) translateY(30px)}60%{transform:scale(1.08) translateY(-5px)}100%{opacity:1;transform:scale(1) translateY(0)}}
    @keyframes glowPulse{0%,100%{box-shadow:0 0 30px rgba(0,212,170,.3),0 0 60px rgba(0,212,170,.1)}50%{box-shadow:0 0 50px rgba(0,212,170,.5),0 0 100px rgba(0,212,170,.2)}}
    @keyframes textReveal{0%{opacity:0;letter-spacing:12px;filter:blur(8px)}100%{opacity:1;letter-spacing:3px;filter:blur(0)}}
    @keyframes subtitleIn{0%{opacity:0;transform:translateY(10px)}100%{opacity:1;transform:translateY(0)}}
    @keyframes lineExpand{0%{width:0}100%{width:120px}}
    @keyframes dotBounce{0%,80%,100%{transform:scale(0)}40%{transform:scale(1)}}
    @keyframes fadeOut{0%{opacity:1}100%{opacity:0}}
    @keyframes ringExpand{0%{width:60px;height:60px;opacity:.8}100%{width:200px;height:200px;opacity:0}}

    .splash-screen{
        position:fixed;inset:0;z-index:99999;
        background:radial-gradient(ellipse at 50% 40%,#0f1a24 0%,#0b0e14 70%);
        display:flex;flex-direction:column;align-items:center;justify-content:center;
        animation:fadeOut .6s ease 2.8s forwards;
        pointer-events:none;
    }
    .splash-ring{
        position:absolute;border:2px solid rgba(0,212,170,.15);border-radius:50%;
        animation:ringExpand 2s ease-out infinite;
    }
    .splash-ring:nth-child(2){animation-delay:.5s;}
    .splash-ring:nth-child(3){animation-delay:1s;}
    .splash-logo{
        width:72px;height:72px;
        background:linear-gradient(135deg,#00d4aa,#00b894);
        border-radius:18px;display:flex;align-items:center;justify-content:center;
        font-size:2rem;
        animation:logoIn .8s cubic-bezier(.34,1.56,.64,1) .2s both, glowPulse 2s ease-in-out infinite;
        position:relative;z-index:2;
    }
    .splash-title{
        font-family:'Noto Sans SC',sans-serif;font-size:1.6rem;font-weight:900;
        color:#00d4aa;margin-top:20px;
        animation:textReveal 1s ease .6s both;
    }
    .splash-sub{
        font-family:'Noto Sans SC',sans-serif;font-size:.8rem;color:#4a5568;
        margin-top:6px;animation:subtitleIn .6s ease 1.2s both;
    }
    .splash-line{
        height:2px;background:linear-gradient(90deg,transparent,#00d4aa,transparent);
        margin-top:16px;border-radius:1px;
        animation:lineExpand 1s ease 1.5s both;
    }
    .splash-dots{display:flex;gap:6px;margin-top:18px;}
    .splash-dots span{
        width:6px;height:6px;background:#00d4aa;border-radius:50%;
        animation:dotBounce 1.4s ease-in-out infinite;
    }
    .splash-dots span:nth-child(2){animation-delay:.16s;}
    .splash-dots span:nth-child(3){animation-delay:.32s;}
    </style>
    <div class="splash-screen">
        <div class="splash-ring"></div>
        <div class="splash-ring"></div>
        <div class="splash-ring"></div>
        <div class="splash-logo">📊</div>
        <div class="splash-title">支撑阻力分析</div>
        <div class="splash-sub">量价智能识别系统</div>
        <div class="splash-line"></div>
        <div class="splash-dots"><span></span><span></span><span></span></div>
    </div>
    """, unsafe_allow_html=True)
    time.sleep(3)
    splash.empty()
    st.session_state.loaded = True

# ═══════════════════════════════════════════════════════════════════
#  主题 CSS
# ═══════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;500;600;700;900&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

@keyframes fadeInUp{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
@keyframes slideIn{from{opacity:0;transform:translateX(-16px)}to{opacity:1;transform:translateX(0)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.45}}
@keyframes glow{0%,100%{text-shadow:0 0 10px rgba(0,212,170,.3)}50%{text-shadow:0 0 20px rgba(0,212,170,.5)}}
@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}
@keyframes borderPulse{0%,100%{border-color:rgba(0,212,170,.08)}50%{border-color:rgba(0,212,170,.2)}}

/* ── 全局 ─────────────────────────── */
.stApp{background:#080a0f!important;font-family:'Noto Sans SC',sans-serif;color:#c5cdd8}
.main .block-container{padding:.6rem .8rem 2rem!important;max-width:100%!important}
section[data-testid="stSidebar"]{display:none!important}
#MainMenu,footer,header{visibility:hidden!important}

/* ── 输入框 ────────────────────────── */
.stTextInput>div>div>input{
    background:rgba(0,212,170,.04)!important;
    border:1.5px solid rgba(0,212,170,.12)!important;border-radius:14px!important;
    color:#00d4aa!important;font-family:'IBM Plex Mono',monospace!important;
    font-size:1.15rem!important;font-weight:600!important;letter-spacing:2px;
    padding:14px 16px!important;
    transition:all .25s!important;
}
.stTextInput>div>div>input:focus{
    border-color:#00d4aa!important;
    box-shadow:0 0 0 3px rgba(0,212,170,.1),0 0 20px rgba(0,212,170,.08)!important;
}
.stTextInput>div>div>input::placeholder{color:#3a4a5c!important;font-weight:400!important;font-size:.9rem!important;letter-spacing:0!important;}

/* ── 分析按钮 ──────────────────────── */
.stButton>button{
    background:linear-gradient(135deg,#00d4aa,#00c49a,#00b894)!important;
    color:#080a0f!important;font-weight:700!important;font-size:.88rem!important;
    border:none!important;border-radius:14px!important;padding:12px 20px!important;
    box-shadow:0 6px 24px rgba(0,212,170,.25),0 0 0 1px rgba(0,212,170,.1);
    transition:all .2s cubic-bezier(.4,0,.2,1)!important;
    letter-spacing:.5px!important;
}
.stButton>button:active{transform:scale(.96)!important;box-shadow:0 2px 12px rgba(0,212,170,.3)!important;}

/* ── 日期范围按钮行 ─────────────────── */
div[data-testid="stHorizontalBlock"] .stButton>button{
    background:rgba(255,255,255,.02)!important;
    border:1px solid rgba(255,255,255,.05)!important;border-radius:10px!important;
    padding:9px 4px!important;color:#6b7a8d!important;
    font-family:'IBM Plex Mono',monospace!important;font-size:.75rem!important;font-weight:600!important;
    box-shadow:none!important;letter-spacing:1px!important;
    transition:all .15s!important;
}
div[data-testid="stHorizontalBlock"] .stButton>button:active{
    background:rgba(0,212,170,.1)!important;border-color:rgba(0,212,170,.25)!important;color:#00d4aa!important;
}

/* ── 品牌栏 ────────────────────────── */
.hdr{
    display:flex;align-items:center;gap:12px;
    padding:10px 0 4px;animation:fadeIn .6s ease;
}
.hdr-icon{
    width:42px;height:42px;
    background:linear-gradient(135deg,#00d4aa,#00b894);
    border-radius:12px;display:flex;align-items:center;justify-content:center;
    font-size:1.2rem;flex-shrink:0;
    box-shadow:0 4px 20px rgba(0,212,170,.3),0 0 0 1px rgba(0,212,170,.15);
}
.hdr-name{
    font-size:1.2rem;font-weight:900;color:#00d4aa;animation:glow 3s ease infinite;
}
.hdr-tag{font-size:.62rem;color:#3a4a5c;letter-spacing:2px;text-transform:uppercase;margin-top:-1px;}

/* ── KPI 网格 ──────────────────────── */
.kpi-g{
    display:grid;grid-template-columns:repeat(3,1fr);gap:8px;
    margin:10px 0;animation:fadeInUp .5s ease both;
}
.k{
    background:linear-gradient(165deg,rgba(255,255,255,.025) 0%,rgba(255,255,255,.005) 100%);
    border:1px solid rgba(255,255,255,.05);
    border-radius:14px;padding:14px 8px 12px;text-align:center;
    position:relative;overflow:hidden;
    transition:all .2s;
    animation:borderPulse 4s ease infinite;
}
.k::after{
    content:'';position:absolute;top:0;left:0;right:0;height:1.5px;
    background:linear-gradient(90deg,transparent,rgba(0,212,170,.2),transparent);
}
.k:active{transform:scale(.97);border-color:rgba(0,212,170,.2);}
.kv{font-family:'IBM Plex Mono',monospace;font-size:1.15rem;font-weight:600;margin-bottom:2px;}
.kl{font-size:.56rem;color:#3a4a5c;text-transform:uppercase;letter-spacing:1.5px;font-weight:600;}

/* ── 区块标题 ──────────────────────── */
.sec{display:flex;align-items:center;gap:9px;margin:18px 0 12px;animation:slideIn .4s ease both;}
.sec-d{width:7px;height:7px;background:#00d4aa;border-radius:50%;box-shadow:0 0 8px rgba(0,212,170,.4);animation:pulse 2s infinite;}
.sec h3{font-size:.85rem;font-weight:700;color:#e2e8f0;letter-spacing:.5px;margin:0;}

/* ── Tabs ──────────────────────────── */
.stTabs [data-baseweb="tab-list"]{
    gap:3px;background:rgba(255,255,255,.015);border-radius:12px;padding:3px;
    border:1px solid rgba(255,255,255,.04);
}
.stTabs [data-baseweb="tab"]{
    border-radius:10px;font-weight:600;font-size:.78rem;color:#4a5568!important;padding:9px 16px;white-space:nowrap;
}
.stTabs [aria-selected="true"]{
    background:rgba(0,212,170,.08)!important;color:#00d4aa!important;
    box-shadow:0 0 12px rgba(0,212,170,.08);
}
.stTabs [data-baseweb="tab-panel"]{animation:fadeIn .35s ease;padding-top:6px!important;}

/* ── 价位卡片 ──────────────────────── */
.lv{
    display:flex;align-items:center;justify-content:space-between;
    background:linear-gradient(160deg,rgba(255,255,255,.02),rgba(255,255,255,.005));
    border:1px solid rgba(255,255,255,.04);border-radius:14px;
    padding:14px 16px;margin-bottom:8px;
    animation:fadeInUp .3s ease both;transition:all .15s;
    position:relative;overflow:hidden;
}
.lv::before{
    content:'';position:absolute;left:0;top:0;bottom:0;width:3px;border-radius:3px 0 0 3px;
}
.lv.zc::before{background:#00d4aa;}
.lv.yl::before{background:#ef4444;}
.lv:active{transform:scale(.98);border-color:rgba(255,255,255,.1);}
.lv-l{display:flex;align-items:center;gap:10px;}
.pill{padding:3px 10px;border-radius:14px;font-size:.62rem;font-weight:700;letter-spacing:.8px;}
.pill.zc{background:rgba(0,212,170,.1);color:#00d4aa;border:1px solid rgba(0,212,170,.15);}
.pill.yl{background:rgba(239,68,68,.1);color:#ef4444;border:1px solid rgba(239,68,68,.15);}
.lv-p{font-family:'IBM Plex Mono',monospace;font-size:1.05rem;font-weight:600;color:#e2e8f0;}
.lv-r{text-align:right;}
.lv-d{font-family:'IBM Plex Mono',monospace;font-size:.76rem;color:#6b7a8d;}
.lv-s{font-size:.68rem;color:#3a4a5c;margin-top:3px;display:flex;align-items:center;gap:4px;justify-content:flex-end;}
.bar-bg{width:48px;height:4px;background:rgba(255,255,255,.05);border-radius:2px;overflow:hidden;}
.bar-f{height:100%;border-radius:2px;transition:width .8s cubic-bezier(.4,0,.2,1);}

/* ── 信号卡片 ──────────────────────── */
.sg{
    background:linear-gradient(160deg,rgba(255,255,255,.02),rgba(255,255,255,.005));
    border:1px solid rgba(255,255,255,.04);border-radius:14px;
    padding:14px 16px;margin-bottom:8px;
    display:flex;gap:12px;align-items:flex-start;
    animation:fadeInUp .35s ease both;transition:all .15s;
}
.sg:active{transform:translateX(3px);border-color:rgba(255,255,255,.1);}
.sg-dot{width:10px;height:10px;border-radius:50%;margin-top:5px;flex-shrink:0;}
.sg-dot.high{background:#ef4444;box-shadow:0 0 10px rgba(239,68,68,.5);animation:pulse 1.5s infinite;}
.sg-dot.medium{background:#f59e0b;box-shadow:0 0 8px rgba(245,158,11,.4);}
.sg-dot.low{background:#3b82f6;box-shadow:0 0 8px rgba(59,130,246,.3);}
.sg-p{font-family:'IBM Plex Mono',monospace;font-size:1.02rem;font-weight:600;color:#e2e8f0;}
.sg-t{font-size:.8rem;color:#94a3b8;margin-top:3px;}
.sg-m{font-size:.7rem;color:#4a5568;margin-top:3px;}

/* ── 空状态 ────────────────────────── */
.empty{text-align:center;padding:40px 16px;animation:fadeIn .5s ease;}
.empty-i{
    width:60px;height:60px;background:rgba(0,212,170,.06);
    border-radius:18px;display:inline-flex;align-items:center;justify-content:center;
    font-size:1.6rem;margin-bottom:14px;border:1px solid rgba(0,212,170,.1);
    box-shadow:0 0 20px rgba(0,212,170,.06);
}

/* ── 日期范围按钮组 ─────────────────── */
.range-bar{
    display:flex;gap:4px;margin:8px 0;animation:fadeIn .4s ease;
}
.range-btn{
    flex:1;padding:8px 4px;border-radius:8px;
    background:rgba(255,255,255,.02);border:1px solid rgba(255,255,255,.04);
    color:#6b7a8d;font-size:.72rem;font-weight:600;
    text-align:center;cursor:pointer;transition:all .15s;
    font-family:'IBM Plex Mono',monospace;
}
.range-btn:active,.range-btn.active{
    background:rgba(0,212,170,.08);border-color:rgba(0,212,170,.2);color:#00d4aa;
}

hr{border-color:rgba(255,255,255,.04)!important}
</style>
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
#  品牌栏
# ═══════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hdr">
    <div class="hdr-icon">📊</div>
    <div><div class="hdr-name">支撑阻力分析</div><div class="hdr-tag">量价智能识别</div></div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
#  搜索
# ═══════════════════════════════════════════════════════════════════
raw_code = st.text_input("代码", value="600519", max_chars=12,
                         placeholder="输入股票代码  如 600519", label_visibility="collapsed")
run = st.button("开始分析", use_container_width=True, type="primary")

# ═══════════════════════════════════════════════════════════════════
#  日期范围选择
# ═══════════════════════════════════════════════════════════════════
if "range_days" not in st.session_state:
    st.session_state.range_days = 365

range_opts = {"1月":30, "3月":90, "6月":180, "1年":365, "2年":730}
range_cols = st.columns(len(range_opts))
for col, (label, days) in zip(range_cols, range_opts.items()):
    if col.button(label, key=f"r_{days}", use_container_width=True):
        st.session_state.range_days = days
        if "result" in st.session_state:
            # 重新分析
            run = True

# ═══════════════════════════════════════════════════════════════════
#  数据
# ═══════════════════════════════════════════════════════════════════
@st.cache_data(ttl=300, show_spinner=False)
def cached(code, start, end):
    return full_analysis(code, start, end)

if run or "result" not in st.session_state:
    if raw_code.strip():
        end_d = datetime.today().strftime("%Y-%m-%d")
        start_d = (datetime.today() - timedelta(days=st.session_state.range_days)).strftime("%Y-%m-%d")
        with st.spinner(f"正在分析 {raw_code.strip()} …"):
            try:
                result = cached(raw_code.strip(), start_d, end_d)
                st.session_state["result"] = result
            except Exception as e:
                st.error(f"❌ {e}")
                st.stop()

result = st.session_state.get("result")
if result is None:
    st.markdown("""<div class="empty"><div class="empty-i">🔍</div>
    <div style="color:#8b98a8;font-size:.95rem;font-weight:600;">输入股票代码开始分析</div>
    <div style="color:#3a4a5c;font-size:.76rem;margin-top:6px;">支持沪深A股 · 输入6位代码</div></div>""",
    unsafe_allow_html=True)
    st.stop()

df = result["df"]
profile = result["profile"]
sr = result["sr_levels"].head(8)
sigs = result["signals"]
cp = result["current_price"]
sname = result.get("name", result["raw_code"])

def sf(v):
    return float(v.iloc[0]) if isinstance(v, pd.Series) else float(v)

chg = sf((df["Close"].iloc[-1] - df["Close"].iloc[-2]) / df["Close"].iloc[-2] * 100)
hi = sf(df["High"].max())
lo = sf(df["Low"].min())
av = sf(df["Volume"].tail(20).mean())

# ═══════════════════════════════════════════════════════════════════
#  KPI
# ═══════════════════════════════════════════════════════════════════
cc = "#00d4aa" if chg >= 0 else "#ef4444"
ca = "▲" if chg >= 0 else "▼"

st.markdown(f"""
<div class="kpi-g">
    <div class="k"><div class="kv" style="color:{cc}">¥{cp:.2f}</div><div class="kl">{sname}</div></div>
    <div class="k"><div class="kv" style="color:{cc}">{ca}{abs(chg):.2f}%</div><div class="kl">涨跌幅</div></div>
    <div class="k"><div class="kv" style="color:#e2e8f0">{len(result['sr_levels'])}</div><div class="kl">关键位</div></div>
    <div class="k"><div class="kv" style="color:#e2e8f0">¥{hi:.2f}</div><div class="kl">最高</div></div>
    <div class="k"><div class="kv" style="color:#e2e8f0">¥{lo:.2f}</div><div class="kl">最低</div></div>
    <div class="k"><div class="kv" style="color:#e2e8f0">{av/1e4:.0f}万</div><div class="kl">均量20D</div></div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
#  Plotly 暗色配置
# ═══════════════════════════════════════════════════════════════════
PL = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(8,10,15,1)",
    font=dict(family="Noto Sans SC,sans-serif", color="#6b7a8d", size=10),
    margin=dict(l=42, r=8, t=10, b=8),
)

# 手机端图表配置 — 禁用缩放拖拽，用按钮控制
CHART_CFG = dict(
    displayModeBar=False,
    scrollZoom=False,
    doubleClick=False,
    responsive=True,
)

tab1, tab2, tab3 = st.tabs(["K线", "量价", "信号"])

# ── K线 ──────────────────────────────────────────────────────────
with tab1:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        vertical_spacing=0.015, row_heights=[0.8, 0.2])

    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"],
        increasing_line_color="#ef4444", decreasing_line_color="#00d4aa",
        increasing_fillcolor="rgba(239,68,68,0.75)",
        decreasing_fillcolor="rgba(0,212,170,0.75)",
        line=dict(width=1),
    ), row=1, col=1)

    # S/R 标注
    for _, lv in sr.iterrows():
        p = lv["price_level"]
        is_s = lv["type"] == "支撑"
        fc = "rgba(0,212,170,0.05)" if is_s else "rgba(239,68,68,0.05)"
        lc = "rgba(0,212,170,0.4)" if is_s else "rgba(239,68,68,0.4)"
        tc = "#00d4aa" if is_s else "#ef4444"
        band = cp * 0.003
        fig.add_hrect(y0=p-band, y1=p+band, fillcolor=fc, line_width=0, row=1, col=1)
        fig.add_hline(y=p, line_dash="dot", line_color=lc, line_width=1,
                      annotation_text=f"{'支' if is_s else '阻'}¥{p:.2f}",
                      annotation_position="right", annotation_font_size=8,
                      annotation_font_color=tc, row=1, col=1)

    vc = ["rgba(239,68,68,0.35)" if c >= o else "rgba(0,212,170,0.35)"
          for c, o in zip(df["Close"], df["Open"])]
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], marker_color=vc,
                         showlegend=False), row=2, col=1)

    fig.update_layout(
        **PL, height=440,
        xaxis_rangeslider_visible=False, showlegend=False,
        yaxis=dict(gridcolor="rgba(255,255,255,0.02)", side="right",
                   tickfont=dict(size=9)),
        yaxis2=dict(gridcolor="rgba(255,255,255,0.02)", side="right",
                    tickfont=dict(size=8), showticklabels=False),
        xaxis=dict(gridcolor="rgba(255,255,255,0.02)"),
        xaxis2=dict(gridcolor="rgba(255,255,255,0.02)"),
        dragmode=False,   # ← 禁用拖拽，解决手机滑动冲突
    )
    # 排除非交易日空白
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat","mon"])])
    st.plotly_chart(fig, use_container_width=True, config=CHART_CFG)

# ── 量价分布 ──────────────────────────────────────────────────────
with tab2:
    fv = go.Figure()
    fv.add_trace(go.Bar(
        y=profile["price_level"], x=profile["total_volume"], orientation="h",
        marker_color="rgba(0,212,170,0.15)",
        marker_line_color="rgba(0,212,170,0.2)", marker_line_width=0.5,
        name="成交量"))
    fv.add_trace(go.Bar(
        y=sr["price_level"], x=sr["total_volume"], orientation="h",
        marker_color="rgba(239,68,68,0.5)",
        marker_line_color="rgba(239,68,68,0.6)", marker_line_width=1,
        name="高成交量节点"))
    fv.add_hline(y=cp, line_dash="dash", line_color="rgba(245,158,11,0.6)",
                line_width=1.5,
                annotation_text=f"现价 ¥{cp:.2f}",
                annotation_font_color="#f59e0b", annotation_font_size=9)
    fv.update_layout(
        **PL, height=380, barmode="overlay", dragmode=False,
        yaxis=dict(gridcolor="rgba(255,255,255,0.02)", tickfont=dict(size=9)),
        xaxis=dict(gridcolor="rgba(255,255,255,0.02)", showticklabels=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, font=dict(size=9)),
    )
    st.plotly_chart(fv, use_container_width=True, config=CHART_CFG)

    # 关键价位
    st.markdown('<div class="sec"><div class="sec-d"></div><h3>关键价位</h3></div>', unsafe_allow_html=True)
    for idx, (_, row) in enumerate(sr.iterrows()):
        pc = "zc" if row["type"] == "支撑" else "yl"
        bc = "#00d4aa" if row["type"] == "支撑" else "#ef4444"
        ds = "+" if row["distance_pct"] > 0 else ""
        st.markdown(f"""
        <div class="lv {pc}" style="animation-delay:{idx*.04}s">
            <div class="lv-l"><span class="pill {pc}">{row["type"]}</span>
            <span class="lv-p">¥{row["price_level"]:.2f}</span></div>
            <div class="lv-r"><div class="lv-d">{ds}{row["distance_pct"]:.1f}%</div>
            <div class="lv-s">{row["strength"]:.0f}%
            <span class="bar-bg"><span class="bar-f" style="width:{row['strength']}%;background:{bc}"></span></span>
            </div></div>
        </div>""", unsafe_allow_html=True)

# ── 信号 ──────────────────────────────────────────────────────────
with tab3:
    st.markdown('<div class="sec"><div class="sec-d"></div><h3>实时信号</h3></div>', unsafe_allow_html=True)
    if sigs:
        for idx, s in enumerate(sigs):
            ds = "+" if s["distance_pct"] > 0 else ""
            st.markdown(f"""
            <div class="sg" style="animation-delay:{idx*.06}s">
                <div class="sg-dot {s['severity']}"></div>
                <div style="flex:1">
                    <div style="display:flex;justify-content:space-between;align-items:baseline">
                        <div class="sg-p">¥{s["level"]:.2f}</div>
                        <span class="pill {'zc' if s['type']=='支撑' else 'yl'}">{s["type"]}</span>
                    </div>
                    <div class="sg-t">{s["signal"]}</div>
                    <div class="sg-m">强度 {s["strength"]:.0f}% · 距离 {ds}{s["distance_pct"]:.1f}%</div>
                </div>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""<div class="empty"><div class="empty-i">✅</div>
        <div style="color:#8b98a8;font-size:.92rem;font-weight:600;">暂无活跃信号</div>
        <div style="color:#3a4a5c;font-size:.76rem;margin-top:6px;max-width:280px;margin:6px auto 0;">
        当前价格未接近关键位。当价格距支撑/阻力位2.5%以内时将触发信号。</div></div>""",
        unsafe_allow_html=True)

    st.markdown('<div class="sec"><div class="sec-d"></div><h3>全部价位</h3></div>', unsafe_allow_html=True)
    for idx, (_, row) in enumerate(sr.iterrows()):
        pc = "zc" if row["type"] == "支撑" else "yl"
        bc = "#00d4aa" if row["type"] == "支撑" else "#ef4444"
        ds = "+" if row["distance_pct"] > 0 else ""
        st.markdown(f"""
        <div class="lv {pc}" style="animation-delay:{idx*.04}s">
            <div class="lv-l"><span class="pill {pc}">{row["type"]}</span>
            <span class="lv-p">¥{row["price_level"]:.2f}</span></div>
            <div class="lv-r"><div class="lv-d">{ds}{row["distance_pct"]:.1f}%</div>
            <div class="lv-s">{row["strength"]:.0f}%
            <span class="bar-bg"><span class="bar-f" style="width:{row['strength']}%;background:{bc}"></span></span>
            </div></div>
        </div>""", unsafe_allow_html=True)

# ── 底部 ──────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;font-size:.55rem;color:#1e2836;margin-top:28px;padding-bottom:20px;line-height:1.6;">
    支撑阻力分析工具 v2.0<br>仅供学习参考 · 不构成投资建议<br>数据来源: 东方财富
</div>
""", unsafe_allow_html=True)
