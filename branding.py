"""전시용 공통 브랜딩(병아리 파스텔) — 각 앱이 독립 배포되도록 폴더마다 복사해 둡니다.
사용법: st.set_page_config(...) 다음 줄에서  import branding; branding.apply()
"""
import streamlit as st

_CSS = """
<style>
/* ── 레이아웃 ───────────────────────────────── */
.block-container { padding-top: 2.4rem; padding-bottom: 3rem; max-width: 1080px; }

/* ── 제목 ─────────────────────────────────────── */
h1 { letter-spacing: -0.02em; font-weight: 800; }
h2, h3 { letter-spacing: -0.01em; }

/* 제목 아래 얇은 골드 구분선 */
h1::after {
  content: ""; display: block; width: 64px; height: 4px;
  margin-top: 0.5rem; border-radius: 999px;
  background: linear-gradient(90deg, #F4B400, #FFD766);
}

/* ── metric을 카드로 ─────────────────────────── */
[data-testid="stMetric"] {
  background: #FFF6E0;
  border: 1px solid #F0E2BC;
  border-radius: 0.9rem;
  padding: 0.9rem 1.1rem;
  box-shadow: 0 1px 4px rgba(180, 140, 20, 0.10);
}
[data-testid="stMetricValue"] { color: #B26B00; font-weight: 800; }
[data-testid="stMetricLabel"] p { font-weight: 600; color: #6B5836; }

/* ── 버튼 ─────────────────────────────────────── */
.stButton > button {
  border-radius: 0.7rem; font-weight: 700; border: 1px solid #F0E2BC;
}
.stButton > button:hover { border-color: #F4B400; }

/* ── 탭 ───────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] { gap: 0.4rem; }
.stTabs [aria-selected="true"] { color: #B26B00; font-weight: 700; }

/* ── expander / 입력 컨테이너 둥글게 ──────────── */
[data-testid="stExpander"] { border-radius: 0.9rem; border-color: #F0E2BC; }

/* ── 알림 박스 톤 살짝 따뜻하게 ──────────────── */
[data-testid="stNotification"] { border-radius: 0.8rem; }
</style>
"""


def apply() -> None:
    """병아리 파스텔 전시용 스타일을 현재 페이지에 입힙니다."""
    st.markdown(_CSS, unsafe_allow_html=True)
