# 실행: streamlit run app.py
# 『모두의 데이터 분석 with AI』 5장 — 서울 지하철 대시보드 (배포용 완전본)
# 핵심 정신: "데이터에 질문을 던지면, 도시의 하루가 보인다"
#   - 밤 11시 챔피언은 어디인지, 어르신이 많이 타는 역은 어디인지,
#     승객은 몇몇 역에 얼마나 쏠려 있는지, 지난 10년 가장 크게 자란 역은 어디인지 —
#     5장의 네 가지 질문을 직접 만지며 탐험합니다.
# 데이터: greatsong/modudata 저장소의 서울열린데이터광장 원본을 바로 읽습니다.
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import branding  # 전시용 공통 스타일

# --- 페이지 기본 설정 (브라우저 탭 제목/아이콘) ---
st.set_page_config(page_title="서울 지하철 대시보드", page_icon="🚇", layout="wide")
branding.apply()  # 병아리 파스텔 테마 적용
st.title("🚇 서울 지하철 대시보드")
st.caption("밤 11시, 사람들이 가장 많이 타는 역은? — 데이터에 질문 던지기 (5장)")

BASE = "https://raw.githubusercontent.com/greatsong/modudata/main/data"
SEOUL = [f"{i}호선" for i in range(1, 10)]  # 책 5장과 동일: 서울 1~9호선만


# --- 데이터 로딩 (@st.cache_data 로 한 번만 내려받고 재사용) ---
@st.cache_data(show_spinner="유·무임 데이터 내려받는 중...")
def load_pay():
    """월별 유·무임 승하차(2015.01~). 서울 1~9호선만 남깁니다."""
    pay = pd.read_csv(f"{BASE}/subway_pay.csv")
    pay = pay[pay["호선명"].isin(SEOUL)].copy()
    pay["연도"] = pay["사용월"] // 100
    return pay


@st.cache_data(show_spinner="시간대별 데이터 내려받는 중... (첫 실행만 오래 걸려요)")
def load_time_latest():
    """시간대별 승하차 원본(31MB)을 내려받아 최신 달만 롱 포맷으로 가공합니다.
    가공된 작은 표만 캐시에 남으므로 두 번째 실행부터는 가볍습니다."""
    tm = pd.read_csv(f"{BASE}/subway_time.csv")
    tm = tm[(tm["사용월"] == tm["사용월"].max()) & tm["호선명"].isin(SEOUL)]
    frames = []
    for c in tm.columns:
        if c.endswith("승차인원") and "시" in c:
            slot = c.replace(" 승차인원", "")  # 예: "04시-05시"
            frames.append(tm[["호선명", "지하철역"]].assign(
                시간대=slot, 승차=tm[c].values,
                하차=tm[c.replace("승차인원", "하차인원")].values))
    long = pd.concat(frames, ignore_index=True)
    # 시간대 순서: 04시부터 다음 날 03시까지(운행 흐름 순)
    slots = [f.iloc[0]["시간대"] for f in frames]
    long["시간대"] = pd.Categorical(long["시간대"], categories=slots, ordered=True)
    return long, slots


pay_all = load_pay()
time, SLOTS = load_time_latest()

latest = int(pay_all["사용월"].max())
latest_label = f"{latest // 100}년 {latest % 100}월"
pay = pay_all[pay_all["사용월"] == latest]  # 최신 달 스냅샷

# --- 핵심 숫자 카드 4장 ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("기준 달", latest_label)
c2.metric("분석 대상", f"서울 1~9호선 {pay['지하철역'].nunique()}개 역")
c3.metric("한 달 총 승차", f"{(pay['유임승차인원'] + pay['무임승차인원']).sum() / 1e8:.1f}억 명")
c4.metric("데이터 기간", f"{pay_all['연도'].min()}~{pay_all['연도'].max()}년")

st.divider()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🌃 시간대 챔피언", "👵 어르신의 지도", "🎯 쏠림", "📈 10년의 변화", "🔍 역 프로파일",
])

# ══════════════════════════════════════════════════════════════════════════
# 질문 ② — 시간대마다 붐비는 역은? (책의 표제 질문: 밤 11시 챔피언)
# ══════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("시간대마다 '챔피언 역'이 바뀝니다")
    st.markdown(
        "출근길의 왕, 점심의 왕, 밤 11시의 왕은 서로 다른 역이에요. "
        "시간대를 고르면 그 시간의 승차 상위 10개 역을 보여 줍니다."
    )

    # 기본값은 책의 질문 그대로 '밤 11시(23시-24시)'
    slot = st.select_slider("시간대 고르기", options=SLOTS, value="23시-24시")
    top = (time[time["시간대"] == slot]
           .nlargest(10, "승차")
           .sort_values("승차"))
    fig = px.bar(top, x="승차", y="지하철역", color="호선명", orientation="h",
                 title=f"{slot} 승차 상위 10개 역 ({latest_label})",
                 labels={"승차": "승차 인원(명)"})
    st.plotly_chart(fig, width="stretch")

    champ = top.iloc[-1]
    st.success(f"**{slot}의 챔피언은 {champ['호선명']} {champ['지하철역']}역** — "
               f"한 달 동안 이 시간에만 {champ['승차']:,}명이 탔어요.")

    # 하루 전체를 한 판에: 시간대별 챔피언 릴레이
    with st.expander("🏆 하루 24시간, 챔피언 릴레이 한눈에 보기"):
        champs = (time.sort_values("승차", ascending=False)
                  .drop_duplicates("시간대")
                  .sort_values("시간대"))
        fig2 = px.bar(champs, x="시간대", y="승차", color="지하철역",
                      text="지하철역", title="시간대별 승차 1위 역",
                      labels={"승차": "승차 인원(명)"})
        fig2.update_traces(textposition="outside")
        fig2.update_layout(showlegend=False)
        st.plotly_chart(fig2, width="stretch")
        st.caption("새벽은 주거지, 아침은 오피스로 향하는 출발지, "
                   "밤은 번화가 — 챔피언의 교대가 곧 도시의 하루입니다.")

# ══════════════════════════════════════════════════════════════════════════
# 질문 ① — 어르신이 많이 타는 역은? (무임 비율 상·하위)
# ══════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("무임 비율로 그린 '어르신의 지도'")
    st.markdown(
        "65세 이상 어르신은 지하철이 무료라서, **무임승차 비율**이 높은 역은 "
        "어르신이 즐겨 찾는 곳이라는 뜻이 됩니다. 데이터가 그린 지도를 볼까요?"
    )

    m = pay.copy()
    m["전체승차"] = m["유임승차인원"] + m["무임승차인원"]
    m["무임비율"] = m["무임승차인원"] / m["전체승차"]
    n = st.slider("상·하위 몇 개씩 볼까요?", 5, 15, 10)
    both = pd.concat([
        m.nlargest(n, "무임비율").assign(구분=f"무임 비율 상위 {n}"),
        m.nsmallest(n, "무임비율").assign(구분=f"무임 비율 하위 {n}"),
    ]).sort_values("무임비율")
    fig = px.bar(both, x="무임비율", y="지하철역", color="구분", orientation="h",
                 color_discrete_sequence=["#F4B400", "#9CB4CC"],
                 hover_data={"호선명": True, "무임비율": ":.1%"},
                 title=f"무임승차 비율 상·하위 {n}개 역 ({latest_label})")
    fig.update_xaxes(tickformat=".0%")
    st.plotly_chart(fig, width="stretch")

    hi, lo = m.nlargest(1, "무임비율").iloc[0], m.nsmallest(1, "무임비율").iloc[0]
    story = ("경동시장·약령시장이 있는 어르신들의 홍대입니다."
             if hi["지하철역"] == "제기동" else "어르신들이 즐겨 찾는 동네라는 뜻이죠.")
    st.success(
        f"**{hi['호선명']} {hi['지하철역']}역은 승차의 {hi['무임비율']:.0%}가 무임** — {story} "
        f"반대로 {lo['호선명']} {lo['지하철역']}역은 {lo['무임비율']:.1%}뿐이에요."
    )

# ══════════════════════════════════════════════════════════════════════════
# 질문 ③ — 승객은 몇몇 역에 쏠려 있을까? (롱테일)
# ══════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("승객은 골고루 타지 않습니다")
    st.markdown(
        "역별 한 달 승차 인원을 히스토그램으로 그려 보면, "
        "**대부분의 역은 왼쪽에, 소수의 초대형 역만 오른쪽 꼬리에** 있습니다."
    )

    g = (pay.assign(승차=pay["유임승차인원"] + pay["무임승차인원"])
         .groupby("지하철역")["승차"].sum()      # 같은 이름 환승역은 합산
         .sort_values(ascending=False))
    fig = px.histogram(x=g.values, nbins=50,
                       title=f"역별 한 달 승차 인원 분포 ({latest_label})",
                       labels={"x": "한 달 승차 인원(명)"})
    fig.update_layout(yaxis_title="역 수")
    st.plotly_chart(fig, width="stretch")

    top20 = int(len(g) * 0.2)
    share = g.head(top20).sum() / g.sum()
    a, b = st.columns(2)
    a.metric(f"상위 20% ({top20}개 역)의 승차 비중", f"{share:.0%}")
    b.metric("1위 역과 중간 역의 격차",
             f"{g.iloc[0] / g.iloc[len(g) // 2]:.0f}배",
             help=f"1위 {g.index[0]}({g.iloc[0]:,}명) ÷ 중간값 역({g.iloc[len(g)//2]:,}명)")

    with st.expander("📊 상위 20개 역 순위 보기"):
        rank = g.head(20).reset_index()
        rank.index += 1
        st.dataframe(rank.rename(columns={"승차": "한 달 승차 인원(명)"}),
                     width="stretch")

# ══════════════════════════════════════════════════════════════════════════
# 질문 ④ — 지난 10년, 가장 크게 자란 역은?
# ══════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("10년 전과 비교하면, 도시의 성장이 보입니다")

    # 역×연도 유동인구(승하차 전부 합산, 같은 이름 환승역 합산)
    ppl = pay_all.assign(
        유동인구=pay_all[["유임승차인원", "무임승차인원",
                          "유임하차인원", "무임하차인원"]].sum(axis=1))
    year = ppl.groupby(["지하철역", "연도"])["유동인구"].sum().reset_index()

    first, last = int(year["연도"].min()), int(year["연도"].max()) - 1  # 마지막 해는 미완성이라 제외
    p = (year.pivot_table(index="지하철역", columns="연도", values="유동인구")
         .dropna(subset=[first, last]))
    p["증가량"] = p[last] - p[first]
    p["증가율"] = (p[last] / p[first] - 1) * 100

    mode = st.radio("무엇으로 순위를 매길까요?", ["증가량(명)", "증가율(%)"], horizontal=True)
    key = "증가량" if mode.startswith("증가량") else "증가율"
    top = p.nlargest(10, key).reset_index().sort_values(key)
    fig = px.bar(top, x=key, y="지하철역", orientation="h",
                 color_discrete_sequence=["#F4B400"],
                 title=f"{first}→{last}년 유동인구 {key} 상위 10개 역")
    st.plotly_chart(fig, width="stretch")
    st.caption("증가량 1위 성수는 '핫플레이스'의 힘, 증가율 상위 지축·마곡은 "
               "'허허벌판에 새 동네'가 생긴 힘 — 같은 성장도 결이 다릅니다.")

    # 역을 골라 10년 흐름을 직접 확인
    stations = sorted(p.index)
    pick = st.multiselect("궁금한 역의 10년 흐름 보기", stations,
                          default=[s for s in ["성수", "마곡", "강남"] if s in stations])
    if pick:
        trend = year[year["지하철역"].isin(pick) & (year["연도"] <= last)]
        fig2 = px.line(trend, x="연도", y="유동인구", color="지하철역", markers=True,
                       title="연간 유동인구(승차+하차) 추이")
        st.plotly_chart(fig2, width="stretch")

    with st.expander("🦠 서울 전체로 보면? — 데이터에 새겨진 코로나"):
        monthly = (ppl.assign(총승차=ppl["유임승차인원"] + ppl["무임승차인원"])
                   .groupby("사용월")["총승차"].sum().reset_index())
        monthly["연월"] = pd.to_datetime(monthly["사용월"].astype(str), format="%Y%m")
        fig3 = px.area(monthly, x="연월", y="총승차",
                       title="서울 지하철 월별 총 승차 인원 (2015~)",
                       color_discrete_sequence=["#F4B400"],
                       labels={"총승차": "총 승차 인원(명)", "연월": ""})
        st.plotly_chart(fig3, width="stretch")
        st.caption("2020년의 절벽이 보이나요? 도시가 멈췄던 시간도 데이터에는 남습니다.")

# ══════════════════════════════════════════════════════════════════════════
# 보너스 — 역 프로파일: 24시간 곡선으로 역의 성격 읽기
# ══════════════════════════════════════════════════════════════════════════
with tab5:
    st.subheader("역마다 '하루의 모양'이 다릅니다")
    st.markdown(
        "승차·하차를 시간대별로 그리면 역의 성격이 드러나요. "
        "**아침에 타는 사람이 많으면 주거지, 아침에 내리는 사람이 많으면 일터**, "
        "밤에 타는 사람이 많으면 번화가입니다. 두 역을 비교해 보세요."
    )

    stations = sorted(time["지하철역"].unique())
    a, b = st.columns(2)
    s1 = a.selectbox("첫 번째 역", stations,
                     index=stations.index("여의도") if "여의도" in stations else 0)
    s2 = b.selectbox("두 번째 역", stations,
                     index=stations.index("홍대입구") if "홍대입구" in stations else 1)

    fig = go.Figure()
    for name, dash in [(s1, None), (s2, "dot")]:
        prof = (time[time["지하철역"] == name]
                .groupby("시간대", observed=True)[["승차", "하차"]].sum()
                .reindex(SLOTS))
        fig.add_scatter(x=SLOTS, y=prof["승차"], name=f"{name} 승차",
                        line=dict(dash=dash, color="#E8930C"))
        fig.add_scatter(x=SLOTS, y=prof["하차"], name=f"{name} 하차",
                        line=dict(dash=dash, color="#6B8E5A"))
    fig.update_layout(title=f"{s1} vs {s2} — 시간대별 승하차 곡선 ({latest_label})",
                      yaxis_title="인원(명)", legend_orientation="h",
                      legend_y=-0.25)
    st.plotly_chart(fig, width="stretch")
    st.caption("실선이 첫 번째 역, 점선이 두 번째 역이에요. "
               "아침 '하차 산봉우리'는 일터, 저녁 '승차 산봉우리'는 퇴근길입니다.")

st.divider()
st.caption("데이터: 서울열린데이터광장 — 지하철 유·무임 승하차 및 시간대별 승하차 "
           "(greatsong/modudata 저장소, 서울 1~9호선) · 『모두의 데이터 분석 with AI』 5장")
