import os
import io
import uuid
import math
import json
import time
import hashlib
import requests
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import FinanceDataReader as fdr
    HAS_FDR = True
except ImportError:
    HAS_FDR = False

# ---------------------------------------------------------
# 페이지 기본 설정 (모바일 & 데스크톱 반응형)
# ---------------------------------------------------------
st.set_page_config(
    page_title="차트 이론 통합 검색기 & 23대 이론(볼린저·박스권·전고점·S/R 전환·20선눌림) · 토스 반자동 콘솔 v25",
    page_icon="📈",
    layout="wide",
)

st.title("📈 차트 이론 통합 검색기 & 개별종목 분석 콘솔 v25")
st.caption("23대 차트 이론(볼린저 스퀴즈·박스권/전고점 돌파·S/R 전환·20선 눌림·엘리어트 4파 엄격) + 손익비(1:3+) 필터 + a16z 2027 섹터 + 개별 검색 + 국내 반자동 주문(Dry-Run ON · 일일 10만 원)")

# ---------------------------------------------------------
# 프리셋 종목 리스트
# ---------------------------------------------------------
ROBOT_CES_TICKERS = {
    "레인보우로보틱스": "277810.KQ", "두산로보틱스": "454910.KS", "뉴로메카": "348340.KQ",
    "유일로보틱스": "388720.KQ", "로보스타": "090360.KQ", "휴림로봇": "090710.KQ",
    "로보티즈": "108490.KQ", "삼현": "437730.KQ", "하이젠알앤엠": "160190.KQ",
    "에스비비테크": "389500.KQ", "에스피지": "058610.KQ", "해성에어로보틱스": "059270.KQ",
    "아진엑스텍": "059120.KQ", "원익홀딩스": "030530.KQ", "포메탈": "119500.KQ",
    "씨피시스템": "413630.KQ", "디케이티": "290550.KQ", "유진로봇": "056080.KQ",
    "현대무벡스": "319400.KQ", "에브리봇": "270660.KQ", "티로보틱스": "117730.KQ",
    "싸이맥스": "160980.KQ", "제우스": "079370.KQ", "클로봇": "466100.KQ",
    "엔젤로보틱스": "455900.KQ",
}

DEFAULT_KR_TICKERS = {
    "삼성전자": "005930.KS", "SK하이닉스": "000660.KS", "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS", "현대차": "005380.KS", "기아": "000270.KS",
    "셀트리온": "068270.KS", "KB금융": "105560.KS", "NAVER": "035420.KS",
    "카카오": "035720.KS", "한화에어로스페이스": "012450.KS", "HD현대중공업": "329180.KS",
    "알테오젠": "196170.KQ", "에코프로비엠": "247540.KQ", "HLB": "028300.KQ",
    "리노공업": "058470.KQ", "칩스앤미디어": "094360.KQ", "쏠리드": "050890.KQ",
    "실리콘투": "257720.KQ", "삼현": "437730.KQ", "두산에너빌리티": "034020.KS",
    "LIG넥스원": "079550.KS", "현대로템": "064350.KS", "한미반도체": "042700.KS",
    "이수페타시스": "007660.KS", "효성중공업": "298040.KS", "HD현대일렉트릭": "267260.KS",
    "레인보우로보틱스": "277810.KQ", "유한양행": "000100.KS", "삼성SDI": "006400.KS",
}

DEFAULT_US_TICKERS = {
    "Apple": "AAPL", "Microsoft": "MSFT", "NVIDIA": "NVDA", "Amazon": "AMZN",
    "Alphabet": "GOOGL", "Meta": "META", "Tesla": "TSLA", "Broadcom": "AVGO",
    "AMD": "AMD", "TSMC": "TSM", "Palantir": "PLTR", "ASML": "ASML",
    "Micron": "MU", "Qualcomm": "QCOM", "ARM": "ARM", "Super Micro": "SMCI",
    "Rigetti": "RGTI", "IonQ": "IONQ", "Rocket Lab": "RKLB", "Vertiv": "VRT",
    "Vistra": "VST", "Constellation Energy": "CEG", "GE Vernova": "GEV",
    "Eli Lilly": "LLY", "Netflix": "NFLX", "CrowdStrike": "CRWD",
}

POWER_GRID_NUCLEAR_TICKERS = {
    "HD현대일렉트릭": "267260.KS", "효성중공업": "298040.KS", "LS ELECTRIC": "010120.KS",
    "제룡전기": "033100.KQ", "일진전기": "103590.KS", "가온전선": "000500.KS",
    "대한전선": "001440.KS", "산일전기": "062040.KS", "두산에너빌리티": "034020.KS",
    "한전기술": "052690.KS", "한전KPS": "051600.KS", "우리기술": "032820.KQ",
    "비에이치아이": "083650.KQ", "LG에너지솔루션": "373220.KS", "삼성SDI": "006400.KS",
}

BIO_HEALTHCARE_TICKERS = {
    "삼성바이오로직스": "207940.KS", "셀트리온": "068270.KS", "알테오젠": "196170.KQ",
    "유한양행": "000100.KS", "HLB": "028300.KQ", "리가켐바이오": "141080.KQ",
    "에이비엘바이오": "298380.KQ", "삼천당제약": "000250.KQ", "한미약품": "128940.KS",
    "SK바이오팜": "326030.KS", "파마리서치": "214450.KQ", "휴젤": "145020.KQ",
    "클래시스": "214150.KQ", "루닛": "328130.KQ", "펩트론": "087010.KQ",
}

SEMI_CORE_SOBUJANG_TICKERS = {
    "삼성전자": "005930.KS", "SK하이닉스": "000660.KS", "한미반도체": "042700.KS",
    "리노공업": "058470.KQ", "HPSP": "403870.KQ", "주성엔지니어링": "036930.KQ",
    "원익IPS": "240810.KQ", "이오테크닉스": "039030.KQ", "테크윙": "089030.KQ",
    "피에스케이홀딩스": "031980.KQ", "파크시스템스": "140860.KQ", "이수페타시스": "007660.KS",
    "칩스앤미디어": "094360.KQ", "가온칩스": "399720.KQ", "오픈엣지테크놀로지": "394280.KQ",
    "DB하이텍": "000990.KS", "하나마이크론": "067310.KQ", "솔브레인": "357780.KQ",
}

DEFENSE_SHIP_FINANCE_TICKERS = {
    "한화에어로스페이스": "012450.KS", "LIG넥스원": "079550.KS", "현대로템": "064350.KS",
    "한국항공우주": "047810.KS", "한화시스템": "272210.KS", "풍산": "103140.KS",
    "HD현대중공업": "329180.KS", "한화오션": "042660.KS", "HD한국조선해양": "009540.KS",
    "삼성중공업": "010140.KS", "KB금융": "105560.KS", "신한지주": "055550.KS",
    "하나금융지주": "086790.KS", "메리츠금융지주": "138040.KS", "삼성화재": "000810.KS",
}

US_2027_LEADERS_TICKERS = {
    "NVIDIA": "NVDA", "Broadcom": "AVGO", "TSMC": "TSM", "ASML": "ASML",
    "Micron": "MU", "ARM": "ARM", "GE Vernova": "GEV", "Vertiv": "VRT",
    "Constellation Energy": "CEG", "Vistra": "VST", "Eaton": "ETN", "Quanta Services": "PWR",
    "Tesla": "TSLA", "Intuitive Surgical": "ISRG", "Symbotic": "SYM", "Teradyne": "TER",
    "Eli Lilly": "LLY", "UnitedHealth": "UNH", "Novo Nordisk": "NVO", "Vertex Pharma": "VRTX",
    "Palantir": "PLTR", "Microsoft": "MSFT", "JPMorgan": "JPM", "Rocket Lab": "RKLB",
}

# a16z 'Big Ideas 2027' 8대 축 신규 섹터 (1·3·4·5·6·7번 확장 · 8번은 OPM/ROE/부채비율 공통 검증)
A16Z_CYBER_SEC_KR = {
    "안랩": "053800.KQ", "지니언스": "263860.KQ",
}

A16Z_PAYMENT_AUTH_KR = {
    "NHN KCP": "060250.KQ", "KG이니시스": "035600.KQ", "카카오페이": "377300.KS",
}

A16Z_MED_ROBOT_DRUG_KR = {
    "큐렉소": "060280.KQ", "고영": "098460.KQ", "루닛": "328130.KQ",
    "뷰노": "338220.KQ", "신테카바이오": "226330.KQ",
}

A16Z_ENT_COMMERCE_GAME_KR = {
    "삼성에스디에스": "018260.KS", "더존비즈온": "012510.KS",
    "NAVER": "035420.KS", "카페24": "042000.KQ",
    "크래프톤": "259960.KS", "시프트업": "462870.KS",
}

A16Z_2027_US_ADDONS = {
    # 1. AI 칩·기계 가상 시험(EDA/CAD)
    "Synopsys": "SNPS", "Cadence": "CDNS", "Autodesk": "ADSK",
    # 4. AI 결제
    "Mastercard": "MA", "Visa": "V",
    # 5. AI 보안·취약점 자동수정
    "Palo Alto": "PANW", "Zscaler": "ZS", "Fortinet": "FTNT", "SentinelOne": "S",
    # 6. AI 신약 탐색
    "Recursion": "RXRX",
    # 7. AI 게임·3D 생성
    "Roblox": "RBLX", "Unity": "U",
}

PROMISING_SECTORS = {
    "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)": {
        "short": "🤖 로봇",
        "tickers": ROBOT_CES_TICKERS,
        "desc": "[a16z #2] 영상 기반 작업 학습·공장용 로봇 도입 단가 하락(인건비 1.9년치) 및 CES 2027 휴머노이드 상용화 수혜군",
    },
    "⚡ AI 전력기기 · 원자력 · ESS (국내 15종목)": {
        "short": "⚡ 전력·원전·ESS",
        "tickers": POWER_GRID_NUCLEAR_TICKERS,
        "desc": "데이터센터 전력망 병목·초고압 변압기·원전·북미 ESS 장기 수주잔고 수혜군 (선수금 감안 부채비율 180% 권장)",
    },
    "🧬 바이오 · 헬스케어 · 의료기기 (국내 15종목)": {
        "short": "🧬 바이오·헬스",
        "tickers": BIO_HEALTHCARE_TICKERS,
        "desc": "월가 2027 최선호 섹터 · AI 신약/플랫폼 기술수출·CDMO·미용의료기기 수출 성장군",
    },
    "💎 AI 반도체 핵심 · 차별화 소부장 (국내 18종목)": {
        "short": "💎 반도체소부장",
        "tickers": SEMI_CORE_SOBUJANG_TICKERS,
        "desc": "[a16z #1 인접] HBM·첨단 패키징·테스트 소켓·온디바이스/설계 IP 등 고ROE·저부채 차별화 핵심 장비/부품군",
    },
    "🛡️ K-방산 · 조선 · 고배당 금융 (국내 15종목)": {
        "short": "🛡️ 방산·조선·금융",
        "tickers": DEFENSE_SHIP_FINANCE_TICKERS,
        "desc": "방공·지상무기 해외 수주 잔고 및 5%대 금리·AI 자동화·밸류업 주주환원 수혜군",
    },
    "🔒 a16z AI 보안 · 취약점 수정 (국내 2종목)": {
        "short": "🔒 AI보안(국내)",
        "tickers": A16Z_CYBER_SEC_KR,
        "desc": "[a16z #5] 코드 취약점 탐지·자동 수정 및 기업·공공 상시 보안(NAC·ZTNA 등) 매출 기반 대장주 (단발성 테마주 제외)",
    },
    "💳 a16z AI 결제 · 인증 인프라 (국내 3종목)": {
        "short": "💳 AI결제·인증",
        "tickers": A16Z_PAYMENT_AUTH_KR,
        "desc": "[a16z #4] 구매·판매 AI 에이전트 협상·거래 확대에 따른 PG·결제 거래대금(TPV)·인증 수요 수혜군",
    },
    "🩺 a16z AI 신약 · 의료 로봇 (국내 5종목)": {
        "short": "🩺 AI신약·의료로봇",
        "tickers": A16Z_MED_ROBOT_DRUG_KR,
        "desc": "[a16z #6] 제약사 실험비·의료진 시간 절감 수혜군 (유상증자·CB 발행 등 현금 보유력 및 ROE·부채비율 점검 필수)",
    },
    "🛒 a16z 기업용 AI · 커머스 · 게임 (국내 6종목)": {
        "short": "🛒 기업AI·커머스·게임",
        "tickers": A16Z_ENT_COMMERCE_GAME_KR,
        "desc": "[a16z #3·#7·#8] 에이전트 실패 학습 자동화·쇼핑 전환율·게임 재방문율 수혜군 (인건비+AI 사용료 합산 OPM 체크)",
    },
    "🇺🇸 미국 2027 주도 섹터 (AI·전력·로봇·헬스 24종목)": {
        "short": "🇺🇸 미국2027주도",
        "tickers": US_2027_LEADERS_TICKERS,
        "desc": "미국 AI 인프라(AVGO/TSM), 전력·원전(GEV/VRT/CEG), 로봇(TSLA/ISRG), 헬스케어(LLY/UNH) 대장주",
    },
    "🇺🇸 a16z Big Ideas 2027 확장 (EDA·결제·보안·신약·게임 12종목)": {
        "short": "🇺🇸 a16z2027확장",
        "tickers": A16Z_2027_US_ADDONS,
        "desc": "[a16z #1·#4·#5·#6·#7] 가상설계(SNPS/CDNS/ADSK)·결제(MA/V)·보안(PANW/ZS/FTNT/S)·신약(RXRX)·게임(RBLX/U)",
    },
}

TICKER_TO_SECTOR_LABEL = {}
for _sec_full, _sec_meta in PROMISING_SECTORS.items():
    _short_lbl = _sec_meta["short"]
    for _stk_name, _stk_tkr in _sec_meta["tickers"].items():
        if _stk_tkr in TICKER_TO_SECTOR_LABEL:
            if _short_lbl not in TICKER_TO_SECTOR_LABEL[_stk_tkr]:
                TICKER_TO_SECTOR_LABEL[_stk_tkr] += f" / {_short_lbl}"
        else:
            TICKER_TO_SECTOR_LABEL[_stk_tkr] = _short_lbl


# ---------------------------------------------------------
# 1단계: KRX 전 종목 스냅샷 수집 & 1초 200종목 고속 압축 엔진
# ---------------------------------------------------------
@st.cache_data(ttl=600)
def load_krx_market_snapshot(market_scope: str) -> pd.DataFrame:
    """KOSPI / KOSDAQ / KOSPI+KOSDAQ 전 종목 당일 시세·거래대금 스냅샷 로드"""
    if not HAS_FDR:
        return pd.DataFrame()
    frames = []
    targets = ["KOSPI", "KOSDAQ"] if market_scope == "ALL" else [market_scope]
    for mkt in targets:
        try:
            df_m = fdr.StockListing(mkt)
            if df_m is not None and not df_m.empty:
                df_m = df_m.copy()
                df_m["_Market"] = mkt
                df_m["_Suffix"] = ".KS" if mkt == "KOSPI" else ".KQ"
                frames.append(df_m)
        except Exception:
            continue
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def filter_stage1_krx(
    df_raw: pd.DataFrame,
    criterion: str,
    target_n: int = 200,
    exclude_noise: bool = True,
    min_amount_eok: float = 10.0,
) -> tuple[dict, dict, dict]:
    """
    1차 1초 고속 필터링:
    - 스팩/우선주/동전주/초저유동성 제거
    - 선택한 수급·추세 기준에 따라 약 200여 개 종목으로 압축
    Returns: (target_dict, meta_info_dict, stats_dict)
    """
    if df_raw is None or df_raw.empty:
        return {}, {}, {"total": 0, "clean": 0, "selected": 0}

    df = df_raw.copy()
    total_cnt = len(df)

    # 숫자형 컬럼 안전 변환
    for col in ["Close", "Volume", "Amount", "Marcap", "Stocks", "ChagesRatio"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        else:
            df[col] = 0.0

    # 기본 거래 정지/거래량 0 제외
    df = df[(df["Close"] > 0) & (df["Volume"] > 0)].copy()

    if exclude_noise:
        # 1) 스팩(SPAC) 제외
        df = df[~df["Name"].astype(str).str.contains("스팩", na=False)]
        # 2) 우선주 제외 (보통주는 종목코드 끝자리가 '0')
        df = df[df["Code"].astype(str).str.endswith("0")]
        # 3) 동전주(1,000원 미만) 제외
        df = df[df["Close"] >= 1000]
        # 4) 최소 거래대금 필터 (단위: 억 원 -> 원 환산)
        if df["Amount"].max() > 0:
            df = df[df["Amount"] >= min_amount_eok * 1e8]

    clean_cnt = len(df)
    if clean_cnt == 0:
        return {}, {}, {"total": total_cnt, "clean": 0, "selected": 0}

    # 회전율(%) 계산 (상장주식수 대비 거래량 비율)
    df["Turnover"] = np.where(df["Stocks"] > 0, (df["Volume"] / df["Stocks"]) * 100.0, 0.0)
    df["Amount_Eok"] = df["Amount"] / 1e8

    # 1차 압축 기준별 정렬
    if "거래대금 상위" in criterion:
        df_sub = df.sort_values("Amount", ascending=False).head(target_n)
    elif "거래량 회전율" in criterion:
        df_sub = df.sort_values(["Turnover", "Amount"], ascending=[False, False]).head(target_n)
    elif "상승 탄력" in criterion:
        cand = df[df["Amount_Eok"] >= max(min_amount_eok, 20.0)]
        if len(cand) < target_n // 2:
            cand = df
        df_sub = cand.sort_values(["ChagesRatio", "Amount"], ascending=[False, False]).head(target_n)
    elif "낙폭 과대" in criterion:
        cand = df[df["Amount_Eok"] >= max(min_amount_eok, 15.0)]
        if len(cand) < target_n // 2:
            cand = df
        df_sub = cand.sort_values(["ChagesRatio", "Amount"], ascending=[True, False]).head(target_n)
    else:  # 시가총액 상위
        df_sub = df.sort_values("Marcap", ascending=False).head(target_n)

    target_dict = {}
    meta_dict = {}
    for _, row in df_sub.iterrows():
        name = str(row["Name"])
        ticker = f"{str(row['Code']).zfill(6)}{row['_Suffix']}"
        target_dict[name] = ticker
        meta_dict[ticker] = {
            "market": row.get("_Market", ""),
            "chg_pct": round(float(row["ChagesRatio"]), 2),
            "amount_eok": round(float(row["Amount_Eok"]), 1),
            "turnover": round(float(row["Turnover"]), 2),
        }

    stats = {"total": total_cnt, "clean": clean_cnt, "selected": len(target_dict)}
    return target_dict, meta_dict, stats


def add_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """이동평균선, RSI(14), 일목균형표(전환선·기준선·선행스팬 A/B) 계산"""
    for p in [5, 20, 60, 75, 120, 200, 240]:
        df[f"MA{p}"] = df["Close"].rolling(p).mean()
    df["ENV_UPPER"] = df["MA20"] * 1.10
    df["ENV_LOWER"] = df["MA20"] * 0.90

    # 볼린저 밴드 (20, 2σ) & 밴드폭(스퀴즈 판별용)
    df["BB_MID"] = df["MA20"]
    bb_std = df["Close"].rolling(20).std(ddof=0)
    df["BB_UPPER"] = df["BB_MID"] + 2.0 * bb_std
    df["BB_LOWER"] = df["BB_MID"] - 2.0 * bb_std
    df["BB_WIDTH"] = (df["BB_UPPER"] - df["BB_LOWER"]) / df["BB_MID"].replace(0, np.nan)

    delta = df["Close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / (loss + 1e-9)
    df["RSI14"] = 100 - (100 / (1 + rs))

    # 일목균형표 (전환선 9, 기준선 26, 선행스팬 A/B 26일 선행)
    high_9 = df["High"].rolling(9).max()
    low_9 = df["Low"].rolling(9).min()
    df["Tenkan"] = (high_9 + low_9) / 2.0

    high_26 = df["High"].rolling(26).max()
    low_26 = df["Low"].rolling(26).min()
    df["Kijun"] = (high_26 + low_26) / 2.0

    high_52 = df["High"].rolling(52).max()
    low_52 = df["Low"].rolling(52).min()
    df["Senkou_A_raw"] = (df["Tenkan"] + df["Kijun"]) / 2.0
    df["Senkou_B_raw"] = (high_52 + low_52) / 2.0
    df["Senkou_A"] = df["Senkou_A_raw"].shift(26)
    df["Senkou_B"] = df["Senkou_B_raw"].shift(26)
    df["Cloud_Top"] = np.maximum(df["Senkou_A"], df["Senkou_B"])
    df["Cloud_Bottom"] = np.minimum(df["Senkou_A"], df["Senkou_B"])
    df["Chikou"] = df["Close"].shift(-26)
    return df


@st.cache_data(ttl=600)
def fetch_ohlcv(ticker: str, days: int = 120, interval: str = "1d") -> pd.DataFrame:
    """일봉(1d) 및 분봉(5m/15m) 데이터 수집 (이평선·일목균형표 계산 여유 기간 확보 후 슬라이싱)"""
    try:
        if interval in ("5m", "15m", "60m"):
            # 분봉 스캔: 5분봉 10일, 15분봉 30일, 60분봉 90일(MA240·일목균형표 계산 여유 확보)
            yf_period = {"5m": "10d", "15m": "30d", "60m": "90d"}[interval]
            df = yf.download(ticker, period=yf_period, interval=interval, progress=False, auto_adjust=False)
            if df is None or df.empty:
                return pd.DataFrame()
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
            df = df[df["Volume"] > 0].copy()
            if len(df) < 55:
                return pd.DataFrame()

            # 타임존 정규화 (국내 종목은 Asia/Seoul, 미국 종목은 America/New_York)
            if getattr(df.index, "tz", None) is not None:
                target_tz = "Asia/Seoul" if (ticker.endswith(".KS") or ticker.endswith(".KQ")) else "America/New_York"
                try:
                    df.index = df.index.tz_convert(target_tz).tz_localize(None)
                except Exception:
                    df.index = df.index.tz_localize(None)

            df = add_technical_indicators(df)
            bar_limit = min(len(df), max(days, 120))
            return df.tail(bar_limit).copy()

        end_dt = datetime.now() + timedelta(days=1)
        fetch_days = max(days + 270, 440)
        start_dt = end_dt - timedelta(days=int(fetch_days * 1.55))
        df = yf.download(ticker, start=start_dt, end=end_dt, progress=False, auto_adjust=False)
        if df is None or df.empty:
            return pd.DataFrame()
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
        df = df[df["Volume"] > 0].copy()  # 9장: 거래량 없는 비정상 캔들 제외

        if len(df) < 80:
            return pd.DataFrame()

        df = add_technical_indicators(df)
        return df.tail(days).copy()
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def fetch_short_info(ticker: str) -> dict:
    """15장: 미국 주식 공매도 지표(yfinance) 및 Fintel 링크 반환"""
    if ticker.endswith(".KS") or ticker.endswith(".KQ"):
        return {}
    clean_ticker = ticker.strip().upper()
    fintel_url = f"https://fintel.io/ss/us/{clean_ticker.lower()}"
    try:
        info = yf.Ticker(clean_ticker).info or {}
        short_pct = info.get("shortPercentOfFloat")
        short_ratio = info.get("shortRatio")
        shares_short = info.get("sharesShort")
        return {
            "short_pct": float(short_pct) * 100.0 if short_pct is not None else None,
            "short_ratio": float(short_ratio) if short_ratio is not None else None,
            "shares_short": int(shares_short) if shares_short is not None else None,
            "fintel_url": fintel_url,
        }
    except Exception:
        return {"short_pct": None, "short_ratio": None, "shares_short": None, "fintel_url": fintel_url}


@st.cache_data(ttl=3600)
def fetch_fundamental_metrics(ticker: str) -> dict:
    """yfinance 기반 ROE(자기자본이익률) 및 부채비율(Debt-to-Equity) 수집 (요약 info + 재무제표 fallback)"""
    clean_ticker = ticker.strip()
    roe_pct = None
    de_pct = None
    opm_pct = None
    pe_val = None
    pbr_val = None
    source_label = "미제공"

    try:
        t = yf.Ticker(clean_ticker)
        info = t.info or {}

        roe_raw = info.get("returnOnEquity")
        if roe_raw is not None and not np.isnan(float(roe_raw)):
            roe_pct = round(float(roe_raw) * 100.0, 2)
            source_label = "yfinance(요약)"

        de_raw = info.get("debtToEquity")
        if de_raw is not None and not np.isnan(float(de_raw)):
            # Yahoo Finance debtToEquity는 이미 % 단위(예: 45.2 -> 45.2%)로 제공됨
            de_pct = round(float(de_raw), 2)
            source_label = "yfinance(요약)"

        opm_raw = info.get("operatingMargins")
        if opm_raw is not None and not np.isnan(float(opm_raw)):
            opm_pct = round(float(opm_raw) * 100.0, 2)

        pe_raw = info.get("forwardPE") or info.get("trailingPE")
        if pe_raw is not None and not np.isnan(float(pe_raw)):
            pe_val = round(float(pe_raw), 2)

        pbr_raw = info.get("priceToBook")
        if pbr_raw is not None and not np.isnan(float(pbr_raw)):
            pbr_val = round(float(pbr_raw), 2)

        # 요약 info에 ROE 또는 부채비율이 누락된 경우 재무제표(대차대조표·손익계산서)에서 직접 산출
        if roe_pct is None or de_pct is None:
            bs = t.balance_sheet
            if bs is not None and not bs.empty:
                latest_bs = bs.iloc[:, 0]
                equity = None
                for eq_key in [
                    "Stockholders Equity",
                    "Total Stockholder Equity",
                    "Common Stock Equity",
                    "Total Equity Gross Minority Interest",
                ]:
                    if eq_key in latest_bs.index and pd.notna(latest_bs[eq_key]):
                        equity = float(latest_bs[eq_key])
                        break

                if equity is not None and equity > 0:
                    if de_pct is None:
                        for liab_key in [
                            "Total Liabilities Net Minority Interest",
                            "Total Liab",
                            "Total Debt",
                        ]:
                            if liab_key in latest_bs.index and pd.notna(latest_bs[liab_key]):
                                de_pct = round((float(latest_bs[liab_key]) / equity) * 100.0, 2)
                                source_label = "yfinance(재무제표)"
                                break

                    if roe_pct is None:
                        inc = t.financials
                        if inc is not None and not inc.empty:
                            latest_inc = inc.iloc[:, 0]
                            for ni_key in [
                                "Net Income",
                                "Net Income Common Stockholders",
                                "Net Income Continuous Operations",
                            ]:
                                if ni_key in latest_inc.index and pd.notna(latest_inc[ni_key]):
                                    roe_pct = round((float(latest_inc[ni_key]) / equity) * 100.0, 2)
                                    source_label = "yfinance(재무제표)"
                                    break
    except Exception:
        pass

    return {
        "roe_pct": roe_pct,
        "de_pct": de_pct,
        "opm_pct": opm_pct,
        "pe": pe_val,
        "pbr": pbr_val,
        "source": source_label,
    }


# ---------------------------------------------------------
# 토스증권 Open API 연동 엔진 (OAuth2 토큰 단일세션 관리 · 계좌/보유종목 조회 · 지지/익절선 자동 산출)
# ---------------------------------------------------------
TOSS_API_BASE_URL = "https://openapi.tossinvest.com"
TOSS_TOKEN_CACHE_FILE = ".toss_token_cache.json"

# 주요 코스닥 종목 코드 집합 (토스 API 응답에 시장 구분이 생략된 경우 .KQ 자동 매핑용)
KNOWN_KOSDAQ_CODES = {
    "437730", "094360", "059270", "050890", "277810", "108490", "348340", "388720",
    "090360", "090710", "160190", "389500", "058610", "059120", "030530", "119500",
    "413630", "290550", "056080", "319400", "270660", "117730", "160980", "079370",
    "466100", "455900", "196170", "247540", "028300", "058470", "257720", "033100",
    "032820", "083650", "141080", "298380", "000250", "214450", "145020", "214150",
    "328130", "087010", "403870", "036930", "240810", "039030", "089030", "031980",
    "140860", "399720", "394280", "067310", "357780",
    "053800", "263860", "060250", "035600", "060280", "098460", "338220", "226330", "042000",
}


def normalize_toss_ticker(raw_code: str, market_hint: str = "") -> tuple[str, bool]:
    """
    토스증권 종목코드를 yfinance 호환 티커로 변환:
    - 국내 6자리 숫자(또는 'A437730' 형태) -> '.KQ' 또는 '.KS'
    - 미국 영문 티커(또는 'NASD:RGTI' 형태) -> 'RGTI'
    Returns: (yf_ticker, is_korean)
    """
    code = str(raw_code or "").strip().upper()
    if ":" in code:
        prefix, code = code.split(":", 1)
        if not market_hint:
            market_hint = prefix

    if code.endswith(".KS") or code.endswith(".KQ"):
        return code, True

    digits = code[1:] if (code.startswith("A") and len(code) == 7 and code[1:].isdigit()) else code
    if len(digits) == 6 and digits.isdigit():
        m_upper = str(market_hint or "").upper()
        if "KOSDAQ" in m_upper or "KQ" in m_upper or "코스닥" in m_upper:
            return f"{digits}.KQ", True
        if "KOSPI" in m_upper or "KS" in m_upper or "코스피" in m_upper:
            return f"{digits}.KS", True
        suffix = ".KQ" if digits in KNOWN_KOSDAQ_CODES else ".KS"
        return f"{digits}{suffix}", True

    return code, False


def _load_cached_toss_token(client_id: str) -> str | None:
    """단일 세션 유지: 24시간 유효한 기존 토스 OAuth2 토큰이 남아 있으면 재사용"""
    key_hash = hashlib.sha256(client_id.encode("utf-8")).hexdigest()[:16]
    now_ts = time.time()

    mem_cache = st.session_state.get("toss_token_cache", {})
    if mem_cache.get("key_hash") == key_hash and mem_cache.get("expires_at", 0) > now_ts + 120:
        return mem_cache.get("access_token")

    if os.path.exists(TOSS_TOKEN_CACHE_FILE):
        try:
            with open(TOSS_TOKEN_CACHE_FILE, "r", encoding="utf-8") as f:
                disk_cache = json.load(f)
            if disk_cache.get("key_hash") == key_hash and disk_cache.get("expires_at", 0) > now_ts + 120:
                st.session_state["toss_token_cache"] = disk_cache
                return disk_cache.get("access_token")
        except Exception:
            pass
    return None


def _save_cached_toss_token(client_id: str, access_token: str, expires_in: int = 86400) -> None:
    key_hash = hashlib.sha256(client_id.encode("utf-8")).hexdigest()[:16]
    entry = {
        "key_hash": key_hash,
        "access_token": access_token,
        "expires_at": time.time() + max(600, int(expires_in) - 300),
        "issued_at_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    st.session_state["toss_token_cache"] = entry
    try:
        with open(TOSS_TOKEN_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_toss_access_token(client_id: str, client_secret: str, force_refresh: bool = False) -> tuple[str | None, str]:
    """토스증권 Open API OAuth2 액세스 토큰 발급 (단일 세션 재사용 우선)"""
    cid = (client_id or "").strip()
    csec = (client_secret or "").strip()
    if not cid or not csec:
        return None, "Client ID와 Client Secret을 모두 입력해 주세요."

    if not force_refresh:
        cached = _load_cached_toss_token(cid)
        if cached:
            return cached, "기존 유효 토큰(24시간 세션) 재사용"

    url = f"{TOSS_API_BASE_URL}/oauth2/token"
    payload = {
        "grant_type": "client_credentials",
        "client_id": cid,
        "client_secret": csec,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 403:
            return None, "403 Forbidden: 토스증권 WTS [설정 → Open API → 허용 IP]에 현재 PC의 공인 IP가 등록되어 있는지 확인하세요."
        if resp.status_code != 200:
            resp = requests.post(url, data=payload, timeout=10)
        if resp.status_code != 200:
            return None, f"토큰 발급 실패 (HTTP {resp.status_code}): {resp.text[:180]}"

        data = resp.json()
        token = data.get("access_token") or (data.get("data") or {}).get("access_token")
        expires_in = data.get("expires_in") or (data.get("data") or {}).get("expires_in") or 86400
        if not token:
            return None, f"응답에 access_token이 없습니다: {str(data)[:180]}"

        _save_cached_toss_token(cid, token, int(expires_in))
        return token, "신규 OAuth2 토큰 발급 완료 (24시간 유효)"
    except requests.exceptions.RequestException as e:
        return None, f"토스증권 API 서버 연결 오류: {e}"


def fetch_toss_accounts(access_token: str) -> tuple[list[dict], str]:
    """토스증권 계좌 목록 및 정수형 accountSeq 조회"""
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"{TOSS_API_BASE_URL}/api/v1/accounts"
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code != 200:
            return [], f"계좌 조회 실패 (HTTP {resp.status_code}): {resp.text[:180]}"
        body = resp.json()
        raw_list = body if isinstance(body, list) else (body.get("accounts") or body.get("data") or [])
        if isinstance(raw_list, dict):
            raw_list = raw_list.get("accounts") or raw_list.get("list") or []

        accounts = []
        for idx, item in enumerate(raw_list):
            seq = item.get("accountSeq") or item.get("seq") or item.get("id")
            acc_no = str(item.get("accountNo") or item.get("accountNumber") or f"계좌-{idx+1}")
            acc_name = str(item.get("accountName") or item.get("nickname") or "토스증권 종합계좌")
            if seq is not None:
                accounts.append({
                    "accountSeq": int(seq),
                    "accountNo": acc_no,
                    "label": f"{acc_name} ({acc_no} · seq:{seq})",
                })
        if not accounts:
            return [], "조회된 계좌가 없습니다."
        return accounts, "계좌 목록 조회 성공"
    except Exception as e:
        return [], f"계좌 조회 중 예외 발생: {e}"


def parse_toss_balance_payload(body: dict | list) -> tuple[list[dict], dict]:
    """
    토스증권 잔고/보유종목 응답 JSON을 표준화된 보유종목 리스트와 예수금 딕셔너리로 파싱
    (문자열 수치 -> float 변환, 국내/해외 통합 처리)
    """
    if isinstance(body, list):
        raw_positions = body
        summary_obj = {}
    elif isinstance(body, dict):
        data_node = body.get("data") if isinstance(body.get("data"), dict) else body
        raw_positions = (
            data_node.get("positions")
            or data_node.get("holdings")
            or data_node.get("stocks")
            or data_node.get("items")
            or body.get("positions")
            or body.get("holdings")
            or []
        )
        summary_obj = data_node
    else:
        return [], {"krw_cash": 0.0, "usd_cash": 0.0}

    def _to_float(val, default=0.0) -> float:
        if val is None or val == "":
            return default
        try:
            return float(str(val).replace(",", "").strip())
        except Exception:
            return default

    krw_cash = _to_float(
        summary_obj.get("krwOrderableAmount")
        or summary_obj.get("orderableCashKrw")
        or summary_obj.get("krwCash")
        or summary_obj.get("depositKrw")
    )
    usd_cash = _to_float(
        summary_obj.get("usdOrderableAmount")
        or summary_obj.get("orderableCashUsd")
        or summary_obj.get("usdCash")
        or summary_obj.get("depositUsd")
    )

    holdings = []
    for p in raw_positions:
        raw_code = str(
            p.get("ticker")
            or p.get("symbol")
            or p.get("stockCode")
            or p.get("isuCd")
            or ""
        ).strip()
        name = str(
            p.get("stockName")
            or p.get("name")
            or p.get("isuNm")
            or raw_code
        ).strip()
        market_hint = str(p.get("market") or p.get("exchange") or p.get("currency") or "")
        yf_ticker, is_kr = normalize_toss_ticker(raw_code, market_hint=market_hint)
        if not yf_ticker:
            continue

        qty = _to_float(p.get("holdingQty") or p.get("qty") or p.get("quantity") or p.get("balanceQty"))
        avg_price = _to_float(p.get("avgPrice") or p.get("averagePrice") or p.get("purchasePrice") or p.get("buyPrice"))
        cur_price = _to_float(p.get("currentPrice") or p.get("nowPrice") or p.get("closePrice") or p.get("evalPrice"))
        if qty <= 0:
            continue

        holdings.append({
            "name": name,
            "ticker": yf_ticker,
            "is_kr": is_kr,
            "currency": "KRW" if is_kr else "USD",
            "qty": qty,
            "avg_price": avg_price,
            "api_cur_price": cur_price,
        })

    return holdings, {"krw_cash": krw_cash, "usd_cash": usd_cash}


def fetch_toss_portfolio(access_token: str, account_seq: int) -> tuple[list[dict], dict, str]:
    """토스증권 Open API에서 국내·미국 보유종목(수량·평단) 및 예수금 조회"""
    headers = {
        "Authorization": f"Bearer {access_token}",
        "X-Tossinvest-Account": str(int(account_seq)),
    }
    candidate_endpoints = [
        f"{TOSS_API_BASE_URL}/api/v1/accounts/balances",
        f"{TOSS_API_BASE_URL}/api/v1/accounts/holdings",
        f"{TOSS_API_BASE_URL}/api/v1/trading/balance",
    ]
    all_holdings = {}
    cash_info = {"krw_cash": 0.0, "usd_cash": 0.0}
    last_err = ""

    for ep in candidate_endpoints:
        try:
            resp = requests.get(ep, headers=headers, timeout=10)
            if resp.status_code == 200:
                h_list, c_dict = parse_toss_balance_payload(resp.json())
                if c_dict.get("krw_cash", 0.0) > 0:
                    cash_info["krw_cash"] = c_dict["krw_cash"]
                if c_dict.get("usd_cash", 0.0) > 0:
                    cash_info["usd_cash"] = c_dict["usd_cash"]
                for h in h_list:
                    all_holdings[h["ticker"]] = h
                if all_holdings:
                    break
            else:
                last_err = f"HTTP {resp.status_code}: {resp.text[:140]}"
        except Exception as e:
            last_err = str(e)

    if not all_holdings:
        return [], cash_info, f"보유종목 조회 결과 없음 ({last_err})"

    return list(all_holdings.values()), cash_info, f"보유종목 {len(all_holdings)}개 동기화 완료"


def get_sample_toss_holdings() -> tuple[list[dict], dict]:
    """API 키 등록 전 즉시 테스트할 수 있는 기본 보유종목 프리셋 (삼현 · 칩스앤미디어 · 리게티)"""
    sample_list = [
        {
            "name": "삼현",
            "ticker": "437730.KQ",
            "is_kr": True,
            "currency": "KRW",
            "qty": 50.0,
            "avg_price": 47357.0,
            "api_cur_price": 61500.0,
        },
        {
            "name": "칩스앤미디어",
            "ticker": "094360.KQ",
            "is_kr": True,
            "currency": "KRW",
            "qty": 300.0,
            "avg_price": 14137.0,
            "api_cur_price": 11000.0,
        },
        {
            "name": "리게티 컴퓨팅",
            "ticker": "RGTI",
            "is_kr": False,
            "currency": "USD",
            "qty": 250.0,
            "avg_price": 14.81,
            "api_cur_price": 10.67,
        },
    ]
    return sample_list, {"krw_cash": 3500000.0, "usd_cash": 1200.0}


# ---------------------------------------------------------
# 반자동 실행형 주문 엔진 (국내주식 전용 · 일일 100,000원 상한 · Dry-Run 기본 ON · OCO/SINGLE/OTO)
# ---------------------------------------------------------
TOSS_ORDER_JOURNAL_FILE = ".toss_order_journal.json"
DEFAULT_DAILY_BUY_LIMIT_KRW = 100000
DEFAULT_SINGLE_BUY_LIMIT_KRW = 100000
DEFAULT_DAILY_MAX_ORDERS = 5
DEFAULT_ORDER_COOLDOWN_SEC = 30
HIGH_VALUE_ORDER_THRESHOLD_KRW = 100_000_000  # 1억 원 이상 confirmHighValueOrder 필요

# 토스증권 Open API 엔드포인트 집중 관리 (공식 개발자 포털 스펙 변경 시 여기만 수정)
TOSS_API_ENDPOINTS = {
    "orders": f"{TOSS_API_BASE_URL}/api/v1/orders",
    "order_detail": f"{TOSS_API_BASE_URL}/api/v1/orders/{{order_id}}",
    "conditional_orders": f"{TOSS_API_BASE_URL}/api/v1/conditional-orders",
    "conditional_detail": f"{TOSS_API_BASE_URL}/api/v1/conditional-orders/{{cond_id}}",
}

# 초당 호출 한도 안전 대기 간격 (초) — 장 초반(09:00~09:10) ORDER_INFO 초당 3회 기준 반영
TOSS_RATE_LIMIT_INTERVALS = {
    "ORDER": 0.15,
    "ORDER_INFO": 0.38,
    "CONDITIONAL_ORDER": 0.25,
    "ACCOUNT": 1.05,
}


def _throttle_toss_call(bucket: str) -> None:
    """호출 한도(Rate Limit) 초과(429) 방지를 위한 버킷별 최소 간격 대기"""
    min_gap = TOSS_RATE_LIMIT_INTERVALS.get(bucket, 0.25)
    ts_map = st.session_state.setdefault("_toss_last_call_ts", {})
    now_m = time.monotonic()
    prev_m = ts_map.get(bucket, 0.0)
    wait_sec = min_gap - (now_m - prev_m)
    if wait_sec > 0:
        time.sleep(wait_sec)
    ts_map[bucket] = time.monotonic()


def is_domestic_kr_ticker(yf_ticker: str) -> bool:
    """국내주식(.KS / .KQ 또는 6자리 코드) 여부 엄격 판정"""
    t = str(yf_ticker or "").strip().upper()
    if t.endswith(".KS") or t.endswith(".KQ"):
        return True
    digits = t[1:] if (t.startswith("A") and len(t) == 7 and t[1:].isdigit()) else t
    return len(digits) == 6 and digits.isdigit()


def to_kr_symbol_code(yf_ticker: str) -> str:
    """yfinance 국내 티커(예: '437730.KQ')를 6자리 종목코드('437730')로 변환"""
    t = str(yf_ticker or "").strip().upper()
    if t.endswith(".KS") or t.endswith(".KQ"):
        return t.split(".", 1)[0]
    if t.startswith("A") and len(t) == 7 and t[1:].isdigit():
        return t[1:]
    return t


def get_krx_tick_size(price: float) -> int:
    """KRX 유가증권·코스닥 공통 호가 단위(2023년 개편 이후 현행 기준)"""
    p = max(0.0, float(price))
    if p < 2000:
        return 1
    if p < 5000:
        return 5
    if p < 20000:
        return 10
    if p < 50000:
        return 50
    if p < 200000:
        return 100
    if p < 500000:
        return 500
    return 1000


def round_krx_tick(price: float, direction: str = "nearest") -> int:
    """가격을 유효 KRX 호가 단위로 보정 (direction: 'nearest' | 'down' | 'up')"""
    p = max(1.0, float(price))
    tick = get_krx_tick_size(p)
    if direction == "down":
        return max(tick, int(math.floor(p / tick) * tick))
    if direction == "up":
        return max(tick, int(math.ceil(p / tick) * tick))
    return max(tick, int(round(p / tick) * tick))


def _load_order_journal() -> dict:
    """로컬 주문 감사 로그(.toss_order_journal.json) 로드"""
    if os.path.exists(TOSS_ORDER_JOURNAL_FILE):
        try:
            with open(TOSS_ORDER_JOURNAL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("entries"), list):
                return data
        except Exception:
            pass
    return {"entries": [], "kill_switch": False}


def _save_order_journal(journal: dict) -> None:
    """로컬 주문 감사 로그 저장 (임시 파일 기록 후 교체)"""
    tmp_path = f"{TOSS_ORDER_JOURNAL_FILE}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(journal, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, TOSS_ORDER_JOURNAL_FILE)
    except Exception:
        try:
            with open(TOSS_ORDER_JOURNAL_FILE, "w", encoding="utf-8") as f:
                json.dump(journal, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


def _append_order_log(entry: dict) -> None:
    journal = _load_order_journal()
    journal["entries"].insert(0, entry)
    journal["entries"] = journal["entries"][:500]
    _save_order_journal(journal)
    st.session_state["toss_order_journal_rev"] = st.session_state.get("toss_order_journal_rev", 0) + 1


def clear_dry_run_logs_today(date_str: str | None = None) -> int:
    """DRY_RUN 가상 주문 로그만 안전하게 삭제 (LIVE 실계좌 로그는 보존)"""
    target_d = date_str or datetime.now().strftime("%Y-%m-%d")
    journal = _load_order_journal()
    before = len(journal["entries"])
    journal["entries"] = [
        e for e in journal["entries"]
        if not (e.get("mode") == "DRY_RUN" and e.get("date") == target_d)
    ]
    removed = before - len(journal["entries"])
    _save_order_journal(journal)
    st.session_state["toss_order_journal_rev"] = st.session_state.get("toss_order_journal_rev", 0) + 1
    return removed


def compute_daily_usage(mode: str, date_str: str | None = None) -> dict:
    """
    금일(KST YYYY-MM-DD) 기준 모드별(DRY_RUN / LIVE) 주문 누적 사용량 집계
    - 차단/실패(BLOCKED, FAILED) 및 취소(CANCELLED) 건은 금액 한도에서 제외
    """
    target_d = date_str or datetime.now().strftime("%Y-%m-%d")
    journal = _load_order_journal()
    buy_krw = 0
    sell_krw = 0
    order_count = 0
    last_symbol_ts: dict[str, float] = {}

    counted_statuses = {"DRY_RUN_LOGGED", "SUBMITTED", "FILLED", "PARTIAL_FILLED", "CONDITIONAL_REGISTERED"}
    for e in journal["entries"]:
        if e.get("date") != target_d or e.get("mode") != mode:
            continue
        st_code = e.get("status", "")
        if st_code not in counted_statuses:
            continue
        action = e.get("side", "")
        amt = int(round(float(e.get("order_amount_krw", 0))))
        if action == "BUY":
            buy_krw += amt
        elif action == "SELL":
            sell_krw += amt
        if e.get("record_type", "ORDER") == "ORDER":
            order_count += 1
        sym = str(e.get("symbol", ""))
        ts = float(e.get("timestamp", 0.0) or 0.0)
        if sym and ts > last_symbol_ts.get(sym, 0.0):
            last_symbol_ts[sym] = ts

    return {
        "date": target_d,
        "mode": mode,
        "buy_krw": buy_krw,
        "sell_krw": sell_krw,
        "total_krw": buy_krw + sell_krw,
        "order_count": order_count,
        "last_symbol_ts": last_symbol_ts,
    }


def generate_client_order_id(symbol: str, side: str) -> str:
    """중복 주문 방지용 고유 clientOrderId(멱등성 키) 생성"""
    ts_part = datetime.now().strftime("%Y%m%d%H%M%S")
    rand_part = uuid.uuid4().hex[:8]
    return f"v21-{to_kr_symbol_code(symbol)}-{side[0]}-{ts_part}-{rand_part}"


def validate_order_safety(
    yf_ticker: str,
    side: str,
    order_type: str,
    quantity: int,
    price_krw: float,
    mode: str,
    daily_buy_limit_krw: int = DEFAULT_DAILY_BUY_LIMIT_KRW,
    single_buy_limit_krw: int = DEFAULT_SINGLE_BUY_LIMIT_KRW,
    max_daily_orders: int = DEFAULT_DAILY_MAX_ORDERS,
    cooldown_sec: int = DEFAULT_ORDER_COOLDOWN_SEC,
    apply_limit_to_sell: bool = False,
    kill_switch: bool = False,
    held_qty: float | None = None,
    krw_cash: float | None = None,
    confirm_live: bool = False,
) -> tuple[bool, list[str], dict]:
    """
    실제/가상 주문 전송 전 다중 안전장치 검증:
    1) 비상 정지(Kill Switch) 2) 국내시장(.KS/.KQ) 전용 3) 실계좌 확인 체크
    4) 수량·단가 양수 및 호가단위 확인 5) 1회·일일 10만 원 상한 6) 일일 횟수 상한
    7) 동일 종목 쿨다운 8) 예수금·보유수량 초과 방지
    """
    reasons = []
    symbol = to_kr_symbol_code(yf_ticker)
    qty = int(quantity)
    rounded_price = round_krx_tick(price_krw, "nearest") if price_krw > 0 else 0
    order_amt = int(qty * rounded_price)
    usage = compute_daily_usage(mode=mode)

    if kill_switch:
        reasons.append("🚨 비상 정지(Kill Switch)가 활성화되어 모든 주문이 차단되었습니다.")

    if not is_domestic_kr_ticker(yf_ticker):
        reasons.append(f"국내시장 전용 설정: 해외 티커({yf_ticker})는 반자동 주문이 차단됩니다.")

    if mode == "LIVE" and not confirm_live:
        reasons.append("실계좌(LIVE) 주문 전송 확인 체크박스가 해제되어 있습니다.")

    if qty <= 0:
        reasons.append("주문 수량은 1주 이상이어야 합니다.")

    if rounded_price <= 0:
        reasons.append("유효한 기준/지정 단가(0원 초과)가 필요합니다.")

    if usage["order_count"] >= max_daily_orders:
        reasons.append(f"일일 최대 주문 횟수 상한({max_daily_orders}회)을 초과했습니다 (현재 {usage['order_count']}회).")

    check_amount_limit = (side == "BUY") or apply_limit_to_sell
    if check_amount_limit:
        used_base = usage["buy_krw"] if side == "BUY" else usage["total_krw"]
        remaining = max(0, int(daily_buy_limit_krw) - used_base)
        if order_amt > int(single_buy_limit_krw):
            reasons.append(
                f"1회 주문 금액 상한 초과: 주문 예정 {order_amt:,}원 > 1회 상한 {int(single_buy_limit_krw):,}원"
            )
        if order_amt > remaining:
            reasons.append(
                f"일일 한도 초과: 주문 예정 {order_amt:,}원 > 금일 잔여 한도 {remaining:,}원 "
                f"(상한 {int(daily_buy_limit_krw):,}원 · 기사용 {used_base:,}원)"
            )
    else:
        remaining = max(0, int(daily_buy_limit_krw) - usage["buy_krw"])

    if side == "BUY" and mode == "LIVE" and krw_cash is not None and krw_cash > 0 and order_amt > krw_cash:
        reasons.append(f"원화 주문가능 예수금 부족: 주문 예정 {order_amt:,}원 > 예수금 {krw_cash:,.0f}원")

    if side == "SELL" and held_qty is not None and held_qty >= 0 and qty > int(held_qty):
        reasons.append(f"보유 수량 초과 매도 차단: 주문 {qty}주 > 보유 {int(held_qty)}주")

    last_ts = usage["last_symbol_ts"].get(symbol, 0.0)
    if last_ts > 0 and cooldown_sec > 0:
        elapsed = time.time() - last_ts
        if elapsed < cooldown_sec:
            reasons.append(
                f"동일 종목({symbol}) 주문 쿨다운 중: {int(math.ceil(cooldown_sec - elapsed))}초 후 재시도 가능"
            )

    meta = {
        "symbol": symbol,
        "qty": qty,
        "price_krw": rounded_price,
        "order_amount_krw": order_amt,
        "used_buy_krw": usage["buy_krw"],
        "remaining_buy_krw": remaining,
        "order_count": usage["order_count"],
        "high_value_confirm_required": order_amt >= HIGH_VALUE_ORDER_THRESHOLD_KRW,
    }
    return len(reasons) == 0, reasons, meta


def build_toss_order_payload(
    yf_ticker: str,
    side: str,
    order_type: str,
    quantity: int,
    price_krw: int,
    client_order_id: str,
) -> dict:
    """토스증권 Open API 주문 생성(POST /api/v1/orders) 요청 페이로드 조립"""
    symbol = to_kr_symbol_code(yf_ticker)
    payload = {
        "symbol": symbol,
        "side": side.upper(),
        "orderType": order_type.upper(),
        "quantity": str(int(quantity)),
        "clientOrderId": client_order_id,
    }
    if order_type.upper() == "LIMIT":
        payload["price"] = str(round_krx_tick(price_krw, "nearest"))
    if int(quantity) * int(round_krx_tick(price_krw, "nearest")) >= HIGH_VALUE_ORDER_THRESHOLD_KRW:
        payload["confirmHighValueOrder"] = True
    return payload


def build_toss_conditional_payload(
    yf_ticker: str,
    cond_type: str,
    side: str,
    quantity: int,
    take_profit_price: int | None = None,
    stop_loss_price: int | None = None,
    single_trigger_price: int | None = None,
    client_order_id: str | None = None,
) -> dict:
    """
    토스증권 서버 감시 조건주문(SINGLE / OCO / OTO) 요청 페이로드 초안 조립
    ※ 실제 포털 문서의 세부 키 이름이 다를 경우 고급 JSON 편집기에서 조정 가능
    """
    symbol = to_kr_symbol_code(yf_ticker)
    cid = client_order_id or generate_client_order_id(yf_ticker, side)
    ct = cond_type.upper()
    legs = []
    if ct == "OCO":
        if take_profit_price and take_profit_price > 0:
            legs.append({
                "role": "TAKE_PROFIT",
                "side": side.upper(),
                "orderType": "LIMIT",
                "triggerPrice": str(round_krx_tick(take_profit_price, "nearest")),
                "price": str(round_krx_tick(take_profit_price, "down")),
                "quantity": str(int(quantity)),
            })
        if stop_loss_price and stop_loss_price > 0:
            legs.append({
                "role": "STOP_LOSS",
                "side": side.upper(),
                "orderType": "MARKET",
                "triggerPrice": str(round_krx_tick(stop_loss_price, "down")),
                "quantity": str(int(quantity)),
            })
    elif ct == "OTO":
        if stop_loss_price and stop_loss_price > 0:
            legs.append({
                "role": "STOP_LOSS",
                "side": "SELL",
                "orderType": "MARKET",
                "triggerPrice": str(round_krx_tick(stop_loss_price, "down")),
                "quantity": str(int(quantity)),
            })
        if take_profit_price and take_profit_price > 0:
            legs.append({
                "role": "TAKE_PROFIT",
                "side": "SELL",
                "orderType": "LIMIT",
                "triggerPrice": str(round_krx_tick(take_profit_price, "nearest")),
                "price": str(round_krx_tick(take_profit_price, "down")),
                "quantity": str(int(quantity)),
            })
    else:  # SINGLE
        trig = single_trigger_price or stop_loss_price or take_profit_price or 0
        legs.append({
            "role": "SINGLE",
            "side": side.upper(),
            "orderType": "LIMIT",
            "triggerPrice": str(round_krx_tick(trig, "nearest")),
            "price": str(round_krx_tick(trig, "nearest")),
            "quantity": str(int(quantity)),
        })

    return {
        "symbol": symbol,
        "conditionType": ct,
        "clientOrderId": cid,
        "orders": legs,
    }


def _toss_headers(access_token: str, account_seq: int) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
        "X-Tossinvest-Account": str(int(account_seq)),
        "Content-Type": "application/json",
    }


def fetch_toss_open_orders(access_token: str, account_seq: int, symbol: str | None = None) -> tuple[list[dict], str]:
    """미체결 주문 조회 (국내 반대 주문 409 사전 차단용)"""
    _throttle_toss_call("ORDER_INFO")
    params = {"status": "OPEN"}
    if symbol:
        params["symbol"] = to_kr_symbol_code(symbol)
    try:
        resp = requests.get(
            TOSS_API_ENDPOINTS["orders"],
            headers=_toss_headers(access_token, account_seq),
            params=params,
            timeout=10,
        )
        if resp.status_code == 401:
            return [], "401 Unauthorized (token-revoked 또는 만료): 단일 세션 토큰 상태를 확인하세요."
        if resp.status_code != 200:
            return [], f"미체결 조회 실패 (HTTP {resp.status_code}): {resp.text[:160]}"
        body = resp.json()
        items = body if isinstance(body, list) else (
            body.get("orders")
            or (body.get("data") or {}).get("orders") if isinstance(body.get("data"), dict) else body.get("data")
        )
        if not isinstance(items, list):
            items = []
        return items, f"미체결 {len(items)}건 조회 완료"
    except Exception as e:
        return [], f"미체결 조회 오류: {e}"


def find_opposite_open_orders(open_orders: list[dict], symbol: str, target_side: str) -> list[dict]:
    """동일 국내 종목에 반대 방향 미체결 주문이 있는지 탐지 (409 에러 예방)"""
    sym_code = to_kr_symbol_code(symbol)
    opp_side = "SELL" if target_side.upper() == "BUY" else "BUY"
    matched = []
    for o in open_orders or []:
        o_sym = to_kr_symbol_code(o.get("symbol") or o.get("stockCode") or "")
        o_side = str(o.get("side") or "").upper()
        o_stat = str(o.get("status") or "OPEN").upper()
        if o_sym == sym_code and o_side == opp_side and o_stat in {"OPEN", "NEW", "PENDING", "ACCEPTED", "PARTIAL_FILLED"}:
            matched.append(o)
    return matched


def cancel_toss_order(access_token: str, account_seq: int, order_id: str) -> tuple[bool, str]:
    """미체결 주문 취소"""
    _throttle_toss_call("ORDER")
    url = TOSS_API_ENDPOINTS["order_detail"].format(order_id=order_id)
    try:
        resp = requests.delete(url, headers=_toss_headers(access_token, account_seq), timeout=10)
        if resp.status_code in (200, 204):
            return True, f"주문({order_id}) 취소 완료"
        return False, f"취소 실패 (HTTP {resp.status_code}): {resp.text[:160]}"
    except Exception as e:
        return False, f"취소 요청 오류: {e}"


def submit_toss_order(access_token: str, account_seq: int, payload: dict) -> tuple[bool, dict, str]:
    """주문 생성 (접수 응답과 실제 체결은 별도로 poll_order_fill에서 확인)"""
    _throttle_toss_call("ORDER")
    try:
        resp = requests.post(
            TOSS_API_ENDPOINTS["orders"],
            headers=_toss_headers(access_token, account_seq),
            json=payload,
            timeout=10,
        )
        if resp.status_code == 401:
            return False, {}, "401 token-revoked/만료: 다른 프로세스에서 토큰이 재발급되었는지 확인하세요."
        if resp.status_code == 409:
            return False, {}, f"409 Conflict: 국내주식 동일 종목 반대 미체결 주문 존재 가능 — {resp.text[:160]}"
        if resp.status_code == 422:
            return False, {}, f"422 거부(예수금/단가/한도 확인): {resp.text[:180]}"
        if resp.status_code == 429:
            return False, {}, "429 Rate Limit 초과: 잠시 후 다시 시도하세요."
        if resp.status_code not in (200, 201):
            return False, {}, f"주문 접수 실패 (HTTP {resp.status_code}): {resp.text[:180]}"
        body = resp.json() if resp.text else {}
        data = body.get("data") if isinstance(body.get("data"), dict) else body
        return True, data, "주문 접수 완료 (체결 확인 대기)"
    except Exception as e:
        return False, {}, f"주문 전송 예외: {e}"


def poll_toss_order_fill(
    access_token: str,
    account_seq: int,
    order_id: str,
    max_polls: int = 8,
    poll_interval: float = 0.6,
) -> tuple[str, int, dict, str]:
    """
    접수 ≠ 체결 처리:
    GET /api/v1/orders/{orderId} 를 주기적 조회하여 status=FILLED 및 체결 수량 확인
    """
    url = TOSS_API_ENDPOINTS["order_detail"].format(order_id=order_id)
    last_status = "SUBMITTED"
    filled_qty = 0
    last_body: dict = {}
    for _ in range(max_polls):
        _throttle_toss_call("ORDER_INFO")
        try:
            resp = requests.get(url, headers=_toss_headers(access_token, account_seq), timeout=10)
            if resp.status_code == 200:
                raw = resp.json()
                last_body = raw.get("data") if isinstance(raw.get("data"), dict) else raw
                last_status = str(last_body.get("status") or "SUBMITTED").upper()
                f_raw = last_body.get("filledQuantity") or last_body.get("filledQty") or last_body.get("execQty") or 0
                try:
                    filled_qty = int(float(str(f_raw).replace(",", "")))
                except Exception:
                    filled_qty = 0
                if last_status == "FILLED":
                    return "FILLED", filled_qty, last_body, f"전량 체결 확인 ({filled_qty}주)"
                if last_status in {"CANCELLED", "REJECTED", "EXPIRED"}:
                    return last_status, filled_qty, last_body, f"주문 종료 상태: {last_status}"
        except Exception as e:
            return last_status, filled_qty, last_body, f"체결 조회 예외: {e}"
        time.sleep(max(0.35, poll_interval))
    return last_status, filled_qty, last_body, f"대기 시간 내 미체결(현재 상태: {last_status}, 체결 {filled_qty}주)"


def submit_toss_conditional_order(access_token: str, account_seq: int, payload: dict) -> tuple[bool, dict, str]:
    """서버 감시 조건주문(SINGLE / OCO / OTO) 등록"""
    _throttle_toss_call("CONDITIONAL_ORDER")
    try:
        resp = requests.post(
            TOSS_API_ENDPOINTS["conditional_orders"],
            headers=_toss_headers(access_token, account_seq),
            json=payload,
            timeout=10,
        )
        if resp.status_code == 409:
            return False, {}, f"409 충돌: 해당 종목에 이미 OCO 조건주문이 등록되어 있을 수 있습니다(종목당 1개 제한) — {resp.text[:160]}"
        if resp.status_code not in (200, 201):
            return False, {}, f"조건주문 등록 실패 (HTTP {resp.status_code}): {resp.text[:180]}"
        body = resp.json() if resp.text else {}
        data = body.get("data") if isinstance(body.get("data"), dict) else body
        return True, data, f"{payload.get('conditionType', 'COND')} 조건주문 등록 완료"
    except Exception as e:
        return False, {}, f"조건주문 등록 예외: {e}"


def fetch_toss_conditional_orders(access_token: str, account_seq: int) -> tuple[list[dict], str]:
    """등록된 조건주문 목록 조회"""
    _throttle_toss_call("CONDITIONAL_ORDER")
    try:
        resp = requests.get(
            TOSS_API_ENDPOINTS["conditional_orders"],
            headers=_toss_headers(access_token, account_seq),
            timeout=10,
        )
        if resp.status_code != 200:
            return [], f"조건주문 조회 실패 (HTTP {resp.status_code}): {resp.text[:160]}"
        body = resp.json()
        items = body if isinstance(body, list) else (
            body.get("conditionalOrders")
            or ((body.get("data") or {}).get("conditionalOrders") if isinstance(body.get("data"), dict) else body.get("data"))
        )
        if not isinstance(items, list):
            items = []
        return items, f"조건주문 {len(items)}건 조회 완료"
    except Exception as e:
        return [], f"조건주문 조회 오류: {e}"


def cancel_toss_conditional_order(access_token: str, account_seq: int, cond_id: str) -> tuple[bool, str]:
    """등록된 조건주문 취소"""
    _throttle_toss_call("CONDITIONAL_ORDER")
    url = TOSS_API_ENDPOINTS["conditional_detail"].format(cond_id=cond_id)
    try:
        resp = requests.delete(url, headers=_toss_headers(access_token, account_seq), timeout=10)
        if resp.status_code in (200, 204):
            return True, f"조건주문({cond_id}) 취소 완료"
        return False, f"조건주문 취소 실패 (HTTP {resp.status_code}): {resp.text[:160]}"
    except Exception as e:
        return False, f"조건주문 취소 오류: {e}"


def render_semi_auto_order_panel(
    panel_key: str,
    stock_name: str,
    yf_ticker: str,
    default_side: str,
    default_entry_price: float,
    default_stop_price: float,
    default_tp1_price: float,
    default_tp2_price: float,
    signal_label: str,
    held_qty: float | None,
    toss_client_id: str,
    safety_cfg: dict,
    strict_elliott_w4: bool = True,
) -> None:
    """
    국내주식 전용 반자동 원클릭 주문 + OCO/SINGLE 조건주문 패널 (v21)
    - 기본 DRY_RUN=True (실계좌 전송 전 가상 검증)
    - 일일 매수 상한 100,000원 및 1회 상한·횟수·쿨다운·반대 미체결(409) 방어 내장
    """
    st.markdown(f"#### 🛡️ 반자동 주문 실행 — **{stock_name}** (`{yf_ticker}` · `{signal_label}`)")

    if not is_domestic_kr_ticker(yf_ticker):
        st.info("🌐 현재 반자동 주문 설정은 **국내시장(.KS / .KQ) 전용**입니다. 해외 종목은 차트 분석·시세 점검만 지원됩니다.")
        return

    mode = "DRY_RUN" if safety_cfg["dry_run"] else "LIVE"
    usage = compute_daily_usage(mode=mode)
    daily_lim = int(safety_cfg["daily_buy_limit_krw"])
    single_lim = int(safety_cfg["single_buy_limit_krw"])
    rem_lim = max(0, daily_lim - usage["buy_krw"])
    symbol = to_kr_symbol_code(yf_ticker)

    # 현재 모드 및 잔여 한도 배지 표시
    badge_col1, badge_col2, badge_col3, badge_col4 = st.columns(4)
    badge_col1.metric("실행 모드", "🧪 가상(DRY-RUN)" if safety_cfg["dry_run"] else "🔴 실계좌(LIVE)")
    badge_col2.metric("금일 누적 매수", f"{usage['buy_krw']:,}원", f"상한 {daily_lim:,}원")
    badge_col3.metric("금일 잔여 매수 한도", f"{rem_lim:,}원")
    badge_col4.metric("금일 주문 횟수", f"{usage['order_count']} / {safety_cfg['max_daily_orders']}회")

    if safety_cfg["kill_switch"]:
        st.error("🚨 **비상 정지(Kill Switch) 작동 중** — 사이드바에서 해제하기 전까지 모든 주문 버튼이 차단됩니다.")

    oc1, oc2, oc3, oc4 = st.columns([1.0, 1.0, 1.1, 1.1])
    side_choice = oc1.radio(
        "주문 방향",
        ["BUY", "SELL"],
        index=0 if default_side == "BUY" else 1,
        format_func=lambda x: "매수 (BUY)" if x == "BUY" else "매도 (SELL)",
        horizontal=True,
        key=f"ord_side_{panel_key}",
    )
    order_type = oc2.selectbox(
        "주문 유형",
        ["LIMIT", "MARKET"],
        format_func=lambda x: "지정가 (LIMIT)" if x == "LIMIT" else "시장가 (MARKET)",
        key=f"ord_type_{panel_key}",
    )
    tick_entry = round_krx_tick(max(100.0, default_entry_price), "nearest")
    limit_price = oc3.number_input(
        f"기준/지정 단가 (호가단위 {get_krx_tick_size(tick_entry):,}원)",
        min_value=1,
        max_value=5000000,
        value=int(tick_entry),
        step=get_krx_tick_size(tick_entry),
        key=f"ord_price_{panel_key}",
    )
    aligned_price = round_krx_tick(limit_price, "nearest")

    # 추천 주문 수량 (매수 시 일일 잔여 한도·1회 상한 이내 자동 계산, 매도 시 보유 수량 기준)
    if side_choice == "BUY":
        cap_krw = min(single_lim, rem_lim)
        rec_qty = max(1, int(cap_krw // max(aligned_price, 1))) if cap_krw >= aligned_price else 1
        max_qty_ui = 1000
    else:
        held_i = int(held_qty) if (held_qty is not None and held_qty >= 1) else 1
        rec_qty = max(1, min(held_i, max(1, held_i // 2))) if held_i > 1 else 1
        max_qty_ui = max(1, held_i)

    qty = oc4.number_input(
        "주문 수량 (주)",
        min_value=1,
        max_value=max_qty_ui,
        value=min(int(rec_qty), max_qty_ui),
        step=1,
        key=f"ord_qty_{panel_key}",
    )
    est_amt = int(qty) * int(aligned_price)

    if side_choice == "BUY" and aligned_price > min(single_lim, rem_lim):
        st.warning(
            f"⚠️ 현재 단가 **{aligned_price:,}원**이 금일 사용 가능 한도(**{min(single_lim, rem_lim):,}원**)보다 높습니다. "
            "1주도 매수 상한을 초과하므로 다른 종목을 선택하거나 한도를 조정하세요."
        )

    # 조건주문(OCO / SINGLE) 설정 영역
    attach_cond = st.checkbox(
        "🎯 서버 감시 조건주문(OCO 익절·손절 / SINGLE) 함께 설정",
        value=True if side_choice == "SELL" else False,
        help="매수 시: 주문 전량 체결(FILLED)이 확인된 뒤에만 OCO를 자동 등록합니다. 매도 시: 보유 물량에 OCO/SINGLE 감시 주문을 직접 등록합니다.",
        key=f"ord_cond_chk_{panel_key}",
    )
    cond_type = "OCO"
    tp_price_val = round_krx_tick(max(aligned_price * 1.05, default_tp1_price or aligned_price * 1.10), "nearest")
    sl_price_val = round_krx_tick(max(1.0, min(aligned_price * 0.97, default_stop_price or aligned_price * 0.95)), "down")
    single_trig_val = sl_price_val

    if attach_cond:
        cc1, cc2, cc3 = st.columns(3)
        cond_type = cc1.selectbox(
            "조건주문 유형",
            ["OCO", "SINGLE", "OTO"] if side_choice == "BUY" else ["OCO", "SINGLE"],
            help="OCO는 동일 종목당 1개만 등록 가능합니다.",
            key=f"ord_cond_type_{panel_key}",
        )
        if cond_type in ("OCO", "OTO"):
            tp_price_val = int(cc2.number_input(
                "목표 익절 트리거가 (원)",
                min_value=1, max_value=5000000, value=int(tp_price_val),
                step=get_krx_tick_size(tp_price_val),
                key=f"ord_tp_{panel_key}",
            ))
            sl_price_val = int(cc3.number_input(
                "손절 방어 트리거가 (원)",
                min_value=1, max_value=5000000, value=int(sl_price_val),
                step=get_krx_tick_size(sl_price_val),
                key=f"ord_sl_{panel_key}",
            ))
        else:
            single_trig_val = int(cc2.number_input(
                "단일 감시 트리거가 (원)",
                min_value=1, max_value=5000000, value=int(sl_price_val),
                step=get_krx_tick_size(sl_price_val),
                key=f"ord_single_{panel_key}",
            ))

    # 페이로드 미리보기 (공식 개발자 문서 스키마 확인·커스터마이징용)
    preview_cid = f"v21-{symbol}-{side_choice[0]}-PREVIEW"
    order_payload_preview = build_toss_order_payload(yf_ticker, side_choice, order_type, int(qty), int(aligned_price), preview_cid)
    cond_payload_preview = build_toss_conditional_payload(
        yf_ticker, cond_type, "SELL", int(qty),
        take_profit_price=tp_price_val, stop_loss_price=sl_price_val, single_trigger_price=single_trig_val,
        client_order_id=f"{preview_cid}-C",
    ) if attach_cond else None

    with st.expander("🔍 전송 JSON 페이로드 미리보기 (API 스펙 대조용)", expanded=False):
        st.caption("※ 토스증권 Open API 포털 최신 명세의 필드명과 일치하는지 실계좌(LIVE) 전환 전 확인하세요. 모의투자 서버는 별도 제공되지 않습니다.")
        st.json({"order_endpoint": TOSS_API_ENDPOINTS["orders"], "order_payload": order_payload_preview})
        if cond_payload_preview:
            st.json({"conditional_endpoint": TOSS_API_ENDPOINTS["conditional_orders"], "conditional_payload": cond_payload_preview})

    krw_cash_val = (st.session_state.get("toss_cash_info") or {}).get("krw_cash")
    ok_safe, block_reasons, safe_meta = validate_order_safety(
        yf_ticker=yf_ticker,
        side=side_choice,
        order_type=order_type,
        quantity=int(qty),
        price_krw=float(aligned_price),
        mode=mode,
        daily_buy_limit_krw=daily_lim,
        single_buy_limit_krw=single_lim,
        max_daily_orders=int(safety_cfg["max_daily_orders"]),
        cooldown_sec=int(safety_cfg["cooldown_sec"]),
        apply_limit_to_sell=bool(safety_cfg["apply_limit_to_sell"]),
        kill_switch=bool(safety_cfg["kill_switch"]),
        held_qty=held_qty if side_choice == "SELL" else None,
        krw_cash=krw_cash_val if (mode == "LIVE" and krw_cash_val is not None) else None,
        confirm_live=bool(safety_cfg["confirm_live"]),
    )

    if not ok_safe:
        for br in block_reasons:
            st.caption(f"🚫 {br}")

    bc1, bc2 = st.columns([1.4, 1.0])
    btn_label = (
        f"🧪 가상 {'매수' if side_choice == 'BUY' else '매도'} 실행 ({est_amt:,}원 · DRY-RUN)"
        if safety_cfg["dry_run"]
        else f"🔴 실계좌 {'매수' if side_choice == 'BUY' else '매도'} 전송 ({est_amt:,}원 · LIVE)"
    )
    exec_order_btn = bc1.button(
        btn_label,
        type="primary" if not safety_cfg["dry_run"] else "secondary",
        use_container_width=True,
        disabled=not ok_safe,
        key=f"btn_exec_ord_{panel_key}",
    )
    exec_cond_only_btn = bc2.button(
        f"🎯 {cond_type} 조건주문만 등록 ({'가상' if safety_cfg['dry_run'] else '실계좌'})",
        use_container_width=True,
        disabled=(not attach_cond) or bool(safety_cfg["kill_switch"]) or (mode == "LIVE" and not safety_cfg["confirm_live"]),
        key=f"btn_exec_cond_{panel_key}",
    )

    if exec_order_btn:
        cid = generate_client_order_id(yf_ticker, side_choice)
        order_payload = build_toss_order_payload(yf_ticker, side_choice, order_type, int(qty), int(aligned_price), cid)
        now_dt = datetime.now()

        if safety_cfg["dry_run"]:
            _append_order_log({
                "date": now_dt.strftime("%Y-%m-%d"),
                "time": now_dt.strftime("%H:%M:%S"),
                "timestamp": time.time(),
                "mode": "DRY_RUN",
                "record_type": "ORDER",
                "symbol": symbol,
                "name": stock_name,
                "side": side_choice,
                "order_type": order_type,
                "qty": int(qty),
                "price_krw": int(aligned_price),
                "order_amount_krw": est_amt,
                "client_order_id": cid,
                "order_id": f"SIM-{cid[-8:]}",
                "status": "DRY_RUN_LOGGED",
                "signal": signal_label,
                "message": "가상 주문 기록 완료 (실계좌 미전송)",
            })
            msg_out = f"🧪 [DRY-RUN] {stock_name}({symbol}) {side_choice} {qty}주 × {aligned_price:,}원 = {est_amt:,}원 가상 기록 완료!"
            if attach_cond:
                cond_cid = generate_client_order_id(yf_ticker, "S")
                _append_order_log({
                    "date": now_dt.strftime("%Y-%m-%d"),
                    "time": now_dt.strftime("%H:%M:%S"),
                    "timestamp": time.time(),
                    "mode": "DRY_RUN",
                    "record_type": "CONDITIONAL",
                    "symbol": symbol,
                    "name": stock_name,
                    "side": "COND",
                    "order_type": cond_type,
                    "qty": int(qty),
                    "price_krw": int(tp_price_val if cond_type in ("OCO", "OTO") else single_trig_val),
                    "order_amount_krw": 0,
                    "client_order_id": cond_cid,
                    "order_id": f"SIMC-{cond_cid[-6:]}",
                    "status": "CONDITIONAL_REGISTERED",
                    "signal": f"{cond_type} TP {tp_price_val:,} / SL {sl_price_val:,}" if cond_type in ("OCO", "OTO") else f"SINGLE {single_trig_val:,}",
                    "message": "가상 체결 확인 후 조건주문 시뮬레이션 등록",
                })
                msg_out += f" + {cond_type} 가상 조건주문 함께 기록됨"
            st.success(msg_out)
        else:
            # LIVE 실계좌 실행 단계
            tok_live = _load_cached_toss_token(toss_client_id)
            accs = st.session_state.get("toss_accounts", [])
            if not tok_live or not accs:
                st.error("실계좌 주문을 전송하려면 먼저 사이드바에서 토스증권 API 동기화(토큰·계좌 연결)를 완료하세요.")
            else:
                acc_seq = int(st.session_state.get("toss_selected_account_seq", accs[0]["accountSeq"]))
                # 1) 국내 반대 미체결 주문 409 사전 체크
                open_list, open_msg = fetch_toss_open_orders(tok_live, acc_seq, symbol=symbol)
                opp_orders = find_opposite_open_orders(open_list, symbol, side_choice)
                if opp_orders:
                    st.error(
                        f"⛔ 국내주식 반대 방향 미체결 주문 {len(opp_orders)}건 감지 (409 에러 방지 차단). "
                        "하단 [주문 내역 · 미체결 관리]에서 반대 주문을 먼저 취소하세요."
                    )
                    _append_order_log({
                        "date": now_dt.strftime("%Y-%m-%d"),
                        "time": now_dt.strftime("%H:%M:%S"),
                        "timestamp": time.time(),
                        "mode": "LIVE",
                        "record_type": "ORDER",
                        "symbol": symbol,
                        "name": stock_name,
                        "side": side_choice,
                        "order_type": order_type,
                        "qty": int(qty),
                        "price_krw": int(aligned_price),
                        "order_amount_krw": est_amt,
                        "client_order_id": cid,
                        "order_id": "",
                        "status": "BLOCKED",
                        "signal": signal_label,
                        "message": f"반대 방향 미체결 {len(opp_orders)}건 존재 (409 방어)",
                    })
                else:
                    # 2) 주문 접수 (POST /api/v1/orders)
                    ok_sub, sub_data, sub_msg = submit_toss_order(tok_live, acc_seq, order_payload)
                    oid = str(sub_data.get("orderId") or sub_data.get("id") or "")
                    if not ok_sub:
                        st.error(sub_msg)
                        _append_order_log({
                            "date": now_dt.strftime("%Y-%m-%d"),
                            "time": now_dt.strftime("%H:%M:%S"),
                            "timestamp": time.time(),
                            "mode": "LIVE",
                            "record_type": "ORDER",
                            "symbol": symbol,
                            "name": stock_name,
                            "side": side_choice,
                            "order_type": order_type,
                            "qty": int(qty),
                            "price_krw": int(aligned_price),
                            "order_amount_krw": est_amt,
                            "client_order_id": cid,
                            "order_id": oid,
                            "status": "FAILED",
                            "signal": signal_label,
                            "message": sub_msg,
                        })
                    else:
                        # 3) 접수 ≠ 체결 확인 (GET /api/v1/orders/{orderId})
                        final_stat = "SUBMITTED"
                        filled_qty = 0
                        poll_msg = sub_msg
                        if oid:
                            with st.spinner(f"체결 확인 중 (orderId: {oid})..."):
                                final_stat, filled_qty, _, poll_msg = poll_toss_order_fill(tok_live, acc_seq, oid)
                        _append_order_log({
                            "date": now_dt.strftime("%Y-%m-%d"),
                            "time": now_dt.strftime("%H:%M:%S"),
                            "timestamp": time.time(),
                            "mode": "LIVE",
                            "record_type": "ORDER",
                            "symbol": symbol,
                            "name": stock_name,
                            "side": side_choice,
                            "order_type": order_type,
                            "qty": int(qty),
                            "price_krw": int(aligned_price),
                            "order_amount_krw": est_amt,
                            "client_order_id": cid,
                            "order_id": oid,
                            "status": final_stat if final_stat in ("FILLED", "PARTIAL_FILLED") else "SUBMITTED",
                            "signal": signal_label,
                            "message": poll_msg,
                        })
                        st.success(f"✅ 주문 접수/조회 결과: {poll_msg} (orderId: {oid or 'N/A'})")

                        # 4) BUY 체결 확인(FILLED) 시에만 조건주문 자동 등록
                        if attach_cond and side_choice == "BUY":
                            if final_stat == "FILLED" and filled_qty > 0:
                                c_cid = generate_client_order_id(yf_ticker, "S")
                                c_payload = build_toss_conditional_payload(
                                    yf_ticker, cond_type, "SELL", filled_qty,
                                    take_profit_price=tp_price_val, stop_loss_price=sl_price_val,
                                    single_trigger_price=single_trig_val, client_order_id=c_cid,
                                )
                                ok_c, c_data, c_msg = submit_toss_conditional_order(tok_live, acc_seq, c_payload)
                                _append_order_log({
                                    "date": now_dt.strftime("%Y-%m-%d"),
                                    "time": now_dt.strftime("%H:%M:%S"),
                                    "timestamp": time.time(),
                                    "mode": "LIVE",
                                    "record_type": "CONDITIONAL",
                                    "symbol": symbol,
                                    "name": stock_name,
                                    "side": "COND",
                                    "order_type": cond_type,
                                    "qty": filled_qty,
                                    "price_krw": int(tp_price_val if cond_type in ("OCO", "OTO") else single_trig_val),
                                    "order_amount_krw": 0,
                                    "client_order_id": c_cid,
                                    "order_id": str(c_data.get("conditionalOrderId") or c_data.get("id") or ""),
                                    "status": "CONDITIONAL_REGISTERED" if ok_c else "FAILED",
                                    "signal": signal_label,
                                    "message": c_msg,
                                })
                                if ok_c:
                                    st.success(f"🎯 {c_msg}")
                                else:
                                    st.error(c_msg)
                            else:
                                st.warning(
                                    f"체결 미확정({final_stat}) 상태이므로 {cond_type} 조건주문은 자동 등록하지 않았습니다. "
                                    "체결 완료 후 [조건주문만 등록] 버튼으로 등록하세요."
                                )

    if exec_cond_only_btn:
        c_cid = generate_client_order_id(yf_ticker, "S")
        now_dt = datetime.now()
        c_payload = build_toss_conditional_payload(
            yf_ticker, cond_type, "SELL", int(qty),
            take_profit_price=tp_price_val, stop_loss_price=sl_price_val,
            single_trigger_price=single_trig_val, client_order_id=c_cid,
        )
        if safety_cfg["dry_run"]:
            _append_order_log({
                "date": now_dt.strftime("%Y-%m-%d"),
                "time": now_dt.strftime("%H:%M:%S"),
                "timestamp": time.time(),
                "mode": "DRY_RUN",
                "record_type": "CONDITIONAL",
                "symbol": symbol,
                "name": stock_name,
                "side": "COND",
                "order_type": cond_type,
                "qty": int(qty),
                "price_krw": int(tp_price_val if cond_type in ("OCO", "OTO") else single_trig_val),
                "order_amount_krw": 0,
                "client_order_id": c_cid,
                "order_id": f"SIMC-{c_cid[-6:]}",
                "status": "CONDITIONAL_REGISTERED",
                "signal": f"{cond_type} TP {tp_price_val:,} / SL {sl_price_val:,}" if cond_type in ("OCO", "OTO") else f"SINGLE {single_trig_val:,}",
                "message": "가상 조건주문 단독 등록 완료",
            })
            st.success(f"🧪 [DRY-RUN] {stock_name}({symbol}) {cond_type} 가상 조건주문({qty}주) 기록 완료!")
        else:
            tok_live = _load_cached_toss_token(toss_client_id)
            accs = st.session_state.get("toss_accounts", [])
            if not tok_live or not accs:
                st.error("실계좌 조건주문 등록을 위해 먼저 사이드바에서 토스증권 API 동기화를 완료하세요.")
            else:
                acc_seq = int(st.session_state.get("toss_selected_account_seq", accs[0]["accountSeq"]))
                ok_c, c_data, c_msg = submit_toss_conditional_order(tok_live, acc_seq, c_payload)
                _append_order_log({
                    "date": now_dt.strftime("%Y-%m-%d"),
                    "time": now_dt.strftime("%H:%M:%S"),
                    "timestamp": time.time(),
                    "mode": "LIVE",
                    "record_type": "CONDITIONAL",
                    "symbol": symbol,
                    "name": stock_name,
                    "side": "COND",
                    "order_type": cond_type,
                    "qty": int(qty),
                    "price_krw": int(tp_price_val if cond_type in ("OCO", "OTO") else single_trig_val),
                    "order_amount_krw": 0,
                    "client_order_id": c_cid,
                    "order_id": str(c_data.get("conditionalOrderId") or c_data.get("id") or ""),
                    "status": "CONDITIONAL_REGISTERED" if ok_c else "FAILED",
                    "signal": signal_label,
                    "message": c_msg,
                })
                if ok_c:
                    st.success(f"🎯 {c_msg}")
                else:
                    st.error(c_msg)



# ---------------------------------------------------------
# 개별 종목 검색 & 23대 차트 이론 즉시 분석 엔진 (v23)
# ---------------------------------------------------------
KR_US_SEARCH_ALIASES = {
    "리게티": "RGTI", "리게티컴퓨팅": "RGTI", "아이온큐": "IONQ", "엔비디아": "NVDA",
    "마이크론": "MU", "브로드컴": "AVGO", "팔란티어": "PLTR", "테슬라": "TSLA",
    "애플": "AAPL", "마이크로소프트": "MSFT", "알파벳": "GOOGL", "구글": "GOOGL",
    "아마존": "AMZN", "메타": "META", "넷플릭스": "NFLX", "퀄컴": "QCOM",
    "팔로알토": "PANW", "클라우드플레어": "NET", "크라우드스트라이크": "CRWD",
    "버티브": "VRT", "비스트라": "VST", "컨스텔레이션": "CEG", "로켓랩": "RKLB",
    "일라이릴리": "LLY", "노보노디스크": "NVO", "슈퍼마이크로": "SMCI",
    "시놉시스": "SNPS", "케이던스": "CDNS", "오토데스크": "ADSK",
    "마스터카드": "MA", "비자": "V", "지스케일러": "ZS", "포티넷": "FTNT",
    "센티넬원": "S", "리커전": "RXRX", "로블록스": "RBLX", "유니티": "U",
}


def build_preset_stock_index() -> list[dict]:
    """앱 내 프리셋 종목(국내·해외) 통합 검색 인덱스 생성"""
    seen: dict[str, dict] = {}
    sources = [DEFAULT_KR_TICKERS, DEFAULT_US_TICKERS, ROBOT_CES_TICKERS,
               POWER_GRID_NUCLEAR_TICKERS, BIO_HEALTHCARE_TICKERS,
               SEMI_CORE_SOBUJANG_TICKERS, DEFENSE_SHIP_FINANCE_TICKERS,
               A16Z_CYBER_SEC_KR, A16Z_PAYMENT_AUTH_KR,
               A16Z_MED_ROBOT_DRUG_KR, A16Z_ENT_COMMERCE_GAME_KR,
               US_2027_LEADERS_TICKERS, A16Z_2027_US_ADDONS]
    for src_d in sources:
        for nm, tkr in src_d.items():
            t_up = str(tkr).strip().upper()
            if t_up not in seen:
                if t_up.endswith(".KS"):
                    mkt = "KOSPI"
                elif t_up.endswith(".KQ"):
                    mkt = "KOSDAQ"
                else:
                    mkt = "US"
                seen[t_up] = {
                    "name": str(nm).strip(),
                    "ticker": t_up,
                    "market": mkt,
                    "is_kr": t_up.endswith((".KS", ".KQ")),
                    "source": "preset",
                    "probe_alt": False,
                }
    return list(seen.values())


def resolve_single_stock_query(query: str, krx_df: pd.DataFrame | None = None) -> list[dict]:
    """
    사용자 입력(종목명 일부, 6자리 코드, A코드, 야후 티커, 영문 티커, 한글 미국주 별칭)을
    검색 후보 리스트로 정규화·매칭하여 반환
    """
    q_raw = str(query or "").strip()
    if not q_raw:
        return []

    q_up = q_raw.upper()
    q_nospace = q_raw.replace(" ", "")
    q_nospace_lo = q_nospace.lower()
    candidates: dict[str, dict] = {}

    def _add_cand(name: str, ticker: str, market: str, priority: int, source: str, probe_alt: bool = False, amount: float = 0.0):
        t_key = str(ticker).strip().upper()
        if not t_key:
            return
        existing = candidates.get(t_key)
        is_kr = t_key.endswith((".KS", ".KQ"))
        best_amt = max(float(amount or 0.0), float(existing.get("_amount", 0.0)) if existing else 0.0)
        item = {
            "name": str(name).strip() or t_key,
            "ticker": t_key,
            "market": market,
            "is_kr": is_kr,
            "source": source,
            "probe_alt": probe_alt,
            "_priority": priority,
            "_amount": best_amt,
        }
        if existing is None or priority < existing["_priority"]:
            candidates[t_key] = item
        elif best_amt > existing.get("_amount", 0.0):
            existing["_amount"] = best_amt

    # 1) 명시적 야후 국내 티커 (예: 437730.KQ, 005930.KS)
    preset_idx = build_preset_stock_index()
    preset_by_ticker = {p["ticker"]: p for p in preset_idx}

    if q_up.endswith((".KS", ".KQ")):
        code_part = q_up.split(".", 1)[0]
        p_hit = preset_by_ticker.get(q_up)
        disp_name = p_hit["name"] if p_hit else q_up
        if krx_df is not None and not krx_df.empty and "Code" in krx_df.columns:
            m = krx_df[krx_df["Code"].astype(str).str.zfill(6) == code_part.zfill(6)]
            if not m.empty:
                disp_name = str(m.iloc[0].get("Name", disp_name))
        _add_cand(disp_name, q_up, "KOSPI" if q_up.endswith(".KS") else "KOSDAQ", 0, "direct")
        return list(candidates.values())

    # 2) 한글 미국주식 별칭 확인 (예: 리게티 -> RGTI)
    if q_nospace in KR_US_SEARCH_ALIASES:
        alias_tkr = KR_US_SEARCH_ALIASES[q_nospace]
        p_hit = preset_by_ticker.get(alias_tkr)
        _add_cand(p_hit["name"] if p_hit else q_raw, alias_tkr, "US", 0, "alias")

    # 3) 6자리 KRX 종목코드 (또는 A437730)
    digits = q_up[1:] if (q_up.startswith("A") and len(q_up) == 7 and q_up[1:].isdigit()) else q_up
    if len(digits) == 6 and digits.isdigit():
        found_in_krx = False
        if krx_df is not None and not krx_df.empty and "Code" in krx_df.columns:
            m = krx_df[krx_df["Code"].astype(str).str.zfill(6) == digits]
            if not m.empty:
                row = m.iloc[0]
                suf = str(row.get("_Suffix") or (".KS" if str(row.get("_Market", "")) == "KOSPI" else ".KQ"))
                mkt = str(row.get("_Market") or ("KOSPI" if suf == ".KS" else "KOSDAQ"))
                _add_cand(str(row.get("Name", digits)), f"{digits}{suf}", mkt, 0, "krx_code")
                found_in_krx = True
        if not found_in_krx:
            for suf_cand in (".KQ", ".KS"):
                t_c = f"{digits}{suf_cand}"
                if t_c in preset_by_ticker:
                    p = preset_by_ticker[t_c]
                    _add_cand(p["name"], t_c, p["market"], 0, "preset_code")
                    found_in_krx = True
        if not found_in_krx:
            est_suf = ".KQ" if digits in KNOWN_KOSDAQ_CODES else ".KS"
            est_mkt = "KOSDAQ" if est_suf == ".KQ" else "KOSPI"
            _add_cand(digits, f"{digits}{est_suf}", est_mkt, 1, "code_probe", probe_alt=True)

    # 4) 프리셋 종목명 / 영문 티커 매칭
    for p in preset_idx:
        nm_ns = p["name"].replace(" ", "").lower()
        t_lo = p["ticker"].lower()
        if q_nospace_lo == nm_ns or q_up == p["ticker"]:
            _add_cand(p["name"], p["ticker"], p["market"], 0, "preset_exact")
        elif nm_ns.startswith(q_nospace_lo) or (p["is_kr"] is False and t_lo.startswith(q_nospace_lo)):
            _add_cand(p["name"], p["ticker"], p["market"], 2, "preset_prefix")
        elif q_nospace_lo in nm_ns or q_nospace_lo in t_lo:
            _add_cand(p["name"], p["ticker"], p["market"], 3, "preset_sub")

    # 5) 전체 KRX 스냅샷 이름 매칭 (코스피·코스닥 전 종목)
    if krx_df is not None and not krx_df.empty and "Name" in krx_df.columns and "Code" in krx_df.columns:
        names_ns = krx_df["Name"].astype(str).str.replace(" ", "", regex=False).str.lower()
        codes_str = krx_df["Code"].astype(str).str.zfill(6)
        exact_mask = names_ns == q_nospace_lo
        sub_mask = names_ns.str.contains(q_nospace_lo, na=False, regex=False) | codes_str.str.contains(q_up, na=False, regex=False)
        matched = krx_df[exact_mask | sub_mask].copy()
        if not matched.empty:
            if "Amount" in matched.columns:
                matched["_amt"] = pd.to_numeric(matched["Amount"], errors="coerce").fillna(0.0)
                matched = matched.sort_values("_amt", ascending=False)
            for _, row in matched.head(20).iterrows():
                nm_r = str(row.get("Name", "")).strip()
                cd_r = str(row.get("Code", "")).zfill(6)
                suf_r = str(row.get("_Suffix") or (".KS" if str(row.get("_Market", "")) == "KOSPI" else ".KQ"))
                mkt_r = str(row.get("_Market") or ("KOSPI" if suf_r == ".KS" else "KOSDAQ"))
                nm_r_ns = nm_r.replace(" ", "").lower()
                if nm_r_ns == q_nospace_lo:
                    pr = 0
                elif nm_r_ns.startswith(q_nospace_lo):
                    pr = 2
                else:
                    pr = 4
                amt_r = float(row.get("_amt", 0.0)) if "_amt" in matched.columns else 0.0
                _add_cand(nm_r, f"{cd_r}{suf_r}", mkt_r, pr, "krx_name", amount=amt_r)

    # 6) 영문 미국 티커 직접 입력 허용 (예: AAPL, RGTI, BRK-B, TSM, SOXL)
    if q_up.isascii() and len(q_up) <= 10 and q_up[0].isalpha() and all(ch.isalnum() or ch in ".-" for ch in q_up):
        if q_up not in candidates:
            _add_cand(q_up, q_up, "US", 5, "us_direct")

    sorted_cands = sorted(candidates.values(), key=lambda x: (x["_priority"], -x.get("_amount", 0.0), len(x["name"]), x["name"]))
    return sorted_cands[:15]


def fetch_single_stock_ohlcv_with_probe(cand: dict, days: int, interval: str) -> tuple[pd.DataFrame, str, str]:
    """개별 종목 OHLCV 조회 (6자리 코드 추정 시 반대 시장 .KS/.KQ 자동 재시도)"""
    tkr = cand["ticker"]
    mkt = cand["market"]
    df = fetch_ohlcv(tkr, days=days, interval=interval)
    if df.empty and cand.get("probe_alt") and tkr.endswith((".KS", ".KQ")):
        alt_tkr = tkr[:-3] + (".KS" if tkr.endswith(".KQ") else ".KQ")
        alt_mkt = "KOSPI" if alt_tkr.endswith(".KS") else "KOSDAQ"
        df_alt = fetch_ohlcv(alt_tkr, days=days, interval=interval)
        if not df_alt.empty:
            return df_alt, alt_tkr, alt_mkt
    return df, tkr, mkt


def _set_single_search_query(q: str) -> None:
    """빠른 선택 버튼·최근 검색 버튼용 콜백 (위젯 상태 충돌 방지)"""
    st.session_state["single_search_input_box"] = q
    st.session_state["single_search_active_query"] = q


def _record_single_search_history(label: str, query: str) -> None:
    hist = list(st.session_state.get("single_search_history", []))
    entry = {"label": label, "query": query}
    hist = [h for h in hist if h.get("query") != query]
    hist.insert(0, entry)
    st.session_state["single_search_history"] = hist[:6]


def render_single_stock_analyzer(
    holdings_level_map: dict,
    vol_mult: float,
    near_pct: float,
    ma20_max_gap: float,
    min_roe: float,
    max_de: float,
    total_seed: float,
    split_mode: str,
    toss_client_id: str,
    safety_cfg: dict,
) -> None:
    """
    상단 전용 개별 종목 검색 & 23대 차트 이론 즉시 분석 보드 (v23)
    - 국내 전 종목(코스피·코스닥) + 6자리 코드 + 미국 티커/한글 별칭 통합 검색
    - 일봉(1d) · 60분봉(60m) · 15분봉(15m) · 5분봉(5m) 즉시 전환
    - 신호 미포착 종목도 지지·저항·엔벨로프·일목·재무·공매도 및 반자동 주문 패널까지 완비
    """
    with st.expander("🔎 개별 종목 검색 & 23대 차트 이론 즉시 분석 (국내·미국)", expanded=True):
        # 빠른 선택 버튼 (주요 보유 3종목 + 대표 주도주)
        q_cols = st.columns([0.85, 0.85, 1.0, 0.85, 0.85, 0.85, 2.2])
        q_presets = [("삼현", "삼현"), ("칩스앤미디어", "칩스앤미디어"), ("RGTI", "RGTI"), ("NVDA", "NVDA"), ("AVGO", "AVGO"), ("삼성전자", "삼성전자")]
        for col_i, (lbl, q_val) in enumerate(q_presets):
            q_cols[col_i].button(lbl, key=f"quick_srch_{q_val}", use_container_width=True, on_click=_set_single_search_query, args=(q_val,))

        hist_list = st.session_state.get("single_search_history", [])
        if hist_list:
            q_cols[6].caption("최근 검색: " + " · ".join([h["label"] for h in hist_list[:4]]))

        # 검색 입력 바 + 캔들 주기 + 봉 수 + 임시 평단가
        sc1, sc2, sc3, sc4, sc5 = st.columns([2.2, 1.25, 0.95, 1.15, 0.9])
        if "single_search_input_box" not in st.session_state:
            st.session_state["single_search_input_box"] = ""

        search_txt = sc1.text_input(
            "종목명 · 코드 · 티커",
            key="single_search_input_box",
            placeholder="예: 삼현, 칩스앤미디어, 437730, RGTI, 엔비디아, NVDA",
        )
        s_tf_label = sc2.selectbox(
            "캔들 주기",
            ["일봉 (1d)", "60분봉 (60m)", "15분봉 (15m)", "5분봉 (5m)"],
            index=0,
            key="single_search_tf",
        )
        s_interval = {
            "일봉 (1d)": "1d",
            "60분봉 (60m)": "60m",
            "15분봉 (15m)": "15m",
            "5분봉 (5m)": "5m",
        }[s_tf_label]
        s_is_intraday = s_interval in ("5m", "15m", "60m")
        s_bars_lbl = sc3.selectbox("표시 봉 수", ["120봉", "180봉", "240봉"], index=0, key="single_search_bars")
        s_days = {"120봉": 120, "180봉": 180, "240봉": 240}[s_bars_lbl]
        custom_avg = sc4.number_input(
            "임시 평단가 (선택)",
            min_value=0.0,
            max_value=5000000.0,
            value=0.0,
            step=100.0,
            help="보유종목 연동 시에는 실제 평단가가 자동 적용됩니다. 미보유 종목에 가상 평단선을 겹쳐 볼 때만 입력하세요.",
            key="single_search_custom_avg",
        )
        with sc5:
            st.write("")
            run_single_btn = st.button("🔍 즉시 분석", type="primary", use_container_width=True, key="btn_run_single")

        if run_single_btn:
            st.session_state["single_search_active_query"] = search_txt.strip()
        elif search_txt.strip() and search_txt.strip() != st.session_state.get("single_search_active_query", ""):
            st.session_state["single_search_active_query"] = search_txt.strip()

        active_q = st.session_state.get("single_search_active_query", "").strip()
        if not active_q:
            st.caption("종목명(한글), 6자리 코드, 미국 티커/별칭을 입력하거나 위 빠른 버튼을 클릭하면 전체 스캔 없이 즉시 23대 차트 이론 분석을 실행합니다.")
            return

        # KRX 전 종목 스냅샷 캐시 활용 (설치되어 있고 한글/코드 입력일 때 조회)
        krx_snap = None
        if HAS_FDR and not (active_q.isascii() and active_q[0].isalpha() and not active_q.upper().endswith((".KS", ".KQ"))):
            try:
                krx_snap = load_krx_market_snapshot("ALL")
            except Exception:
                krx_snap = None

        cands = resolve_single_stock_query(active_q, krx_df=krx_snap)
        if not cands:
            st.warning(f"'{active_q}'에 해당하는 종목을 찾지 못했습니다. 정확한 종목명·6자리 코드·영문 티커로 다시 입력해 보세요.")
            return

        if len(cands) > 1:
            cand_labels = [f"{c['name']} ({c['ticker']} · {c['market']})" for c in cands]
            sel_c_lbl = st.selectbox("검색 후보가 여러 개입니다 — 분석할 종목을 선택하세요:", cand_labels, key=f"single_cand_sel_{active_q}")
            sel_cand = cands[cand_labels.index(sel_c_lbl)]
        else:
            sel_cand = cands[0]

        with st.spinner(f"📊 {sel_cand['name']} ({sel_cand['ticker']}) {s_tf_label} 데이터 수집 및 23대 차트 이론 분석 중..."):
            df_s, real_tkr, real_mkt = fetch_single_stock_ohlcv_with_probe(sel_cand, days=s_days, interval=s_interval)

        if df_s.empty:
            st.error(f"**{sel_cand['name']} ({real_tkr})**의 `{s_tf_label}` 시세 데이터를 불러오지 못했습니다. 티커/종목코드를 확인하거나 다른 캔들 주기를 선택해 보세요.")
            return

        disp_name = sel_cand["name"]
        is_kr_s = real_tkr.endswith((".KS", ".KQ"))
        _record_single_search_history(disp_name, real_tkr if disp_name == real_tkr else disp_name)

        sigs_s, warns_s = analyze_stock_v25(
            df_s, vol_mult=vol_mult, near_pct=near_pct, ma20_max_gap=ma20_max_gap,
            is_intraday=s_is_intraday, strict_elliott_w4=strict_elliott_w4,
        )
        sigs_sorted = sorted(sigs_s, key=lambda x: x["score"], reverse=True)
        cm_s = detect_candle_and_ma_signals(df_s, vol_mult=vol_mult)

        if sigs_sorted:
            prio_grade, prio_score, prio_note = evaluate_combo_priority([s["type"] for s in sigs_sorted], warns_s)
        else:
            if any("매수 금지!" in w for w in warns_s):
                prio_grade, prio_note = "⛔ 매수 금지!", "장기선 역배열·일목 구름 아래·엔벨로프 하단 이탈 경고 구간"
            elif any("[매도!]" in w for w in warns_s):
                prio_grade, prio_note = "🔴 매도 경고!", "천장 반전·데드크로스·리테스트 경고 구간"
            else:
                prio_grade, prio_note = "🟡 관망 (특수신호 미포착)", "현재 봉 기준 20대 진입 신호 미충족 — 지지·저항 및 거래량 변화 추적"

        # 핵심 지표 산출
        c_now = float(df_s["Close"].iloc[-1])
        c_prev = float(df_s["Close"].iloc[-2]) if len(df_s) >= 2 else c_now
        chg_val = c_now - c_prev
        chg_pct = ((c_now / c_prev) - 1.0) * 100.0 if c_prev > 0 else 0.0
        vol_now = float(df_s["Volume"].iloc[-1])
        vol_ma20 = float(df_s["Volume"].iloc[-21:-1].mean()) if len(df_s) >= 21 else float(df_s["Volume"].mean())
        vol_ratio = vol_now / (vol_ma20 + 1e-9)
        rsi_now = float(df_s["RSI14"].iloc[-1]) if ("RSI14" in df_s.columns and not np.isnan(df_s["RSI14"].iloc[-1])) else 50.0
        ma20_now = float(df_s["MA20"].iloc[-1]) if ("MA20" in df_s.columns and not np.isnan(df_s["MA20"].iloc[-1])) else c_now
        env_up = float(df_s["ENV_UPPER"].iloc[-1]) if ("ENV_UPPER" in df_s.columns and not np.isnan(df_s["ENV_UPPER"].iloc[-1])) else ma20_now * 1.10
        env_lo = float(df_s["ENV_LOWER"].iloc[-1]) if ("ENV_LOWER" in df_s.columns and not np.isnan(df_s["ENV_LOWER"].iloc[-1])) else ma20_now * 0.90
        bb_up_s = float(df_s["BB_UPPER"].iloc[-1]) if ("BB_UPPER" in df_s.columns and not np.isnan(df_s["BB_UPPER"].iloc[-1])) else np.nan
        bb_lo_s = float(df_s["BB_LOWER"].iloc[-1]) if ("BB_LOWER" in df_s.columns and not np.isnan(df_s["BB_LOWER"].iloc[-1])) else np.nan
        bb_w_s = float(df_s["BB_WIDTH"].iloc[-1]) * 100.0 if ("BB_WIDTH" in df_s.columns and not np.isnan(df_s["BB_WIDTH"].iloc[-1])) else np.nan
        cloud_top = float(df_s["Cloud_Top"].iloc[-1]) if ("Cloud_Top" in df_s.columns and not np.isnan(df_s["Cloud_Top"].iloc[-1])) else np.nan
        cloud_bot = float(df_s["Cloud_Bottom"].iloc[-1]) if ("Cloud_Bottom" in df_s.columns and not np.isnan(df_s["Cloud_Bottom"].iloc[-1])) else np.nan

        def _fp(v: float) -> str:
            if np.isnan(v):
                return "N/A"
            return f"{v:,.0f}원" if is_kr_s else f"${v:,.2f}"

        # 보유 연동 우선, 미보유 시 임시 평단가 적용
        held_rec = holdings_level_map.get(real_tkr)
        eff_avg = float(held_rec["avg_price"]) if held_rec else (float(custom_avg) if custom_avg > 0 else 0.0)
        lvl_s = compute_holding_support_target(df_s, avg_price=eff_avg if eff_avg > 0 else c_now, sigs=sigs_sorted)
        overlay_info = dict(held_rec) if held_rec else (
            {
                "avg_price": eff_avg, "is_kr": is_kr_s,
                "sup1": lvl_s["sup1"], "sup2": lvl_s["sup2"],
                "stop": lvl_s["stop"], "tp1": lvl_s["tp1"], "tp2": lvl_s["tp2"],
            }
            if eff_avg > 0 else None
        )

        # 상단 요약 메트릭
        sec_lbl_s = TICKER_TO_SECTOR_LABEL.get(real_tkr, "일반/기타")
        st.markdown(f"### {disp_name} (`{real_tkr}` · {real_mkt} · `{s_tf_label}`)")
        st.caption(f"🧭 **소속 섹터 분류:** `{sec_lbl_s}`")
        hm1, hm2, hm3, hm4, hm5 = st.columns(5)
        hm1.metric("최신 현재가", _fp(c_now), f"{chg_val:+,.0f}원 ({chg_pct:+.2f}%)" if is_kr_s else f"{chg_val:+,.2f} ({chg_pct:+.2f}%)")
        hm2.metric("거래량 (20봉 평균 대비)", f"{vol_ratio:.2f}배", "강한 수요 (1.5배↑)" if vol_ratio >= 1.5 else ("보통 (1.0배↑)" if vol_ratio >= 1.0 else "거래량 감소/냉각"))
        hm3.metric("RSI(14)", f"{rsi_now:.1f}", "과매수 경계(70↑)" if rsi_now >= 70 else ("과매도권(30↓)" if rsi_now <= 30 else "중립 추세권"))
        hm4.metric("캔들·이평 4대 신호", cm_s["primary_badge"])
        hm5.metric("최종 판정 등급", prio_grade)

        st.info(f"**판정 요약:** {prio_note}")
        if warns_s:
            for w in warns_s:
                st.warning(w)

        # 포착된 신호 선택 (복수 신호 시 차트 오버레이 기준 전환 가능)
        if sigs_sorted:
            sig_labels_s = []
            for _s_item in sigs_sorted:
                _s_rr1, _s_rr2, _ = compute_plan_rr(_s_item.get("plan"))
                sig_labels_s.append(f"{_s_item['type']} (적합도 {_s_item['score']} · 손익비 1:{_s_rr2:.2f})")
            if len(sigs_sorted) > 1:
                chosen_lbl_s = st.radio(
                    f"✨ **{len(sigs_sorted)}개 조건** 동시 포착 — 차트·매매계획 기준 선택:",
                    sig_labels_s,
                    horizontal=True,
                    key=f"single_sig_radio_{real_tkr}_{s_interval}",
                )
                sel_sig_s = sigs_sorted[sig_labels_s.index(chosen_lbl_s)]
            else:
                sel_sig_s = sigs_sorted[0]
            _sel_rr1_s, _sel_rr2_s, _sel_rr_b_s = compute_plan_rr(sel_sig_s.get("plan"))
            st.caption(
                f"**근거:** {sel_sig_s['reason']} | "
                f"**손익비:** {_sel_rr_b_s} (T2 **`1 : {_sel_rr2_s:.2f}`** / T1 **`1 : {_sel_rr1_s:.2f}`**)"
            )
        else:
            sel_sig_s = {
                "type": "추세 · 지지/저항 점검 (신호 대기)",
                "score": 50.0,
                "reason": "현재 봉 기준 특수 매수·매도 조건 미충족",
                "channel": None,
                "upper_line": None,
                "lower_line": None,
                "candle_ma": cm_s,
                "plan": {
                    "entry": lvl_s["sup1"],
                    "split2": lvl_s["sup2"],
                    "stop": lvl_s["stop"],
                    "target1": lvl_s["tp1"],
                    "target2": lvl_s["tp2"],
                },
            }

        # 차트 표시 옵션
        tc1, tc2, tc3, tc4 = st.columns([1.15, 1.2, 1.15, 1.5])
        default_ichi_s = bool(sel_sig_s.get("show_ichimoku", False)) or any(s.get("show_ichimoku", False) for s in sigs_sorted)
        show_ichi_s = tc1.checkbox("☁️ 일목 구름대 표시", value=default_ichi_s, key=f"single_ichi_{real_tkr}_{s_interval}")
        show_env_s = tc2.checkbox("📉 엔벨로프(±10%)", value=True, key=f"single_env_{real_tkr}_{s_interval}")
        show_bb_s = tc3.checkbox("📊 볼린저(20,2σ)", value=True, key=f"single_bb_{real_tkr}_{s_interval}")
        if held_rec:
            tc4.caption(f"💜 보유 평단({_fp(float(held_rec['avg_price']))} · {int(held_rec['보유수량'])}주)")
        elif eff_avg > 0:
            tc4.caption(f"💜 임시 평단({_fp(eff_avg)})")

        fig_s = plot_trend_chart_v25(
            df_s, disp_name, real_tkr, sel_sig_s,
            show_ichimoku=show_ichi_s,
            holding_info=overlay_info,
            force_show_envelope=show_env_s,
            force_show_bollinger=show_bb_s,
        )
        st.plotly_chart(fig_s, use_container_width=True)

        # 핵심 가격선(생명선) 요약 표
        plan_s = sel_sig_s["plan"]
        lvl_rows = [
            {
                "항목": "지지 · 진입 · 방어",
                "1차 진입/지지": _fp(plan_s["entry"]),
                "2차 분할 지지": _fp(plan_s["split2"]),
                "손절·관망선": _fp(plan_s["stop"]),
                "1차 목표가": _fp(plan_s["target1"]),
                "2차 목표가": _fp(plan_s["target2"]),
            },
            {
                "항목": "엔벨로프(20봉 ±10%)",
                "1차 진입/지지": f"하단 {_fp(env_lo)}",
                "2차 분할 지지": f"중심(20선) {_fp(ma20_now)}",
                "손절·관망선": "하단 종가 이탈 금지",
                "1차 목표가": f"중심 {_fp(ma20_now)}",
                "2차 목표가": f"상단 {_fp(env_up)}",
            },
            {
                "항목": "볼린저 밴드(20, 2σ)",
                "1차 진입/지지": f"하단 {_fp(bb_lo_s)}",
                "2차 분할 지지": f"중심(20선) {_fp(ma20_now)}",
                "손절·관망선": f"밴드폭 {bb_w_s:.1f}%" if not np.isnan(bb_w_s) else "하단 이탈 금지",
                "1차 목표가": f"중심 {_fp(ma20_now)}",
                "2차 목표가": f"상단 {_fp(bb_up_s)}",
            },
            {
                "항목": "일목 구름대",
                "1차 진입/지지": f"하단 {_fp(cloud_bot)}",
                "2차 분할 지지": f"상단 {_fp(cloud_top)}",
                "손절·관망선": "구름 아래 매수 금지",
                "1차 목표가": f"전고점/N {_fp(lvl_s['tp1'])}",
                "2차 목표가": f"확장/E {_fp(lvl_s['tp2'])}",
            },
        ]
        st.dataframe(pd.DataFrame(lvl_rows), use_container_width=True, hide_index=True)

        # 재무 건전성 & 공매도(미국)
        fund_s = fetch_fundamental_metrics(real_tkr)
        fc1, fc2, fc3, fc4 = st.columns(4)
        fc1.metric("ROE", f"{fund_s['roe_pct']:.2f}%" if fund_s.get("roe_pct") is not None else "미조회")
        fc2.metric("부채비율", f"{fund_s['de_pct']:.2f}%" if fund_s.get("de_pct") is not None else "미조회")
        fc3.metric("영업이익률", f"{fund_s['opm_pct']:.2f}%" if fund_s.get("opm_pct") is not None else "N/A")
        f_pe, f_pbr = fund_s.get("pe"), fund_s.get("pbr")
        fc4.metric("PER / PBR", f"{f_pe:.1f} / {f_pbr:.2f}" if (f_pe is not None and f_pbr is not None) else "N/A")

        if not is_kr_s:
            s_info_u = fetch_short_info(real_tkr)
            sp = s_info_u.get("short_pct")
            sr = s_info_u.get("short_ratio")
            su1, su2, su3 = st.columns([1.2, 1.2, 1.4])
            su1.metric("미국 공매도 비율", f"{sp:.2f}%" if sp is not None else "조회 불가")
            su2.metric("상환 소요 기간", f"{sr:.2f}일" if sr is not None else "N/A")
            with su3:
                st.write("")
                st.link_button("🔗 Fintel 상세 지표 열기", s_info_u.get("fintel_url", "https://fintel.io/"), use_container_width=True)
        else:
            # 국내주식 전용 반자동 매매 콘솔 직접 연동 (일일 10만 원 · DRY-RUN 기본 ON)
            st.divider()
            default_dir = "SELL" if (held_rec is not None and any("[매도!]" in w for w in warns_s)) else "BUY"
            render_semi_auto_order_panel(
                panel_key=f"single_{real_tkr}_{s_interval}",
                stock_name=disp_name,
                yf_ticker=real_tkr,
                default_side=default_dir,
                default_entry_price=float(plan_s["entry"] if default_dir == "BUY" else c_now),
                default_stop_price=float(plan_s["stop"]),
                default_tp1_price=float(plan_s["target1"]),
                default_tp2_price=float(plan_s["target2"]),
                signal_label=str(sel_sig_s["type"]),
                held_qty=float(held_rec["보유수량"]) if held_rec else None,
                toss_client_id=toss_client_id,
                safety_cfg=safety_cfg,
            )


def compute_plan_rr(plan: dict | None) -> tuple[float, float, str]:
    """매매 계획(plan)의 1차(T1)·2차(T2) 손익비와 등급 배지를 안전하게 산출"""
    if not plan:
        return 0.0, 0.0, "⚪ 미산출"
    entry = float(plan.get("entry", 0.0) or 0.0)
    stop = float(plan.get("stop", 0.0) or 0.0)
    t1 = float(plan.get("target1", entry) or entry)
    t2 = float(plan.get("target2", t1) or t1)
    if entry <= 0 or stop <= 0 or entry <= stop:
        return 0.0, 0.0, "⚠️ 손절선확인"
    risk = entry - stop
    rr1 = round(max(t1 - entry, 0.0) / risk, 2)
    rr2 = round(max(t2 - entry, 0.0) / risk, 2)
    if rr2 >= 3.0:
        badge = "🔥 1:3+ 우량"
    elif rr2 >= 2.0:
        badge = "✅ 1:2+ 양호"
    elif rr2 >= 1.0:
        badge = "🟡 1:1+ 보통"
    else:
        badge = "⚪ 1:1 미만"
    return rr1, rr2, badge


def apply_rr_filter_and_sort(
    df_in: pd.DataFrame,
    min_rr: float = 3.0,
    rr_basis: str = "T2 (2차 목표)",
    sort_priority: str = "⚖️ 손익비 높은 순 → 우선순위 → 적합도",
    is_grouped: bool = True,
) -> pd.DataFrame:
    """결과 표(종목별 통합 요약 / 신호별 전체 펼치기)에 최소 손익비 필터와 정렬 우선 옵션을 일괄 적용"""
    if df_in is None or df_in.empty:
        return pd.DataFrame() if df_in is None else df_in.copy()

    out = df_in.copy()
    if is_grouped:
        rr_col = "최고_손익비_수치" if "T2" in rr_basis else "T1_손익비_수치"
        score_col = "최고 적합도"
    else:
        rr_col = "손익비_수치" if "T2" in rr_basis else "손익비_T1_수치"
        score_col = "적합도"

    if min_rr > 0 and rr_col in out.columns:
        out = out[out[rr_col] >= float(min_rr)]

    if out.empty:
        return out

    if "손익비 높은 순" in sort_priority:
        sort_cols = [rr_col, "우선순위_점수", score_col]
    elif "우선순위 등급" in sort_priority:
        sort_cols = ["우선순위_점수", "중복 수", rr_col, score_col]
    elif "중복 수 많은 순" in sort_priority:
        sort_cols = ["중복 수", rr_col, score_col]
    elif "적합도 높은 순" in sort_priority:
        sort_cols = [score_col, rr_col, "중복 수"]
    elif "거래대금 상위" in sort_priority:
        sort_cols = ["거래대금(억)", rr_col, score_col]
    else:
        sort_cols = [rr_col, "우선순위_점수", score_col]

    valid_cols = [c for c in sort_cols if c in out.columns]
    if valid_cols:
        out = out.sort_values(valid_cols, ascending=[False] * len(valid_cols))
    return out.reset_index(drop=True)


def evaluate_fundamental_filter(
    fund: dict,
    min_roe: float = 10.0,
    max_de: float = 120.0,
    allow_missing: bool = True,
) -> tuple[bool, str, float]:
    """ROE 및 부채비율 기준 통과 여부, 등급 배지, 정렬 가산점 반환"""
    roe = fund.get("roe_pct")
    de = fund.get("de_pct")

    if roe is None and de is None:
        return allow_missing, "⚪ 미조회", 0.0

    if roe is None or de is None:
        if roe is not None and roe < min_roe:
            return False, "⚠️ ROE 미달", 0.0
        if de is not None and de > max_de:
            return False, "⚠️ 부채 초과", 0.0
        return allow_missing, "⚪ 일부미조회", 1.5

    passed = (roe >= min_roe) and (de <= max_de)
    if roe >= 15.0 and de <= 50.0:
        grade = "🏆 초우량"
        bonus = 6.0
    elif roe >= 12.0 and de <= 100.0:
        grade = "✅ 우량"
        bonus = 4.0
    elif passed:
        grade = "🟢 기준충족"
        bonus = 2.0
    else:
        grade = "⚠️ 기준미달"
        bonus = 0.0

    return passed, grade, bonus


# ---------------------------------------------------------
# 7장 최적화: 최외각 꼬리 추세선 + 매물대(Volume Profile) 계산
# ---------------------------------------------------------
def compute_volume_profile_levels(df: pd.DataFrame, bins: int = 24):
    """거래량 집중 매물대(지지/저항 후보 가격대) 산출"""
    prices = (df["High"].values + df["Low"].values + df["Close"].values) / 3.0
    vols = df["Volume"].values
    p_min, p_max = float(np.min(df["Low"].values)), float(np.max(df["High"].values))
    if p_max <= p_min:
        return []
    hist, edges = np.histogram(prices, bins=bins, range=(p_min, p_max), weights=vols)
    centers = (edges[:-1] + edges[1:]) / 2.0
    top_idx = np.argsort(hist)[::-1][:4]
    levels = sorted([float(centers[i]) for i in top_idx])
    return levels


def find_outer_lower_line(lows: np.ndarray):
    """7장: 캔들 최외각(꼬리) 저점-저점 직선 작도"""
    n = len(lows)
    if n < 25:
        return None
    p1 = int(np.argmin(lows[: int(n * 0.65)]))
    min_slope = float("inf")
    best_p2 = None

    start_j = p1 + max(6, n // 12)
    for j in range(start_j, n - 2):
        slope = (lows[j] - lows[p1]) / (j - p1)
        if slope < min_slope:
            min_slope = slope
            best_p2 = j

    if best_p2 is None:
        return None
    intercept = lows[p1] - min_slope * p1
    return {"p1": p1, "p2": best_p2, "slope": min_slope, "intercept": intercept}


def find_outer_upper_line(highs: np.ndarray):
    """7장: 캔들 최외각(꼬리) 고점-고점 직선 작도 ('파란 지붕')"""
    n = len(highs)
    if n < 25:
        return None
    p1 = int(np.argmax(highs[: int(n * 0.65)]))
    max_slope = -float("inf")
    best_p2 = None

    start_j = p1 + max(6, n // 12)
    for j in range(start_j, n - 2):
        slope = (highs[j] - highs[p1]) / (j - p1)
        if slope > max_slope:
            max_slope = slope
            best_p2 = j

    if best_p2 is None:
        return None
    intercept = highs[p1] - max_slope * p1
    return {"p1": p1, "p2": best_p2, "slope": max_slope, "intercept": intercept}


def build_parallel_channel(df: pd.DataFrame, line: dict, mode: str):
    """
    7장 작도법:
    - 상향(mode='up'): 하단(저점-저점) 기준 -> 두 점 사이 최고점에 평행 상단 -> 1:1 중단
    - 하향(mode='down'): 상단(고점-고점) 기준 -> 두 점 사이 최저점에 평행 하단 -> 1:1 중단
    - 보조 추세선(aux_offset): 살짝 튀어나간 꼬리가 있으면 반대쪽에도 동일 폭 적용
    """
    highs = df["High"].values
    lows = df["Low"].values
    n = len(df)
    x_all = np.arange(n)
    p1, p2 = line["p1"], line["p2"]
    slope, intercept = line["slope"], line["intercept"]

    if mode == "up":
        seg_idx = np.arange(p1, p2 + 1)
        diffs = highs[seg_idx] - (slope * seg_idx + intercept)
        max_diff = float(np.max(diffs))
        if max_diff <= 0:
            max_diff = float(np.max(highs - (slope * x_all + intercept)))
        lower_int = intercept
        upper_int = intercept + max_diff
    else:
        seg_idx = np.arange(p1, p2 + 1)
        diffs = (slope * seg_idx + intercept) - lows[seg_idx]
        max_diff = float(np.max(diffs))
        if max_diff <= 0:
            max_diff = float(np.max((slope * x_all + intercept) - lows))
        upper_int = intercept
        lower_int = intercept - max_diff

    width = max(1e-6, upper_int - lower_int)
    mid_int = (upper_int + lower_int) / 2.0

    up_overshoot = float(np.max(highs - (slope * x_all + upper_int)))
    lo_overshoot = float(np.max((slope * x_all + lower_int) - lows))
    raw_aux = max(up_overshoot, lo_overshoot, 0.0)
    aux_offset = raw_aux if (0.04 * width <= raw_aux <= 0.25 * width) else 0.0

    span = p2 - p1
    valid_until = p2 + span

    return {
        "slope": slope,
        "upper_int": upper_int,
        "mid_int": mid_int,
        "lower_int": lower_int,
        "aux_offset": aux_offset,
        "p1": p1,
        "p2": p2,
        "valid_until": valid_until,
        "width": width,
    }


def detect_choch_fib_pullback(df: pd.DataFrame, lower_line: dict | None, vol_mult: float = 1.5, near_pct: float = 0.04):
    """
    SMC 구조전환(CHoCH) + 피보나치 되돌림(0.5~0.618) + 상승 채널 하단 중첩 타점 탐지:
    1) 직전 하락/조정 파동의 주요 스윙 고점(CHoCH 기준선) 형성
    2) 이후 스윙 저점(Fib 1.0)에서 출발한 강한 상승 파동이 CHoCH 고점을 상향 돌파하며 신고점(Fib 0.0) 형성
    3) 현재 주가가 돌파 이후 피보나치 0.5~0.618 황금 되돌림 구간(Entry Long)까지 눌림목 조정
    4) 손절선(StopLoss)은 Fib 0.786 / 채널 하단 이탈 지점, 목표가(Target)는 고점 및 상단 채널 연장선
    """
    n = len(df)
    if n < 35:
        return None

    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    closes = df["Close"].values
    vols = df["Volume"].values
    idx_now = n - 1
    close_now = float(closes[-1])
    low_now = float(lows[-1])
    open_now = float(opens[-1])

    look_start = max(0, n - 65)
    best_setup = None
    best_score = -1.0

    # 스윙 고점(CHoCH 기준선) 후보 탐색: 최근 8봉 이전의 국소 고점
    for c_idx in range(look_start + 3, n - 8):
        local_w = highs[max(look_start, c_idx - 3) : min(n, c_idx + 4)]
        if highs[c_idx] < np.max(local_w):
            continue
        choch_lvl = float(highs[c_idx])

        # c_idx 이후 ~ 현재-4 사이에서 스윙 저점(Fib 1.0) 탐색
        if c_idx + 2 >= n - 4:
            continue
        sub_lows = lows[c_idx + 1 : n - 3]
        rel_l = int(np.argmin(sub_lows))
        l_idx = c_idx + 1 + rel_l
        swing_low = float(lows[l_idx])

        # CHoCH 고점 대비 최소 6% 이상 하락 조정이 있었는지 확인
        if swing_low >= choch_lvl * 0.94:
            continue

        # l_idx 이후 ~ 현재-2 사이에서 CHoCH 돌파 및 임펄스 최고점(Fib 0.0) 탐색
        if l_idx + 2 >= n - 1:
            continue
        sub_highs = highs[l_idx + 1 : n - 1]
        rel_h = int(np.argmax(sub_highs))
        h_idx = l_idx + 1 + rel_h
        swing_high = float(highs[h_idx])

        # 구조전환(CHoCH) 돌파 조건: 임펄스 고점이 기존 CHoCH 고점을 최소 2% 이상 상향 돌파
        if swing_high <= choch_lvl * 1.02:
            continue

        leg_range = swing_high - swing_low
        if leg_range / (swing_low + 1e-9) < 0.10:
            continue

        # 최초로 CHoCH를 종가 돌파한 캔들 위치 찾기
        break_candidates = np.where(closes[l_idx + 1 : h_idx + 1] > choch_lvl)[0]
        if len(break_candidates) == 0:
            continue
        choch_break_idx = l_idx + 1 + int(break_candidates[0])

        # 피보나치 되돌림 레벨 계산 (0 = swing_high, 1 = swing_low)
        fib_236 = swing_high - 0.236 * leg_range
        fib_382 = swing_high - 0.382 * leg_range
        fib_500 = swing_high - 0.500 * leg_range
        fib_618 = swing_high - 0.618 * leg_range
        fib_786 = swing_high - 0.786 * leg_range

        # 현재 종가(또는 당일 저가 반등)가 피보나치 0.382 ~ 0.65 눌림목 존에 진입했는지 판별
        in_golden_zone = (fib_618 * 0.98 <= close_now <= fib_382 * 1.01) or (
            (low_now <= fib_500 * 1.005) and (close_now >= fib_618 * 0.975) and (close_now <= fib_236)
        )
        # 0.786 아래로 깊게 무너진 경우 제외
        if not in_golden_zone or close_now < fib_786:
            continue

        # 돌파 파동 거래량 vs 눌림목 거래량 감소(건전한 조정) 확인
        imp_vol = float(np.mean(vols[l_idx : h_idx + 1]))
        pb_vol = float(np.mean(vols[h_idx + 1 : idx_now + 1])) if idx_now > h_idx else imp_vol
        vol_dry = pb_vol < imp_vol * 0.90

        # 상승 평행 채널 하단과 Fib 0.5~0.618 구간의 중첩 여부 확인
        ch_up = None
        channel_overlap = False
        if lower_line is not None and lower_line["slope"] > 0:
            ch_up = build_parallel_channel(df, lower_line, mode="up")
            ch_lo_now = ch_up["slope"] * idx_now + ch_up["lower_int"]
            if abs(ch_lo_now - close_now) / (close_now + 1e-9) <= max(0.045, near_pct * 1.3):
                channel_overlap = True

        # Fib 0.559(0.5~0.618 정중앙)에 가까울수록 높은 점수
        fib_ratio_now = (swing_high - close_now) / (leg_range + 1e-9)
        dist_center = abs(fib_ratio_now - 0.559)
        score = 78.0 - dist_center * 45.0
        if vol_dry:
            score += 7.0
        if channel_overlap:
            score += 10.0
        if close_now >= open_now:  # 눌림목 구간 양봉 반등 시 가산
            score += 4.0
        score = round(min(99.0, max(65.0, score)), 1)

        if score > best_score:
            best_score = score
            stop_lvl = round(min(fib_786, fib_618 * 0.965), 2)
            t1 = round(swing_high, 2)
            ext_target = swing_high + 0.382 * leg_range
            if ch_up is not None:
                ch_up_now = ch_up["slope"] * idx_now + ch_up["upper_int"]
                t2 = round(max(ext_target, ch_up_now), 2)
            else:
                t2 = round(ext_target, 2)

            overlap_txt = " + 상승 채널 하단 지지 중첩!" if channel_overlap else ""
            dry_txt = " · 눌림목 거래량 감소" if vol_dry else ""
            best_setup = {
                "score": score,
                "reason": (
                    f"CHoCH({choch_lvl:,.0f}) 돌파 후 피보나치 {fib_ratio_now*100:.1f}% "
                    f"(0.5–0.618 황금구간: {fib_618:,.0f}–{fib_500:,.0f}) 눌림목{dry_txt}{overlap_txt}"
                ),
                "channel": ch_up,
                "lower_line": lower_line if channel_overlap else None,
                "choch_fib": {
                    "choch_idx": c_idx,
                    "choch_break_idx": choch_break_idx,
                    "choch_lvl": choch_lvl,
                    "low_idx": l_idx,
                    "high_idx": h_idx,
                    "swing_low": swing_low,
                    "swing_high": swing_high,
                    "fib_236": fib_236,
                    "fib_382": fib_382,
                    "fib_500": fib_500,
                    "fib_618": fib_618,
                    "fib_786": fib_786,
                    "stop_lvl": stop_lvl,
                },
                "plan": {
                    "entry": close_now,
                    "split2": round(fib_618, 2),
                    "stop": stop_lvl,
                    "target1": t1,
                    "target2": t2,
                },
            }

    return best_setup


def detect_micro_w_pattern(df: pd.DataFrame, upper_line: dict | None, vol_mult: float = 1.5):
    """
    ⑪ 미시파동(약 3개월 = 60거래일) W형(쌍바닥·짝궁뎅이 저점 상향) 반등 및 파란 지붕 돌파 탐지:
    - 60거래일 내 두 번의 의미 있는 저점(L1, L2)이 형성되고 L2 >= L1 * 0.975 (쌍바닥 또는 저점 높인 W형)
    - 두 저점 사이의 중간 고점(넥라인) 또는 하락 상단('파란 지붕')을 양봉 돌파하거나 돌파 직전 반등 확인
    """
    n = len(df)
    if n < 45:
        return None

    win = min(65, n)
    sub = df.iloc[-win:]
    lows = sub["Low"].values
    highs = sub["High"].values
    closes = sub["Close"].values
    opens = sub["Open"].values
    vols = sub["Volume"].values
    m = len(sub)

    close_now = float(closes[-1])
    open_now = float(opens[-1])
    vol_now = float(vols[-1])
    vol_ma20 = float(np.mean(vols[-21:-1])) if m >= 21 else float(np.mean(vols))
    vol_ratio = vol_now / (vol_ma20 + 1e-9)

    # 전반부(0 ~ m*0.55) 저점 L1, 후반부(m*0.45 ~ m-2) 저점 L2 탐색
    split_mid = int(m * 0.5)
    if split_mid < 10 or m - split_mid < 10:
        return None

    idx1 = int(np.argmin(lows[:split_mid]))
    idx2 = split_mid + int(np.argmin(lows[split_mid : m - 1]))
    if idx2 - idx1 < 10:
        return None

    l1 = float(lows[idx1])
    l2 = float(lows[idx2])

    # W형 조건: 두 번째 저점이 첫 번째 저점을 크게 깨지 않거나(-2.5% 이내) 오히려 살짝 높임(짝궁뎅이 W형)
    if l2 < l1 * 0.975 or l2 > l1 * 1.15:
        return None

    # L1과 L2 사이 중간 고점(W의 가운데 꼭짓점 = 넥라인)
    neck = float(np.max(highs[idx1 : idx2 + 1]))
    if neck <= max(l1, l2) * 1.05:
        return None

    # 현재 주가가 L2 이후 반등하여 넥라인 부근(96% 이상) 도달 또는 돌파했는지 확인
    if close_now < neck * 0.96 or close_now < open_now:
        return None

    higher_low = l2 >= l1 * 1.005
    broke_neck = close_now > neck
    broke_blue_roof = False
    if upper_line is not None and upper_line["slope"] < 0:
        roof_now = upper_line["slope"] * (n - 1) + upper_line["intercept"]
        if close_now > roof_now:
            broke_blue_roof = True

    score = 75.0
    if higher_low:
        score += 7.0
    if broke_neck:
        score += 8.0
    if broke_blue_roof:
        score += 8.0
    if vol_ratio >= vol_mult:
        score += 4.0
    score = round(min(98.0, score), 1)

    shape_txt = "저점 높인 짝궁뎅이 W형" if higher_low else "쌍바닥 W형"
    roof_txt = " + 파란 지붕 돌파!" if broke_blue_roof else (" + 넥라인 돌파" if broke_neck else " · 넥라인 돌파 직전")
    stop_lvl = round(min(l1, l2) * 0.97, 2)
    t1 = round(neck + (neck - min(l1, l2)) * 0.618, 2)
    t2 = round(neck + (neck - min(l1, l2)) * 1.0, 2)

    return {
        "score": score,
        "reason": f"미시파동(3개월) {shape_txt} (저점 {l1:,.0f}→{l2:,.0f}, 넥라인 {neck:,.0f}){roof_txt}",
        "plan": {
            "entry": close_now,
            "split2": round(l2, 2),
            "stop": stop_lvl,
            "target1": t1,
            "target2": t2,
        },
    }


def detect_gc_first_pullback(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04):
    """
    ⑫ 20일선·60일선 골든크로스 후 첫 눌림 (20일선 지지 + 거래량 마름) 포착:
    1) 최근 3~22거래일 내 20일 이동평균선이 60일 이동평균선을 상향 돌파(① 골든크로스)
    2) 골든크로스 전후(±2봉)에 20일 평균 대비 거래량 증가(① 거래량 증가) 동반 확인
    3) 돌파 후 직전 고점 형성 뒤, 20일선 위로 내려오는 '첫 번째 눌림목' 구간 진입
    4) 현재 캔들이 상승 중인 20일선 위에서 지지(② 20일선 지지)를 받으면서 거래량이 급감(② 거래량 마름)
    """
    n = len(df)
    if n < 65:
        return None

    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    closes = df["Close"].values
    vols = df["Volume"].values
    ma20 = df["MA20"].values
    ma60 = df["MA60"].values

    idx_now = n - 1
    if np.isnan(ma20[idx_now]) or np.isnan(ma60[idx_now]):
        return None

    close_now = float(closes[idx_now])
    low_now = float(lows[idx_now])
    open_now = float(opens[idx_now])
    vol_now = float(vols[idx_now])
    ma20_now = float(ma20[idx_now])
    ma60_now = float(ma60[idx_now])

    # 현재 정배열 유지 (MA20 > MA60)
    if ma20_now <= ma60_now:
        return None

    # 최근 3 ~ 35거래일 사이에서 가장 최근 20일선·60일선 골든크로스 탐색
    gc_idx = None
    start_scan = max(21, n - 36)
    for k in range(n - 3, start_scan - 1, -1):
        if np.isnan(ma20[k]) or np.isnan(ma60[k]) or np.isnan(ma20[k - 1]) or np.isnan(ma60[k - 1]):
            continue
        if ma20[k - 1] <= ma60[k - 1] and ma20[k] > ma60[k]:
            gc_idx = k
            break

    if gc_idx is None:
        return None

    # 골든크로스 이후 20일선이 계속 우상향 중인지 확인
    if ma20_now < float(ma20[gc_idx]):
        return None

    # ① 골든크로스 전후(±2봉) 거래량 증가 확인
    gc_win_start = max(0, gc_idx - 2)
    gc_win_end = min(n - 1, gc_idx + 3)
    base_vol = float(np.mean(vols[max(0, gc_win_start - 20) : max(1, gc_win_start)]))
    gc_peak_vol = float(np.max(vols[gc_win_start:gc_win_end]))
    gc_vol_ratio = gc_peak_vol / (base_vol + 1e-9)
    if gc_vol_ratio < max(1.3, vol_mult * 0.9):
        return None

    # 골든크로스 이후 ~ 직전 봉 사이에서 상승 고점(peak_idx) 탐색
    if gc_idx >= idx_now - 1:
        return None
    post_gc_highs = highs[gc_idx:idx_now]
    rel_peak = int(np.argmax(post_gc_highs))
    peak_idx = gc_idx + rel_peak
    peak_high = float(highs[peak_idx])

    # 고점이 골든크로스 당시 20일선보다 최소 3% 이상 상승했었는지 & 현재는 고점 대비 눌림 상태인지 확인
    if peak_high < float(ma20[gc_idx]) * 1.03 or peak_idx >= idx_now:
        return None
    if close_now >= peak_high * 0.995:
        return None

    # '첫 눌림' 검증: 골든크로스부터 고점 형성까지 20일선을 크게 이탈한 적이 없어야 함
    if peak_idx > gc_idx:
        seg_closes = closes[gc_idx : peak_idx + 1]
        seg_ma20 = ma20[gc_idx : peak_idx + 1]
        if np.any(seg_closes < seg_ma20 * 0.98):
            return None

    # ② 20일선 지지 확인: 저가 또는 종가가 20일선 근접 영역까지 내려왔고, 종가는 20일선 위(또는 -1.5% 이내) 방어
    tol_upper = max(0.03, near_pct * 0.85)
    touched_near_ma20 = (low_now <= ma20_now * (1.0 + tol_upper)) or (close_now <= ma20_now * (1.0 + tol_upper))
    held_above_ma20 = close_now >= ma20_now * 0.985
    if not (touched_near_ma20 and held_above_ma20):
        return None

    # ② 거래량 마름 확인: 당일 거래량이 골든크로스 거래량 대비 55% 이하 & 최근 20일 평균 대비 감소
    vol_ma20_now = float(np.mean(vols[-21:-1])) if n >= 21 else base_vol
    dry_vs_gc = vol_now / (gc_peak_vol + 1e-9)
    dry_vs_avg = vol_now / (vol_ma20_now + 1e-9)
    if not (dry_vs_gc <= 0.60 and dry_vs_avg <= 0.90):
        return None

    # 점수 산출 (거래량 마름 정도 + 20일선 밀착 지지 + 양봉/도지 반등 여부)
    ma20_gap_pct = abs(close_now - ma20_now) / (ma20_now + 1e-9)
    score = 80.0
    score += max(0.0, (0.60 - dry_vs_gc) * 20.0)        # 거래량이 마를수록 가점
    score += max(0.0, (0.03 - ma20_gap_pct) * 200.0)    # 20일선에 바짝 붙을수록 가점
    if close_now >= open_now:                           # 지지 양봉/도지 마감 시 가점
        score += 4.0
    if gc_vol_ratio >= 2.0:                             # 골든크로스 거래량 폭발 강도 가점
        score += 3.0
    score = round(min(99.0, max(72.0, score)), 1)

    days_since_gc = idx_now - gc_idx
    dry_pct = (1.0 - dry_vs_gc) * 100.0
    split2_lvl = round(ma60_now, 2)
    stop_lvl = round(min(ma20_now, ma60_now) * 0.97, 2)
    t1 = round(peak_high, 2)
    t2 = round(max(peak_high * 1.12, peak_high + (peak_high - ma20_now)), 2)

    return {
        "score": score,
        "reason": (
            f"{days_since_gc}거래일 전 20·60일선 골든크로스(거래량 {gc_vol_ratio:.1f}배) 후 "
            f"첫 눌림 20일선({ma20_now:,.0f}) 지지 · 거래량 {dry_pct:.0f}% 급감(마름)"
        ),
        "gc_pullback": {
            "gc_idx": gc_idx,
            "peak_idx": peak_idx,
            "pullback_start_idx": min(idx_now, peak_idx + 1),
            "pullback_end_idx": idx_now,
            "ma20_now": ma20_now,
            "ma60_now": ma60_now,
            "peak_high": peak_high,
        },
        "plan": {
            "entry": close_now,
            "split2": split2_lvl,
            "stop": stop_lvl,
            "target1": t1,
            "target2": t2,
        },
    }


def detect_elliott_abc_impulse(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04, strict_w4: bool = True):
    """
    ⑬ 엘리어트 조정파동(240일선 상승 + A-B-C 조정 완료) 후 1·2·4파 매수타점 및 5파 매도선 탐지:
    1) 전제 조건: 240일 이동평균선(MA240) 우상향 유지 ('240선 상승')
    2) A-B-C 조정 완료: 고점(Start) -> A파 저점 -> B파 반등 고점 -> C파 최종 저점('손절' 기준선) 형성
    3) 추세 전환 돌파: C파 직전 반등 고점(초록 '돌파' 기준선)을 상향 돌파하며 상승 추진 파동 개시
    4) 매수타점 판별:
       - [1차 매수타점] C파 완료 후 돌파 기준선 상향 돌파 직후(1파 초입)
       - [2차 매수타점] 1파 고점 형성 후 20일선('20선 상승') 위에서 2파 눌림목 지지
       - [3차 매수타점] 3파 고점 형성 후 20일선('20선 상승') 위에서 4파 눌림목 지지
    5) 목표가: 엘리어트 5파 목표 매도선('5 - 매도') 산출
    """
    n = len(df)
    if n < 55:
        return None

    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    closes = df["Close"].values
    vols = df["Volume"].values
    ma20 = df["MA20"].values
    ma60 = df["MA60"].values
    ma120 = df["MA120"].values
    ma240 = df["MA240"].values if "MA240" in df.columns else np.full(n, np.nan)

    idx_now = n - 1
    close_now = float(closes[idx_now])
    low_now = float(lows[idx_now])
    open_now = float(opens[idx_now])
    vol_now = float(vols[idx_now])

    if np.isnan(ma20[idx_now]) or np.isnan(ma60[idx_now]):
        return None
    ma20_now = float(ma20[idx_now])

    # 1) 240일선 우상향 검증 (데이터가 240봉 미만인 신규상장주는 120일선·60일선 우상향으로 대체)
    ma240_rising = False
    ma_long_label = "240일선"
    if not np.isnan(ma240[idx_now]):
        ref_idx = max(0, idx_now - 20)
        while ref_idx < idx_now and np.isnan(ma240[ref_idx]):
            ref_idx += 1
        if ref_idx < idx_now and float(ma240[idx_now]) > float(ma240[ref_idx]):
            # 현재 주가가 240일선 위이거나 240일선 부근(-3.5% 이내)에서 지지 반등 중이어야 함
            if close_now >= float(ma240[idx_now]) * 0.965:
                ma240_rising = True
    elif not np.isnan(ma120[idx_now]):
        ref_idx = max(0, idx_now - 20)
        while ref_idx < idx_now and np.isnan(ma120[ref_idx]):
            ref_idx += 1
        if ref_idx < idx_now and float(ma120[idx_now]) > float(ma120[ref_idx]) and close_now >= float(ma120[idx_now]) * 0.97:
            ma240_rising = True
            ma_long_label = "120일선(장기)"

    if not ma240_rising:
        return None

    # 최근 20일선 우상향 여부 ('20선 상승')
    ma20_ref = float(ma20[max(0, idx_now - 5)]) if not np.isnan(ma20[max(0, idx_now - 5)]) else ma20_now
    ma20_rising = ma20_now >= ma20_ref * 0.992

    vol_ma20 = float(np.mean(vols[-21:-1])) if n >= 21 else float(np.mean(vols))
    vol_ratio = vol_now / (vol_ma20 + 1e-9)

    look_start = max(0, n - 85)
    best_setup = None
    best_score = -1.0

    # A-B-C 조정파동 탐색:
    # Start 고점(s_idx) -> A파 저점(a_idx) -> B파 고점(b_idx) -> C파 저점(c_idx)
    for s_idx in range(look_start + 2, n - 18):
        local_s = highs[max(look_start, s_idx - 3) : min(n, s_idx + 4)]
        if highs[s_idx] < np.max(local_s):
            continue
        p_start = float(highs[s_idx])

        # A파 국소 스윙 저점 탐색: s_idx 이후 최소 6% 이상 하락 후 반등하는 첫 스윙 저점
        if s_idx + 4 >= n - 12:
            continue
        a_idx = None
        for k_a in range(s_idx + 3, n - 11):
            win_a = lows[max(s_idx + 1, k_a - 3) : min(n - 8, k_a + 4)]
            if lows[k_a] <= np.min(win_a) and lows[k_a] <= p_start * 0.94:
                a_idx = k_a
                break
        if a_idx is None:
            continue
        p_a = float(lows[a_idx])

        # B파 국소 스윙 고점 탐색: a_idx 이후 반등하여 국소 고점을 형성 (Start 고점 이하)
        if a_idx + 3 >= n - 8:
            continue
        b_idx = None
        for k_b in range(a_idx + 3, n - 7):
            win_b = highs[max(a_idx + 1, k_b - 3) : min(n - 4, k_b + 4)]
            if highs[k_b] >= np.max(win_b) and highs[k_b] >= p_a * 1.03:
                b_idx = k_b
                break
        if b_idx is None:
            continue
        p_b = float(highs[b_idx])
        if p_b > p_start * 1.015:
            continue

        # C파 최종 저점: b_idx 이후 ~ n-2 사이에서 최종 조정 저점
        if b_idx + 3 >= n - 2:
            continue
        seg_c = lows[b_idx + 2 : n - 1]
        c_idx = b_idx + 2 + int(np.argmin(seg_c))
        p_c = float(lows[c_idx])

        # C파 저점은 B파 고점 대비 최소 5% 이상 하락해야 하며, A파 저점 부근 또는 하회(p_c <= p_a * 1.02)
        if p_c > p_b * 0.95 or p_c > p_a * 1.02:
            continue

        # 현재 주가가 C파 저점을 훼손하지 않고 위에서 움직이고 있는지 확인
        if close_now <= p_c * 1.01 or np.min(lows[c_idx + 1 :]) < p_c * 0.985:
            continue

        # 초록색 '돌파' 기준선 설정:
        # B -> C 구간 내 의미 있는 내부 반등 고점(C파 4파 고점)이 있으면 그 고점을, 없으면 B파 고점을 사용
        break_idx = b_idx
        break_lvl = p_b
        if c_idx - b_idx >= 6:
            inner_highs = highs[b_idx + 2 : c_idx - 1]
            if len(inner_highs) > 0:
                rel_in = int(np.argmax(inner_highs))
                cand_lvl = float(inner_highs[rel_in])
                if cand_lvl >= p_c * 1.04:
                    break_idx = b_idx + 2 + rel_in
                    break_lvl = cand_lvl

        # C파 저점 이후 돌파 기준선(break_lvl)을 상향 돌파했는지 확인
        post_c_closes = closes[c_idx + 1 :]
        post_c_highs = highs[c_idx + 1 :]
        broke_indices = np.where(post_c_closes > break_lvl)[0]
        if len(broke_indices) == 0:
            continue
        first_break_idx = c_idx + 1 + int(broke_indices[0])

        # C파 이후 추진 파동(1파 · 2파 · 3파 · 4파) 구조 판별
        # 1파 고점 탐색: first_break_idx 이후 처음으로 꺾이는 첫 국소 고점(Wave 1 peak)
        w1_idx = first_break_idx
        for k in range(first_break_idx, min(n - 1, first_break_idx + 14)):
            if highs[k] >= highs[w1_idx]:
                w1_idx = k
            elif k >= w1_idx + 2 and highs[k] < highs[w1_idx] * 0.99:
                break
        p_w1 = float(highs[w1_idx])
        w1_len = max(p_w1 - p_c, 1e-6)

        stage_name = ""
        stage_badge = ""
        w2_idx = None
        p_w2 = None
        w3_idx = None
        p_w3 = None
        w4_idx = None
        p_w4 = None
        score = 78.0

        # Case A: 돌파 직후 1차 매수타점 (1파 초입, w1_idx가 최근 2봉 이내)
        if idx_now - first_break_idx <= 3 and w1_idx >= idx_now - 1:
            if close_now <= break_lvl * 1.08:
                stage_name = "1차 매수타점 (C파 완료·돌파선 상향 돌파)"
                stage_badge = "1차 매수(돌파)"
                score += 8.0 + (5.0 if vol_ratio >= vol_mult else 0.0)

        # Case B / C: 1파 고점 이후 눌림목(2파) 또는 3파 고점 이후 눌림목(4파) 진행 중
        if not stage_name and w1_idx < idx_now - 1:
            # 1파 고점 이후 최저점 = 2파 저점 후보
            sub_after_w1 = lows[w1_idx + 1 :]
            rel_w2 = int(np.argmin(sub_after_w1))
            w2_idx = w1_idx + 1 + rel_w2
            p_w2 = float(lows[w2_idx])

            # 2파 저점은 C파 저점(손절선)을 깨지 않아야 함 (엘리어트 절대 원칙)
            if p_w2 <= p_c:
                continue

            # 2파 저점 이후에 1파 고점을 넘어서는 3파가 이미 나왔는지 확인
            if w2_idx < idx_now - 2 and float(np.max(highs[w2_idx + 1 : idx_now])) > p_w1 * 1.02:
                rel_w3 = int(np.argmax(highs[w2_idx + 1 : idx_now]))
                w3_idx = w2_idx + 1 + rel_w3
                p_w3 = float(highs[w3_idx])

                # 현재 3파 고점 이후 4파 눌림목(20일선 지지) 구간인지 확인
                w4_idx = idx_now
                p_w4 = low_now
                near_ma20_w4 = (low_now <= ma20_now * (1.0 + near_pct)) and (close_now >= ma20_now * 0.985)
                if strict_w4:
                    post_w3_low = float(np.min(lows[w3_idx + 1 : idx_now + 1]))
                    above_w1_overlap = post_w3_low > p_w1  # 원전 엄격 원칙: 4파 저점 > 1파 고점
                    w4_mode_txt = "저점>1파고점 엄격"
                else:
                    post_w3_close = float(np.min(closes[w3_idx + 1 : idx_now + 1]))
                    above_w1_overlap = post_w3_close >= p_w1  # 완화 모드: 종가 1파 고점 유지
                    w4_mode_txt = "종가≥1파고점 유지"
                if near_ma20_w4 and above_w1_overlap and close_now < p_w3 * 0.99:
                    stage_name = f"3차 매수타점 (3파 후 4파 눌림 · 20일선 지지 · {w4_mode_txt})"
                    stage_badge = "3차 매수(4파·20선)"
                    score += 14.0 + (4.0 if ma20_rising else 0.0)
            else:
                # 현재 1파 고점 이후 2파 눌림목(20일선 지지) 구간인지 확인
                near_ma20_w2 = (low_now <= ma20_now * (1.0 + near_pct)) and (close_now >= ma20_now * 0.98)
                fib_retrace_w1 = (p_w1 - close_now) / w1_len
                if near_ma20_w2 and (0.20 <= fib_retrace_w1 <= 0.72):
                    w2_idx = idx_now
                    p_w2 = low_now
                    stage_name = "2차 매수타점 (1파 후 2파 눌림 · 20일선 지지)"
                    stage_badge = "2차 매수(2파·20선)"
                    score += 11.0 + (4.0 if ma20_rising else 0.0)

        if not stage_name:
            continue

        if close_now >= open_now:
            score += 3.0
        score = round(min(99.0, score), 1)

        if score > best_score:
            best_score = score
            stop_lvl = round(p_c * 0.985, 2)
            # 엘리어트 5파 목표 매도선('5 - 매도') 산출
            if p_w3 is not None:
                t1 = round(p_w3, 2)
                wave5_target = round(max(p_start, p_w3 + 0.618 * w1_len), 2)
            else:
                t1 = round(max(p_w1, p_b), 2)
                wave5_target = round(max(p_start, p_c + 2.0 * w1_len), 2)

            split2_lvl = round(max(ma20_now, break_lvl) if close_now > break_lvl else p_c * 1.02, 2)
            best_setup = {
                "score": score,
                "reason": (
                    f"{ma_long_label} 상승 중 A-B-C 조정 완료(C저점 {p_c:,.0f}) → "
                    f"**{stage_name}** · 5파 목표 매도선 {wave5_target:,.0f}"
                ),
                "elliott": {
                    "s_idx": s_idx,
                    "p_start": p_start,
                    "a_idx": a_idx,
                    "p_a": p_a,
                    "b_idx": b_idx,
                    "p_b": p_b,
                    "c_idx": c_idx,
                    "p_c": p_c,
                    "break_idx": break_idx,
                    "break_lvl": break_lvl,
                    "first_break_idx": first_break_idx,
                    "w1_idx": w1_idx,
                    "p_w1": p_w1,
                    "w2_idx": w2_idx,
                    "p_w2": p_w2,
                    "w3_idx": w3_idx,
                    "p_w3": p_w3,
                    "w4_idx": w4_idx,
                    "p_w4": p_w4,
                    "stage_badge": stage_badge,
                    "stop_lvl": stop_lvl,
                    "wave5_target": wave5_target,
                },
                "plan": {
                    "entry": close_now,
                    "split2": split2_lvl,
                    "stop": stop_lvl,
                    "target1": t1,
                    "target2": wave5_target,
                },
            }

    return best_setup


def detect_breakout_fail_fib_support(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04):
    """
    ⑭ 고점 돌파 실패(Breakout Fail) 후 피보나치 0.5~0.618 지지 반등 포착:
    1) 직전 스윙 고점 저항선(resist_lvl) 형성 후 U자/V자 조정 저점(Fib 1.0) 형성
    2) 저점에서 출발한 상승 파동이 직전 고점 저항선(resist_lvl)을 상향 돌파하며 단기 고점(Fib 0.0) 기록
    3) 돌파에 안착하지 못하고 다시 저항선 아래로 밀려남 (Breakout Fail)
    4) 직전 상승 파동(저점 -> 돌파 고점)의 피보나치 0.50~0.618 황금 지지 구간에서 하락을 멈추고 지지 반등 확인
       (0.618 아래를 종가로 이탈하면 관망 처리하여 제외)
    """
    n = len(df)
    if n < 35:
        return None

    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    close_now = float(closes[idx_now])
    low_now = float(lows[idx_now])
    high_now = float(highs[idx_now])
    open_now = float(opens[idx_now])

    look_start = max(0, n - 75)
    best_setup = None
    best_score = -1.0

    # 직전 고점 저항선(resist_idx, resist_lvl) 탐색
    for r_idx in range(look_start + 3, n - 10):
        win_r = highs[max(look_start, r_idx - 3) : min(n, r_idx + 4)]
        if highs[r_idx] < np.max(win_r):
            continue
        resist_lvl = float(highs[r_idx])

        # r_idx 이후 ~ 현재-5 사이에서 조정 바닥 저점(Fib 1.0) 탐색
        if r_idx + 3 >= n - 5:
            continue
        sub_lows = lows[r_idx + 2 : n - 4]
        l_idx = r_idx + 2 + int(np.argmin(sub_lows))
        swing_low = float(lows[l_idx])

        # 저항선 대비 최소 8% 이상 하락 조정이 선행되었는지 확인
        if swing_low > resist_lvl * 0.92:
            continue

        # l_idx 이후 ~ 현재-2 사이에서 저항선을 돌파한 단기 고점(Fib 0.0, Breakout Fail 꼭짓점) 탐색
        if l_idx + 2 >= n - 1:
            continue
        sub_highs = highs[l_idx + 1 : n - 1]
        p_idx = l_idx + 1 + int(np.argmax(sub_highs))
        swing_high = float(highs[p_idx])

        # 고점 돌파 조건: swing_high가 직전 저항선(resist_lvl)을 최소 0.5% 이상 ~ 18% 이내로 돌파(가짜 돌파 범위)
        if not (resist_lvl * 1.005 <= swing_high <= resist_lvl * 1.18):
            continue

        # 저항선 위에서 실제로 고점 돌파가 일어났는지(고가 돌파) 확인
        if np.max(highs[l_idx + 1 : p_idx + 1]) <= resist_lvl:
            continue

        # Breakout Fail 조건: 돌파 고점(p_idx) 이후 다시 저항선(resist_lvl) 아래로 밀려났음
        if close_now >= resist_lvl * 0.998 or idx_now <= p_idx:
            continue

        leg_range = swing_high - swing_low
        if leg_range / (swing_low + 1e-9) < 0.10:
            continue

        # 피보나치 되돌림 계산 (0.0 = swing_high, 1.0 = swing_low)
        fib_382 = swing_high - 0.382 * leg_range
        fib_500 = swing_high - 0.500 * leg_range
        fib_618 = swing_high - 0.618 * leg_range
        fib_786 = swing_high - 0.786 * leg_range

        # 핵심 규칙: "0.5~0.618에서 멈추면 매수. 그 아래를 깨면 관망입니다."
        # 1) 돌파 고점 이후 종가 기준으로 Fib 0.618 아래를 깬 적이 없어야 함
        post_peak_closes = closes[p_idx + 1 :]
        if np.min(post_peak_closes) < fib_618 * 0.985:
            continue

        # 2) 현재 종가 또는 당일 저가가 Fib 0.50~0.618 황금 지지 구간에 안착/반등 중인지 판별
        in_fib_zone = (fib_618 * 0.985 <= close_now <= fib_500 * 1.02) or (
            (low_now <= fib_500 * 1.005) and (close_now >= fib_618 * 0.985) and (close_now <= fib_382)
        )
        if not in_fib_zone:
            continue

        # 눌림목 구간 거래량 감소 및 지지 캔들(양봉 또는 긴 아랫꼬리) 확인
        imp_vol = float(np.mean(vols[l_idx : p_idx + 1]))
        pb_vol = float(np.mean(vols[p_idx + 1 : idx_now + 1]))
        vol_dry = pb_vol < imp_vol * 0.88

        c_rng = max(high_now - low_now, 1e-9)
        lower_tail = (min(open_now, close_now) - low_now) / c_rng
        has_support_candle = (close_now >= open_now) or (lower_tail >= 0.35)

        fib_ratio_now = (swing_high - close_now) / (leg_range + 1e-9)
        dist_center = abs(fib_ratio_now - 0.559)

        score = 81.0 - dist_center * 40.0
        if vol_dry:
            score += 7.0
        if has_support_candle:
            score += 6.0
        if fib_500 <= resist_lvl <= swing_high:  # 돌파 실패 폭이 간결한 전형적 패턴 가점
            score += 3.0
        score = round(min(99.0, max(70.0, score)), 1)

        if score > best_score:
            best_score = score
            stop_lvl = round(fib_618 * 0.98, 2)  # Fib 0.618 하회 시 관망·손절 기준
            t1 = round(resist_lvl, 2)
            t2 = round(max(swing_high, swing_high + 0.272 * leg_range), 2)

            dry_txt = " · 눌림 거래량 감소" if vol_dry else ""
            candle_txt = " · 지지 반등캔들" if has_support_candle else ""
            best_setup = {
                "score": score,
                "reason": (
                    f"직전 고점({resist_lvl:,.0f}) 돌파 실패 후 상승 파동 피보나치 {fib_ratio_now*100:.1f}% "
                    f"(0.5–0.618 지지존: {fib_618:,.0f}–{fib_500:,.0f}) 멈춤 확인{dry_txt}{candle_txt}"
                ),
                "breakout_fail": {
                    "r_idx": r_idx,
                    "resist_lvl": resist_lvl,
                    "l_idx": l_idx,
                    "swing_low": swing_low,
                    "p_idx": p_idx,
                    "swing_high": swing_high,
                    "fib_382": fib_382,
                    "fib_500": fib_500,
                    "fib_618": fib_618,
                    "fib_786": fib_786,
                    "stop_lvl": stop_lvl,
                },
                "plan": {
                    "entry": close_now,
                    "split2": round(fib_618, 2),
                    "stop": stop_lvl,
                    "target1": t1,
                    "target2": t2,
                },
            }

    return best_setup


def detect_marubozu_base_candle_pullback(
    df: pd.DataFrame,
    vol_mult: float = 1.5,
    near_pct: float = 0.04,
    is_intraday: bool = False,
) -> tuple[dict | None, list[str], dict | None]:
    """
    ⑮ 1.5배 거래량 장대양봉 기준봉 시가 지지 진입 & 장대양 붕괴 시 반등 매도 경고:
    1) 최근 1~8봉(일봉 또는 5m/15m 분봉) 내 직전 20봉 평균 대비 1.5배(vol_mult) 이상 거래량을 동반한
       꽉 찬 장대양봉(기준봉) 출현 -> 장대양봉 시가(빨간 점선)를 생명선으로 설정
    2) [진입 신호] 기준봉 이후 1~5봉 되돌림 구간에서 장대양봉 시가(빨간 점선)를 이탈하지 않고 지지 시 매수 포착
    3) [붕괴 경고] 장대양봉 시가 아래로 종가 이탈('장대양 붕괴') 발생 시 신규 진입 차단 +
       무너진 장대양봉 시가 부근으로 반등할 때 '장대양 붕괴 시 → 반등 매도' 경고 발령
    Returns: (support_signal_dict | None, warnings_list, base_candle_vis_dict | None)
    """
    n = len(df)
    if n < 25:
        return None, [], None

    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    close_now = float(closes[idx_now])
    low_now = float(lows[idx_now])
    high_now = float(highs[idx_now])
    open_now = float(opens[idx_now])
    vol_now = float(vols[idx_now])

    min_body_pct = 0.012 if is_intraday else 0.030
    req_vol_mult = max(1.5, vol_mult)

    # 최근 1 ~ 8봉 전 범위에서 가장 최근의 1.5배 거래량 장대양봉(기준봉) 탐색
    scan_start = max(20, n - 9)
    base_idx = None
    base_vol_x = 0.0
    base_body_pct = 0.0

    for k in range(n - 2, scan_start - 1, -1):
        o_k = float(opens[k])
        c_k = float(closes[k])
        h_k = float(highs[k])
        l_k = float(lows[k])
        if o_k <= 0 or c_k <= o_k:
            continue

        body_pct = (c_k - o_k) / o_k
        c_rng = max(h_k - l_k, 1e-9)
        body_ratio = (c_k - o_k) / c_rng
        upper_shadow = (h_k - c_k) / c_rng

        prev_v_avg = float(np.mean(vols[k - 20 : k]))
        v_x = float(vols[k]) / (prev_v_avg + 1e-9)

        if body_pct >= min_body_pct and body_ratio >= 0.50 and upper_shadow <= 0.35 and v_x >= req_vol_mult:
            base_idx = k
            base_vol_x = v_x
            base_body_pct = body_pct
            break

    if base_idx is None:
        return None, [], None

    base_open = float(opens[base_idx])
    base_close = float(closes[base_idx])
    base_high = float(highs[base_idx])
    base_mid = (base_open + base_close) / 2.0
    base_vol = float(vols[base_idx])
    bars_since = idx_now - base_idx

    post_closes = closes[base_idx + 1 :]
    post_lows = lows[base_idx + 1 :]

    # 장대양봉 시가(빨간 점선) 붕괴 여부 판정
    broke_base_open = bool(np.min(post_closes) < base_open * 0.995) or (close_now < base_open * 0.995)

    vis_meta = {
        "b_idx": base_idx,
        "base_open": base_open,
        "base_mid": base_mid,
        "base_close": base_close,
        "base_high": base_high,
        "vol_x": base_vol_x,
        "body_pct": base_body_pct * 100.0,
        "status": "broken" if broke_base_open else "support",
    }

    # Case A: 장대양 붕괴 발생 -> 반등 매도 경고 발령 (신규 진입 금지)
    if broke_base_open:
        dist_to_open = (close_now - base_open) / (base_open + 1e-9)
        if -0.04 <= dist_to_open <= 0.012:
            warn_msg = (
                f"🚨 [장대양 붕괴 → 반등 매도 경고] {bars_since}봉 전 1.5배량({base_vol_x:.1f}배) 장대양봉 시가({base_open:,.2f}) "
                f"붕괴 후 저항선 부근({dist_to_open*100:+.1f}%) 반등 중 — 보유 물량 반등 매도 / 신규 진입 금지!"
            )
        else:
            warn_msg = (
                f"⚠️ [장대양 붕괴 경고] {bars_since}봉 전 1.5배량({base_vol_x:.1f}배) 기준봉 시가({base_open:,.2f}) 이탈 — "
                f"신규 매수 보류, {base_open:,.2f} 부근 기술적 반등 시 매도 대응"
            )
        return None, [warn_msg], vis_meta

    # Case B: 되돌림 안 깨지면 -> 진입! (1~5봉 내 눌림목에서 장대양봉 시가 위 지지 확인)
    if bars_since > 5:
        return None, [], vis_meta

    # 과도한 급등 추격 방지 (기준봉 고가 대비 +4% 이내 눌림/횡보 구간만 포착)
    if close_now > base_high * 1.04:
        return None, [], vis_meta

    # 저가 역시 기준봉 시가를 크게 깨지 않았는지 확인
    if float(np.min(post_lows)) < base_open * 0.99:
        return None, [], vis_meta

    vol_dry_ratio = vol_now / (base_vol + 1e-9)
    vol_dried = vol_dry_ratio <= 0.85
    held_above_mid = close_now >= base_mid * 0.998

    score = 81.0
    if held_above_mid:
        score += 7.0
    if vol_dried:
        score += 6.0
    if close_now >= open_now:
        score += 3.0
    if base_vol_x >= 2.2:
        score += 3.0
    score = round(min(99.0, score), 1)

    zone_txt = f"몸통 50%({base_mid:,.2f}) 상단 초강세 지지" if held_above_mid else f"기준봉 시가({base_open:,.2f}) 빨간점선 방어"
    dry_txt = f" · 거래량 {(1.0 - vol_dry_ratio)*100:.0f}% 감소" if vol_dried else ""
    stop_lvl = round(base_open * 0.985, 2)
    t1 = round(base_high, 2)
    t2 = round(base_high + (base_close - base_open) * 0.618, 2)

    sig_dict = {
        "score": score,
        "reason": (
            f"{bars_since}봉 전 거래량 {base_vol_x:.1f}배 장대양봉(+{base_body_pct*100:.1f}%) 출현 후 "
            f"되돌림 이탈 없이 {zone_txt}{dry_txt} → 진입 타점!"
        ),
        "base_candle": vis_meta,
        "plan": {
            "entry": close_now,
            "split2": round(base_open, 2),
            "stop": stop_lvl,
            "target1": t1,
            "target2": t2,
        },
    }
    return sig_dict, [], vis_meta


def evaluate_combo_priority(sig_types: list[str], warnings: list[str]) -> tuple[str, int, str]:
    """
    ⑮ 장대양봉 기준봉 되돌림, ⑯ 캔들·이평 4대 신호, ⑨ 일목 삼역호전·구름꼬임, ⑰ 오더블럭·FVG, ⑱ 확정패턴 중복 시
    매수·매도 우선순위 등급(A+ / A / B+ / 매수금지 / 매도경고) 자동 산출
    Returns: (grade_badge, priority_rank_score, action_note)
    """
    has_no_buy_warn = any("매수 금지!" in w for w in warnings)
    has_sell_warn = any("[매도!]" in w for w in warnings)
    has_breakdown_warn = any("장대양 붕괴" in w for w in warnings)
    has_23_sr = any("㉓ " in t for t in sig_types)
    has_22_brk = any("㉒ " in t for t in sig_types)
    has_21_bb = any("㉑ 볼린저" in t for t in sig_types)
    has_20_hammer = any("망치형 고가 돌파" in t for t in sig_types)
    has_20_climax = any("클라이맥스 투매 반전" in t for t in sig_types)
    has_19 = any("⑲ 엔벨로프" in t for t in sig_types)
    has_18 = any("⑱ 확정 패턴 돌파" in t for t in sig_types)
    has_17_3 = any("3요소" in t for t in sig_types)
    has_17 = any("⑰ " in t for t in sig_types)
    has_9_3 = any("삼역호전" in t for t in sig_types)
    has_16 = any("⑯ 캔들·이평선 매수신호" in t for t in sig_types)
    has_15 = any("⑮ 장대양봉 기준봉" in t for t in sig_types)
    has_12 = any("⑫ 골든크로스 첫눌림" in t for t in sig_types)
    has_8 = any("⑧ 20일선 돌파" in t for t in sig_types)
    has_14 = any("⑭ 돌파실패" in t for t in sig_types)

    if has_no_buy_warn:
        return "⛔ 매수 금지!", 5, "장기선 우하향 역배열 또는 일목 구름 아래 구간 — 추격 매수 절대 금지"
    if has_sell_warn:
        return "🔴 매도 경고!", 8, "천장 반전 캔들·데드크로스·H&S 넥라인 되돌림·깨진 오더블럭 리테스트 출현 — 익절/청산 우선"
    if has_breakdown_warn and not has_15:
        return "⛔ 관망/반등매도", 10, "장대양봉 시가 붕괴 — 신규 매수 금지, 기준봉 시가 반등 시 매도 우선"

    if (has_15 and has_12) or (has_17_3 and (has_15 or has_9_3 or has_12)):
        return "🏆 A+ (1순위·최상급)", 100, "골든크로스·기준봉·진짜오더블럭(FVG)·삼역호전 최상급 중첩 (비중 100% 최우선 진입)"
    if has_15 and (has_8 or has_16 or has_17 or has_9_3 or has_18 or has_20_hammer or has_22_brk or has_23_sr):
        return "🥇 A (2순위·추세초입)", 90, "기준봉 시가 지지 + 추세돌파/삼역호전/오더블럭/확정패턴 중첩 (비중 70% 분할 진입)"
    if has_17_3 or (has_9_3 and (has_12 or has_8 or has_18)):
        return "🥇 A (SMC·삼역호전 우량)", 89, "진짜 오더블럭 3요소 또는 일목 삼역호전(3신호 점등) 확인"
    if has_15 and has_14:
        return "🥈 B+ (3순위·바닥반전)", 82, "돌파실패 Fib 0.5-0.618 구간 내 신규 기준봉 시가 지지 (비중 50% 보수적 진입)"
    if (has_16 or has_18 or has_17) and (has_12 or has_8 or has_14 or has_9_3):
        return "🥇 A (패턴+추세중첩)", 88, "확정 캔들/오더블럭/삼역호전과 추세 눌림목 조건 동시 충족"
    if has_15:
        return "⭐ A- (기준봉단독)", 75, "1.5배량 장대양봉 시가(빨간점선) 지지 확인 (단독 기준봉 진입)"
    if has_22_brk and has_23_sr:
        return "🥇 A (돌파+지지중첩)", 87, "박스권·전고점 돌파 안착과 저항→지지 전환/20선 눌림 동시 확인"
    if has_16 or has_18 or has_17 or has_9_3 or has_20_hammer or has_22_brk:
        return "🟢 A- (확정신호)", 74, "일목 삼역호전 · 오더블럭 · 박스권/전고점 돌파 · 망치형 · 확정 패턴 포착"
    if has_23_sr:
        return "⭐ B+ (지지·20선눌림)", 77, "저항→지지 전환(S/R Flip) 리테스트 확인 또는 정배열 20일선 눌림목 지지"
    if has_20_climax:
        return "🥈 B+ (클라이맥스 반전)", 76, "10일 급락 끝 3배량 투매 아래꼬리 마감 + 거래량 냉각 저가 방어 — 투매 시작가 1차 익절"
    if has_21_bb:
        return "⚡ B (볼린저 스퀴즈·반등)", 73, "볼린저 밴드(20, 2σ) 스퀴즈 확장 돌파 · 하단 복귀 반등 · 중심선 지지 확인"
    if has_19:
        return "⚡ B (단기반등·20선목표)", 71, "엔벨로프(20일선 -10%) 하단 터치 후 종가 위 마감 — 20일선 중심선까지 단기 반등 스윙"
    if len(sig_types) >= 3:
        return "💎 B (3중복·유력)", 70, "3개 이상 차트 이론 동시 충족"
    if len(sig_types) == 2:
        return "🔥 B- (2중복·관심)", 62, "2개 차트 이론 동시 충족"
    return "⚪ C (단일신호)", 50, "단일 차트 조건 충족"


def detect_candle_and_ma_signals(df: pd.DataFrame, vol_mult: float = 1.5) -> dict:
    """
    ⑯ Day 1–8 캔들 반전/지속 패턴 + 이동평균선 4원칙(매수! / 매도! / 매수금지! / 매도금지!) 통합 판별 엔진:
    - [🟢 매수!]
      1) 아침의 별 (모닝스타 · Day 7): 하락권 긴 음봉 -> 작은 별(십자봉) -> 음봉 몸통 50% 이상 회복 긴 양봉
      2) 강기 포선 (상승 장악형 · Day 5) / 하락 삼매 회복 (Day 7): 하락권 음봉 실체를 다음 봉 양봉이 완전히 감쌈
      3) 강세 하라미선 돌파 확인 (Day 4 & 6): 큰 음봉 내 작은 봉 잉태 후 직전 저항 돌파/양봉 전환
      4) 잠자리십자선 (Dragonfly Doji · Day 3): 하락 바닥권 긴 아랫꼬리(60%↑) 도지 전환 징조
      5) 이평선 골든크로스 (매수!): 장기선(MA200/120/75) 우상향 중 단기선(MA5/20) 상향 돌파
    - [🔴 매도!]
      1) 저녁의 별 (이브닝 스타 · Day 8): 고점권 긴 양봉 -> 작은 별(★) -> 양봉 몸통 50% 아래로 깨는 긴 음봉
      2) 약기 포선 (하락 장악형 · Day 5) / 상승 삼매 회귀 (Day 8): 고점권 양봉 실체를 다음 봉 음봉이 완전히 덮음
      3) 목봉선 (교수형 · Day 4) / 묘비십자선 (Day 3): 천장권 긴 아랫꼬리(실체 2배↑) 또는 긴 윗꼬리 경고
      4) 하라미 브레이크 사인 (Day 6): 고점 절돌파 후 하라미 하단 경계선 음봉 이탈
      5) 이평선 데드크로스 (매도!): 장기선 우하향 중 단기선 하향 이탈
    - [⛔ 매수 금지!]: 장기선(MA200/120/75)이 명확히 우하향(하락 방향)인데 단기선이 일시 상향 돌파/반등할 때
    - [🛡️ 매도 금지!]: 장기선(MA200/120/75)이 우상향(상승 방향)인데 단기선이 일시 하향 이탈(건전한 눌림목)할 때
    """
    n = len(df)
    empty_res = {
        "primary_badge": "⚪ 중립 (추세 관찰)",
        "category": "NEUTRAL",
        "buy_patterns": [],
        "sell_patterns": [],
        "no_buy_reasons": [],
        "no_sell_reasons": [],
        "buy_score": 0.0,
        "sell_score": 0.0,
        "marker_idx": max(0, n - 1),
        "marker_label": "",
        "plan": None,
    }
    if n < 25:
        return empty_res

    opens = df["Open"].values
    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    o0, h0, l0, c0 = float(opens[idx_now]), float(highs[idx_now]), float(lows[idx_now]), float(closes[idx_now])
    o1, h1, l1, c1 = float(opens[idx_now - 1]), float(highs[idx_now - 1]), float(lows[idx_now - 1]), float(closes[idx_now - 1])
    o2, h2, l2, c2 = float(opens[idx_now - 2]), float(highs[idx_now - 2]), float(lows[idx_now - 2]), float(closes[idx_now - 2])

    rng0 = max(h0 - l0, 1e-9)
    rng1 = max(h1 - l1, 1e-9)
    rng2 = max(h2 - l2, 1e-9)

    body0 = abs(c0 - o0)
    body1 = abs(c1 - o1)
    body2 = abs(c2 - o2)

    u_tail0 = h0 - max(o0, c0)
    l_tail0 = min(o0, c0) - l0

    # 최근 20봉 고점·저점 내 현재·패턴 위치 (0.0 = 바닥, 1.0 = 천장)
    win20_hi = float(np.max(highs[max(0, n - 20) :]))
    win20_lo = float(np.min(lows[max(0, n - 20) :]))
    win20_span = max(win20_hi - win20_lo, 1e-9)
    pos20 = (c0 - win20_lo) / win20_span
    pos20_low = (min(l0, l1, l2) - win20_lo) / win20_span
    pos20_high = (max(h0, h1, h2) - win20_lo) / win20_span

    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    # 장기 이동평균선 선택 (MA200 -> MA120 -> MA75 -> MA60 순)
    long_arr = None
    long_name = "장기선"
    for col_cand, lbl_cand in [("MA200", "200일선"), ("MA120", "120일선"), ("MA75", "75일선"), ("MA60", "60일선")]:
        if col_cand in df.columns and not np.isnan(df[col_cand].iloc[idx_now]):
            ref_i = max(0, idx_now - 10)
            if not np.isnan(df[col_cand].iloc[ref_i]):
                long_arr = df[col_cand].values
                long_name = lbl_cand
                break

    ma5 = df["MA5"].values if "MA5" in df.columns else np.full(n, np.nan)
    ma20 = df["MA20"].values if "MA20" in df.columns else np.full(n, np.nan)

    is_long_rising = False
    is_long_falling = False
    long_now = np.nan
    if long_arr is not None:
        long_now = float(long_arr[idx_now])
        long_prev10 = float(long_arr[max(0, idx_now - 10)])
        slope_pct = (long_now - long_prev10) / (long_prev10 + 1e-9)
        if slope_pct > 0.0025:
            is_long_rising = True
        elif slope_pct < -0.0025:
            is_long_falling = True

    # 단기선(MA5)과 중기선(MA20) 최근 2봉 내 골든크로스 / 데드크로스 판별
    short_gc = False
    short_dc = False
    if n >= 23 and not (np.isnan(ma5[idx_now]) or np.isnan(ma20[idx_now]) or np.isnan(ma5[idx_now - 1]) or np.isnan(ma20[idx_now - 1])):
        if ma5[idx_now - 1] <= ma20[idx_now - 1] and ma5[idx_now] > ma20[idx_now]:
            short_gc = True
        elif n >= 24 and not (np.isnan(ma5[idx_now - 2]) or np.isnan(ma20[idx_now - 2])):
            if ma5[idx_now - 2] <= ma20[idx_now - 2] and ma5[idx_now - 1] > ma20[idx_now - 1] and ma5[idx_now] > ma20[idx_now]:
                short_gc = True

        if ma5[idx_now - 1] >= ma20[idx_now - 1] and ma5[idx_now] < ma20[idx_now]:
            short_dc = True
        elif n >= 24 and not (np.isnan(ma5[idx_now - 2]) or np.isnan(ma20[idx_now - 2])):
            if ma5[idx_now - 2] >= ma20[idx_now - 2] and ma5[idx_now - 1] < ma20[idx_now - 1] and ma5[idx_now] < ma20[idx_now]:
                short_dc = True

    buy_patterns = []
    sell_patterns = []
    no_buy_reasons = []
    no_sell_reasons = []
    buy_score = 0.0
    sell_score = 0.0

    # -------------------------------------------------
    # 1) 이동평균선 4원칙 판정 (매수! / 매수 금지! / 매도! / 매도 금지!)
    # -------------------------------------------------
    if short_gc:
        if is_long_falling and (not np.isnan(long_now)) and c0 < long_now:
            no_buy_reasons.append(f"⛔ [매수 금지!] {long_name}({long_now:,.2f}) 하락 방향 중 단기 골든크로스 — 역배열 기술적 반등 주의")
        elif is_long_rising:
            buy_patterns.append(f"이평선 매수! ({long_name} 우상향 중 단기 골든크로스)")
            buy_score += 84.0
        else:
            buy_patterns.append("단기 골든크로스 (5·20선 상향 돌파)")
            buy_score += 76.0

    if short_dc:
        if is_long_rising and (not np.isnan(long_now)) and c0 >= long_now * 0.965:
            no_sell_reasons.append(f"🛡️ [매도 금지!] {long_name}({long_now:,.2f}) 상승 방향 유지 중 단기 눌림목 이탈 — 성급한 투매 금지")
        elif is_long_falling:
            sell_patterns.append(f"이평선 매도! ({long_name} 하락 방향 중 데드크로스)")
            sell_score += 85.0
        else:
            sell_patterns.append("단기 데드크로스 (5·20선 하향 이탈)")
            sell_score += 75.0



    # -------------------------------------------------
    # 2) Day 3–8 매수(바닥 반전) 캔들 패턴 탐지
    # -------------------------------------------------
    # [Day 7] 아침의 별 (모닝스타): 긴 음봉(p2) + 작은 별(p1) + 절반 이상 회복 긴 양봉(i)
    is_p2_long_bear = (c2 < o2) and (body2 / rng2 >= 0.45) and ((o2 - c2) / max(o2, 1e-9) >= 0.015)
    is_p1_star = body1 <= body2 * 0.48
    is_i0_long_bull = (c0 > o0) and (body0 / rng0 >= 0.45) and (c0 >= (o2 + c2) / 2.0)
    if pos20_low <= 0.35 and is_p2_long_bear and is_p1_star and is_i0_long_bull:
        buy_patterns.append("아침의 별(모닝스타 · Day7 바닥반전)")
        buy_score = max(buy_score, 88.0)

    # [Day 5 & Day 7] 강기 포선 (상승 장악형) / 하락 삼매 회복
    is_p1_bear = (c1 < o1) and (body1 / rng1 >= 0.30)
    is_engulf_bull = (c0 > o0) and (o0 <= c1 * 1.004) and (c0 >= o1 * 0.998) and (body0 > body1 * 1.15)
    if pos20_low <= 0.35 and is_p1_bear and is_engulf_bull:
        buy_patterns.append("강기 포선(상승장악형)·하락삼매 (Day5·7)")
        buy_score = max(buy_score, 85.0)

    # [Day 4 & Day 6] 강세 하라미선 + 돌파 확인
    is_p1_big_bear = (c1 < o1) and (body1 / max(o1, 1e-9) >= 0.02)
    is_harami_inside = (body0 <= body1 * 0.55) and (min(o0, c0) >= c1 * 0.998) and (max(o0, c0) <= o1 * 1.002)
    if pos20_low <= 0.38 and is_p1_big_bear and is_harami_inside and (c0 >= o0 or c0 > h1 * 0.985):
        buy_patterns.append("강세 하라미선 잉태·돌파준비 (Day4·6)")
        buy_score = max(buy_score, 79.0)

    # [Day 3] 잠자리십자선 (Dragonfly Doji) 바닥 전환 징조
    if pos20_low <= 0.30 and (body0 <= rng0 * 0.16) and (l_tail0 >= rng0 * 0.60) and (u_tail0 <= rng0 * 0.16):
        buy_patterns.append("잠자리십자선(도지 · Day3 바닥전환)")
        buy_score = max(buy_score, 80.0)

    # -------------------------------------------------
    # 3) Day 3–8 매도(천장 반전) 캔들 패턴 탐지
    # -------------------------------------------------
    # [Day 8] 저녁의 별 (이브닝 스타): 긴 양봉(p2) + 고점 작은 별(p1) + 절반 아래로 깨는 긴 음봉(i)
    is_p2_long_bull = (c2 > o2) and (body2 / rng2 >= 0.45) and ((c2 - o2) / max(o2, 1e-9) >= 0.015)
    is_p1_top_star = (body1 <= body2 * 0.48) and (max(o1, c1) >= c2 * 0.992)
    is_i0_long_bear = (c0 < o0) and (body0 / rng0 >= 0.45) and (c0 <= (o2 + c2) / 2.0)
    if pos20_high >= 0.72 and is_p2_long_bull and is_p1_top_star and is_i0_long_bear:
        sell_patterns.append("저녁의 별(이브닝스타 · Day8 천장경고)")
        sell_score = max(sell_score, 89.0)

    # [Day 5 & Day 8] 약기 포선 (하락 장악형) / 상승 삼매 회귀
    is_p1_bull = (c1 > o1) and (body1 / rng1 >= 0.30)
    is_engulf_bear = (c0 < o0) and (o0 >= c1 * 0.996) and (c0 <= o1 * 1.002) and (body0 > body1 * 1.15)
    if pos20_high >= 0.75 and is_p1_bull and is_engulf_bear:
        sell_patterns.append("약기 포선(하락장악형)·상승삼매 (Day5·8)")
        sell_score = max(sell_score, 86.0)

    # [Day 4] 목봉선 (교수형): 천장권에서 아랫꼬리가 실체의 2배 이상인 경고 캔들
    if pos20_high >= 0.78 and (body0 > 0) and (l_tail0 >= body0 * 2.0) and (u_tail0 <= rng0 * 0.16) and (c0 <= o0):
        sell_patterns.append("목봉선(교수형 · Day4 천장전환경고)")
        sell_score = max(sell_score, 81.0)

    # [Day 3] 묘비십자선 (Gravestone Doji): 천장권에서 긴 윗꼬리(60%↑) 도지
    if pos20_high >= 0.78 and (body0 <= rng0 * 0.16) and (u_tail0 >= rng0 * 0.60) and (l_tail0 <= rng0 * 0.16):
        sell_patterns.append("묘비십자선(도지 · Day3 고점경고)")
        sell_score = max(sell_score, 80.0)

    # [Day 6] 하라미 브레이크 사인: 고점 절돌파 후 하라미 하단 경계선 음봉 이탈
    is_p1_big_bull = (c1 > o1) and (body1 / max(o1, 1e-9) >= 0.02)
    is_bear_harami = (c0 < o0) and (body0 <= body1 * 0.55) and (o0 <= c1 * 1.002) and (c0 >= o1 * 0.998)
    if pos20_high >= 0.75 and is_p1_big_bull and is_bear_harami and (h0 < h1):
        sell_patterns.append("하라미 브레이크 사인(고점 절돌파 · Day6)")
        sell_score = max(sell_score, 78.0)

    if vol_ratio >= vol_mult:
        if buy_score > 0:
            buy_score = min(99.0, buy_score + 4.0)
        if sell_score > 0:
            sell_score = min(99.0, sell_score + 4.0)

    # -------------------------------------------------
    # 4) 최종 4대 상태 우선순위 결정 (매수금지 > 매도! > 매도금지! > 매수!)
    # -------------------------------------------------
    plan = None
    if no_buy_reasons and not buy_patterns:
        primary_badge = "⛔ 매수 금지!"
        category = "NO_BUY"
        marker_label = "⛔ 매수 금지!"
    elif sell_patterns:
        primary_badge = f"🔴 매도! ({sell_patterns[0].split('(')[0].strip()})"
        category = "SELL"
        marker_label = f"🔴 매도! {sell_patterns[0].split('(')[0].strip()}"
    elif no_sell_reasons:
        primary_badge = "🛡️ 매도 금지! (눌림목 보유)"
        category = "NO_SELL"
        marker_label = "🛡️ 매도 금지!"
    elif buy_patterns:
        short_b = buy_patterns[0].split("(")[0].strip()
        primary_badge = f"🟢 매수! ({short_b})"
        category = "BUY"
        marker_label = f"🟢 매수! {short_b}"
        stop_lvl = round(min(l0, l1, l2) * 0.975, 2)
        risk_u = max(c0 - stop_lvl, c0 * 0.03)
        plan = {
            "entry": round(c0, 2),
            "split2": round(min(c0 * 0.985, (o0 + c0) / 2.0), 2),
            "stop": stop_lvl,
            "target1": round(max(win20_hi, c0 + risk_u * 1.5), 2),
            "target2": round(max(win20_hi * 1.08, c0 + risk_u * 2.5), 2),
        }
    else:
        primary_badge = "⚪ 중립 (추세 관찰)"
        category = "NEUTRAL"
        marker_label = ""

    return {
        "primary_badge": primary_badge,
        "category": category,
        "buy_patterns": buy_patterns,
        "sell_patterns": sell_patterns,
        "no_buy_reasons": no_buy_reasons,
        "no_sell_reasons": no_sell_reasons,
        "buy_score": round(buy_score, 1),
        "sell_score": round(sell_score, 1),
        "marker_idx": idx_now,
        "marker_label": marker_label,
        "plan": plan,
    }


def detect_ichimoku_advanced(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04) -> tuple[dict | None, list[str], dict]:
    """
    ⑨ 고도화 — 일목균형표 1·2·6·7·9·10탄 통합 판별 엔진:
    - 일목 1탄 ('구름 위에서만 산다'): 구름 아래 = ⛔ 매수 금지! / 구름 안 = 🟡 관망(휴식) / 구름 위 + 전환선>기준선 = 진입
    - 일목 2탄 ('두꺼우면 벽, 얇으면 문'): 두꺼운 구름(>=4.5%) 벽 경고 vs 얇은 구름(<=1.8%)·꼬임 돌파 가점
    - 일목 6·7탄 ('구름 꼬임' & '꼬임 방향 미리 읽기'): 선행스팬 A·B 교차(꼬임) ±3봉 내 구름 위 마감 + 후행스팬>캔들 + 전환선>기준선
    - 일목 9탄 ('삼역호전'): ① 전환선 > 기준선 + ② 후행스팬 > 캔들 + ③ 구름 위 마감 3신호 동시 점등(3 signals ON)
    - 일목 10탄 ('N계산치 & E계산치 익절가'): 첫 파동(A->B) 길이만큼 눌림 저점(C)에서 N = C + (B - A) [절반 익절], E = B + (B - A) [나머지 익절]
    """
    n = len(df)
    meta = {"zone": "unknown", "three_signals": False, "twist_near": False, "thick_wall": False, "ne_targets": None}
    if n < 55 or not all(c in df.columns for c in ("Cloud_Top", "Cloud_Bottom", "Tenkan", "Kijun")):
        return None, [], meta

    closes = df["Close"].values
    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    vols = df["Volume"].values
    ct = df["Cloud_Top"].values
    cb = df["Cloud_Bottom"].values
    tk = df["Tenkan"].values
    kj = df["Kijun"].values

    idx_now = n - 1
    if any(np.isnan(arr[idx_now]) for arr in (ct, cb, tk, kj)):
        return None, [], meta

    c_now = float(closes[idx_now])
    o_now = float(opens[idx_now])
    ct_now = float(ct[idx_now])
    cb_now = float(cb[idx_now])
    tk_now = float(tk[idx_now])
    kj_now = float(kj[idx_now])

    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    warns = []
    cloud_thick_pct = (ct_now - cb_now) / max(c_now, 1e-9)
    is_thick_wall = cloud_thick_pct >= 0.045
    is_thin_door = cloud_thick_pct <= 0.018
    meta["thick_wall"] = is_thick_wall

    # 구름 꼬임(선행스팬 A·B 교차) 탐지
    twist_near = False
    twist_info_txt = ""
    if "Senkou_A" in df.columns and "Senkou_B" in df.columns:
        sa = df["Senkou_A"].values
        sb = df["Senkou_B"].values
        diff_cur = sa - sb
        for k in range(max(1, idx_now - 3), idx_now + 1):
            if not (np.isnan(diff_cur[k]) or np.isnan(diff_cur[k - 1])):
                if diff_cur[k - 1] * diff_cur[k] <= 0:
                    twist_near = True
                    twist_info_txt = f"구름 꼬임({idx_now - k}봉 전 교차 · 두께 0 문 돌파)"
                    break
    if not twist_near and "Senkou_A_raw" in df.columns and "Senkou_B_raw" in df.columns:
        sa_r = df["Senkou_A_raw"].values
        sb_r = df["Senkou_B_raw"].values
        for k in range(max(1, idx_now - 3), idx_now + 1):
            if not (np.isnan(sa_r[k]) or np.isnan(sb_r[k]) or np.isnan(sa_r[k - 1]) or np.isnan(sb_r[k - 1])):
                if (sa_r[k - 1] - sb_r[k - 1]) * (sa_r[k] - sb_r[k]) <= 0:
                    twist_near = True
                    twist_info_txt = "미래 구름 꼬임(선행스팬 교차) 생성 구간"
                    break
    meta["twist_near"] = twist_near

    # 후행스팬(Lagging Span: 현재 종가 > 26봉 전 캔들 고가/종가)
    chikou_bullish = False
    if idx_now >= 26:
        ref_c26 = float(closes[idx_now - 26])
        ref_h26 = float(highs[idx_now - 26])
        chikou_bullish = c_now > max(ref_c26, ref_h26 * 0.995)

    tk_bullish = tk_now > kj_now
    above_cloud = c_now > ct_now
    below_cloud = c_now < cb_now
    inside_cloud = (cb_now <= c_now <= ct_now)

    if below_cloud:
        meta["zone"] = "below"
        if c_now > o_now and tk_bullish:
            warns.append(f"⛔ [매수 금지! · 일목 구름 아래] 현재가({c_now:,.2f})가 구름 하단({cb_now:,.2f}) 아래 위치 — 구름 위 마감 전 매수 금지")
        return None, warns, meta

    if inside_cloud:
        meta["zone"] = "inside"
        if is_thick_wall:
            warns.append(f"🧱 [일목 두꺼운 구름 벽] 구름대(두께 {cloud_thick_pct*100:.1f}%) 내부 저항 구간 — 구름 상단({ct_now:,.2f}) 돌파 전 관망(휴식)")
        else:
            warns.append(f"🟡 [일목 구름 안 관망] 구름대({cb_now:,.2f}–{ct_now:,.2f}) 내부 방향 탐색 중 — 구름 위 마감 확인 후 진입")
        return None, warns, meta

    meta["zone"] = "above"
    if not tk_bullish:
        return None, warns, meta

    three_signals_on = above_cloud and tk_bullish and chikou_bullish
    meta["three_signals"] = three_signals_on

    look_slice = slice(max(0, n - 4), n - 1)
    valid_prev = ~np.isnan(ct[look_slice])
    fresh_cloud_break = bool(np.any(closes[look_slice][valid_prev] <= ct[look_slice][valid_prev])) if np.any(valid_prev) else False
    fresh_tk_cross = (not np.isnan(tk[idx_now - 1])) and (not np.isnan(kj[idx_now - 1])) and (tk[idx_now - 1] <= kj[idx_now - 1])
    cloud_gap = (c_now - ct_now) / max(ct_now, 1e-9)
    near_cloud_support = (cloud_gap <= max(0.10, near_pct * 2.2)) and (c_now >= o_now)

    if not (fresh_cloud_break or fresh_tk_cross or near_cloud_support or three_signals_on):
        return None, warns, meta

    # 일목 10탄: N계산치 & E계산치 목표가 산출 (첫 파동 저점 A -> 고점 B -> 눌림 저점 C, C > A)
    win_ne = min(50, n)
    sub_l = lows[-win_ne:]
    rel_a = int(np.argmin(sub_l[: max(8, win_ne - 10)]))
    idx_a = n - win_ne + rel_a
    val_a = float(lows[idx_a])

    ne_targets = None
    if idx_a + 3 < idx_now - 2:
        seg_b = highs[idx_a + 2 : idx_now - 1]
        rel_b = int(np.argmax(seg_b))
        idx_b = idx_a + 2 + rel_b
        val_b = float(highs[idx_b])
        if val_b > val_a * 1.04 and idx_b + 1 <= idx_now:
            seg_c = lows[idx_b + 1 : idx_now + 1]
            rel_c = int(np.argmin(seg_c))
            idx_c = idx_b + 1 + rel_c
            val_c = float(lows[idx_c])
            if val_c > val_a and val_c < val_b and c_now >= val_c:
                wave1_len = val_b - val_a
                n_target = round(val_c + wave1_len, 2)  # N = 절반 익절
                e_target = round(val_b + wave1_len, 2)  # E = 나머지 익절
                ne_targets = {
                    "idx_a": idx_a, "val_a": val_a,
                    "idx_b": idx_b, "val_b": val_b,
                    "idx_c": idx_c, "val_c": val_c,
                    "n_target": n_target,
                    "e_target": e_target,
                }
                meta["ne_targets"] = ne_targets

    score = 78.0
    tags = []
    if three_signals_on:
        score += 10.0
        tags.append("🌟 삼역호전(전환>기준·후행>캔들·구름위 3신호 ON)")
    else:
        tags.append("구름 위 마감 + 전환선>기준선")
    if twist_near:
        score += 6.0
        tags.append(twist_info_txt)
    elif is_thin_door:
        score += 4.0
        tags.append(f"얇은 구름 문({cloud_thick_pct*100:.1f}%) 돌파")
    if vol_ratio >= vol_mult:
        score += min(6.0, vol_ratio * 2.0)
    score = round(min(99.0, score), 1)

    if ne_targets is not None:
        t1 = ne_targets["n_target"]
        t2 = ne_targets["e_target"]
        stop_lvl = round(min(ct_now * 0.985, ne_targets["val_c"] * 0.985), 2)
        ne_txt = f" · N목표(절반익절) {t1:,.0f} / E목표(나머지) {t2:,.0f}"
    else:
        t1 = round(c_now * 1.10, 2)
        t2 = round(c_now * 1.20, 2)
        stop_lvl = round(ct_now * 0.97, 2)
        ne_txt = ""

    sig_dict = {
        "score": score,
        "reason": f"{' + '.join(tags)} (구름상단 {ct_now:,.0f} 지지 · 구름 안 복귀 시 손절){ne_txt}",
        "show_ichimoku": True,
        "ichimoku_break_idx": idx_now if (fresh_cloud_break or fresh_tk_cross) else None,
        "ichimoku_adv": {
            "three_signals": three_signals_on,
            "twist_near": twist_near,
            "ne_targets": ne_targets,
        },
        "plan": {
            "entry": c_now,
            "split2": round(max(kj_now, ct_now), 2),
            "stop": stop_lvl,
            "target1": t1,
            "target2": t2,
        },
    }
    return sig_dict, warns, meta


def detect_orderblock_and_fvg(df: pd.DataFrame, vol_mult: float = 1.5) -> tuple[dict | None, list[str], dict | None]:
    """
    ⑰ 스마트 머니(SMC) 진짜 오더블럭(저점 사냥 + 고점 돌파 + FVG) & FVG(빈칸) 첫 터치 + 깨진 오더블럭 리테스트 매도 경고
    """
    n = len(df)
    if n < 30:
        return None, [], None

    opens = df["Open"].values
    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values

    idx_now = n - 1
    c_now = float(closes[idx_now])
    o_now = float(opens[idx_now])
    l_now = float(lows[idx_now])
    h_now = float(highs[idx_now])

    warns = []
    scan_start = max(10, n - 35)
    best_ob_buy = None
    best_ob_score = -1.0
    vis_ob = None

    for ob_i in range(scan_start, n - 3):
        if closes[ob_i] >= opens[ob_i]:
            continue
        ob_low = float(lows[ob_i])
        ob_high = float(highs[ob_i])
        if ob_high <= ob_low:
            continue

        prev_hi = float(np.max(highs[max(0, ob_i - 15) : ob_i]))
        prev_lo = float(np.min(lows[max(0, ob_i - 12) : ob_i]))

        # ① 저점 사냥
        swept_low = float(np.min(lows[max(0, ob_i - 1) : ob_i + 1])) <= prev_lo * 1.002

        # ② 구조 돌파
        brk_end = min(n - 1, ob_i + 4)
        if ob_i + 1 >= brk_end:
            continue
        post_brk_hi = float(np.max(highs[ob_i + 1 : brk_end]))
        if post_brk_hi <= prev_hi * 1.005:
            continue

        # ③ 빈칸(FVG)
        fvg_zone = None
        for k in range(ob_i + 1, min(n - 1, ob_i + 4)):
            if k - 1 >= 0 and k + 1 < n:
                gap_lo = float(highs[k - 1])
                gap_hi = float(lows[k + 1])
                if gap_hi > gap_lo * 1.002:
                    fvg_zone = (gap_lo, gap_hi, k)
                    break

        mid_closes = closes[brk_end:idx_now]
        broke_down = bool(len(mid_closes) > 0 and np.min(mid_closes) < ob_low * 0.992) or (c_now < ob_low * 0.992)

        # Case 1: 깨진 오더블럭 리테스트 매도 경고
        if broke_down:
            if ob_low * 0.975 <= h_now and c_now <= ob_high * 1.005:
                warns.append(
                    f"🔴 [매도! · 깨진 오더블럭 리테스트] 지지 오더블럭({ob_low:,.2f}–{ob_high:,.2f}) 붕괴 후 "
                    f"하단 저항 첫 리테스트 중 — 지지가 저항으로 전환된 매도(탈출) 구간!"
                )
                vis_ob = {
                    "ob_idx": ob_i, "ob_low": ob_low, "ob_high": ob_high,
                    "fvg_zone": fvg_zone, "status": "broken_retest", "three_ok": bool(swept_low and fvg_zone),
                }
            continue

        # Case 2: 살아있는 오더블럭/FVG 박스 첫 터치 롱 진입
        already_visited = bool(len(mid_closes) > 0 and np.min(lows[brk_end:idx_now]) <= ob_high * 1.002)
        if already_visited:
            continue

        touched_ob = (l_now <= ob_high * 1.008) and (c_now >= ob_low * 0.992)
        touched_fvg = False
        if fvg_zone is not None:
            touched_fvg = (l_now <= fvg_zone[1] * 1.005) and (c_now >= fvg_zone[0] * 0.992)

        if touched_ob or touched_fvg:
            three_ok = bool(swept_low and (fvg_zone is not None))
            sc = 80.0
            if three_ok:
                sc += 12.0
            elif fvg_zone is not None:
                sc += 6.0
            if swept_low:
                sc += 4.0
            if c_now >= o_now:
                sc += 3.0
            sc = round(min(99.0, sc), 1)

            if sc > best_ob_score:
                best_ob_score = sc
                stop_lvl = round(ob_low * 0.985, 2)
                risk_u = max(c_now - stop_lvl, c_now * 0.03)
                t1 = round(max(post_brk_hi, c_now + risk_u * 1.8), 2)
                t2 = round(max(post_brk_hi * 1.08, c_now + risk_u * 3.0), 2)

                tags = []
                if three_ok:
                    tags.append("🏆 진짜 오더블럭 3요소(저점사냥+구조돌파+FVG)")
                else:
                    tags.append("오더블럭(마지막 음봉 박스)" if touched_ob else "FVG(3캔들 빈칸)")
                if fvg_zone is not None:
                    tags.append(f"FVG 빈칸({fvg_zone[0]:,.2f}–{fvg_zone[1]:,.2f})")

                vis_meta = {
                    "ob_idx": ob_i,
                    "ob_low": ob_low,
                    "ob_high": ob_high,
                    "fvg_zone": fvg_zone,
                    "status": "support_revisit",
                    "three_ok": three_ok,
                }
                best_ob_buy = {
                    "score": sc,
                    "reason": f"{' + '.join(tags)} 첫 재방문(첫 터치) 지지 반등! (손절: 박스 저점 {ob_low:,.2f} 이탈)",
                    "ob_fvg": vis_meta,
                    "plan": {
                        "entry": c_now,
                        "split2": round((ob_low + ob_high) / 2.0, 2),
                        "stop": stop_lvl,
                        "target1": t1,
                        "target2": t2,
                    },
                }

    if best_ob_buy is not None:
        return best_ob_buy, warns, best_ob_buy["ob_fvg"]
    return None, warns, vis_ob


def detect_confirmed_patterns_and_hs(df: pd.DataFrame, vol_mult: float = 1.5) -> tuple[dict | None, list[str], dict | None]:
    """
    ⑱ 확정형 캔들·차트 패턴 판별 엔진:
    1) 도지(Doji) 캔들 매매법: 무승부 십자 캔들 다음 봉이 도지 고점 돌파 시 🟢 매수! / 저점 붕괴 시 🔴 매도! / 고점 도지 출현 시 분할익절 경고
    2) 잉태형(Harami) 고점 돌파 확정: 큰 음봉 내 작은 봉 잉태 후 다음 봉이 큰 음봉 고점 돌파 시 🟢 매수!
    3) 쌍바닥(Double Bottom) 2바닥 거래량 감소 + 넥라인 돌파 확정
    4) 헤드앤숄더(Head & Shoulders) 천장 넥라인 되돌림 매도 경고
    """
    n = len(df)
    if n < 35:
        return None, [], None

    opens = df["Open"].values
    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    o0, h0, l0, c0 = float(opens[idx_now]), float(highs[idx_now]), float(lows[idx_now]), float(closes[idx_now])
    o1, h1, l1, c1 = float(opens[idx_now - 1]), float(highs[idx_now - 1]), float(lows[idx_now - 1]), float(closes[idx_now - 1])
    o2, h2, l2, c2 = float(opens[idx_now - 2]), float(highs[idx_now - 2]), float(lows[idx_now - 2]), float(closes[idx_now - 2])

    rng0 = max(h0 - l0, 1e-9)
    rng1 = max(h1 - l1, 1e-9)
    rng2 = max(h2 - l2, 1e-9)
    body0 = abs(c0 - o0)
    body1 = abs(c1 - o1)
    body2 = abs(c2 - o2)

    win25_hi = float(np.max(highs[max(0, n - 25) :]))
    win25_lo = float(np.min(lows[max(0, n - 25) :]))
    win25_span = max(win25_hi - win25_lo, 1e-9)
    pos_now = (c0 - win25_lo) / win25_span

    warns = []
    buy_reasons = []
    buy_score = 0.0
    stop_candidates = []
    target_candidates = []
    vis_meta = {}

    # 1) 도지(Doji) 캔들 매매법
    is_doji_now = (body0 <= rng0 * 0.15) and (rng0 > 0)
    is_doji_prev = (body1 <= rng1 * 0.15) and (rng1 > 0)

    if is_doji_now:
        if pos_now >= 0.78:
            warns.append(f"⚠️ [고점 도지 출현 · 익절 경계] 상승 고점권에서 무승부 십자 캔들(고가 {h0:,.2f} / 저가 {l0:,.2f}) 출현 — 저가 이탈 시 분할 익절 준비!")
        elif pos_now <= 0.35:
            warns.append(f"⏳ [바닥 도지 출현 · 진입 대기] 무승부 십자 캔들 출현 — 도지만 보고 진입 금지! 다음 봉이 도지 고점({h0:,.2f}) 돌파 시 매수")

    if is_doji_prev:
        pos_prev = (c1 - win25_lo) / win25_span
        if pos_prev <= 0.45 and c0 > h1 and c0 > o0:
            buy_reasons.append(f"도지 고점({h1:,.2f}) 상향 돌파 확정 (방향 확인 매수!)")
            buy_score = max(buy_score, 84.0)
            stop_candidates.append(l1 * 0.985)
            target_candidates.append(win25_hi)
        elif pos_prev >= 0.65 and c0 < l1 and c0 < o0:
            warns.append(f"🔴 [매도! · 고점 도지 저점 붕괴] 고점권 도지 저점({l1:,.2f})을 음봉 이탈 — 즉시 익절/청산 구간!")

    # 2) 잉태형(Harami) 고점 돌파 확정
    is_big_bear_p2 = (c2 < o2) and (body2 / rng2 >= 0.45) and ((o2 - c2) / max(o2, 1e-9) >= 0.02)
    is_harami_p1 = (body1 <= body2 * 0.50) and (min(o1, c1) >= c2 * 0.998) and (max(o1, c1) <= o2 * 1.002)
    pos_p2 = (l2 - win25_lo) / win25_span
    if pos_p2 <= 0.42 and is_big_bear_p2 and is_harami_p1 and c0 > h2 and c0 > o0:
        buy_reasons.append(f"잉태형(Harami) 큰 음봉 고점({h2:,.2f}) 돌파 확정!")
        buy_score = max(buy_score, 86.0)
        stop_candidates.append(min(l2, l1) * 0.985)
        target_candidates.append(win25_hi)

    # 3) 쌍바닥(Double Bottom) 2바닥 거래량 감소 + 넥라인 돌파 확정
    win_db = min(55, n)
    sub_l = lows[-win_db:]
    sub_h = highs[-win_db:]
    sub_v = vols[-win_db:]
    half_db = win_db // 2
    if half_db >= 10:
        b1_rel = int(np.argmin(sub_l[:half_db]))
        b2_rel = half_db + int(np.argmin(sub_l[half_db : win_db - 1]))
        if b2_rel - b1_rel >= 8:
            b1_val = float(sub_l[b1_rel])
            b2_val = float(sub_l[b2_rel])
            same_floor = abs(b2_val - b1_val) / max(b1_val, 1e-9) <= 0.035
            vol_b1 = float(np.mean(sub_v[max(0, b1_rel - 1) : b1_rel + 2]))
            vol_b2 = float(np.mean(sub_v[max(0, b2_rel - 1) : b2_rel + 2]))
            vol_decreased_b2 = vol_b2 < vol_b1 * 0.95
            neck_val = float(np.max(sub_h[b1_rel : b2_rel + 1]))
            broke_neckline = (c0 > neck_val) and (closes[idx_now - 1] <= neck_val * 1.01) and (c0 > o0)

            if same_floor and vol_decreased_b2 and broke_neckline and neck_val > b2_val * 1.04:
                buy_reasons.append(f"쌍바닥(2바닥 거래량 감소) 넥라인({neck_val:,.2f}) 돌파 확정!")
                buy_score = max(buy_score, 88.0)
                stop_candidates.append(b2_val * 0.98)
                target_candidates.append(neck_val + (neck_val - b2_val))
                vis_meta["double_bottom"] = {
                    "b1_idx": n - win_db + b1_rel, "b1_val": b1_val,
                    "b2_idx": n - win_db + b2_rel, "b2_val": b2_val,
                    "neck_val": neck_val,
                }

    # 4) 헤드앤숄더(Head & Shoulders) 천장 넥라인 붕괴 후 되돌림 매도 경고
    win_hs = min(60, n)
    hs_h = highs[-win_hs:]
    hs_l = lows[-win_hs:]
    if win_hs >= 30:
        head_rel = int(np.argmax(hs_h[8 : win_hs - 8])) + 8
        head_val = float(hs_h[head_rel])
        ls_rel = int(np.argmax(hs_h[: max(4, head_rel - 3)]))
        ls_val = float(hs_h[ls_rel])
        if head_rel + 4 < win_hs - 3:
            rs_rel = head_rel + 3 + int(np.argmax(hs_h[head_rel + 3 : win_hs - 2]))
            rs_val = float(hs_h[rs_rel])
            if (head_val > ls_val * 1.03) and (head_val > rs_val * 1.03) and (rs_val >= ls_val * 0.92):
                nl1 = float(np.min(hs_l[ls_rel : head_rel + 1]))
                nl2 = float(np.min(hs_l[head_rel : rs_rel + 1]))
                neckline_hs = (nl1 + nl2) / 2.0
                post_rs_closes = closes[n - win_hs + rs_rel + 1 :]
                broke_nl = bool(len(post_rs_closes) > 0 and np.min(post_rs_closes) < neckline_hs * 0.992)
                if broke_nl and (neckline_hs * 0.975 <= h0) and (c0 <= neckline_hs * 1.012):
                    hs_target = round(neckline_hs - (head_val - neckline_hs), 2)
                    warns.append(
                        f"🔴 [매도! · 헤드앤숄더 넥라인 되돌림] 머리({head_val:,.2f}) 후 넥라인({neckline_hs:,.2f}) 이탈 뒤 "
                        f"재터치 저항 중 — 되돌림 매도 구간! (손절: 오른어깨 {rs_val:,.2f} 위 / 하방목표: {hs_target:,.2f})"
                    )
                    vis_meta["head_shoulders"] = {
                        "ls_idx": n - win_hs + ls_rel, "ls_val": ls_val,
                        "head_idx": n - win_hs + head_rel, "head_val": head_val,
                        "rs_idx": n - win_hs + rs_rel, "rs_val": rs_val,
                        "neckline": neckline_hs,
                    }

    if buy_reasons:
        stop_lvl = round(min(stop_candidates), 2) if stop_candidates else round(l0 * 0.97, 2)
        t1 = round(max(target_candidates), 2) if target_candidates else round(c0 * 1.10, 2)
        t2 = round(max(t1 * 1.08, c0 + (c0 - stop_lvl) * 2.5), 2)
        sig_dict = {
            "score": round(min(99.0, buy_score), 1),
            "reason": " + ".join(buy_reasons) + f" (손절 기준: {stop_lvl:,.2f})",
            "confirmed_pat": vis_meta,
            "plan": {
                "entry": c0,
                "split2": round(min(c0 * 0.985, (o0 + c0) / 2.0), 2),
                "stop": stop_lvl,
                "target1": t1,
                "target2": t2,
            },
        }
        return sig_dict, warns, vis_meta

    return None, warns, (vis_meta if vis_meta else None)


def detect_envelope_signal(df: pd.DataFrame, env_pct: float = 0.10, vol_mult: float = 1.5) -> tuple[dict | None, list[str], dict | None]:
    """
    ⑲ 엔벨로프(Envelope · 20일선 ±10%) 이격 회귀 매매법:
    - 세팅: 중심선 = 20일선(MA20), 상단선 = MA20 * (1 + env_pct), 하단선 = MA20 * (1 - env_pct)
    1) [🟢 단기 반등 매수] 장중 저가가 하단선(MA20 -10%) 이하(또는 +0.5% 근접)까지 급락했다가
       당일 종가가 하단선 위(Close > ENV_LOWER)에서 회복 마감 시 저가 매수 유입 판정 -> 1차 목표가 = 중심선(20일선)!
    2) [⛔ 매수 금지!] 하단선 터치 후 당일 종가가 하단선 아래(Close <= ENV_LOWER)에서 마감 시
       받아주는 수급 부재로 판단하여 매수 금지 경고 발령!
    3) [🔴 단기 익절 경계] 주가가 상단선(MA20 +10%) 이상 도달/돌파 시 20일선 대비 과열 차익 실현 경계!
    """
    n = len(df)
    if n < 22 or "MA20" not in df.columns:
        return None, [], None

    idx_now = n - 1
    ma20_now = float(df["MA20"].iloc[idx_now])
    if np.isnan(ma20_now) or ma20_now <= 0:
        return None, [], None

    env_up = round(ma20_now * (1.0 + env_pct), 2)
    env_lo = round(ma20_now * (1.0 - env_pct), 2)

    o0 = float(df["Open"].iloc[idx_now])
    h0 = float(df["High"].iloc[idx_now])
    l0 = float(df["Low"].iloc[idx_now])
    c0 = float(df["Close"].iloc[idx_now])
    vols = df["Volume"].values
    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    warns = []
    vis_meta = {
        "env_pct": env_pct,
        "ma20_now": ma20_now,
        "env_up": env_up,
        "env_lo": env_lo,
        "status": "neutral",
    }

    # Case 1: 하단선(20일선 -10%) 아래에서 종가 마감 -> 받아주는 사람 없음 -> 절대 매수 금지!
    if c0 <= env_lo:
        vis_meta["status"] = "broken_below"
        warns.append(
            f"⛔ [매수 금지! · 엔벨로프 하단(-{env_pct*100:.0f}%) 이탈 마감] "
            f"종가({c0:,.2f})가 하단선({env_lo:,.2f}) 아래 마감 — 받아주는 수급 부재, 추가 하락 경계(손대지 않기)"
        )
        return None, warns, vis_meta

    # Case 2: 상단선(20일선 +10%) 도달/돌파 -> 단기 과열 · 익절 경계
    if h0 >= env_up or c0 >= env_up:
        vis_meta["status"] = "upper_overheat"
        gap_up_pct = ((c0 / ma20_now) - 1.0) * 100.0
        warns.append(
            f"⚠️ [엔벨로프 상단(+{env_pct*100:.0f}%) 과열 · 익절 경계] "
            f"20일선({ma20_now:,.2f}) 대비 이격 {gap_up_pct:+.1f}% 도달 — 추격 매수 자제, 분할 익절 참고"
        )

    # Case 3: 장중 저가가 하단선(20일선 -10%) 이하(또는 +0.5% 이내)까지 빠졌다가 종가는 하단선 위에서 마감 -> 단기 반등 매수!
    touched_lower = l0 <= env_lo * 1.005
    closed_above_lower = c0 > env_lo * 1.001
    upside_to_ma20 = (ma20_now - c0) / max(c0, 1e-9)

    if touched_lower and closed_above_lower and upside_to_ma20 >= 0.03:
        vis_meta["status"] = "lower_rebound"
        rng0 = max(h0 - l0, 1e-9)
        lower_tail_pct = ((min(o0, c0) - l0) / rng0) * 100.0
        score = 77.0
        if l0 < env_lo:
            score += 5.0
        if c0 >= o0:
            score += 4.0
        if lower_tail_pct >= 35.0:
            score += 4.0
        if vol_ratio >= vol_mult:
            score += 3.0
        score = round(min(96.0, score), 1)

        stop_lvl = round(min(l0, env_lo) * 0.985, 2)
        t1 = round(ma20_now, 2)
        t2 = round(env_up, 2)

        sig_dict = {
            "score": score,
            "reason": (
                f"엔벨로프(20일선 -{env_pct*100:.0f}% 하단 {env_lo:,.2f}) 저가({l0:,.2f}) 터치 후 "
                f"하단선 위({c0:,.2f}) 회복 마감 (아랫꼬리 {lower_tail_pct:.0f}%) → 1차 목표: 중심선 20일선({t1:,.2f})"
            ),
            "envelope": vis_meta,
            "plan": {
                "entry": c0,
                "split2": round(env_lo, 2),
                "stop": stop_lvl,
                "target1": t1,
                "target2": t2,
            },
        }
        return sig_dict, warns, vis_meta

    return None, warns, vis_meta


def detect_climax_and_volume_tail_signals(
    df: pd.DataFrame,
    vol_mult: float = 1.5,
    vp_levels: list[float] | None = None,
) -> tuple[list[dict], list[str], dict | None]:
    """
    ⑳ 캔들·꼬리 & 거래량 심화 엔진 (DAY 01 캔들과 꼬리 + DAY 02 거래량 읽기):
    1) [클라이맥스 매매법] (역추세 투매 반전 스윙):
       - ① 최근 10일 동안 10% 넘게 빠진 하락 끝자락
       - ② 평소(20일 평균) 3배 넘는 대량 거래량이 1~2봉 폭발
       - ③ 그 봉 종가가 위쪽에서 마감(긴 아래꼬리 형성; 종가가 바닥 마감 시 투매 진행 중이므로 제외)
       - ④ 다음 1~4봉 동안 거래량이 식으면서(폭발 거래량의 65% 이하) 투매 봉 저가를 깨지 않고 마감 시 진입
       - 익절 = 투매 시작한 가격 / 손절 = 거래량 터진 봉 저가 아래 / 나머지는 손절을 진입가로 올리고 추세 추종
    2) [망치형(Hammer) 고가 돌파 확정]:
       - ① 며칠~몇 주 하락 끝 + ② 아래꼬리가 몸통의 2배 이상(윗꼬리 거의 없음) + ③ 거래량 1.5배 이상
       - ④ 다음 봉이 망치 고가 위에서 마감할 때 확정 진입 (손절 = 망치 꼬리 끝 아래)
    3) [고점 긴 윗꼬리 분할 익절 경고]:
       - 상승 고점권에서 긴 윗꼬리(전체 범위 45% 이상, 몸통 1.5배 이상) 출현 시 매도 압력 경고
    4) [저항선 앞 약한 수요 경고]:
       - 주요 저항선(전고점·구름상단·엔벨로프 상단·매물대 ±3% 이내) 앞에서 상승하는데 거래량이 20일 평균 아래로 줄어드는 경우 경고
    """
    n = len(df)
    if n < 25:
        return [], [], None

    opens = df["Open"].values
    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    o0, h0, l0, c0 = float(opens[idx_now]), float(highs[idx_now]), float(lows[idx_now]), float(closes[idx_now])
    o1, h1, l1, c1 = float(opens[idx_now - 1]), float(highs[idx_now - 1]), float(lows[idx_now - 1]), float(closes[idx_now - 1])

    rng0 = max(h0 - l0, 1e-9)
    rng1 = max(h1 - l1, 1e-9)
    body0 = abs(c0 - o0)
    body1 = abs(c1 - o1)
    u_tail0 = h0 - max(o0, c0)
    l_tail0 = min(o0, c0) - l0
    u_tail1 = h1 - max(o1, c1)
    l_tail1 = min(o1, c1) - l1

    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    win20_hi = float(np.max(highs[max(0, n - 20) :]))
    win20_lo = float(np.min(lows[max(0, n - 20) :]))
    win20_span = max(win20_hi - win20_lo, 1e-9)
    pos_now = (c0 - win20_lo) / win20_span

    out_signals = []
    warns = []
    vis_meta = {}

    # -------------------------------------------------
    # 1) 클라이맥스 매매법 (10일 10% 하락 끝 + 3배 거래량 + 긴 아래꼬리 마감 + 거래량 식으며 저가 방어)
    # -------------------------------------------------
    best_climax = None
    best_climax_score = -1.0
    scan_c_start = max(20, n - 5)
    for c_idx in range(scan_c_start, idx_now):
        # ① c_idx 이전 10거래일 고점 대비 10% 이상 하락 끝자락인지 검증
        look10_start = max(0, c_idx - 10)
        if c_idx - look10_start < 5:
            continue
        selloff_start_hi = float(np.max(highs[look10_start:c_idx]))
        c_low = float(lows[c_idx])
        c_high = float(highs[c_idx])
        c_open = float(opens[c_idx])
        c_close = float(closes[c_idx])
        if selloff_start_hi <= 0 or (selloff_start_hi - c_low) / selloff_start_hi < 0.10:
            continue

        # ② 평소(c_idx 직전 20봉 평균) 3배 넘는 대량 거래량 폭발 확인
        pre_c_vol = float(np.mean(vols[max(0, c_idx - 20) : c_idx]))
        c_vol = float(vols[c_idx])
        c_vol_x = c_vol / (pre_c_vol + 1e-9)
        if c_vol_x < 3.0:
            continue

        # ③ 그 봉 종가가 위쪽에서 마감(긴 아래꼬리; 종가가 바닥 마감이면 투매 진행 중이므로 제외)
        c_rng = max(c_high - c_low, 1e-9)
        c_ltail_ratio = (min(c_open, c_close) - c_low) / c_rng
        c_close_pos = (c_close - c_low) / c_rng
        if not (c_ltail_ratio >= 0.40 and c_close_pos >= 0.55):
            continue

        # ④ 다음 며칠 동안 거래량이 식으면서 투매 봉 저가를 깨지 않고 마감
        post_lows = lows[c_idx + 1 : idx_now + 1]
        post_closes = closes[c_idx + 1 : idx_now + 1]
        if len(post_lows) == 0:
            continue
        if float(np.min(post_lows)) < c_low * 0.992 or float(np.min(post_closes)) < c_low:
            continue

        # 현재 봉 거래량이 폭발 거래량 대비 65% 이하로 식었는지 확인
        cool_ratio = float(vols[idx_now]) / (c_vol + 1e-9)
        if cool_ratio > 0.65:
            continue

        # 아직 투매 시작 가격까지 4% 이상 상승 여력이 남아 있어야 유효
        if (selloff_start_hi - c0) / max(c0, 1e-9) < 0.04:
            continue

        sc = 81.0 + min(8.0, (c_vol_x - 3.0) * 2.5) + (4.0 if c0 >= o0 else 0.0) + (3.0 if cool_ratio <= 0.40 else 0.0)
        sc = round(min(97.0, sc), 1)
        if sc > best_climax_score:
            best_climax_score = sc
            stop_lvl = round(c_low * 0.985, 2)
            t1 = round(selloff_start_hi, 2)
            t2 = round(selloff_start_hi * 1.10, 2)
            c_meta = {
                "c_idx": c_idx,
                "climax_low": c_low,
                "selloff_start_hi": selloff_start_hi,
                "vol_x": c_vol_x,
                "cool_pct": (1.0 - cool_ratio) * 100.0,
            }
            best_climax = {
                "score": sc,
                "reason": (
                    f"10일 급락(-{(1.0 - c_low/selloff_start_hi)*100:.1f}%) 끝 {c_vol_x:.1f}배 대량 투매 아래꼬리 마감 후 "
                    f"거래량 {(1.0 - cool_ratio)*100:.0f}% 냉각·저가({c_low:,.2f}) 방어 → 1차 익절: 투매 시작가({t1:,.2f})"
                ),
                "climax_meta": c_meta,
                "plan": {
                    "entry": c0,
                    "split2": round((c_low + c0) / 2.0, 2),
                    "stop": stop_lvl,
                    "target1": t1,
                    "target2": t2,
                },
            }

    if best_climax is not None:
        vis_meta["climax"] = best_climax["climax_meta"]
        out_signals.append({
            "type": "⑳ 클라이맥스 투매 반전 (3배량·거래량냉각)",
            "score": best_climax["score"],
            "reason": best_climax["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "climax_vol": vis_meta,
            "plan": best_climax["plan"],
        })

    # -------------------------------------------------
    # 2) 망치형(Hammer) 고가 돌파 확정 (하락 끝 + 아래꼬리 2배↑ + 1.5배 거래량 + 다음 봉 고가 위 마감)
    # -------------------------------------------------
    pos_prev = (l1 - win20_lo) / win20_span
    pre_h1_vol = float(np.mean(vols[max(0, n - 22) : idx_now - 1])) if n >= 22 else vol_ma20
    vol1_x = float(vols[idx_now - 1]) / (pre_h1_vol + 1e-9)
    is_hammer_prev = (
        (pos_prev <= 0.35)
        and (body1 > 0)
        and (l_tail1 >= body1 * 2.0)
        and (u_tail1 <= rng1 * 0.18)
        and (vol1_x >= max(1.5, vol_mult))
    )
    if is_hammer_prev and (c0 > h1) and (c0 > o0):
        stop_h = round(l1 * 0.985, 2)
        t1_h = round(max(win20_hi, c0 + (c0 - stop_h) * 1.6), 2)
        t2_h = round(max(win20_hi * 1.08, c0 + (c0 - stop_h) * 2.6), 2)
        vis_meta["hammer"] = {"h_idx": idx_now - 1, "hammer_high": h1, "hammer_low": l1, "vol1_x": vol1_x}
        out_signals.append({
            "type": "⑳-확정 망치형 고가 돌파 (1.5배량)",
            "score": round(min(96.0, 84.0 + min(6.0, (vol1_x - 1.5) * 3.0)), 1),
            "reason": (
                f"하락 끝자락 {vol1_x:.1f}배 거래량 망치형(아래꼬리 몸통 2배↑) 출현 후 "
                f"금일 망치 고가({h1:,.2f}) 상향 돌파 마감! (손절: 꼬리 끝 {l1:,.2f} 아래)"
            ),
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "climax_vol": vis_meta,
            "plan": {
                "entry": c0,
                "split2": round(h1, 2),
                "stop": stop_h,
                "target1": t1_h,
                "target2": t2_h,
            },
        })

    # -------------------------------------------------
    # 3) 고점 긴 윗꼬리 분할 익절 경고 (DAY 01)
    # -------------------------------------------------
    if pos_now >= 0.78 and (u_tail0 >= rng0 * 0.45) and (u_tail0 >= max(body0, rng0 * 0.08) * 1.5):
        warns.append(
            f"⚠️ [고점 긴 윗꼬리 · 분할 익절 경계] 상승 고점권에서 긴 윗꼬리(고가 {h0:,.2f} → 종가 {c0:,.2f}) 출현 — "
            f"상단 매도 물량 출회 신호, 분할 익절 및 추격 자제"
        )

    # -------------------------------------------------
    # 4) 저항선 앞 '약한 수요'(상승 + 거래량 감소) 경고 (DAY 02)
    # -------------------------------------------------
    if c0 > o0 and c0 > c1 and vol_ratio < 0.95 and float(vols[idx_now]) < float(vols[idx_now - 1]):
        res_candidates = [win20_hi]
        if vp_levels:
            res_candidates.extend([lvl for lvl in vp_levels if lvl >= c0 * 0.99])
        if "Cloud_Top" in df.columns and not np.isnan(df["Cloud_Top"].iloc[idx_now]):
            ct_v = float(df["Cloud_Top"].iloc[idx_now])
            if ct_v >= c0 * 0.99:
                res_candidates.append(ct_v)
        if "ENV_UPPER" in df.columns and not np.isnan(df["ENV_UPPER"].iloc[idx_now]):
            eu_v = float(df["ENV_UPPER"].iloc[idx_now])
            if eu_v >= c0 * 0.99:
                res_candidates.append(eu_v)

        near_res = None
        for rv in sorted(res_candidates):
            if 0.0 <= (rv - c0) / max(c0, 1e-9) <= 0.03:
                near_res = rv
                break

        if near_res is not None:
            warns.append(
                f"⚠️ [저항 앞 약한 수요 · 돌파 추격 주의] 저항선({near_res:,.2f}) 인접 상승 중 "
                f"거래량 감소(20일 평균의 {vol_ratio:.2f}배) — 매수세 약화로 돌파 실패·꺾임 경계"
            )

    return out_signals, warns, (vis_meta if vis_meta else None)


def detect_bollinger_band_signals(
    df: pd.DataFrame,
    vol_mult: float = 1.5,
) -> tuple[list[dict], list[str], dict | None]:
    """
    ㉑ 볼린저 밴드(20, 2σ) 스퀴즈 확장 · 하단 터치 후 종가 복귀 반등 · 중심선 지지 매매법:
    - 장기 이동평균선(MA120/MA60) 우하향 역배열에서는 하단 반등 매수 금지(밴드 워킹·데드캣 바운스 방지)
    1) [⛔ 매수 금지! · 밴드 워킹] 종가가 하단선(BB_LOWER) 아래에 위치하거나 연속 이탈 시 추격 금지
    2) [🟢 스퀴즈 상방 확장 돌파] 최근 60봉(가용 최소 20봉) 하위 20% 수축 후 상단선(BB_UPPER) 양봉·거래량 돌파
    3) [🟢 하단 복귀 반등] 장기 역배열이 아닌 상태에서 저가 ≤ 하단선 터치 후 종가 > 하단선 회복 마감(중심선 20선 목표)
    4) [🟢 중심선(20봉선) 지지] 상승 중인 중심선 부근 눌림 지지 양봉 마감
    """
    n = len(df)
    if n < 25 or not all(c in df.columns for c in ("BB_UPPER", "BB_LOWER", "BB_MID", "BB_WIDTH")):
        return [], [], None

    idx_now = n - 1
    bb_up = float(df["BB_UPPER"].iloc[idx_now])
    bb_mid = float(df["BB_MID"].iloc[idx_now])
    bb_lo = float(df["BB_LOWER"].iloc[idx_now])
    bb_w_arr = df["BB_WIDTH"].values
    bb_w_now = float(bb_w_arr[idx_now])
    bb_w_prev = float(bb_w_arr[idx_now - 1])
    if any(np.isnan(v) for v in (bb_up, bb_mid, bb_lo, bb_w_now, bb_w_prev)) or bb_mid <= 0:
        return [], [], None

    o0 = float(df["Open"].iloc[idx_now])
    h0 = float(df["High"].iloc[idx_now])
    l0 = float(df["Low"].iloc[idx_now])
    c0 = float(df["Close"].iloc[idx_now])
    c1 = float(df["Close"].iloc[idx_now - 1])
    vols = df["Volume"].values
    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    rng0 = max(h0 - l0, 1e-9)
    lower_tail_pct = ((min(o0, c0) - l0) / rng0) * 100.0
    upper_shadow = (h0 - max(o0, c0)) / rng0

    # 장기선 방향성 필터 (역배열 하단 반등/밴드 워킹 차단)
    is_long_falling = False
    long_name = "장기선"
    for col_cand, lbl_cand in [("MA120", "120일선"), ("MA60", "60일선")]:
        if col_cand in df.columns and not np.isnan(df[col_cand].iloc[idx_now]):
            ref_i = max(0, idx_now - 10)
            if not np.isnan(df[col_cand].iloc[ref_i]):
                lv_now = float(df[col_cand].iloc[idx_now])
                lv_prev = float(df[col_cand].iloc[ref_i])
                if lv_prev > 0 and (lv_now - lv_prev) / lv_prev < -0.004 and c0 < lv_now:
                    is_long_falling = True
                    long_name = lbl_cand
                break

    out_signals: list[dict] = []
    warns: list[str] = []
    vis_meta = {
        "bb_up": round(bb_up, 2),
        "bb_mid": round(bb_mid, 2),
        "bb_lo": round(bb_lo, 2),
        "bb_width_pct": round(bb_w_now * 100.0, 2),
        "status": "neutral",
    }

    # Case 1: 하단 이탈(밴드 워킹) 매수 금지
    prev_bb_lo = float(df["BB_LOWER"].iloc[idx_now - 1]) if not np.isnan(df["BB_LOWER"].iloc[idx_now - 1]) else bb_lo
    if c0 <= bb_lo:
        vis_meta["status"] = "band_walk_below"
        walk_txt = " (연속 하단 이탈 밴드 워킹)" if c1 <= prev_bb_lo else ""
        warns.append(
            f"⛔ [매수 금지! · 볼린저 하단 이탈{walk_txt}] 종가({c0:,.2f})가 하단밴드({bb_lo:,.2f}) 아래 마감 — "
            f"하단선 위 회복 확인 전 매수 금지"
        )
        return out_signals, warns, vis_meta

    # Case 2: 볼린저 스퀴즈 수축 후 상방 확장 돌파
    w_hist = bb_w_arr[max(0, idx_now - 60) : idx_now]
    valid_w = w_hist[~np.isnan(w_hist)]
    squeeze_recent = False
    if len(valid_w) >= 20:
        q20 = float(np.percentile(valid_w, 20))
        recent_w = bb_w_arr[max(0, idx_now - 5) : idx_now]
        valid_rec = recent_w[~np.isnan(recent_w)]
        squeeze_recent = bool(len(valid_rec) > 0 and float(np.min(valid_rec)) <= q20 * 1.02)

    is_squeeze_breakout = (
        squeeze_recent
        and (bb_w_now > bb_w_prev)
        and (c0 > bb_up)
        and (c0 > o0)
        and (upper_shadow <= 0.40)
        and (vol_ratio >= vol_mult)
        and (not is_long_falling)
    )
    if is_squeeze_breakout:
        vis_meta["status"] = "squeeze_breakout"
        half_band = max(bb_up - bb_mid, c0 * 0.03)
        stop_lvl = round(bb_mid * 0.985, 2)
        t1 = round(c0 + half_band * 1.2, 2)
        t2 = round(c0 + half_band * 2.2, 2)
        sc = round(min(97.0, 82.0 + min(8.0, (vol_ratio - vol_mult) * 4.0) + 4.0), 1)
        out_signals.append({
            "type": "㉑ 볼린저 스퀴즈 상방 확장 돌파",
            "score": sc,
            "reason": (
                f"밴드폭 수축(스퀴즈) 후 확장 전환 + 상단밴드({bb_up:,.2f}) 거래량 {vol_ratio:.1f}배 양봉 돌파! "
                f"(손절: 중심선 {bb_mid:,.2f} 이탈)"
            ),
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "bollinger": vis_meta,
            "plan": {
                "entry": c0,
                "split2": round(bb_up, 2),
                "stop": stop_lvl,
                "target1": t1,
                "target2": t2,
            },
        })
    elif h0 >= bb_up or c0 >= bb_up:
        vis_meta["status"] = "upper_overheat"
        warns.append(
            f"⚠️ [볼린저 상단 터치 · 단기 과열 경계] 고가/종가가 상단밴드({bb_up:,.2f}) 도달 — "
            f"스퀴즈 돌파 미충족 시 추격 매수 자제·분할 익절 참고"
        )

    # Case 3: 하단 터치 후 종가 위 복귀 반등 (장기 역배열 차단)
    touched_lo = l0 <= bb_lo * 1.005
    closed_above_lo = c0 > bb_lo * 1.001
    upside_to_mid = (bb_mid - c0) / max(c0, 1e-9)
    if touched_lo and closed_above_lo and upside_to_mid >= 0.03 and ((c0 >= o0) or (lower_tail_pct >= 30.0)):
        if is_long_falling:
            warns.append(
                f"⛔ [매수 금지! · 볼린저 하단 반등(역배열)] 하단밴드({bb_lo:,.2f}) 복귀 시도이나 {long_name} 우하향 중 — "
                f"밴드 워킹 재개 주의"
            )
        else:
            vis_meta["status"] = "lower_rebound"
            stop_lvl = round(min(l0, bb_lo) * 0.985, 2)
            t1 = round(bb_mid, 2)
            t2 = round(bb_up, 2)
            sc = round(min(94.0, 76.0 + (4.0 if c0 >= o0 else 0.0) + (4.0 if lower_tail_pct >= 35.0 else 0.0) + (3.0 if vol_ratio >= vol_mult else 0.0)), 1)
            out_signals.append({
                "type": "㉑ 볼린저 하단 복귀 반등 (20선 목표)",
                "score": sc,
                "reason": (
                    f"하단밴드({bb_lo:,.2f}) 저가({l0:,.2f}) 터치 후 종가({c0:,.2f}) 밴드 안 회복 마감 "
                    f"(아랫꼬리 {lower_tail_pct:.0f}%) → 1차 목표: 중심선({t1:,.2f})"
                ),
                "channel": None,
                "upper_line": None,
                "lower_line": None,
                "bollinger": vis_meta,
                "plan": {
                    "entry": c0,
                    "split2": round(bb_lo, 2),
                    "stop": stop_lvl,
                    "target1": t1,
                    "target2": t2,
                },
            })

    # Case 4: 상승 중인 중심선(20봉선) 안착 지지 (스퀴즈 돌파와 미중복 시)
    ref_mid_5 = float(df["BB_MID"].iloc[max(0, idx_now - 5)])
    mid_rising = (not np.isnan(ref_mid_5)) and (bb_mid > ref_mid_5)
    if (
        (not is_squeeze_breakout)
        and (not is_long_falling)
        and mid_rising
        and (l0 <= bb_mid * 1.015)
        and (bb_mid * 0.99 <= c0 <= bb_mid * 1.035)
        and (c0 > o0)
        and (c0 < bb_up * 0.98)
    ):
        if vis_meta["status"] == "neutral":
            vis_meta["status"] = "mid_support"
        stop_lvl = round(min(l0, bb_mid) * 0.975, 2)
        t1 = round(bb_up, 2)
        t2 = round(bb_up + (bb_up - bb_mid) * 0.618, 2)
        out_signals.append({
            "type": "㉑ 볼린저 중심선(20선) 지지 안착",
            "score": round(min(92.0, 77.0 + (4.0 if vol_ratio >= 1.2 else 0.0)), 1),
            "reason": f"우상향 중심선({bb_mid:,.2f}) 눌림 지지 양봉 안착 → 1차 목표: 상단밴드({t1:,.2f})",
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "bollinger": vis_meta,
            "plan": {
                "entry": c0,
                "split2": round(bb_mid, 2),
                "stop": stop_lvl,
                "target1": t1,
                "target2": t2,
            },
        })

    return out_signals, warns, vis_meta


def detect_box_and_prev_high_breakout(
    df: pd.DataFrame,
    vol_mult: float = 1.5,
) -> tuple[list[dict], list[str], dict | None]:
    """
    ㉒ 수평 박스권 상단 돌파 & 전고점 돌파·안착 매매법 (set1 #1 · set3 #6):
    1) [수평 박스권 돌파]: 20~45봉 횡보 박스(고저폭 4~16%, 상·하단 각각 2회 이상 터치) 상단을
       거래량 1.5배↑ 양봉(긴 윗꼬리 제외)으로 돌파 마감
    2) [전고점 돌파·안착]: 스윙 전고점을 최근 1~3봉 전 거래량 동반 돌파한 뒤,
       돌파 후 모든 봉 종가가 전고점 위(-0.5% 허용)에서 안착 유지
    """
    n = len(df)
    if n < 30:
        return [], [], None

    opens = df["Open"].values
    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    o0, h0, l0, c0 = float(opens[idx_now]), float(highs[idx_now]), float(lows[idx_now]), float(closes[idx_now])
    rng0 = max(h0 - l0, 1e-9)
    upper_shadow0 = (h0 - max(o0, c0)) / rng0

    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    def _count_clustered_touches(arr_idx: np.ndarray, min_gap: int = 3) -> int:
        cnt = 0
        last_i = -999
        for k_i in arr_idx:
            if int(k_i) - last_i >= min_gap:
                cnt += 1
                last_i = int(k_i)
        return cnt

    out_signals: list[dict] = []
    warns: list[str] = []
    vis_meta: dict = {}

    # -------------------------------------------------
    # 1) 수평 박스권 상단 돌파 (20~45봉 횡보 박스)
    # -------------------------------------------------
    best_box = None
    best_box_score = -1.0
    for win_w in (30, 20, 45):
        if n <= win_w + 1:
            continue
        s_i = idx_now - win_w
        seg_h = highs[s_i:idx_now]
        seg_l = lows[s_i:idx_now]
        box_hi = float(np.max(seg_h))
        box_lo = float(np.min(seg_l))
        if box_lo <= 0:
            continue
        width_pct = (box_hi - box_lo) / box_lo
        if not (0.04 <= width_pct <= 0.16):
            continue

        top_hits = np.where(seg_h >= box_hi * 0.97)[0]
        bot_hits = np.where(seg_l <= box_lo * 1.03)[0]
        top_cnt = _count_clustered_touches(top_hits, min_gap=3)
        bot_cnt = _count_clustered_touches(bot_hits, min_gap=3)
        if top_cnt < 2 or bot_cnt < 2:
            continue

        was_inside = float(closes[idx_now - 1]) <= box_hi * 1.005
        broke_up = (c0 > box_hi * 1.005) and (c0 <= box_hi * 1.08) and (c0 > o0)
        if was_inside and broke_up and (vol_ratio >= vol_mult) and (upper_shadow0 <= 0.40):
            box_h = box_hi - box_lo
            stop_lvl = round(max(box_lo, box_hi * 0.965), 2)
            t1 = round(box_hi + box_h * 1.0, 2)
            t2 = round(box_hi + box_h * 1.618, 2)
            sc = round(min(97.0, 80.0 + min(8.0, (vol_ratio - vol_mult) * 4.0) + min(5.0, (top_cnt + bot_cnt) * 0.8) + (4.0 if width_pct <= 0.11 else 0.0)), 1)
            if sc > best_box_score:
                best_box_score = sc
                best_box = {
                    "score": sc,
                    "meta": {"start_idx": s_i, "box_hi": round(box_hi, 2), "box_lo": round(box_lo, 2), "touches": top_cnt + bot_cnt},
                    "reason": (
                        f"{win_w}봉 횡보 박스권({box_lo:,.2f}–{box_hi:,.2f}, 폭 {width_pct*100:.1f}%, 상·하단 {top_cnt}/{bot_cnt}회 터치) "
                        f"상단 거래량 {vol_ratio:.1f}배 양봉 돌파! (손절: {stop_lvl:,.2f})"
                    ),
                    "plan": {
                        "entry": c0,
                        "split2": round(box_hi, 2),
                        "stop": stop_lvl,
                        "target1": t1,
                        "target2": t2,
                    },
                }

    if best_box is not None:
        vis_meta["box"] = best_box["meta"]
        out_signals.append({
            "type": "㉒ 박스권 상단 돌파 (거래량 확인)",
            "score": best_box["score"],
            "reason": best_box["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "box_high_brk": vis_meta,
            "plan": best_box["plan"],
        })

    # -------------------------------------------------
    # 2) 전고점 돌파 후 1~3봉 안착 확인 (추격 매수 방지)
    # -------------------------------------------------
    best_ph = None
    best_ph_score = -1.0
    scan_ph_start = max(5, n - 65)
    for ph_i in range(scan_ph_start, n - 6):
        win_ph = highs[max(0, ph_i - 3) : min(n, ph_i + 4)]
        if highs[ph_i] < np.max(win_ph):
            continue
        prev_hi = float(highs[ph_i])

        # 최근 1~3봉 전(n-4 ~ n-2)에 전고점을 돌파하고 현재까지 종가 안착한 케이스 탐색
        for brk_i in range(max(ph_i + 4, n - 4), idx_now):
            if float(closes[brk_i - 1]) > prev_hi * 1.002 or float(closes[brk_i]) <= prev_hi:
                continue
            dip_low = float(np.min(lows[ph_i + 1 : brk_i]))
            if dip_low > prev_hi * 0.95:
                continue
            # 돌파 전 조기 돌파 여부 배제
            if float(np.max(closes[ph_i + 1 : brk_i])) > prev_hi * 1.015:
                continue

            pre_brk_vol = float(np.mean(vols[max(0, brk_i - 20) : brk_i]))
            brk_vol_x = float(vols[brk_i]) / (pre_brk_vol + 1e-9)
            if brk_vol_x < max(1.3, vol_mult * 0.9):
                continue

            # 돌파 봉부터 현재 봉까지 모두 전고점 위(-0.5% 허용) 안착 확인
            hold_closes = closes[brk_i : idx_now + 1]
            if float(np.min(hold_closes)) < prev_hi * 0.995:
                continue
            if c0 > prev_hi * 1.09:
                continue
            lower_tail_0 = (min(o0, c0) - l0) / rng0
            if not (c0 >= o0 or lower_tail_0 >= 0.35):
                continue

            bars_held = idx_now - brk_i
            leg = max(prev_hi - dip_low, prev_hi * 0.08)
            stop_lvl = round(prev_hi * 0.965, 2)
            t1 = round(max(float(np.max(highs[brk_i : idx_now + 1])) * 1.03, prev_hi + leg * 0.618), 2)
            t2 = round(prev_hi + leg * 1.0, 2)
            sc = round(min(96.0, 81.0 + min(6.0, (brk_vol_x - 1.3) * 3.0) + min(4.0, bars_held * 1.5)), 1)
            if sc > best_ph_score:
                best_ph_score = sc
                best_ph = {
                    "score": sc,
                    "meta": {"ph_idx": ph_i, "brk_idx": brk_i, "level": round(prev_hi, 2), "bars_held": bars_held},
                    "reason": (
                        f"전고점({prev_hi:,.2f})을 {bars_held}봉 전 거래량 {brk_vol_x:.1f}배로 돌파 후 "
                        f"전고점 위 종가 안착 확인! (손절: {stop_lvl:,.2f})"
                    ),
                    "plan": {
                        "entry": c0,
                        "split2": round(prev_hi, 2),
                        "stop": stop_lvl,
                        "target1": t1,
                        "target2": t2,
                    },
                }

    if best_ph is not None:
        vis_meta["prev_high"] = best_ph["meta"]
        out_signals.append({
            "type": "㉒ 전고점 돌파·안착 확인",
            "score": best_ph["score"],
            "reason": best_ph["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "box_high_brk": vis_meta,
            "plan": best_ph["plan"],
        })

    return out_signals, warns, (vis_meta if vis_meta else None)


def detect_sr_flip_and_ma20_pullback(
    df: pd.DataFrame,
    vol_mult: float = 1.5,
    near_pct: float = 0.04,
) -> tuple[list[dict], list[str], dict | None]:
    """
    ㉓ 저항→지지 전환(S/R Flip) 리테스트 & 정배열 상승추세 일반 20일선 눌림목 (set2 #3 · set3 #5):
    1) [저항→지지 전환 리테스트]: 과거 저항 고점 돌파(+2%↑) 후 고점(+4%↑) 찍고 첫/둘째 되돌림에서
       저항선 부근(-2.5%~+2.5%) 터치 + 확인 캔들(양봉 또는 긴 아래꼬리) 지지 마감
    2) [상승추세 일반 20일선 눌림]: 정배열(MA20 > MA60) 우상향 중 2·3차 20일선 재접근,
       거래량 감소(0.95배 이하) + 양봉/아래꼬리 지지 확인 (골든크로스 첫눌림 ⑫ 보완)
    """
    n = len(df)
    if n < 35:
        return [], [], None

    opens = df["Open"].values
    highs = df["High"].values
    lows = df["Low"].values
    closes = df["Close"].values
    vols = df["Volume"].values

    idx_now = n - 1
    o0, h0, l0, c0 = float(opens[idx_now]), float(highs[idx_now]), float(lows[idx_now]), float(closes[idx_now])
    rng0 = max(h0 - l0, 1e-9)
    lower_tail_ratio = (min(o0, c0) - l0) / rng0
    has_confirm_candle = (c0 > o0) or (lower_tail_ratio >= 0.35)

    vol_ma20 = float(np.mean(vols[max(0, n - 21) : idx_now])) if n >= 21 else float(np.mean(vols))
    vol_ratio = float(vols[idx_now]) / (vol_ma20 + 1e-9)

    out_signals: list[dict] = []
    warns: list[str] = []
    vis_meta: dict = {}

    # -------------------------------------------------
    # 1) 저항→지지 전환(S/R Flip) 리테스트 확인 캔들
    # -------------------------------------------------
    best_sr = None
    best_sr_score = -1.0
    if has_confirm_candle:
        scan_r_start = max(5, n - 75)
        for r_i in range(scan_r_start, n - 10):
            win_r = highs[max(0, r_i - 3) : min(n, r_i + 4)]
            if highs[r_i] < np.max(win_r):
                continue
            res_lvl = float(highs[r_i])

            # 저항선을 명확히(+2%↑) 돌파한 첫 봉 탐색
            brk_cands = np.where(closes[r_i + 2 : n - 3] >= res_lvl * 1.02)[0]
            if len(brk_cands) == 0:
                continue
            brk_i = r_i + 2 + int(brk_cands[0])
            if idx_now - brk_i > 25 or idx_now - brk_i < 3:
                continue

            peak_hi = float(np.max(highs[brk_i:idx_now]))
            if peak_hi < res_lvl * 1.04 or c0 >= peak_hi * 0.985:
                continue

            # 돌파 후 중간에 저항선이 크게(-3%↑) 무너진 적 없어야 유효
            if float(np.min(closes[brk_i:idx_now])) < res_lvl * 0.97:
                continue

            # 첫째/둘째 리테스트만 유효 (왕복 소진된 가격대 제외)
            if brk_i + 2 < idx_now:
                prior_retests = int(np.sum(lows[brk_i + 2 : idx_now] <= res_lvl * 1.015))
                if prior_retests > 1:
                    continue
            else:
                prior_retests = 0

            # 현재 봉이 저항→지지 전환선 터치 후 위에서 확인 마감
            touched_zone = (res_lvl * 0.975 <= l0 <= res_lvl * 1.025)
            held_above = c0 >= res_lvl * 0.99
            if not (touched_zone and held_above):
                continue

            stop_lvl = round(min(l0, res_lvl) * 0.975, 2)
            t1 = round(peak_hi, 2)
            t2 = round(peak_hi + (peak_hi - res_lvl) * 0.618, 2)
            sc = round(min(96.0, 81.0 + (4.0 if c0 > o0 else 0.0) + (4.0 if lower_tail_ratio >= 0.35 else 0.0) + (3.0 if vol_ratio <= 0.95 else 0.0) + (3.0 if prior_retests == 0 else 0.0)), 1)
            if sc > best_sr_score:
                best_sr_score = sc
                best_sr = {
                    "score": sc,
                    "meta": {"res_idx": r_i, "brk_idx": brk_i, "level": round(res_lvl, 2), "retests": prior_retests + 1},
                    "reason": (
                        f"과거 저항({res_lvl:,.2f}) 돌파 후 첫 되돌림({prior_retests + 1}회차) 지지 확인 "
                        f"({'양봉' if c0 > o0 else f'아래꼬리 {lower_tail_ratio*100:.0f}%'}) → 1차 목표: 전고점({t1:,.2f})"
                    ),
                    "plan": {
                        "entry": c0,
                        "split2": round(res_lvl, 2),
                        "stop": stop_lvl,
                        "target1": t1,
                        "target2": t2,
                    },
                }

    if best_sr is not None:
        vis_meta["sr_flip"] = best_sr["meta"]
        out_signals.append({
            "type": "㉓ 저항→지지 전환(S/R Flip) 리테스트",
            "score": best_sr["score"],
            "reason": best_sr["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "sr_ma20": vis_meta,
            "plan": best_sr["plan"],
        })

    # -------------------------------------------------
    # 2) 정배열 상승추세 일반 20일선 눌림목 지지 (2·3차 눌림 포함)
    # -------------------------------------------------
    if "MA20" in df.columns and "MA60" in df.columns:
        ma20 = df["MA20"].values
        ma60 = df["MA60"].values
        ma120 = df["MA120"].values if "MA120" in df.columns else np.full(n, np.nan)
        ma20_now = float(ma20[idx_now])
        ma60_now = float(ma60[idx_now])
        ma120_now = float(ma120[idx_now]) if not np.isnan(ma120[idx_now]) else np.nan
        if not (np.isnan(ma20_now) or np.isnan(ma60_now)):
            ma20_prev5 = float(ma20[max(0, idx_now - 5)])
            ma60_prev10 = float(ma60[max(0, idx_now - 10)])
            ma20_rising = (not np.isnan(ma20_prev5)) and (ma20_now > ma20_prev5)
            ma60_ok = (not np.isnan(ma60_prev10)) and (ma60_now >= ma60_prev10 * 0.998)
            aligned_long = (ma20_now > ma60_now) and (
                (not np.isnan(ma120_now) and ma60_now >= ma120_now * 0.995) or ma60_ok
            )

            win_ext = closes[max(0, idx_now - 12) : idx_now]
            win_ext_ma20 = ma20[max(0, idx_now - 12) : idx_now]
            valid_ext = ~np.isnan(win_ext_ma20)
            was_extended = bool(np.any(win_ext[valid_ext] >= win_ext_ma20[valid_ext] * 1.04)) if np.any(valid_ext) else False

            near_ma20 = (l0 <= ma20_now * (1.0 + near_pct)) and (ma20_now * 0.985 <= c0 <= ma20_now * 1.045)
            if aligned_long and ma20_rising and was_extended and near_ma20 and (vol_ratio <= 0.95) and ((c0 >= o0) or (lower_tail_ratio >= 0.35)):
                recent_hi = float(np.max(highs[max(0, idx_now - 15) : idx_now]))
                stop_lvl = round(min(l0, ma20_now) * 0.97, 2)
                t1 = round(max(recent_hi, c0 * 1.06), 2)
                t2 = round(max(t1 * 1.08, recent_hi + max(recent_hi - ma20_now, 0.0) * 0.618), 2)
                vis_meta["ma20_pb"] = {"ma20_now": round(ma20_now, 2), "vol_ratio": round(vol_ratio, 2)}
                out_signals.append({
                    "type": "㉓ 상승추세 20일선 눌림목 지지",
                    "score": round(min(94.0, 79.0 + (4.0 if c0 > o0 else 0.0) + (4.0 if vol_ratio <= 0.70 else 2.0) + (3.0 if (not np.isnan(ma120_now) and ma60_now > ma120_now) else 0.0)), 1),
                    "reason": (
                        f"정배열 상승 중 우상향 20일선({ma20_now:,.2f}) 눌림 지지 · "
                        f"거래량 감소({vol_ratio:.2f}배) 확인 → 1차 목표: 최근 고점({t1:,.2f})"
                    ),
                    "channel": None,
                    "upper_line": None,
                    "lower_line": None,
                    "sr_ma20": vis_meta,
                    "plan": {
                        "entry": c0,
                        "split2": round(ma20_now, 2),
                        "stop": stop_lvl,
                        "target1": t1,
                        "target2": t2,
                    },
                })

    return out_signals, warns, (vis_meta if vis_meta else None)






@st.cache_data(ttl=1800)
def analyze_leader_wave_cycle(leader_ticker: str = "005930.KS") -> dict:
    """
    대장주(기본: 삼성전자 005930.KS — SK하이닉스·SOXL·코스피 기준점)의
    거시파동(약 4개월 = 80거래일) & 미시파동(약 3개월 = 60거래일 W형 vs M형) 상태 진단 및 순환매 섹터 추천
    """
    df = fetch_ohlcv(leader_ticker, days=160)
    if df.empty or len(df) < 85:
        return {
            "ok": False,
            "leader_ticker": leader_ticker,
            "macro_phase": "거시 4개월 박스권 · 지지/저항 순환 국면",
            "micro_pattern": "W형 · M형 분기점 탐색 중",
            "breath": "짧게 끊어 먹는 매매 권장 (지지선 매수 · 저항선 익절)",
            "rec_sectors": [
                "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)",
                "⚡ AI 전력기기 · 원자력 · ESS (국내 15종목)",
                "🧬 바이오 · 헬스케어 · 의료기기 (국내 15종목)",
                "💎 AI 반도체 핵심 · 차별화 소부장 (국내 18종목)",
            ],
            "summary": "대장주(삼성전자) 실시간 데이터 지연으로 균형 순환매(로봇·전력·바이오·반도체소부장) 모드로 동작합니다.",
        }

    n = len(df)
    close_now = float(df["Close"].iloc[-1])
    ma20_now = float(df["MA20"].iloc[-1])
    ma60_now = float(df["MA60"].iloc[-1])

    # 1) 거시파동 (약 4개월 = 85거래일) 진단: 대추세 하단 지지 여부 & 파란 지붕 돌파 여부
    df_macro = df.tail(90).copy()
    lo_line = find_outer_lower_line(df_macro["Low"].values)
    up_line = find_outer_upper_line(df_macro["High"].values)

    macro_support_intact = False
    if lo_line is not None and lo_line["slope"] > 0:
        lo_val = lo_line["slope"] * (len(df_macro) - 1) + lo_line["intercept"]
        macro_support_intact = close_now >= lo_val * 0.985

    blue_roof_broken = False
    blue_roof_val = None
    if up_line is not None and up_line["slope"] < 0:
        blue_roof_val = up_line["slope"] * (len(df_macro) - 1) + up_line["intercept"]
        blue_roof_broken = close_now > blue_roof_val

    # 2) 미시파동 (약 3개월 = 60거래일) 진단: W형 vs M형 판별
    df_micro = df.tail(62).copy()
    m_len = len(df_micro)
    half = m_len // 2
    low1 = float(df_micro["Low"].iloc[:half].min())
    low2 = float(df_micro["Low"].iloc[half:].min())
    high1 = float(df_micro["High"].iloc[:half].max())
    high2 = float(df_micro["High"].iloc[half:].max())

    if blue_roof_broken and (low2 >= low1 * 0.97) and (close_now > ma20_now):
        micro_pattern = "① W형 상승 전환 (파란 지붕 돌파)"
        macro_phase = "거시 4개월 파동 상방 개방 (추세 확장 국면)"
        breath = "중장타 추세 추종 가능 (반도체·SOXL·소부장 주도)"
        rec_sectors = [
            "💎 AI 반도체 핵심 · 차별화 소부장 (국내 18종목)",
            "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)",
            "🇺🇸 미국 2027 주도 섹터 (AI·전력·로봇·헬스 24종목)",
        ]
    elif (not blue_roof_broken) and (high2 < high1 * 0.98) and (close_now < ma60_now):
        micro_pattern = "② M형 저항 경계 (파란 지붕 하단 박스권)"
        macro_phase = "거시 4개월 조정·박스권 파동 (대추세 하단 이탈 후 재정비)"
        breath = "짧게 끊어 먹는 매매 권장 (지지선 분할 매수 · 저항선 익절 + 비반도체 순환매)"
        rec_sectors = [
            "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)",
            "⚡ AI 전력기기 · 원자력 · ESS (국내 15종목)",
            "🧬 바이오 · 헬스케어 · 의료기기 (국내 15종목)",
            "🛡️ K-방산 · 조선 · 고배당 금융 (국내 15종목)",
        ]
    else:
        micro_pattern = "⏳ W형 · M형 분기점 탐색 중 (눌림목 지지 테스트)"
        macro_phase = "거시 4개월 신규 파동 초입 (파란 지붕 돌파 여부 검증 구간)"
        breath = "1차 지지선 눌림목 선별 접근 (반도체 소부장 + 2027 주도 섹터 병행)"
        rec_sectors = [
            "💎 AI 반도체 핵심 · 차별화 소부장 (국내 18종목)",
            "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)",
            "⚡ AI 전력기기 · 원자력 · ESS (국내 15종목)",
            "🧬 바이오 · 헬스케어 · 의료기기 (국내 15종목)",
        ]

    roof_str = f"{blue_roof_val:,.0f}" if blue_roof_val is not None else "N/A"
    summary = (
        f"대장주({leader_ticker}) 현재가 **{close_now:,.0f}** (20일선 {ma20_now:,.0f} / 60일선 {ma60_now:,.0f} / 파란지붕 {roof_str}) → "
        f"**{macro_phase}** · **{micro_pattern}** · 전략: **{breath}**"
    )
    return {
        "ok": True,
        "leader_ticker": leader_ticker,
        "close": close_now,
        "macro_phase": macro_phase,
        "micro_pattern": micro_pattern,
        "breath": breath,
        "rec_sectors": rec_sectors,
        "summary": summary,
    }


# ---------------------------------------------------------
# 2단계: 일목균형표 + 4장·7~13장 통합 신호 탐지 & 매매 계획 산출 엔진
# ---------------------------------------------------------
def analyze_stock_v25(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04, ma20_max_gap: float = 0.08, is_intraday: bool = False, strict_elliott_w4: bool = True):
    n = len(df)
    if n < 45:
        return [], []

    highs = df["High"].values
    lows = df["Low"].values
    opens = df["Open"].values
    closes = df["Close"].values
    vols = df["Volume"].values
    ma20 = df["MA20"].values
    ma60 = df["MA60"].values
    ma120 = df["MA120"].values
    rsi_now = float(df["RSI14"].iloc[-1]) if not np.isnan(df["RSI14"].iloc[-1]) else 50.0

    idx_now = n - 1
    close_now = float(closes[-1])
    low_now = float(lows[-1])
    high_now = float(highs[-1])
    open_now = float(opens[-1])
    vol_now = float(vols[-1])
    vol_ma20 = float(np.mean(vols[-21:-1])) if n >= 21 else float(np.mean(vols))
    vol_ratio = vol_now / (vol_ma20 + 1e-9)

    vp_levels = compute_volume_profile_levels(df)
    supports_below = [lvl for lvl in vp_levels if lvl < close_now * 0.99]
    resistances_above = [lvl for lvl in vp_levels if lvl > close_now * 1.01]

    def has_nearby_support(price: float, tol: float = 0.035):
        return any(abs(lvl - price) / (price + 1e-9) <= tol for lvl in vp_levels)

    signals = []
    warnings = []

    lower_line = find_outer_lower_line(lows)
    upper_line = find_outer_upper_line(highs)

    # -----------------------------------------------------
    # 9장 부정 패턴 사전 경고: 상향 발산(상발) / 상향 삼각수렴(상삼수)
    # -----------------------------------------------------
    if upper_line and lower_line and upper_line["slope"] > 0 and lower_line["slope"] > 0:
        if upper_line["slope"] > lower_line["slope"] * 1.15:
            warnings.append("⚠️ 상향 발산(상발) 의심 — 9장 부정적 패턴(접근 자제 권장)")
        elif lower_line["slope"] > upper_line["slope"] * 1.15:
            warnings.append("⚠️ 상향 삼각수렴(상삼수) 의심 — 9장 부정적 패턴(하단 이탈 유념)")

    # -----------------------------------------------------
    # ⑨ 일목균형표 통합 (삼역호전 · 구름 두께/꼬임 · N/E 계산치 목표가 · 구름 아래 매수금지)
    # -----------------------------------------------------
    ichi_sig, ichi_warns, ichi_meta = detect_ichimoku_advanced(df, vol_mult=vol_mult, near_pct=near_pct)
    if ichi_warns:
        warnings.extend(ichi_warns)
    if ichi_sig is not None:
        sig_title = (
            "⑨ 일목 삼역호전·구름꼬임 돌파"
            if ichi_meta.get("three_signals")
            else "⑨ 일목균형표 구름 위 마감"
        )
        signals.append({
            "type": sig_title,
            "score": ichi_sig["score"],
            "reason": ichi_sig["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": None,
            "show_ichimoku": True,
            "ichimoku_break_idx": ichi_sig["ichimoku_break_idx"],
            "ichimoku_adv": ichi_sig["ichimoku_adv"],
            "plan": ichi_sig["plan"],
        })

    # -----------------------------------------------------
    # ⑧ 20일선 돌파 + 상승 추세 종목 포착 (4장)
    # -----------------------------------------------------
    if not np.isnan(ma20[-1]) and not np.isnan(ma20[-2]) and not np.isnan(ma60[-1]):
        ma20_now = float(ma20[-1])
        ma20_prev = float(ma20[-2])
        ma60_now = float(ma60[-1])
        ma120_now = float(ma120[-1]) if not np.isnan(ma120[-1]) else ma60_now

        ma60_rising = (not np.isnan(ma60[-10])) and (ma60_now >= float(ma60[-10]) * 0.995)
        macro_uptrend = (close_now > ma60_now) and ((ma60_now >= ma120_now * 0.99) or ma60_rising)
        channel_uptrend = (lower_line is not None) and (lower_line["slope"] > 0)
        is_uptrend = macro_uptrend or (channel_uptrend and close_now > ma60_now * 0.98)

        ma20_stable = (not np.isnan(ma20[-5])) and (ma20_now >= float(ma20[-5]) * 0.985)
        was_below_ma20 = (closes[-2] <= ma20_prev * 1.002) or (
            n >= 3 and not np.isnan(ma20[-3]) and closes[-3] <= float(ma20[-3]) and closes[-2] <= ma20_prev * 1.01
        )
        crossed_above = (close_now > ma20_now) and (close_now > open_now)
        gap_pct = (close_now - ma20_now) / (ma20_now + 1e-9)
        within_gap = 0.0 < gap_pct <= ma20_max_gap

        if is_uptrend and ma20_stable and was_below_ma20 and crossed_above and within_gap and (vol_ratio >= vol_mult):
            full_aligned = (ma20_now > ma60_now > ma120_now)
            ch_up = build_parallel_channel(df, lower_line, mode="up") if channel_uptrend else None

            score = min(100.0, 74.0 + min(vol_ratio, 4.0) * 4.0 + (8.0 if full_aligned else 0.0) + (6.0 if channel_uptrend else 0.0))

            if ch_up is not None:
                t1 = round(max(ch_up["slope"] * idx_now + ch_up["mid_int"], close_now * 1.08), 2)
                t2 = round(max(ch_up["slope"] * idx_now + ch_up["upper_int"], close_now * 1.16), 2)
            else:
                t1 = round(resistances_above[0], 2) if resistances_above else round(close_now * 1.10, 2)
                t2 = round(resistances_above[1], 2) if len(resistances_above) > 1 else round(close_now * 1.20, 2)

            split2_lvl = round(max(ma20_now, ma60_now), 2)
            stop_lvl = round(min(low_now, ma20_now) * 0.97, 2)

            align_txt = "이평선 정배열(20>60>120)" if full_aligned else "60일선 위 상승 추세"
            signals.append({
                "type": "⑧ 20일선 돌파 상승 추세",
                "score": round(score, 1),
                "reason": f"{align_txt} 중 20일선({ma20_now:,.0f}) 양봉 돌파 (이격 +{gap_pct*100:.1f}%, 거래량 {vol_ratio:.1f}배)",
                "channel": ch_up, "upper_line": None,
                "lower_line": lower_line if channel_uptrend else None,
                "ma20_break_idx": idx_now,
                "plan": {
                    "entry": close_now, "split2": split2_lvl,
                    "stop": stop_lvl, "target1": t1, "target2": t2,
                },
            })

    # -----------------------------------------------------
    # ① 건강한 상향 추세 하단 접근 (8장)
    # -----------------------------------------------------
    if lower_line and lower_line["slope"] > 0:
        ch = build_parallel_channel(df, lower_line, mode="up")
        lower_now = ch["slope"] * idx_now + ch["lower_int"]
        mid_now = ch["slope"] * idx_now + ch["mid_int"]
        upper_now = ch["slope"] * idx_now + ch["upper_int"]

        if close_now > upper_now * 1.01:
            warnings.append("🔥 상향 추세 상단 돌파(환희 구간) — 8장: 신규 진입 자제, 보유자 익절 영역")

        if ch["width"] > 0 and lower_now > 0:
            recent_start = max(ch["p2"], n - 35)
            recent_idx = np.arange(recent_start, n)
            rel_heights = (highs[recent_idx] - (ch["slope"] * recent_idx + ch["lower_int"])) / ch["width"]
            touched_upper = float(np.max(rel_heights)) >= 0.80

            dist_to_lower = (close_now - lower_now) / lower_now
            if touched_upper and (-0.015 <= dist_to_lower <= near_pct):
                sup_overlap = has_nearby_support(lower_now)
                score = min(100.0, 82.0 - abs(dist_to_lower) * 400 + (12.0 if sup_overlap else 0.0))
                next_sup = supports_below[-1] if supports_below else lower_now * 0.94
                signals.append({
                    "type": "① 상향 추세 하단 접근",
                    "score": round(score, 1),
                    "reason": f"건강한 상향 채널(상단 터치 확인), 하단 대비 {dist_to_lower*100:+.1f}%"
                              + (" · 매물대 지지 중첩!" if sup_overlap else ""),
                    "channel": ch, "upper_line": None, "lower_line": lower_line,
                    "plan": {
                        "entry": close_now, "split2": round(min(lower_now, next_sup), 2),
                        "stop": round(lower_now * 0.97, 2),
                        "target1": round(mid_now, 2), "target2": round(upper_now, 2),
                    },
                })

    # -----------------------------------------------------
    # ② 하향 추세 상단('파란 지붕') 돌파 & ⑥ 강하향 과매도 (8장)
    # -----------------------------------------------------
    if upper_line and upper_line["slope"] < 0:
        ch = build_parallel_channel(df, upper_line, mode="down")
        upper_now = ch["slope"] * idx_now + ch["upper_int"]
        upper_prev = ch["slope"] * (idx_now - 1) + ch["upper_int"]
        lower_now = ch["slope"] * idx_now + ch["lower_int"]
        mid_now = ch["slope"] * idx_now + ch["mid_int"]

        is_bullish = close_now > open_now
        candle_range = max(high_now - low_now, 1e-9)
        lower_tail_ratio = (min(open_now, close_now) - low_now) / candle_range
        upper_tail_ratio = (high_now - max(open_now, close_now)) / candle_range

        broke_out = (closes[-2] <= upper_prev * 1.015) and (close_now > upper_now) and is_bullish and (vol_ratio >= vol_mult)
        near_roof = (0.94 <= close_now / upper_now <= 1.005) and (lower_tail_ratio >= 0.38) and (vol_ratio >= vol_mult)
        scratched_roof = (high_now > upper_now) and (close_now <= upper_now) and (upper_tail_ratio >= 0.35) and (vol_ratio >= 1.2)

        t1 = resistances_above[0] if resistances_above else close_now * 1.10
        t2 = resistances_above[1] if len(resistances_above) > 1 else close_now * 1.20

        if broke_out:
            signals.append({
                "type": "② 하향 상단(파란 지붕) 돌파",
                "score": round(min(100.0, 72.0 + vol_ratio * 10), 1),
                "reason": f"파란 지붕 돌파 + 양봉 + 거래량 {vol_ratio:.1f}배 동반 (추세 전환 신호)",
                "channel": ch, "upper_line": upper_line, "lower_line": None,
                "plan": {
                    "entry": close_now, "split2": round(upper_now * 0.98, 2),
                    "stop": round(upper_now * 0.95, 2),
                    "target1": round(t1, 2), "target2": round(t2, 2),
                },
            })
        elif near_roof:
            signals.append({
                "type": "②-보조 파란 지붕 돌파 직전",
                "score": round(min(94.0, 66.0 + vol_ratio * 10), 1),
                "reason": f"하단 미터치 + 아랫꼬리({lower_tail_ratio*100:.0f}%) + 거래량 {vol_ratio:.1f}배 (선진입 후보)",
                "channel": ch, "upper_line": upper_line, "lower_line": None,
                "plan": {
                    "entry": close_now, "split2": round(low_now, 2),
                    "stop": round(low_now * 0.97, 2),
                    "target1": round(upper_now * 1.05, 2), "target2": round(t1, 2),
                },
            })
        elif scratched_roof:
            signals.append({
                "type": "②-관찰 파란 지붕 윗꼬리 흠집",
                "score": round(min(85.0, 58.0 + vol_ratio * 8), 1),
                "reason": f"상단 돌파 시도 후 윗꼬리({upper_tail_ratio*100:.0f}%) 흠집 발생 — 이후 눌림목 관찰",
                "channel": ch, "upper_line": upper_line, "lower_line": None,
                "plan": {
                    "entry": round(mid_now, 2), "split2": round(lower_now, 2),
                    "stop": round(lower_now * 0.96, 2),
                    "target1": round(upper_now, 2), "target2": round(t1, 2),
                },
            })

        if close_now < lower_now * 0.99 and rsi_now <= 38.0:
            sup_near = has_nearby_support(close_now, tol=0.05)
            next_sup = supports_below[-1] if supports_below else close_now * 0.92
            score = min(96.0, 68.0 + (38.0 - rsi_now) * 1.2 + (10.0 if sup_near else 0.0))
            signals.append({
                "type": "⑥ 강하향 과매도 (하단 이탈)",
                "score": round(score, 1),
                "reason": f"하향 하단 이탈 + RSI {rsi_now:.1f} 과매도"
                          + (" · 매물대 지지 부근!" if sup_near else " (아래 매물대 지지 확인 후 분할 접근)"),
                "channel": ch, "upper_line": upper_line, "lower_line": None,
                "plan": {
                    "entry": close_now, "split2": round(next_sup, 2),
                    "stop": round(next_sup * 0.95, 2),
                    "target1": round(lower_now, 2), "target2": round(mid_now, 2),
                },
            })

    # -----------------------------------------------------
    # ③ 고점 수평형 삼각수렴(고수삼) / ④ 하향 삼각수렴(하삼수) / ⑤ 하향 발산(하발)
    # -----------------------------------------------------
    if upper_line and lower_line:
        s_up, i_up = upper_line["slope"], upper_line["intercept"]
        s_lo, i_lo = lower_line["slope"], lower_line["intercept"]
        up_now = s_up * idx_now + i_up
        lo_now = s_lo * idx_now + i_lo

        if s_up < 0 and s_lo > 0:
            apex_x = (i_lo - i_up) / (s_up - s_lo)
            start_x = min(upper_line["p1"], lower_line["p1"])
            if apex_x > start_x + 15:
                progress = (idx_now - start_x) / (apex_x - start_x)
                is_high_zone = close_now >= float(np.max(highs)) * 0.75
                in_pattern = (lo_now * 0.97 <= close_now <= up_now * 1.05)
                if 0.60 <= progress <= 0.88 and is_high_zone and in_pattern:
                    steep_bottom = abs(s_lo) > abs(s_up)
                    score = min(100.0, 90.0 - abs(progress - 0.75) * 180 + (8.0 if steep_bottom else 0.0))
                    signals.append({
                        "type": "③ 고점 수평형 수렴 (고수삼)",
                        "score": round(score, 1),
                        "reason": f"고점권 수렴 {progress*100:.0f}% (70~80% 변곡 구간)"
                                  + (" · 하단 기울기 우세(상방 확률↑)" if steep_bottom else ""),
                        "channel": None, "upper_line": upper_line, "lower_line": lower_line,
                        "plan": {
                            "entry": close_now, "split2": round(lo_now, 2),
                            "stop": round(lo_now * 0.96, 2),
                            "target1": round(up_now * 1.05, 2), "target2": round(float(np.max(highs)) * 1.12, 2),
                        },
                    })

        if s_up < 0 and s_lo < 0 and s_up < s_lo:
            apex_x = (i_lo - i_up) / (s_up - s_lo)
            start_x = min(upper_line["p1"], lower_line["p1"])
            if apex_x > idx_now:
                mid_x = int((start_x + idx_now) / 2)
                vol_start_spike = float(np.max(vols[max(0, start_x - 2):start_x + 3])) > vol_ma20 * 3.5
                vol_first = float(np.mean(vols[start_x:mid_x])) if mid_x > start_x else vol_ma20
                vol_second = float(np.mean(vols[mid_x:idx_now])) if idx_now > mid_x else vol_ma20
                vol_drying = vol_second < vol_first * 0.85
                near_lower = (lo_now * 0.97 <= close_now <= lo_now * (1 + near_pct * 1.5))

                if (not vol_start_spike) and vol_drying and near_lower and close_now <= up_now * 1.03:
                    dry_pct = (1.0 - vol_second / (vol_first + 1e-9)) * 100
                    signals.append({
                        "type": "④ 하향 삼각수렴 (하삼수)",
                        "score": round(min(100.0, 65.0 + dry_pct), 1),
                        "reason": f"하향 수렴 + 거래량 {dry_pct:.0f}% 감소(마름 확인), 패턴 하단 지지 부근",
                        "channel": None, "upper_line": upper_line, "lower_line": lower_line,
                        "plan": {
                            "entry": close_now, "split2": round(lo_now, 2),
                            "stop": round(lo_now * 0.96, 2),
                            "target1": round(up_now, 2), "target2": round(up_now * 1.12, 2),
                        },
                    })

        if s_up < 0 and s_lo < 0 and s_lo < s_up:
            seg_lows = lows[-25:]
            min1_idx = int(np.argmin(seg_lows[:14]))
            min2_idx = 14 + int(np.argmin(seg_lows[14:]))
            l1, l2 = float(seg_lows[min1_idx]), float(seg_lows[min2_idx])
            is_double_bottom = (abs(l2 - l1) / (l1 + 1e-9) <= 0.035) and (close_now <= l2 * (1 + near_pct * 2.0))
            if is_double_bottom:
                signals.append({
                    "type": "⑤ 하향 발산 / 쌍바닥 (하발)",
                    "score": 78.0,
                    "reason": f"하향 구간 저점 방어(쌍바닥 {min(l1, l2):,.0f} 부근 확인) — 방어적 진입 후보",
                    "channel": None, "upper_line": upper_line, "lower_line": lower_line,
                    "plan": {
                        "entry": close_now, "split2": round(min(l1, l2), 2),
                        "stop": round(min(l1, l2) * 0.96, 2),
                        "target1": round(up_now, 2), "target2": round(up_now * 1.10, 2),
                    },
                })

    # -----------------------------------------------------
    # ⑦ 세력의 흔적: 매집봉 탐지 (12장 2/3)
    # -----------------------------------------------------
    lookback = min(15, n - 21)
    found_acc_idx = None
    found_acc_vol_x = 0.0

    for k in range(n - lookback, n):
        if np.isnan(ma120[k]) or np.isnan(ma60[k]) or np.isnan(ma20[k]):
            continue
        is_reverse_aligned = (ma20[k] < ma60[k] < ma120[k])
        prev_v_ma = float(np.mean(vols[k - 20:k]))
        v_x = float(vols[k]) / (prev_v_ma + 1e-9)
        c_rng = max(float(highs[k] - lows[k]), 1e-9)
        u_tail = (float(highs[k]) - max(float(opens[k]), float(closes[k]))) / c_rng

        if is_reverse_aligned and v_x >= max(2.8, vol_mult * 1.8) and u_tail >= 0.40:
            found_acc_idx = k
            found_acc_vol_x = v_x

    if found_acc_idx is not None:
        days_ago = idx_now - found_acc_idx
        acc_low = float(lows[found_acc_idx])
        acc_high = float(highs[found_acc_idx])
        signals.append({
            "type": "⑦ 세력 매집봉 포착 (12장)",
            "score": round(min(98.0, 70.0 + min(found_acc_vol_x, 10) * 2.5), 1),
            "reason": f"장기 역배열 바닥권에서 {days_ago}거래일 전 거래량 {found_acc_vol_x:.1f}배 + 긴 윗꼬리 매집봉 출현 (하향 상단 돌파 시 주목)",
            "channel": build_parallel_channel(df, upper_line, mode="down") if (upper_line and upper_line["slope"] < 0) else None,
            "upper_line": upper_line, "lower_line": None,
            "acc_idx": found_acc_idx,
            "plan": {
                "entry": close_now, "split2": round(acc_low, 2),
                "stop": round(acc_low * 0.95, 2),
                "target1": round(acc_high, 2), "target2": round(acc_high * 1.15, 2),
            },
        })

    # -----------------------------------------------------
    # ⑩ SMC 구조전환(CHoCH) + 피보나치(0.5~0.618) 눌림목 타점
    # -----------------------------------------------------
    choch_res = detect_choch_fib_pullback(df, lower_line, vol_mult=vol_mult, near_pct=near_pct)
    if choch_res is not None:
        signals.append({
            "type": "⑩ CHoCH·피보나치(0.5-0.618) 눌림목",
            "score": choch_res["score"],
            "reason": choch_res["reason"],
            "channel": choch_res["channel"],
            "upper_line": None,
            "lower_line": choch_res["lower_line"],
            "choch_fib": choch_res["choch_fib"],
            "plan": choch_res["plan"],
        })

    # -----------------------------------------------------
    # ⑪ 미시파동(약 3개월) W형(쌍바닥 · 짝궁뎅이 저점 상향) 반등 포착
    # -----------------------------------------------------
    mw_res = detect_micro_w_pattern(df, upper_line, vol_mult=vol_mult)
    if mw_res is not None:
        signals.append({
            "type": "⑪ 미시파동 W형 반등 (3개월)",
            "score": mw_res["score"],
            "reason": mw_res["reason"],
            "channel": build_parallel_channel(df, upper_line, mode="down") if (upper_line and upper_line["slope"] < 0) else None,
            "upper_line": upper_line,
            "lower_line": lower_line,
            "plan": mw_res["plan"],
        })

    # -----------------------------------------------------
    # ⑫ 20일선·60일선 골든크로스 후 첫 눌림 (20일선 지지 + 거래량 마름)
    # -----------------------------------------------------
    gc_pb = detect_gc_first_pullback(df, vol_mult=vol_mult, near_pct=near_pct)
    if gc_pb is not None:
        signals.append({
            "type": "⑫ 골든크로스 첫눌림 (20일선 지지)",
            "score": gc_pb["score"],
            "reason": gc_pb["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "gc_pullback": gc_pb["gc_pullback"],
            "plan": gc_pb["plan"],
        })

    # -----------------------------------------------------
    # ⑬ 엘리어트 조정파동(240일선 상승 + ABC 완료) 후 1·2·4파 매수 & 5파 매도
    # -----------------------------------------------------
    el_res = detect_elliott_abc_impulse(df, vol_mult=vol_mult, near_pct=near_pct, strict_w4=strict_elliott_w4)
    if el_res is not None:
        signals.append({
            "type": "⑬ 엘리어트 ABC·1·2·4파 매수타점",
            "score": el_res["score"],
            "reason": el_res["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "elliott": el_res["elliott"],
            "plan": el_res["plan"],
        })

    # -----------------------------------------------------
    # ⑭ 고점 돌파 실패(Breakout Fail) 후 피보나치 0.5~0.618 지지 반등 포착
    # -----------------------------------------------------
    bf_res = detect_breakout_fail_fib_support(df, vol_mult=vol_mult, near_pct=near_pct)
    if bf_res is not None:
        signals.append({
            "type": "⑭ 돌파실패·피보나치(0.5-0.618) 반등",
            "score": bf_res["score"],
            "reason": bf_res["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "breakout_fail": bf_res["breakout_fail"],
            "plan": bf_res["plan"],
        })

    # -----------------------------------------------------
    # ⑮ 1.5배 거래량 장대양봉 기준봉 시가 지지 진입 & 장대양 붕괴 시 반등 매도 경고
    # -----------------------------------------------------
    bc_sig, bc_warns, bc_vis = detect_marubozu_base_candle_pullback(
        df, vol_mult=vol_mult, near_pct=near_pct, is_intraday=is_intraday
    )
    if bc_warns:
        warnings.extend(bc_warns)
    if bc_sig is not None:
        signals.append({
            "type": "⑮ 장대양봉 기준봉 시가 지지",
            "score": bc_sig["score"],
            "reason": bc_sig["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "base_candle": bc_sig["base_candle"],
            "plan": bc_sig["plan"],
        })
    elif bc_vis is not None and bc_vis.get("status") == "broken" and signals:
        # 다른 신호가 포착되었더라도 장대양봉 시가가 붕괴된 상태면 차트 시각화를 위해 메타 부착
        for s_item in signals:
            s_item["base_candle"] = bc_vis

    # -----------------------------------------------------
    # ⑯ Day 1–8 캔들 반전/지속 패턴 + 이동평균선 4원칙 (매수! / 매도! / 매수금지! / 매도금지!)
    # -----------------------------------------------------
    cm_res = detect_candle_and_ma_signals(df, vol_mult=vol_mult)
    cm_cat = cm_res["category"]

    if cm_cat == "NO_BUY":
        warnings.extend(cm_res["no_buy_reasons"])
    elif cm_cat == "SELL":
        for sp in cm_res["sell_patterns"]:
            warnings.append(f"🔴 [매도!] {sp} 포착 — 고점권 추세 반전 또는 하락 데드크로스 경계")
    elif cm_cat == "NO_SELL":
        warnings.extend(cm_res["no_sell_reasons"])
        signals.append({
            "type": "⑯-보유 매도 금지! (장기선 상승·눌림목)",
            "score": 76.0,
            "reason": cm_res["no_sell_reasons"][0],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "candle_ma": cm_res,
            "plan": {
                "entry": close_now,
                "split2": round(float(df["MA60"].iloc[-1]) if not np.isnan(df["MA60"].iloc[-1]) else close_now * 0.95, 2),
                "stop": round(close_now * 0.94, 2),
                "target1": round(float(np.max(highs[-20:])), 2),
                "target2": round(float(np.max(highs[-20:])) * 1.10, 2),
            },
        })
    elif cm_cat == "BUY" and cm_res["plan"] is not None:
        buy_desc = " + ".join(cm_res["buy_patterns"])
        signals.append({
            "type": "⑯ 캔들·이평선 매수신호",
            "score": cm_res["buy_score"],
            "reason": f"🟢 [매수!] {buy_desc} 포착 (거래량 {vol_ratio:.1f}배)",
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "candle_ma": cm_res,
            "plan": cm_res["plan"],
        })

    # -----------------------------------------------------
    # ⑰ 진짜 오더블럭(저점 사냥 + 구조 돌파 + FVG) 첫 터치 & 깨진 오더블럭 리테스트 매도 경고
    # -----------------------------------------------------
    ob_sig, ob_warns, ob_vis = detect_orderblock_and_fvg(df, vol_mult=vol_mult)
    if ob_warns:
        warnings.extend(ob_warns)
    if ob_sig is not None:
        ob_label = (
            "⑰ 진짜 오더블럭·FVG 첫터치 (3요소)"
            if ob_sig["ob_fvg"].get("three_ok")
            else "⑰ 오더블럭·FVG 첫 재방문"
        )
        signals.append({
            "type": ob_label,
            "score": ob_sig["score"],
            "reason": ob_sig["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "ob_fvg": ob_sig["ob_fvg"],
            "plan": ob_sig["plan"],
        })
    elif ob_vis is not None and signals:
        for s_item in signals:
            s_item["ob_fvg"] = ob_vis

    # -----------------------------------------------------
    # ⑱ 패턴 확정(도지 고점돌파 · 잉태형 고점돌파 · 쌍바닥 넥라인돌파) & 헤드앤숄더 넥라인 되돌림 매도
    # -----------------------------------------------------
    cp_sig, cp_warns, cp_vis = detect_confirmed_patterns_and_hs(df, vol_mult=vol_mult)
    if cp_warns:
        warnings.extend(cp_warns)
    if cp_sig is not None:
        signals.append({
            "type": "⑱ 확정 패턴 돌파 (도지·잉태형·쌍바닥)",
            "score": cp_sig["score"],
            "reason": cp_sig["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "confirmed_pat": cp_sig["confirmed_pat"],
            "plan": cp_sig["plan"],
        })
    elif cp_vis is not None and signals:
        for s_item in signals:
            s_item["confirmed_pat"] = cp_vis

    # -----------------------------------------------------
    # ⑲ 엔벨로프(20일선 ±10%) 하단 터치 후 종가 위 마감(목표가 20일선) & 하단 아래 마감 시 매수금지
    # -----------------------------------------------------
    env_sig, env_warns, env_vis = detect_envelope_signal(df, env_pct=0.10, vol_mult=vol_mult)
    if env_warns:
        warnings.extend(env_warns)
    if env_sig is not None:
        signals.append({
            "type": "⑲ 엔벨로프(20일선±10%) 하단 반등",
            "score": env_sig["score"],
            "reason": env_sig["reason"],
            "channel": None,
            "upper_line": None,
            "lower_line": lower_line,
            "envelope": env_sig["envelope"],
            "plan": env_sig["plan"],
        })
    elif env_vis is not None and signals:
        for s_item in signals:
            s_item["envelope"] = env_vis

    # -----------------------------------------------------
    # ⑳ 클라이맥스 투매 반전(3배량·냉각) · 망치형 고가돌파 · 고점 윗꼬리 · 저항 앞 약한수요 경고
    # -----------------------------------------------------
    cv_sigs, cv_warns, cv_vis = detect_climax_and_volume_tail_signals(
        df, vol_mult=vol_mult, vp_levels=vp_levels
    )
    if cv_warns:
        warnings.extend(cv_warns)
    if cv_sigs:
        for cvs in cv_sigs:
            cvs["lower_line"] = lower_line
            signals.append(cvs)
    elif cv_vis is not None and signals:
        for s_item in signals:
            s_item["climax_vol"] = cv_vis

    # -----------------------------------------------------
    # ㉑ 볼린저 밴드(20, 2σ) 스퀴즈 확장 · 하단 복귀 반등 · 중심선 지지 · 밴드 워킹 매수금지
    # -----------------------------------------------------
    bb_sigs, bb_warns, bb_vis = detect_bollinger_band_signals(df, vol_mult=vol_mult)
    if bb_warns:
        warnings.extend(bb_warns)
    if bb_sigs:
        for bbs in bb_sigs:
            bbs["lower_line"] = lower_line
            signals.append(bbs)
    elif bb_vis is not None and signals:
        for s_item in signals:
            s_item["bollinger"] = bb_vis

    # -----------------------------------------------------
    # ㉒ 수평 박스권 상단 돌파 & 전고점 돌파·안착 확인
    # -----------------------------------------------------
    bh_sigs, bh_warns, bh_vis = detect_box_and_prev_high_breakout(df, vol_mult=vol_mult)
    if bh_warns:
        warnings.extend(bh_warns)
    if bh_sigs:
        for bhs in bh_sigs:
            bhs["lower_line"] = lower_line
            signals.append(bhs)
    elif bh_vis is not None and signals:
        for s_item in signals:
            s_item["box_high_brk"] = bh_vis

    # -----------------------------------------------------
    # ㉓ 저항→지지 전환(S/R Flip) 리테스트 & 정배열 일반 20일선 눌림목 지지
    # -----------------------------------------------------
    sr_sigs, sr_warns, sr_vis = detect_sr_flip_and_ma20_pullback(df, vol_mult=vol_mult, near_pct=near_pct)
    if sr_warns:
        warnings.extend(sr_warns)
    if sr_sigs:
        for srs in sr_sigs:
            srs["lower_line"] = lower_line
            signals.append(srs)
    elif sr_vis is not None and signals:
        for s_item in signals:
            s_item["sr_ma20"] = sr_vis

    for s_item in signals:
        if "candle_ma" not in s_item:
            s_item["candle_ma"] = cm_res

    return signals, warnings


# ---------------------------------------------------------
# Plotly 인터랙티브 차트 (일목균형표 구름대 + 추세선 + 이평선 + RSI)
# ---------------------------------------------------------
def compute_holding_support_target(df: pd.DataFrame, avg_price: float, sigs: list[dict]) -> dict:
    """
    보유종목의 일봉 데이터 + 14대 차트 이론 신호 + 보유 평단을 결합해
    ① 1차 핵심 지지선, ② 2차 분할 지지선, ③ 손절·관망 기준선, ④ 1차·2차 목표 익절선 및 행동 가이드를 자동 산출
    """
    n = len(df)
    close_now = float(df["Close"].iloc[-1])
    highs = df["High"].values
    lows = df["Low"].values
    ma20_now = float(df["MA20"].iloc[-1]) if ("MA20" in df.columns and not np.isnan(df["MA20"].iloc[-1])) else close_now * 0.95
    ma60_now = float(df["MA60"].iloc[-1]) if ("MA60" in df.columns and not np.isnan(df["MA60"].iloc[-1])) else close_now * 0.90

    win = min(45, n)
    sub_lows = lows[-win:]
    sub_highs = highs[-win:]
    l_rel = int(np.argmin(sub_lows))
    swing_low = float(sub_lows[l_rel])
    if l_rel < win - 1:
        swing_high = float(np.max(sub_highs[l_rel:]))
    else:
        swing_high = float(np.max(sub_highs))
    if swing_high <= swing_low:
        swing_high = max(close_now, swing_low * 1.12)

    leg = swing_high - swing_low
    fib_500 = swing_high - 0.500 * leg
    fib_618 = swing_high - 0.618 * leg

    top_sig = sorted(sigs, key=lambda x: x["score"], reverse=True)[0] if sigs else None
    if top_sig is not None:
        p = top_sig["plan"]
        sup1 = round(min(close_now * 0.995, max(p["split2"], fib_500, ma20_now * 0.985)), 2)
        sup2 = round(min(sup1 * 0.97, max(fib_618, ma60_now)), 2)
        stop_lvl = round(p["stop"], 2)
        tp1 = round(max(p["target1"], swing_high), 2)
        tp2 = round(max(p["target2"], avg_price * 1.03 if avg_price > tp1 else swing_high + 0.382 * leg), 2)
        sig_label = " + ".join([s["type"] for s in sorted(sigs, key=lambda x: x["score"], reverse=True)[:2]])
    else:
        sup1 = round(max(fib_500, ma20_now * 0.985), 2)
        sup2 = round(max(fib_618, ma60_now), 2)
        stop_lvl = round(min(fib_618, sup2) * 0.98, 2)
        tp1 = round(swing_high if swing_high > close_now * 1.02 else close_now * 1.10, 2)
        base_ext = swing_high + 0.382 * leg
        tp2 = round(max(base_ext, avg_price * 1.03 if avg_price > tp1 else base_ext), 2)
        sig_label = "지지·저항 추세 추적 중"

    if close_now <= stop_lvl * 1.015:
        action_badge = "🔴 손절·관망선 근접 (익절/관망 점검)"
    elif close_now >= tp1 * 0.985:
        action_badge = "🎯 1차 익절권 도달 (분할 익절 권장)"
    elif abs(close_now - sup1) / (sup1 + 1e-9) <= 0.03:
        action_badge = "🟡 1차 핵심 지지 테스트 (분할 매수 관찰)"
    else:
        action_badge = "🟢 지지선 위 홀딩 (목표가 대기)"

    return {
        "sup1": sup1,
        "sup2": sup2,
        "stop": stop_lvl,
        "tp1": tp1,
        "tp2": tp2,
        "sig_label": sig_label,
        "action_badge": action_badge,
        "top_sig": top_sig,
    }


def plot_trend_chart_v25(df: pd.DataFrame, name: str, ticker: str, sig: dict, show_ichimoku: bool = False, holding_info: dict | None = None, force_show_envelope: bool = False, force_show_bollinger: bool = False):
    n = len(df)
    # 분봉(5m/15m) 데이터일 경우 야간·주말 빈 공백 없이 연속 표시되도록 포맷된 문자열 축 사용
    is_intraday_df = False
    tf_name = "일봉"
    if isinstance(df.index, pd.DatetimeIndex) and n >= 2:
        delta_sec = (df.index[1] - df.index[0]).total_seconds()
        if 0 < delta_sec < 86400:
            is_intraday_df = True
            tf_name = "5분봉" if delta_sec <= 360 else ("15분봉" if delta_sec <= 1200 else "60분봉")
    dates = df.index.strftime("%m-%d %H:%M") if is_intraday_df else df.index
    x_idx = np.arange(n)
    vp_levels = compute_volume_profile_levels(df)
    is_ma20_sig = (sig.get("ma20_break_idx") is not None) or (sig.get("gc_pullback") is not None)

    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True,
        vertical_spacing=0.03, row_heights=[0.66, 0.18, 0.16]
    )

    if show_ichimoku and "Senkou_A" in df.columns and df["Senkou_A"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=dates, y=df["Senkou_A"], mode="lines", name="선행스팬 A",
                line=dict(color="rgba(46, 125, 50, 0.55)", width=1),
            ), row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=dates, y=df["Senkou_B"], mode="lines", name="선행스팬 B (구름대)",
                line=dict(color="rgba(211, 47, 47, 0.55)", width=1),
                fill="tonexty", fillcolor="rgba(129, 199, 132, 0.18)",
            ), row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=dates, y=df["Tenkan"], mode="lines", name="전환선(9일)",
                line=dict(color="#ff6d00", width=1.8),
            ), row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=dates, y=df["Kijun"], mode="lines", name="기준선(26일)",
                line=dict(color="#1565c0", width=1.8),
            ), row=1, col=1,
        )
        if "Chikou" in df.columns and df["Chikou"].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=dates, y=df["Chikou"], mode="lines", name="후행스팬(26봉 뒤)",
                    line=dict(color="#7b1fa2", width=1.6, dash="dot"),
                ), row=1, col=1,
            )

    fig.add_trace(
        go.Candlestick(
            x=dates, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
            name=tf_name, increasing_line_color="#ef5350", decreasing_line_color="#1976d2",
        ), row=1, col=1,
    )
    is_gc_sig = (sig.get("gc_pullback") is not None)
    is_el_sig = (sig.get("elliott") is not None)
    if is_el_sig:
        is_ma20_sig = True
    for ma_col, color in [("MA20", "#ff9800"), ("MA60", "#4caf50"), ("MA120", "#9c27b0"), ("MA240", "#e91e63")]:
        if ma_col in df.columns and df[ma_col].notna().any():
            hi_ma = (
                (ma_col == "MA20" and is_ma20_sig)
                or (ma_col == "MA60" and is_gc_sig)
                or (ma_col == "MA240" and is_el_sig)
            )
            lw = 2.5 if hi_ma else (1.4 if ma_col == "MA240" else 1.0)
            op = 0.95 if hi_ma else (0.35 if show_ichimoku else 0.65)
            fig.add_trace(
                go.Scatter(x=dates, y=df[ma_col], mode="lines", name=ma_col,
                           line=dict(color=color, width=lw), opacity=op),
                row=1, col=1,
            )

    for lvl in vp_levels:
        fig.add_hline(y=lvl, line_dash="dot", line_color="rgba(120,120,120,0.45)",
                      line_width=1, row=1, col=1)

    ch = sig.get("channel")
    if ch is not None:
        s = ch["slope"]
        y_up = s * x_idx + ch["upper_int"]
        y_mid = s * x_idx + ch["mid_int"]
        y_lo = s * x_idx + ch["lower_int"]

        is_down = s < 0
        up_color = "#1565c0" if is_down else "#d32f2f"
        up_label = "상단(파란 지붕)" if is_down else "추세 상단"

        fig.add_trace(go.Scatter(x=dates, y=y_up, mode="lines", name=up_label, line=dict(color=up_color, width=2.2)), row=1, col=1)
        fig.add_trace(go.Scatter(x=dates, y=y_mid, mode="lines", name="추세 중단(1:1)", line=dict(color="gray", width=1.2, dash="dash")), row=1, col=1)
        fig.add_trace(go.Scatter(x=dates, y=y_lo, mode="lines", name="추세 하단", line=dict(color="#2e7d32", width=2.2)), row=1, col=1)

        if ch.get("aux_offset", 0) > 0:
            aux = ch["aux_offset"]
            fig.add_trace(go.Scatter(x=dates, y=y_up + aux, mode="lines", name="상단 보조",
                                     line=dict(color=up_color, width=1, dash="dot")), row=1, col=1)
            fig.add_trace(go.Scatter(x=dates, y=y_lo - aux, mode="lines", name="하단 보조",
                                     line=dict(color="#2e7d32", width=1, dash="dot")), row=1, col=1)
    else:
        u_line = sig.get("upper_line")
        l_line = sig.get("lower_line")
        if u_line:
            fig.add_trace(go.Scatter(x=dates, y=u_line["slope"] * x_idx + u_line["intercept"],
                                     mode="lines", name="패턴 상단", line=dict(color="#1565c0", width=2.2)), row=1, col=1)
        if l_line:
            fig.add_trace(go.Scatter(x=dates, y=l_line["slope"] * x_idx + l_line["intercept"],
                                     mode="lines", name="패턴 하단", line=dict(color="#2e7d32", width=2.2)), row=1, col=1)

    if sig.get("ichimoku_break_idx") is not None:
        ii = sig["ichimoku_break_idx"]
        fig.add_trace(go.Scatter(
            x=[dates[ii]], y=[df["Low"].iloc[ii] * 0.97],
            mode="markers+text", text=["구름 위 돌파"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=13, color="#2e7d32"),
            name="구름 위 돌파"
        ), row=1, col=1)

    if sig.get("ma20_break_idx") is not None:
        bi = sig["ma20_break_idx"]
        fig.add_trace(go.Scatter(
            x=[dates[bi]], y=[df["Low"].iloc[bi] * 0.97],
            mode="markers+text", text=["20일선 돌파"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=13, color="#ff6f00"),
            name="20일선 돌파"
        ), row=1, col=1)

    if sig.get("acc_idx") is not None:
        ai = sig["acc_idx"]
        fig.add_trace(go.Scatter(
            x=[dates[ai]], y=[df["High"].iloc[ai] * 1.03],
            mode="markers+text", text=["매집봉"], textposition="top center",
            marker=dict(symbol="triangle-down", size=12, color="#e91e63"),
            name="매집봉"
        ), row=1, col=1)

    # ⑩ CHoCH 구조전환선 + 피보나치(0.5~0.618) Entry Long 박스 + StopLoss 시각화
    cf = sig.get("choch_fib")
    if cf is not None:
        c_idx = cf["choch_idx"]
        b_idx = cf["choch_break_idx"]
        h_idx = cf["high_idx"]
        choch_lvl = cf["choch_lvl"]
        fib_500 = cf["fib_500"]
        fib_618 = cf["fib_618"]
        stop_lvl = cf["stop_lvl"]

        # CHoCH 수평 구조전환선
        fig.add_trace(go.Scatter(
            x=[dates[c_idx], dates[-1]],
            y=[choch_lvl, choch_lvl],
            mode="lines",
            name="CHoCH 구조전환선",
            line=dict(color="#111111", width=2.0, dash="dashdot"),
        ), row=1, col=1)

        # CHoCH 돌파 마커
        fig.add_trace(go.Scatter(
            x=[dates[b_idx]], y=[df["Low"].iloc[b_idx] * 0.975],
            mode="markers+text", text=["CHoCH 돌파"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=12, color="#1565c0"),
            name="CHoCH 돌파",
        ), row=1, col=1)

        # 피보나치 0.382 / 0.5 / 0.618 / 0.786(StopLoss) 라인
        fib_start_date = dates[h_idx]
        fib_end_date = dates[-1]
        for f_val, f_name, f_col, f_dash in [
            (cf["fib_382"], "Fib 0.382", "rgba(255, 152, 0, 0.75)", "dot"),
            (fib_500, "Fib 0.50 (매수상단)", "rgba(46, 125, 50, 0.9)", "dash"),
            (fib_618, "Fib 0.618 (매수하단)", "rgba(0, 121, 107, 0.9)", "dash"),
            (stop_lvl, "StopLoss (손절선)", "rgba(211, 47, 47, 0.95)", "solid"),
        ]:
            fig.add_trace(go.Scatter(
                x=[fib_start_date, fib_end_date],
                y=[f_val, f_val],
                mode="lines",
                name=f_name,
                line=dict(color=f_col, width=1.6 if "StopLoss" in f_name else 1.2, dash=f_dash),
            ), row=1, col=1)

        # Entry Long (Fib 0.5 ~ 0.618) 하이라이트 박스
        fig.add_shape(
            type="rect",
            x0=fib_start_date, x1=fib_end_date,
            y0=fib_618, y1=fib_500,
            fillcolor="rgba(46, 125, 50, 0.16)",
            line=dict(color="rgba(46, 125, 50, 0.55)", width=1),
            row=1, col=1,
        )

    # ⑫ 20·60일선 골든크로스 + 첫 눌림(20일선 지지 · 거래량 마름) 시각화
    gcp = sig.get("gc_pullback")
    if gcp is not None:
        g_idx = gcp["gc_idx"]
        pb_s = gcp["pullback_start_idx"]
        pb_e = gcp["pullback_end_idx"]

        # ① 골든크로스 마커
        fig.add_trace(go.Scatter(
            x=[dates[g_idx]], y=[df["Low"].iloc[g_idx] * 0.965],
            mode="markers+text", text=["① 골든크로스"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=13, color="#d32f2f"),
            name="① 골든크로스",
        ), row=1, col=1)

        # 첫 눌림 구간 세로 하이라이트 음영
        fig.add_vrect(
            x0=dates[pb_s], x1=dates[pb_e],
            fillcolor="rgba(25, 118, 210, 0.12)",
            line_width=0,
            row="all", col=1,
        )

        # ② 20일선 지지 마커
        fig.add_trace(go.Scatter(
            x=[dates[pb_e]], y=[df["Low"].iloc[pb_e] * 0.965],
            mode="markers+text", text=["② 20일선 첫눌림"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=13, color="#1565c0"),
            name="② 20일선 첫눌림",
        ), row=1, col=1)

    # ⑬ 엘리어트 조정파동(A-B-C) + 1·2·4파 매수타점 + 5파 매도선 시각화
    el = sig.get("elliott")
    if el is not None:
        s_i, a_i, b_i, c_i = el["s_idx"], el["a_idx"], el["b_idx"], el["c_idx"]
        brk_i = el["break_idx"]
        f_brk_i = el["first_break_idx"]
        w1_i = el["w1_idx"]

        # 1) 파란색 A-B-C 조정파동 지그재그 선
        abc_x = [dates[s_i], dates[a_i], dates[b_i], dates[c_i]]
        abc_y = [el["p_start"], el["p_a"], el["p_b"], el["p_c"]]
        fig.add_trace(go.Scatter(
            x=abc_x, y=abc_y,
            mode="lines+markers+text",
            text=["고점", "A파", "B파", "C파(완료)"],
            textposition=["top center", "bottom center", "top center", "bottom center"],
            line=dict(color="#1565c0", width=2.4),
            marker=dict(size=7, color="#1565c0"),
            name="ABC 조정파동",
        ), row=1, col=1)

        # 2) C파 저점 '손절' 수평선
        fig.add_trace(go.Scatter(
            x=[dates[c_i], dates[-1]],
            y=[el["stop_lvl"], el["stop_lvl"]],
            mode="lines",
            name="C파 손절선",
            line=dict(color="#d32f2f", width=1.8, dash="dash"),
        ), row=1, col=1)

        # 3) 초록색 '돌파' 기준 수평선
        fig.add_trace(go.Scatter(
            x=[dates[brk_i], dates[-1]],
            y=[el["break_lvl"], el["break_lvl"]],
            mode="lines",
            name="돌파 기준선(초록)",
            line=dict(color="#2e7d32", width=1.8, dash="dashdot"),
        ), row=1, col=1)

        # 4) 빨간색 추진 파동 (C -> 1파 -> 2파 -> 3파 -> 4파) 경로
        imp_x = [dates[c_i], dates[w1_i]]
        imp_y = [el["p_c"], el["p_w1"]]
        imp_txt = ["", "1파"]
        if el.get("w2_idx") is not None:
            imp_x.append(dates[el["w2_idx"]])
            imp_y.append(el["p_w2"])
            imp_txt.append("2파")
        if el.get("w3_idx") is not None:
            imp_x.append(dates[el["w3_idx"]])
            imp_y.append(el["p_w3"])
            imp_txt.append("3파")
        if el.get("w4_idx") is not None:
            imp_x.append(dates[el["w4_idx"]])
            imp_y.append(el["p_w4"])
            imp_txt.append("4파")

        fig.add_trace(go.Scatter(
            x=imp_x, y=imp_y,
            mode="lines+markers+text",
            text=imp_txt,
            textposition="top center",
            line=dict(color="#e53935", width=2.4),
            marker=dict(size=7, color="#e53935"),
            name="상승 추진파(1·2·4파)",
        ), row=1, col=1)

        # 5) 1·2·4파 매수타점 강조 마커
        entry_pts_x = [dates[f_brk_i]]
        entry_pts_y = [df["Low"].iloc[f_brk_i] * 0.965]
        entry_pts_lbl = ["1차 매수(돌파)"]
        if el.get("w2_idx") is not None:
            entry_pts_x.append(dates[el["w2_idx"]])
            entry_pts_y.append(el["p_w2"] * 0.97)
            entry_pts_lbl.append("2차 매수(2파·20선)")
        if el.get("w4_idx") is not None:
            entry_pts_x.append(dates[el["w4_idx"]])
            entry_pts_y.append(el["p_w4"] * 0.97)
            entry_pts_lbl.append("3차 매수(4파·20선)")

        fig.add_trace(go.Scatter(
            x=entry_pts_x, y=entry_pts_y,
            mode="markers+text",
            text=entry_pts_lbl,
            textposition="bottom center",
            marker=dict(symbol="triangle-up", size=13, color="#2e7d32"),
            name="1·2·4파 매수타점",
        ), row=1, col=1)

        # 6) 5파 목표 매도선 ('5 - 매도')
        w5_y = el["wave5_target"]
        fig.add_trace(go.Scatter(
            x=[dates[w1_i], dates[-1]],
            y=[w5_y, w5_y],
            mode="lines",
            name="5파 매도선(목표가)",
            line=dict(color="#111111", width=2.2, dash="solid"),
        ), row=1, col=1)
        fig.add_annotation(
            x=dates[-1], y=w5_y,
            text=f"🎯 5파 매도 ({w5_y:,.0f})",
            showarrow=False, yshift=12, xanchor="right",
            font=dict(color="#111111", size=11),
        )

    # ⑭ 고점 돌파 실패(Breakout Fail) + 피보나치 0.5~0.618 지지 반등 시각화
    bf = sig.get("breakout_fail")
    if bf is not None:
        r_i = bf["r_idx"]
        p_i = bf["p_idx"]
        res_lvl = bf["resist_lvl"]
        f500 = bf["fib_500"]
        f618 = bf["fib_618"]
        st_lvl = bf["stop_lvl"]

        # 1) 파란색 직전 고점 저항선
        fig.add_trace(go.Scatter(
            x=[dates[r_i], dates[-1]],
            y=[res_lvl, res_lvl],
            mode="lines",
            name="직전 고점 저항선",
            line=dict(color="#1565c0", width=2.2, dash="solid"),
        ), row=1, col=1)

        # 2) Breakout Fail 꼭짓점 마커
        fig.add_trace(go.Scatter(
            x=[dates[p_i]], y=[df["High"].iloc[p_i] * 1.03],
            mode="markers+text", text=["Breakout Fail"], textposition="top center",
            marker=dict(symbol="triangle-down", size=13, color="#d32f2f"),
            name="Breakout Fail",
        ), row=1, col=1)

        # 3) 피보나치 0.382 / 0.50 / 0.618 / 관망·손절선(0.618 이탈)
        fib_x0 = dates[p_i]
        fib_x1 = dates[-1]
        for f_val, f_lbl, f_col, f_dash in [
            (bf["fib_382"], "Fib 0.382", "rgba(255, 152, 0, 0.75)", "dot"),
            (f500, "Fib 0.50 (매수상단)", "rgba(25, 118, 210, 0.9)", "dash"),
            (f618, "Fib 0.618 (매수하단)", "rgba(0, 121, 107, 0.95)", "dash"),
            (st_lvl, "관망·손절선 (0.618 이탈)", "rgba(211, 47, 47, 0.95)", "solid"),
        ]:
            fig.add_trace(go.Scatter(
                x=[fib_x0, fib_x1],
                y=[f_val, f_val],
                mode="lines",
                name=f_lbl,
                line=dict(color=f_col, width=1.7 if "관망" in f_lbl else 1.2, dash=f_dash),
            ), row=1, col=1)

        # 4) Fib 0.50 ~ 0.618 지지 매수 존 하이라이트 박스
        fig.add_shape(
            type="rect",
            x0=fib_x0, x1=fib_x1,
            y0=f618, y1=f500,
            fillcolor="rgba(25, 118, 210, 0.16)",
            line=dict(color="rgba(25, 118, 210, 0.65)", width=1.2),
            row=1, col=1,
        )

        # 5) 현재 봉 지지 반등 매수 마커
        fig.add_trace(go.Scatter(
            x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.965],
            mode="markers+text", text=["0.5~0.618 지지 반등"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=13, color="#2e7d32"),
            name="0.5~0.618 지지 반등",
        ), row=1, col=1)

    # ⑮ 1.5배 거래량 장대양봉 기준봉 시가(빨간 점선) & 되돌림 지지 진입 / 붕괴 반등매도 시각화
    bc = sig.get("base_candle")
    if bc is not None:
        b_i = bc["b_idx"]
        b_open = bc["base_open"]
        b_mid = bc["base_mid"]
        b_status = bc.get("status", "support")
        vol_x = bc.get("vol_x", 1.5)

        # 1) 기준봉 상단 '1.5배량↑' 마커
        fig.add_trace(go.Scatter(
            x=[dates[b_i]], y=[df["High"].iloc[b_i] * 1.02],
            mode="markers+text",
            text=[f"🔥 {vol_x:.1f}배량↑ 기준봉"],
            textposition="top center",
            marker=dict(symbol="diamond", size=11, color="#d32f2f"),
            name="1.5배량 기준봉",
        ), row=1, col=1)

        # 2) 장대양봉 시가 빨간 점선 (생명선)
        line_lbl = "장대양봉 시가 (붕괴·반등매도선)" if b_status == "broken" else "장대양봉 시가 (빨간점선 지지)"
        fig.add_trace(go.Scatter(
            x=[dates[b_i], dates[-1]],
            y=[b_open, b_open],
            mode="lines",
            name=line_lbl,
            line=dict(color="#d32f2f", width=2.2, dash="dash"),
        ), row=1, col=1)

        # 3) 장대양봉 몸통 50% 중심선
        fig.add_trace(go.Scatter(
            x=[dates[b_i], dates[-1]],
            y=[b_mid, b_mid],
            mode="lines",
            name="기준봉 몸통 50%",
            line=dict(color="rgba(255, 111, 0, 0.75)", width=1.2, dash="dot"),
        ), row=1, col=1)

        # 4) 되돌림 지지 진입 또는 붕괴 반등 매도 마커
        if b_status == "broken":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["High"].iloc[-1] * 1.02],
                mode="markers+text",
                text=["🚨 장대양 붕괴→반등매도"],
                textposition="top center",
                marker=dict(symbol="triangle-down", size=13, color="#b71c1c"),
                name="장대양 붕괴 경고",
            ), row=1, col=1)
        else:
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.975],
                mode="markers+text",
                text=["되돌림 안깨짐→진입!"],
                textposition="bottom center",
                marker=dict(symbol="triangle-up", size=13, color="#2e7d32"),
                name="기준봉 시가 지지 진입",
            ), row=1, col=1)

    # ⑰ 일목 N계산치(절반 익절) & E계산치(나머지 익절) 목표선 시각화
    i_adv = sig.get("ichimoku_adv") or {}
    ne_t = i_adv.get("ne_targets")
    if ne_t is not None:
        c_i = ne_t["idx_c"]
        fig.add_trace(go.Scatter(
            x=[dates[ne_t["idx_a"]], dates[ne_t["idx_b"]], dates[c_i]],
            y=[ne_t["val_a"], ne_t["val_b"], ne_t["val_c"]],
            mode="lines+markers+text",
            text=["A(저점)", "B(첫파동)", "C(반등매수)"],
            textposition=["bottom center", "top center", "bottom center"],
            line=dict(color="#00897b", width=2.0, dash="dot"),
            marker=dict(size=7, color="#00897b"),
            name="일목 ABC 파동",
        ), row=1, col=1)
        for t_val, t_lbl, t_col in [
            (ne_t["n_target"], f"🎯 N계산치 절반익절 ({ne_t['n_target']:,.0f})", "#ef6c00"),
            (ne_t["e_target"], f"🏆 E계산치 나머지익절 ({ne_t['e_target']:,.0f})", "#d84315"),
        ]:
            fig.add_trace(go.Scatter(
                x=[dates[c_i], dates[-1]], y=[t_val, t_val],
                mode="lines", name=t_lbl,
                line=dict(color=t_col, width=1.8, dash="dash"),
            ), row=1, col=1)

    # ⑱ 오더블럭(Order Block) 박스 & FVG(빈칸) 시각화
    ob_meta = sig.get("ob_fvg")
    if ob_meta is not None:
        ob_i = ob_meta["ob_idx"]
        ob_lo = ob_meta["ob_low"]
        ob_hi = ob_meta["ob_high"]
        is_broken_ob = ob_meta.get("status") == "broken_retest"
        box_fill = "rgba(211, 47, 47, 0.16)" if is_broken_ob else "rgba(25, 118, 210, 0.16)"
        box_line = "rgba(211, 47, 47, 0.75)" if is_broken_ob else "rgba(25, 118, 210, 0.75)"
        fig.add_shape(
            type="rect",
            x0=dates[ob_i], x1=dates[-1],
            y0=ob_lo, y1=ob_hi,
            fillcolor=box_fill,
            line=dict(color=box_line, width=1.3),
            row=1, col=1,
        )
        fvg_z = ob_meta.get("fvg_zone")
        if fvg_z is not None:
            fig.add_shape(
                type="rect",
                x0=dates[fvg_z[2]], x1=dates[-1],
                y0=fvg_z[0], y1=fvg_z[1],
                fillcolor="rgba(156, 39, 176, 0.14)",
                line=dict(color="rgba(156, 39, 176, 0.65)", width=1.1, dash="dot"),
                row=1, col=1,
            )

    # ⑲ 쌍바닥 넥라인 / 헤드앤숄더 넥라인 시각화
    cp_meta = sig.get("confirmed_pat") or {}
    if "double_bottom" in cp_meta:
        db = cp_meta["double_bottom"]
        fig.add_trace(go.Scatter(
            x=[dates[db["b1_idx"]], dates[-1]],
            y=[db["neck_val"], db["neck_val"]],
            mode="lines", name="쌍바닥 넥라인(돌파)",
            line=dict(color="#1565c0", width=2.0, dash="dash"),
        ), row=1, col=1)
    if "head_shoulders" in cp_meta:
        hs = cp_meta["head_shoulders"]
        fig.add_trace(go.Scatter(
            x=[dates[hs["ls_idx"]], dates[-1]],
            y=[hs["neckline"], hs["neckline"]],
            mode="lines", name="H&S 넥라인(되돌림 매도)",
            line=dict(color="#c62828", width=2.0, dash="dash"),
        ), row=1, col=1)

    # ⑳ 엔벨로프(20일선 ±10%) 상·하단 밴드 및 하단 반등/이탈 마커 시각화
    env_meta = sig.get("envelope")
    if (env_meta is not None or force_show_envelope) and "ENV_UPPER" in df.columns and "ENV_LOWER" in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df["ENV_UPPER"], mode="lines", name="엔벨로프 상단(+10%)",
            line=dict(color="rgba(230, 81, 0, 0.65)", width=1.3, dash="dot"),
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=dates, y=df["ENV_LOWER"], mode="lines", name="엔벨로프 하단(-10%)",
            line=dict(color="rgba(2, 119, 189, 0.80)", width=1.5, dash="dash"),
        ), row=1, col=1)
        if env_meta is not None and env_meta.get("status") == "lower_rebound":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.965],
                mode="markers+text", text=["엔벨로프 하단반등→20선목표"], textposition="bottom center",
                marker=dict(symbol="triangle-up", size=13, color="#0277bd"),
                name="엔벨로프 하단 반등",
            ), row=1, col=1)
        elif env_meta is not None and env_meta.get("status") == "broken_below":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["High"].iloc[-1] * 1.025],
                mode="markers+text", text=["⛔ 엔벨로프 하단이탈(매수금지)"], textposition="top center",
                marker=dict(symbol="x", size=13, color="#c62828"),
                name="엔벨로프 하단 이탈",
            ), row=1, col=1)

    # ㉑ 클라이맥스 투매 반전 & 망치형 고가 돌파 시각화
    cv_meta = sig.get("climax_vol") or {}
    if "climax" in cv_meta:
        cm_d = cv_meta["climax"]
        c_i = cm_d["c_idx"]
        fig.add_trace(go.Scatter(
            x=[dates[c_i]], y=[cm_d["climax_low"] * 0.965],
            mode="markers+text",
            text=[f"🔥 {cm_d['vol_x']:.1f}배 투매 클라이맥스"],
            textposition="bottom center",
            marker=dict(symbol="diamond", size=12, color="#d84315"),
            name="투매 클라이맥스",
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=[dates[c_i], dates[-1]],
            y=[cm_d["selloff_start_hi"], cm_d["selloff_start_hi"]],
            mode="lines",
            name="투매 시작가(1차 익절)",
            line=dict(color="#ef6c00", width=1.8, dash="dash"),
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=[dates[c_i], dates[-1]],
            y=[cm_d["climax_low"], cm_d["climax_low"]],
            mode="lines",
            name="클라이맥스 저가(손절)",
            line=dict(color="#c62828", width=1.6, dash="dot"),
        ), row=1, col=1)
    if "hammer" in cv_meta:
        hm_d = cv_meta["hammer"]
        h_i = hm_d["h_idx"]
        fig.add_trace(go.Scatter(
            x=[dates[h_i]], y=[hm_d["hammer_low"] * 0.965],
            mode="markers+text",
            text=["🔨 망치형(1.5배량)"],
            textposition="bottom center",
            marker=dict(symbol="triangle-up", size=12, color="#2e7d32"),
            name="망치형 캔들",
        ), row=1, col=1)

    # ㉒ 볼린저 밴드(20, 2σ) 오버레이
    bb_meta = sig.get("bollinger")
    if (bb_meta is not None or force_show_bollinger) and "BB_UPPER" in df.columns and "BB_LOWER" in df.columns:
        fig.add_trace(go.Scatter(
            x=dates, y=df["BB_UPPER"], mode="lines", name="볼린저 상단(20,2)",
            line=dict(color="rgba(123, 31, 162, 0.70)", width=1.4, dash="dashdot"),
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=dates, y=df["BB_LOWER"], mode="lines", name="볼린저 하단(20,2)",
            line=dict(color="rgba(0, 131, 143, 0.78)", width=1.4, dash="dashdot"),
            fill="tonexty", fillcolor="rgba(123, 31, 162, 0.05)",
        ), row=1, col=1)
        if bb_meta is not None:
            bb_st = bb_meta.get("status")
            if bb_st == "squeeze_breakout":
                fig.add_trace(go.Scatter(
                    x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.965],
                    mode="markers+text", text=["BB 스퀴즈 돌파"], textposition="bottom center",
                    marker=dict(symbol="triangle-up", size=13, color="#6a1b9a"),
                    name="BB 스퀴즈 돌파",
                ), row=1, col=1)
            elif bb_st == "lower_rebound":
                fig.add_trace(go.Scatter(
                    x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.965],
                    mode="markers+text", text=["BB 하단반등→중심선"], textposition="bottom center",
                    marker=dict(symbol="triangle-up", size=13, color="#00838f"),
                    name="BB 하단 반등",
                ), row=1, col=1)
            elif bb_st == "band_walk_below":
                fig.add_trace(go.Scatter(
                    x=[dates[-1]], y=[df["High"].iloc[-1] * 1.025],
                    mode="markers+text", text=["⛔ BB 하단이탈(매수금지)"], textposition="top center",
                    marker=dict(symbol="x", size=13, color="#c62828"),
                    name="BB 하단 이탈",
                ), row=1, col=1)

    # ㉓ 수평 박스권 돌파 & 전고점 돌파·안착 오버레이
    bh_meta = sig.get("box_high_brk") or {}
    if "box" in bh_meta:
        bx = bh_meta["box"]
        bs_i = bx["start_idx"]
        fig.add_shape(
            type="rect",
            x0=dates[bs_i], x1=dates[-1],
            y0=bx["box_lo"], y1=bx["box_hi"],
            fillcolor="rgba(33, 150, 243, 0.10)",
            line=dict(color="rgba(25, 118, 210, 0.70)", width=1.4, dash="dash"),
            row=1, col=1,
        )
        fig.add_trace(go.Scatter(
            x=[dates[bs_i], dates[-1]], y=[bx["box_hi"], bx["box_hi"]],
            mode="lines", name="박스 상단(돌파선)",
            line=dict(color="#1565c0", width=1.8, dash="solid"),
        ), row=1, col=1)
    if "prev_high" in bh_meta:
        ph = bh_meta["prev_high"]
        fig.add_trace(go.Scatter(
            x=[dates[ph["ph_idx"]], dates[-1]], y=[ph["level"], ph["level"]],
            mode="lines", name="전고점 돌파·안착선",
            line=dict(color="#2e7d32", width=1.9, dash="dashdot"),
        ), row=1, col=1)

    # ㉔ 저항→지지 전환(S/R Flip) 수평선 & 확인 마커
    sr_meta = sig.get("sr_ma20") or {}
    if "sr_flip" in sr_meta:
        srf = sr_meta["sr_flip"]
        fig.add_trace(go.Scatter(
            x=[dates[srf["res_idx"]], dates[-1]], y=[srf["level"], srf["level"]],
            mode="lines", name="저항→지지 전환선(S/R Flip)",
            line=dict(color="#00897b", width=2.0, dash="dash"),
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.96],
            mode="markers+text", text=["S/R 지지확인"], textposition="bottom center",
            marker=dict(symbol="triangle-up", size=12, color="#00897b"),
            name="S/R 지지 확인",
        ), row=1, col=1)

    # ⑯ Day 1–8 캔들 · 이동평균선 4원칙 신호 마커 (🟢 매수! / 🔴 매도! / ⛔ 매수 금지! / 🛡️ 매도 금지!)
    cm_vis = sig.get("candle_ma")
    if cm_vis is not None and cm_vis.get("category") in ("BUY", "SELL", "NO_BUY", "NO_SELL"):
        cm_cat = cm_vis["category"]
        cm_lbl = cm_vis.get("marker_label", "")
        if cm_cat == "BUY":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.955],
                mode="markers+text", text=[cm_lbl], textposition="bottom center",
                marker=dict(symbol="triangle-up", size=14, color="#1b5e20"),
                name="🟢 캔들·이평 매수!",
            ), row=1, col=1)
        elif cm_cat == "NO_SELL":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["Low"].iloc[-1] * 0.96],
                mode="markers+text", text=[cm_lbl], textposition="bottom center",
                marker=dict(symbol="diamond", size=13, color="#0277bd"),
                name="🛡️ 매도 금지! (눌림목 보유)",
            ), row=1, col=1)
        elif cm_cat == "SELL":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["High"].iloc[-1] * 1.035],
                mode="markers+text", text=[cm_lbl], textposition="top center",
                marker=dict(symbol="triangle-down", size=14, color="#c62828"),
                name="🔴 캔들·이평 매도!",
            ), row=1, col=1)
        elif cm_cat == "NO_BUY":
            fig.add_trace(go.Scatter(
                x=[dates[-1]], y=[df["High"].iloc[-1] * 1.035],
                mode="markers+text", text=[cm_lbl], textposition="top center",
                marker=dict(symbol="x", size=13, color="#ad1457"),
                name="⛔ 매수 금지! (역배열 반등)",
            ), row=1, col=1)

    # 💼 토스증권 내 보유종목 평단선 · 핵심 지지선 · 손절/관망선 · 목표 익절선 오버레이
    if holding_info is not None:
        h_avg = float(holding_info.get("avg_price", 0.0))
        h_sup1 = float(holding_info.get("sup1", 0.0))
        h_stop = float(holding_info.get("stop", 0.0))
        h_tp1 = float(holding_info.get("tp1", 0.0))
        h_tp2 = float(holding_info.get("tp2", 0.0))
        is_kr_h = bool(holding_info.get("is_kr", True))
        fmt_h = ",.0f" if is_kr_h else ",.2f"

        def _fmt_price(v: float) -> str:
            return f"{v:{fmt_h}}원" if is_kr_h else f"${v:{fmt_h}}"

        if h_avg > 0:
            fig.add_hline(
                y=h_avg, line_dash="dot", line_color="#6a1b9a", line_width=2.3,
                annotation_text=f"💜 내 보유평단 ({_fmt_price(h_avg)})",
                annotation_position="top left",
                annotation_font=dict(color="#6a1b9a", size=11),
                row=1, col=1,
            )
        if h_sup1 > 0:
            fig.add_hline(
                y=h_sup1, line_dash="dash", line_color="#2e7d32", line_width=1.8,
                annotation_text=f"🟢 1차 지지선 ({_fmt_price(h_sup1)})",
                annotation_position="bottom left",
                annotation_font=dict(color="#2e7d32", size=10),
                row=1, col=1,
            )
        if h_stop > 0:
            fig.add_hline(
                y=h_stop, line_dash="solid", line_color="#d32f2f", line_width=1.6,
                annotation_text=f"🔴 손절·관망선 ({_fmt_price(h_stop)})",
                annotation_position="bottom right",
                annotation_font=dict(color="#d32f2f", size=10),
                row=1, col=1,
            )
        if h_tp1 > 0:
            fig.add_hline(
                y=h_tp1, line_dash="dashdot", line_color="#ef6c00", line_width=1.8,
                annotation_text=f"🎯 1차 익절선 ({_fmt_price(h_tp1)})",
                annotation_position="top right",
                annotation_font=dict(color="#ef6c00", size=10),
                row=1, col=1,
            )
        if h_tp2 > 0 and abs(h_tp2 - h_tp1) / max(h_tp1, 1e-6) > 0.02:
            fig.add_hline(
                y=h_tp2, line_dash="solid", line_color="#111111", line_width=1.8,
                annotation_text=f"🏆 2차 익절선 ({_fmt_price(h_tp2)})",
                annotation_position="top right",
                annotation_font=dict(color="#111111", size=10),
                row=1, col=1,
            )

    vol_colors = ["#ef5350" if c >= o else "#1976d2" for o, c in zip(df["Open"], df["Close"])]
    fig.add_trace(go.Bar(x=dates, y=df["Volume"], name="거래량", marker_color=vol_colors, opacity=0.75), row=2, col=1)

    fig.add_trace(go.Scatter(x=dates, y=df["RSI14"], mode="lines", name="RSI(14)", line=dict(color="#7b1fa2", width=1.5)), row=3, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="red", line_width=0.8, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="blue", line_width=0.8, row=3, col=1)

    fig.update_layout(
        title=f"{name} ({ticker}) — {sig['type']}",
        xaxis_rangeslider_visible=False,
        height=640,
        margin=dict(l=15, r=15, t=48, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
    )
    fig.update_yaxes(title_text="가격", row=1, col=1)
    fig.update_yaxes(title_text="거래량", row=2, col=1)
    fig.update_yaxes(title_text="RSI", range=[0, 100], row=3, col=1)
    return fig


# ---------------------------------------------------------
# 사이드바 설정 UI (1단계 고속 압축 + 2단계 정밀 분석)
# ---------------------------------------------------------
with st.sidebar:
    with st.expander("🏦 토스증권 Open API 계좌 연동", expanded=True):
        default_cid = os.getenv("TOSS_CLIENT_ID", "")
        default_csec = os.getenv("TOSS_CLIENT_SECRET", "")
        toss_client_id = st.text_input("Client ID", value=default_cid, placeholder="토스증권 WTS 발급 Client ID")
        toss_client_secret = st.text_input("Client Secret", value=default_csec, type="password", placeholder="Client Secret 입력")

        t_col1, t_col2 = st.columns(2)
        sync_toss_btn = t_col1.button("🔌 API 동기화", use_container_width=True, help="OAuth2 토큰 발급 후 토스증권 보유종목·평단·지지/익절선 자동 조회")
        demo_toss_btn = t_col2.button("📋 샘플 연동", use_container_width=True, help="삼현·칩스앤미디어·리게티 보유 데이터로 즉시 화면 테스트")

        force_new_token = st.checkbox(
            "토큰 강제 재발급",
            value=False,
            help="체크 해제 시 24시간 유효한 기존 토큰을 재사용하여 단일 세션을 안전하게 유지합니다.",
        )

        if sync_toss_btn:
            with st.spinner("토스증권 Open API 인증 및 보유 잔고 조회 중..."):
                tok, tok_msg = get_toss_access_token(toss_client_id, toss_client_secret, force_refresh=force_new_token)
                if not tok:
                    st.error(tok_msg)
                else:
                    accs, acc_msg = fetch_toss_accounts(tok)
                    if not accs:
                        st.error(acc_msg)
                    else:
                        st.session_state["toss_accounts"] = accs
                        sel_seq = accs[0]["accountSeq"]
                        st.session_state["toss_selected_account_seq"] = int(sel_seq)
                        h_list, c_info, p_msg = fetch_toss_portfolio(tok, sel_seq)
                        if not h_list:
                            st.warning(p_msg)
                        else:
                            st.session_state["toss_holdings_raw"] = h_list
                            st.session_state["toss_cash_info"] = c_info
                            st.session_state["toss_sync_status"] = f"✅ {tok_msg} · {p_msg}"
                            st.session_state.pop("toss_analyzed_cache", None)

        if demo_toss_btn:
            d_list, d_cash = get_sample_toss_holdings()
            st.session_state["toss_holdings_raw"] = d_list
            st.session_state["toss_cash_info"] = d_cash
            st.session_state["toss_sync_status"] = "📋 내 보유종목 샘플(삼현 · 칩스앤미디어 · 리게티) 연동 완료"
            st.session_state.pop("toss_analyzed_cache", None)

        if "toss_accounts" in st.session_state and len(st.session_state["toss_accounts"]) > 1:
            acc_opts = st.session_state["toss_accounts"]
            chosen_acc = st.selectbox("연동 계좌 선택", acc_opts, format_func=lambda a: a["label"])
            st.session_state["toss_selected_account_seq"] = int(chosen_acc["accountSeq"])
            if st.button("선택 계좌 잔고 새로고침", use_container_width=True):
                tok_cached = _load_cached_toss_token(toss_client_id)
                if tok_cached:
                    h_list, c_info, p_msg = fetch_toss_portfolio(tok_cached, chosen_acc["accountSeq"])
                    if h_list:
                        st.session_state["toss_holdings_raw"] = h_list
                        st.session_state["toss_cash_info"] = c_info
                        st.session_state["toss_sync_status"] = f"✅ {p_msg}"
                        st.session_state.pop("toss_analyzed_cache", None)

        if "toss_sync_status" in st.session_state:
            st.caption(st.session_state["toss_sync_status"])
            if st.button("연동 해제", use_container_width=True):
                for k in ["toss_holdings_raw", "toss_cash_info", "toss_sync_status", "toss_analyzed_cache"]:
                    st.session_state.pop(k, None)
                st.rerun()

    st.divider()
    with st.expander("🛡️ 반자동 매매 안전장치 (국내 · 일일 10만 원)", expanded=True):
        _j_state = _load_order_journal()
        kill_switch_on = st.toggle(
            "🚨 비상 정지 (Kill Switch)",
            value=bool(_j_state.get("kill_switch", False)),
            help="활성화 시 모든 가상·실계좌 주문 버튼이 즉시 잠깁니다.",
        )
        if kill_switch_on != bool(_j_state.get("kill_switch", False)):
            _j_state["kill_switch"] = kill_switch_on
            _save_order_journal(_j_state)

        dry_run_mode = st.checkbox(
            "🧪 가상매매 모드 (DRY-RUN · 기본 ON)",
            value=True,
            help="토스 Open API 공식 문서상 모의투자 서버 안내가 없으므로 기본값은 가상 기록(DRY-RUN)입니다.",
        )
        confirm_live_chk = False
        if not dry_run_mode:
            st.warning("⚠️ **실계좌 주문 모드입니다.** 실제 체결 및 수수료·세금이 발생합니다.")
            confirm_live_chk = st.checkbox("실계좌(LIVE) 주문 전송을 확인합니다", value=False)

        daily_buy_limit_krw = st.number_input(
            "일일 최대 매수 한도 (원)",
            min_value=10000,
            max_value=5000000,
            value=DEFAULT_DAILY_BUY_LIMIT_KRW,
            step=10000,
            help="기본값 100,000원 (국내주식 전용 · KST 일자 기준 자동 리셋)",
        )
        single_buy_limit_krw = st.number_input(
            "1회 최대 매수 한도 (원)",
            min_value=10000,
            max_value=int(daily_buy_limit_krw),
            value=min(DEFAULT_SINGLE_BUY_LIMIT_KRW, int(daily_buy_limit_krw)),
            step=10000,
        )
        apply_limit_to_sell = st.checkbox(
            "매도 주문에도 일일 금액 한도 동일 적용",
            value=False,
            help="해제 시 기존 보유물량 손절·OCO 익절 매도는 보유 수량 범위 내에서 허용됩니다(매수는 항상 10만 원 상한).",
        )
        max_daily_orders = st.slider("일일 최대 주문 횟수 (어뷰징 방지)", 1, 20, DEFAULT_DAILY_MAX_ORDERS, 1)
        order_cooldown_sec = st.slider("동일 종목 주문 쿨다운 (초)", 0, 300, DEFAULT_ORDER_COOLDOWN_SEC, 10)

        _active_mode = "DRY_RUN" if dry_run_mode else "LIVE"
        _u = compute_daily_usage(mode=_active_mode)
        _ratio = min(1.0, _u["buy_krw"] / max(1, int(daily_buy_limit_krw)))
        st.progress(_ratio, text=f"[{_active_mode}] 금일 매수 {_u['buy_krw']:,} / {int(daily_buy_limit_krw):,}원")
        if dry_run_mode:
            if st.button("🧹 오늘 DRY-RUN 로그 초기화", use_container_width=True):
                removed_cnt = clear_dry_run_logs_today()
                st.caption(f"가상 주문 로그 {removed_cnt}건 삭제됨")
                st.rerun()

    safety_cfg = {
        "dry_run": dry_run_mode,
        "confirm_live": confirm_live_chk,
        "kill_switch": kill_switch_on,
        "daily_buy_limit_krw": int(daily_buy_limit_krw),
        "single_buy_limit_krw": int(single_buy_limit_krw),
        "apply_limit_to_sell": apply_limit_to_sell,
        "max_daily_orders": int(max_daily_orders),
        "cooldown_sec": int(order_cooldown_sec),
    }

    st.divider()
    st.header("⚙️ 검색 설정")
    market_choice = st.radio(
        "🌐 검색 대상",
        ["코스피", "코스닥", "해외"],
        index=0,
        horizontal=True,
    )

    stage1_n = 200
    stage1_criterion = "거래대금 상위 (시장 주도주 · 추천)"
    exclude_noise = True
    min_amount_eok = 10.0

    OVERSEAS_CORE_TICKERS = {**DEFAULT_US_TICKERS, **US_2027_LEADERS_TICKERS, **A16Z_2027_US_ADDONS}

    if market_choice in ("코스피", "코스닥"):
        st.markdown(f"##### ⚡ {market_choice} 1차 고속 압축 설정")
        stage1_criterion = st.selectbox(
            "1차 압축 기준",
            [
                "거래대금 상위 (시장 주도주 · 추천)",
                "거래량 회전율 급증 (세력 수급 · 매집봉)",
                "상승 탄력 + 거래대금 (돌파 · 추세 추종)",
                "낙폭 과대 + 거래대금 (강하향 과매도 · 쌍바닥)",
                "시가총액 상위 (대형 · 우량주)",
            ],
        )
        stage1_n = st.slider("1차 압축 종목 수 (2차 정밀 분석 대상)", 50, 300, 200, step=25)
        min_amount_eok = st.number_input("최소 거래대금 기준 (억 원)", min_value=0.0, max_value=500.0, value=10.0, step=5.0)
        exclude_noise = st.checkbox("스팩(SPAC)·우선주·동전주(1,000원 미만) 제외", value=True)
        if not HAS_FDR:
            st.warning(f"FinanceDataReader 미설치로 {market_choice} 핵심 종목군으로 대체됩니다.")
    else:
        st.caption(f"🇺🇸 **해외 핵심 주도주 {len(OVERSEAS_CORE_TICKERS)}종목** (빅테크 · AI반도체 · 양자 · 전력 · 로봇 · 헬스 · **a16z 2027 EDA/결제/보안/신약/게임**) 정밀 분석")

    st.divider()
    st.markdown("##### 📐 2차 차트 이론 정밀 설정")
    tf_label = st.radio(
        "⏱️ 캔들 주기 (일봉 · 60/15/5분봉 스캔)",
        ["일봉 (1d · 스윙/중장기)", "60분봉 (60m · 중단기 파동)", "15분봉 (15m · 당일·단기 파동)", "5분봉 (5m · 장초반 9:30 기준봉)"],
        index=0,
        horizontal=False,
    )
    interval_code = {
        "일봉 (1d · 스윙/중장기)": "1d",
        "60분봉 (60m · 중단기 파동)": "60m",
        "15분봉 (15m · 당일·단기 파동)": "15m",
        "5분봉 (5m · 장초반 9:30 기준봉)": "5m",
    }[tf_label]
    is_intraday_mode = interval_code in ("5m", "15m", "60m")

    if is_intraday_mode:
        bar_cnt_label = st.radio(
            "분봉 분석 캔들 수",
            ["최근 120봉", "최근 240봉", "최근 360봉"],
            index=1,
            horizontal=True,
        )
        period_days = {"최근 120봉": 120, "최근 240봉": 240, "최근 360봉": 360}[bar_cnt_label]
        st.caption("※ 분봉 모드에서는 1.5배량 장대양봉 기준봉(⑮)과 ⑧·⑫·⑭ 중복 우선순위 등급이 분봉 기준으로 실시간 계산됩니다.")
    else:
        period_label = st.radio(
            "추세 기간 (14장 스윙/장투 호흡)",
            ["소추세 (60거래일)", "중추세 (120거래일)", "대추세 (240거래일)"],
            index=1,
        )
        period_days = {"소추세 (60거래일)": 60, "중추세 (120거래일)": 120, "대추세 (240거래일)": 240}[period_label]

    vol_mult = st.slider("돌파 최소 거래량 배수 (20일 평균 대비)", 1.1, 3.0, 1.5, 0.1)
    near_pct = st.slider("추세 하단 근접 허용치 (%)", 1.5, 8.0, 4.0, 0.5) / 100.0
    ma20_max_gap = st.slider("20일선 돌파 시 최대 이격도 (%)", 2.0, 15.0, 8.0, 0.5) / 100.0
    strict_elliott_w4 = st.checkbox(
        "엘리어트 4파 엄격 기준 (저점 > 1파 고점)",
        value=True,
        help="해제 시 완화 모드(종가 ≥ 1파 고점 유지)로 전환합니다. 원전 기준은 저점이 1파 고점을 침범하지 않아야 유효합니다.",
        key="chk_strict_elliott_w4",
    )

    st.divider()
    st.markdown("##### 🏦 재무 건전성 자동 필터 (yfinance)")
    enable_fund_filter = st.checkbox(
        "ROE · 부채비율 자동 필터 적용",
        value=True,
        help="체크 시 설정한 최소 ROE 이상 및 최대 부채비율 이하 종목만 필터링합니다. 스캔 후에도 실시간 조절이 가능합니다.",
    )
    min_roe = st.slider("최소 ROE (% 이상)", -10.0, 40.0, 10.0, 1.0)
    max_de = st.slider("최대 부채비율 (% 이하)", 20.0, 300.0, 120.0, 10.0)
    allow_missing_fund = st.checkbox(
        "재무 데이터 미제공 종목 포함",
        value=True,
        help="일부 코스닥 중소형주는 yfinance에 재무 데이터가 누락될 수 있습니다. 해제 시 ROE·부채비율이 모두 확인된 우량주만 남깁니다.",
    )

    st.divider()
    st.subheader("💰 13장 분할 매수 계산기")
    total_seed = st.number_input("총 투자 시드 (만 원)", min_value=10, max_value=100000, value=100, step=10)
    split_mode = st.radio("분할 비중 (13장)", ["1 : 1 : 2 (표준)", "1 : 2 : 3 (방어적)"], horizontal=True)

    run_btn = st.button("🚀 1차 압축 → 2차 정밀 스캔 실행", type="primary", use_container_width=True)


# ---------------------------------------------------------
# 2단계 파이프라인 스캔 실행 (1초 1차 압축 -> 2차 병렬 정밀 분석)
# ---------------------------------------------------------
if run_btn:
    meta_dict = {}
    stage1_summary = ""

    if market_choice in ("코스피", "코스닥"):
        t0 = time.perf_counter()
        scope = "KOSPI" if market_choice == "코스피" else "KOSDAQ"
        suffix = ".KS" if scope == "KOSPI" else ".KQ"
        with st.spinner(f"⚡ 1단계: {market_choice}({scope}) 시세 스냅샷 로딩 및 {stage1_n}개 고속 압축 중..."):
            df_krx = load_krx_market_snapshot(scope)
            target_dict, meta_dict, s1_stats = filter_stage1_krx(
                df_krx,
                criterion=stage1_criterion,
                target_n=stage1_n,
                exclude_noise=exclude_noise,
                min_amount_eok=min_amount_eok,
            )
        elapsed_s1 = time.perf_counter() - t0

        if not target_dict:
            all_kr_presets = {**DEFAULT_KR_TICKERS}
            for _sec_meta in PROMISING_SECTORS.values():
                for _k, _v in _sec_meta["tickers"].items():
                    if _v.endswith((".KS", ".KQ")):
                        all_kr_presets[_k] = _v
            target_dict = {k: v for k, v in all_kr_presets.items() if v.endswith(suffix)}
            st.warning(f"{market_choice} 전 종목 스냅샷 응답 지연으로 {market_choice} 핵심 {len(target_dict)}종목으로 대체 스캔합니다.")
        else:
            stage1_summary = (
                f"⚡ **[{market_choice}] 1단계 고속 압축 완료 ({elapsed_s1:.2f}초):** "
                f"전체 **{s1_stats['total']:,}종목** → 노이즈 제외 **{s1_stats['clean']:,}종목** → "
                f"**[{stage1_criterion}] 기준 상위 {s1_stats['selected']}종목** 압축 완료! (2단계 정밀 분석 진행)"
            )
            st.info(stage1_summary)
    else:
        target_dict = dict(OVERSEAS_CORE_TICKERS)
        stage1_summary = f"🇺🇸 **[해외] 글로벌 핵심 주도주 {len(target_dict)}종목 (빅테크 · AI반도체 · 양자 · 전력 · 로봇 · 헬스 · a16z 2027 확장) 정밀 분석**"
        st.info(stage1_summary)

    results = []
    data_store = {}
    warn_store = {}

    progress_bar = st.progress(0, text=f"🔍 2단계: 압축된 {len(target_dict)}종목 [{interval_code}] 차트 이론 정밀 분석 중...")
    total = len(target_dict)
    completed = 0

    def process_one(item):
        name, ticker = item
        df = fetch_ohlcv(ticker, days=period_days, interval=interval_code)
        if df.empty:
            return name, ticker, df, [], [], {}
        sigs, warns = analyze_stock_v25(
            df, vol_mult=vol_mult, near_pct=near_pct, ma20_max_gap=ma20_max_gap,
            is_intraday=is_intraday_mode, strict_elliott_w4=strict_elliott_w4,
        )
        fund = fetch_fundamental_metrics(ticker) if sigs else {}
        return name, ticker, df, sigs, warns, fund

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(process_one, it) for it in target_dict.items()]
        for fut in as_completed(futures):
            completed += 1
            name, ticker, df, sigs, warns, fund = fut.result()
            if completed % 5 == 0 or completed == total:
                progress_bar.progress(completed / max(1, total), text=f"🔍 2단계 차트 + 3단계 재무 분석 ({completed}/{total}): {name}")
            if not df.empty:
                if warns:
                    warn_store[ticker] = warns
                if sigs:
                    data_store[ticker] = df
                    m_info = meta_dict.get(ticker, {})
                    sig_count = len(sigs)
                    sigs_sorted = sorted(sigs, key=lambda x: x["score"], reverse=True)
                    combined_types = " + ".join([s["type"] for s in sigs_sorted])
                    prio_grade, prio_score, prio_note = evaluate_combo_priority([s["type"] for s in sigs_sorted], warns)
                    cm_badge_str = (sigs_sorted[0].get("candle_ma") or {}).get("primary_badge", "⚪ 중립 (추세 관찰)")

                    roe_val = fund.get("roe_pct")
                    de_val = fund.get("de_pct")
                    opm_val = fund.get("opm_pct")

                    for s in sigs_sorted:
                        plan = s["plan"]
                        rr1, rr, rr_badge = compute_plan_rr(plan)
                        sec_tag = TICKER_TO_SECTOR_LABEL.get(ticker, "일반/기타")
                        row_item = {
                            "소속 섹터": sec_tag,
                            "종목명": name,
                            "티커": ticker,
                            "캔들·이평 신호": cm_badge_str,
                            "우선순위 등급": prio_grade,
                            "우선순위_점수": prio_score,
                            "우선순위 전략": prio_note,
                            "중복 수": sig_count,
                            "포착 조건": s["type"],
                            "동시 포착 조건": combined_types,
                            "현재가": round(float(df["Close"].iloc[-1]), 2),
                            "등락률(%)": m_info.get("chg_pct", round(((df["Close"].iloc[-1] / df["Close"].iloc[-2]) - 1) * 100, 2)),
                            "거래대금(억)": m_info.get("amount_eok", round((df["Close"].iloc[-1] * df["Volume"].iloc[-1]) / 1e8, 1)),
                            "ROE(%)": roe_val,
                            "부채비율(%)": de_val,
                            "영업이익률(%)": opm_val,
                            "RSI(14)": round(float(df["RSI14"].iloc[-1]), 1) if not np.isnan(df["RSI14"].iloc[-1]) else 50.0,
                            "손익비_T1_수치": rr1,
                            "T1 손익비": f"1 : {rr1:.2f}",
                            "손익비_수치": rr,
                            "예상 손익비": f"1 : {rr:.2f}",
                            "손익비 등급": rr_badge,
                            "적합도": s["score"],
                            "해석 요약": s["reason"],
                            "_sig": s,
                            "_all_sigs": sigs_sorted,
                            "_fund": fund,
                        }
                        results.append(row_item)

    progress_bar.empty()
    st.session_state["scan_results_v25"] = results
    st.session_state["data_store_v25"] = data_store
    st.session_state["warn_store_v25"] = warn_store
    st.session_state["stage1_summary_v25"] = stage1_summary


# ---------------------------------------------------------
# 상단 전용 보드: 토스증권 연동 내 보유종목 실시간 평단 · 손익률 · 지지선 · 익절선 자동 진단
# ---------------------------------------------------------
HOLDINGS_LEVEL_MAP = {}
if "toss_holdings_raw" in st.session_state and st.session_state["toss_holdings_raw"]:
    raw_holdings = st.session_state["toss_holdings_raw"]
    cash_info = st.session_state.get("toss_cash_info", {"krw_cash": 0.0, "usd_cash": 0.0})

    if "toss_analyzed_cache" not in st.session_state:
        analyzed_rows = []
        analyzed_dfs = {}
        with st.spinner("📊 토스증권 보유종목의 실시간 차트 · 지지선 · 익절선 계산 중..."):
            for h in raw_holdings:
                tkr = h["ticker"]
                df_h = fetch_ohlcv(tkr, days=period_days, interval=interval_code)
                if not df_h.empty:
                    cur_p = round(float(df_h["Close"].iloc[-1]), 2)
                    sigs_h, warns_h = analyze_stock_v25(
                        df_h, vol_mult=vol_mult, near_pct=near_pct, ma20_max_gap=ma20_max_gap,
                        is_intraday=is_intraday_mode, strict_elliott_w4=strict_elliott_w4,
                    )
                    cm_h = detect_candle_and_ma_signals(df_h, vol_mult=vol_mult)
                    lvl_info = compute_holding_support_target(df_h, avg_price=h["avg_price"], sigs=sigs_h)
                    lvl_info["cm_badge"] = cm_h["primary_badge"]
                    lvl_info["cm_meta"] = cm_h
                    analyzed_dfs[tkr] = (df_h, sigs_h, warns_h)
                else:
                    cur_p = h["api_cur_price"] if h["api_cur_price"] > 0 else h["avg_price"]
                    lvl_info = {
                        "sup1": round(cur_p * 0.94, 2),
                        "sup2": round(cur_p * 0.89, 2),
                        "stop": round(cur_p * 0.87, 2),
                        "tp1": round(cur_p * 1.10, 2),
                        "tp2": round(cur_p * 1.22, 2),
                        "sig_label": "시세 데이터 대기", "cm_badge": "⚪ 대기", "cm_meta": None,
                        "action_badge": "⚪ 데이터 확인 중",
                        "top_sig": None,
                    }

                qty = h["qty"]
                avg_p = h["avg_price"]
                pnl_amt = (cur_p - avg_p) * qty
                pnl_pct = ((cur_p / avg_p) - 1.0) * 100.0 if avg_p > 0 else 0.0
                to_tp1_pct = ((lvl_info["tp1"] / cur_p) - 1.0) * 100.0 if cur_p > 0 else 0.0
                to_sup1_pct = ((lvl_info["sup1"] / cur_p) - 1.0) * 100.0 if cur_p > 0 else 0.0

                row_rec = {
                    "종목명": h["name"],
                    "티커": tkr,
                    "통화": h["currency"],
                    "is_kr": h["is_kr"],
                    "보유수량": qty,
                    "avg_price": avg_p,
                    "cur_price": cur_p,
                    "평균매수가": f"{avg_p:,.0f}원" if h["is_kr"] else f"${avg_p:,.2f}",
                    "현재가": f"{cur_p:,.0f}원" if h["is_kr"] else f"${cur_p:,.2f}",
                    "수익률(%)": round(pnl_pct, 2),
                    "평가손익": f"{pnl_amt:+,.0f}원" if h["is_kr"] else f"${pnl_amt:+,.2f}",
                    "1차 핵심지지": f"{lvl_info['sup1']:,.0f}원 ({to_sup1_pct:+.1f}%)" if h["is_kr"] else f"${lvl_info['sup1']:,.2f} ({to_sup1_pct:+.1f}%)",
                    "2차 분할지지": f"{lvl_info['sup2']:,.0f}원" if h["is_kr"] else f"${lvl_info['sup2']:,.2f}",
                    "손절·관망선": f"{lvl_info['stop']:,.0f}원" if h["is_kr"] else f"${lvl_info['stop']:,.2f}",
                    "1차 목표익절": f"{lvl_info['tp1']:,.0f}원 ({to_tp1_pct:+.1f}%)" if h["is_kr"] else f"${lvl_info['tp1']:,.2f} ({to_tp1_pct:+.1f}%)",
                    "2차 목표익절": f"{lvl_info['tp2']:,.0f}원" if h["is_kr"] else f"${lvl_info['tp2']:,.2f}",
                    "캔들·이평 신호": lvl_info.get("cm_badge", "⚪ 중립"), "포착 차트신호": lvl_info["sig_label"],
                    "대응 상태": ("🚨 장대양 붕괴→반등매도" if any("장대양 붕괴" in w for w in warns_h) else lvl_info["action_badge"]),
                    "sup1": lvl_info["sup1"],
                    "sup2": lvl_info["sup2"],
                    "stop": lvl_info["stop"],
                    "tp1": lvl_info["tp1"],
                    "tp2": lvl_info["tp2"],
                }
                analyzed_rows.append(row_rec)
        st.session_state["toss_analyzed_cache"] = {
            "rows": analyzed_rows,
            "dfs": analyzed_dfs,
        }

    cache_obj = st.session_state["toss_analyzed_cache"]
    h_rows = cache_obj["rows"]
    h_dfs = cache_obj["dfs"]
    for hr in h_rows:
        HOLDINGS_LEVEL_MAP[hr["티커"]] = hr

    with st.expander("💼 토스증권 내 보유종목 실시간 포트폴리오 & 지지·익절선 자동 진단", expanded=True):
        kr_eval = sum(r["cur_price"] * r["보유수량"] for r in h_rows if r["is_kr"])
        kr_cost = sum(r["avg_price"] * r["보유수량"] for r in h_rows if r["is_kr"])
        us_eval = sum(r["cur_price"] * r["보유수량"] for r in h_rows if not r["is_kr"])
        us_cost = sum(r["avg_price"] * r["보유수량"] for r in h_rows if not r["is_kr"])

        m1, m2, m3, m4 = st.columns(4)
        m1.metric(
            "국내주식 평가금액",
            f"{kr_eval:,.0f}원",
            f"{kr_eval - kr_cost:+,.0f}원 ({((kr_eval/kr_cost)-1)*100:+.2f}%)" if kr_cost > 0 else "보유 없음",
        )
        m2.metric(
            "미국주식 평가금액",
            f"${us_eval:,.2f}",
            f"${us_eval - us_cost:+,.2f} ({((us_eval/us_cost)-1)*100:+.2f}%)" if us_cost > 0 else "보유 없음",
        )
        m3.metric("원화 주문가능(예수금)", f"{cash_info.get('krw_cash', 0.0):,.0f}원")
        m4.metric("달러 주문가능(예수금)", f"${cash_info.get('usd_cash', 0.0):,.2f}")

        h_df_view = pd.DataFrame(h_rows)
        h_cols = [
            "종목명", "티커", "보유수량", "평균매수가", "현재가", "수익률(%)", "평가손익",
            "1차 핵심지지", "손절·관망선", "1차 목표익절", "2차 목표익절", "캔들·이평 신호", "포착 차트신호", "대응 상태"
        ]
        st.dataframe(h_df_view[h_cols], use_container_width=True, hide_index=True)

        sel_h_label = st.selectbox(
            "📈 보유종목 차트 (내 평단선 · 지지선 · 손절/관망선 · 목표 익절선 오버레이) 선택",
            [f"{r['종목명']} ({r['티커']}) — 수익률 {r['수익률(%)']:+.2f}% | {r['대응 상태']}" for r in h_rows],
            key="toss_holding_chart_sel",
        )
        sel_h_idx = [f"{r['종목명']} ({r['티커']}) — 수익률 {r['수익률(%)']:+.2f}% | {r['대응 상태']}" for r in h_rows].index(sel_h_label)
        sel_h_row = h_rows[sel_h_idx]
        sel_h_tkr = sel_h_row["티커"]

        if sel_h_tkr in h_dfs:
            df_h_plot, sigs_h_plot, warns_h_plot = h_dfs[sel_h_tkr]
            for wh in warns_h_plot:
                st.warning(wh)
            base_sig_h = (
                sorted(sigs_h_plot, key=lambda x: x["score"], reverse=True)[0]
                if sigs_h_plot
                else {
                    "type": "보유종목 지지·익절선 추적",
                    "score": 80.0,
                    "reason": "보유 평단 대비 지지·익절 기준선 표시",
                    "channel": None,
                    "upper_line": None,
                    "lower_line": None,
                    "plan": {
                        "entry": sel_h_row["sup1"],
                        "split2": sel_h_row["sup2"],
                        "stop": sel_h_row["stop"],
                        "target1": sel_h_row["tp1"],
                        "target2": sel_h_row["tp2"],
                    },
                }
            )
            if "candle_ma" not in base_sig_h and sel_h_row.get("cm_meta") is not None:
                base_sig_h = dict(base_sig_h)
                base_sig_h["candle_ma"] = sel_h_row["cm_meta"]
            show_ichi_h = st.checkbox(
                "☁️ 보유종목 차트에 일목균형표 구름대 표시",
                value=bool(base_sig_h.get("show_ichimoku", False)),
                key=f"ichi_holding_{sel_h_tkr}",
            )
            fig_h = plot_trend_chart_v25(
                df_h_plot,
                sel_h_row["종목명"],
                sel_h_tkr,
                base_sig_h,
                show_ichimoku=show_ichi_h,
                holding_info=sel_h_row,
            )
            st.plotly_chart(fig_h, use_container_width=True)
            st.divider()
            render_semi_auto_order_panel(
                panel_key=f"holding_{sel_h_tkr}",
                stock_name=sel_h_row["종목명"],
                yf_ticker=sel_h_tkr,
                default_side="SELL",
                default_entry_price=float(sel_h_row["cur_price"]),
                default_stop_price=float(sel_h_row["stop"]),
                default_tp1_price=float(sel_h_row["tp1"]),
                default_tp2_price=float(sel_h_row["tp2"]),
                signal_label=str(sel_h_row.get("포착 차트신호", "보유종목")),
                held_qty=float(sel_h_row["보유수량"]),
                toss_client_id=toss_client_id,
                safety_cfg=safety_cfg,
            )

# ---------------------------------------------------------
# 전용 보드: 개별 종목 검색 & 23대 차트 이론 즉시 분석 (v23)
# ---------------------------------------------------------
render_single_stock_analyzer(
    holdings_level_map=HOLDINGS_LEVEL_MAP,
    vol_mult=vol_mult,
    near_pct=near_pct,
    ma20_max_gap=ma20_max_gap,
    min_roe=min_roe,
    max_de=max_de,
    total_seed=total_seed,
    split_mode=split_mode,
    toss_client_id=toss_client_id,
    safety_cfg=safety_cfg,
    strict_elliott_w4=strict_elliott_w4,
)

# ---------------------------------------------------------
# 섹터 분류 기준표: a16z 'Big Ideas 2027' 8대 축 및 전체 프리셋 섹터 (v23)
# ---------------------------------------------------------
with st.expander("🧭 섹터 분류 기준표 (a16z 'Big Ideas 2027' 반영 · 총 11개 섹터)", expanded=False):
    _sec_summary_rows = [
        {
            "섹터명": sec_full,
            "필터 배지": meta["short"],
            "종목 수": len(meta["tickers"]),
            "분류 기준 · 체크포인트": meta["desc"],
            "대표 종목": ", ".join([f"{k}({v})" for k, v in list(meta["tickers"].items())[:8]]) + (" 외" if len(meta["tickers"]) > 8 else ""),
        }
        for sec_full, meta in PROMISING_SECTORS.items()
    ]
    st.dataframe(pd.DataFrame(_sec_summary_rows), use_container_width=True, hide_index=True)
    st.caption("※ a16z #8 기준: 기업용 AI·SaaS·신규 테마 종목은 인건비 절감 효과와 AI API/클라우드 사용료(영업이익률 OPM·ROE·부채비율)를 함께 점검합니다. `헥토파이낸셜(234340)`은 KRX 스냅샷/개별 종목 검색으로 즉시 조회 가능합니다.")

# ---------------------------------------------------------
# 전용 콘솔: 주문 실행 감사 로그 · 미체결 취소 · 조건주문 관리 (v21)
# ---------------------------------------------------------
with st.expander("📋 반자동 주문 콘솔 & 실행 로그 (일일 10만 원 추적 · 미체결/조건주문 관리)", expanded=True):
    _u_dry = compute_daily_usage("DRY_RUN")
    _u_live = compute_daily_usage("LIVE")
    jc1, jc2, jc3, jc4 = st.columns(4)
    jc1.metric("가상(DRY-RUN) 금일 매수", f"{_u_dry['buy_krw']:,}원", f"{_u_dry['order_count']}회 주문")
    jc2.metric("실계좌(LIVE) 금일 매수", f"{_u_live['buy_krw']:,}원", f"{_u_live['order_count']}회 주문")
    jc3.metric("실계좌 잔여 매수 한도", f"{max(0, safety_cfg['daily_buy_limit_krw'] - _u_live['buy_krw']):,}원", f"상한 {safety_cfg['daily_buy_limit_krw']:,}원")
    jc4.metric("시스템 상태", "🚨 비상정지" if safety_cfg["kill_switch"] else ("🧪 DRY-RUN" if safety_cfg["dry_run"] else "🔴 LIVE"))

    _j_all = _load_order_journal().get("entries", [])
    if _j_all:
        _j_df = pd.DataFrame(_j_all)
        _j_cols = [c for c in ["date", "time", "mode", "record_type", "name", "symbol", "side", "order_type", "qty", "price_krw", "order_amount_krw", "status", "order_id", "client_order_id", "message"] if c in _j_df.columns]
        st.dataframe(_j_df[_j_cols].head(50), use_container_width=True, hide_index=True)
        _csv_buf = io.StringIO()
        _j_df[_j_cols].to_csv(_csv_buf, index=False, encoding="utf-8-sig")
        st.download_button(
            "📥 주문 로그 CSV 다운로드",
            data=_csv_buf.getvalue().encode("utf-8-sig"),
            file_name=f"toss_order_journal_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )
    else:
        st.caption("아직 기록된 주문 로그가 없습니다. 보유종목 또는 스캔 결과 하단의 [반자동 주문 실행] 패널에서 DRY-RUN 테스트부터 시작해 보세요.")

    # 실계좌 미체결 / 조건주문 조회 & 취소 도구
    _tok_mgr = _load_cached_toss_token(toss_client_id) if toss_client_id else None
    _accs_mgr = st.session_state.get("toss_accounts", [])
    mc1, mc2 = st.columns(2)
    with mc1:
        if st.button("🔄 실계좌 미체결 주문 조회", use_container_width=True, disabled=(not _tok_mgr or not _accs_mgr)):
            _aseq = int(st.session_state.get("toss_selected_account_seq", _accs_mgr[0]["accountSeq"]))
            _ol, _om = fetch_toss_open_orders(_tok_mgr, _aseq)
            st.session_state["toss_open_orders_cache"] = _ol
            st.caption(_om)
        _cached_open = st.session_state.get("toss_open_orders_cache", [])
        if _cached_open:
            st.dataframe(pd.DataFrame(_cached_open), use_container_width=True, hide_index=True)
            _oid_choices = [str(o.get("orderId") or o.get("id") or "") for o in _cached_open if (o.get("orderId") or o.get("id"))]
            if _oid_choices:
                _sel_cancel_oid = st.selectbox("취소할 미체결 orderId", _oid_choices, key="sel_cancel_open_oid")
                if st.button("❌ 선택 미체결 주문 취소", key="btn_cancel_open_oid"):
                    _aseq = int(st.session_state.get("toss_selected_account_seq", _accs_mgr[0]["accountSeq"]))
                    _ok_cn, _msg_cn = cancel_toss_order(_tok_mgr, _aseq, _sel_cancel_oid)
                    (st.success if _ok_cn else st.error)(_msg_cn)
    with mc2:
        if st.button("🔄 실계좌 조건주문 조회", use_container_width=True, disabled=(not _tok_mgr or not _accs_mgr)):
            _aseq = int(st.session_state.get("toss_selected_account_seq", _accs_mgr[0]["accountSeq"]))
            _cl, _cm = fetch_toss_conditional_orders(_tok_mgr, _aseq)
            st.session_state["toss_cond_orders_cache"] = _cl
            st.caption(_cm)
        _cached_cond = st.session_state.get("toss_cond_orders_cache", [])
        if _cached_cond:
            st.dataframe(pd.DataFrame(_cached_cond), use_container_width=True, hide_index=True)
            _cid_choices = [str(c.get("conditionalOrderId") or c.get("id") or "") for c in _cached_cond if (c.get("conditionalOrderId") or c.get("id"))]
            if _cid_choices:
                _sel_cancel_cid = st.selectbox("취소할 조건주문 ID", _cid_choices, key="sel_cancel_cond_id")
                if st.button("❌ 선택 조건주문 취소", key="btn_cancel_cond_id"):
                    _aseq = int(st.session_state.get("toss_selected_account_seq", _accs_mgr[0]["accountSeq"]))
                    _ok_cc, _msg_cc = cancel_toss_conditional_order(_tok_mgr, _aseq, _sel_cancel_cid)
                    (st.success if _ok_cc else st.error)(_msg_cc)

# ---------------------------------------------------------
# 결과 출력 (다중 필터 중복 추출 + 13장 매매 계획 카드)
# ---------------------------------------------------------
if "scan_results_v25" in st.session_state:
    results = st.session_state["scan_results_v25"]
    data_store = st.session_state["data_store_v25"]
    warn_store = st.session_state.get("warn_store_v25", {})
    s1_msg = st.session_state.get("stage1_summary_v25", "")

    if s1_msg:
        st.caption(s1_msg)

    if not results:
        st.info("현재 조건에 부합하는 종목이 없습니다. 1차 압축 기준이나 민감도(거래량 배수·이격도)를 조절해 보세요.")
    else:
        # 실시간 재무 건전성(ROE · 부채비율) 평가 반영
        enriched_results = []
        for r in results:
            fund = r.get("_fund", {})
            f_pass, f_grade, f_bonus = evaluate_fundamental_filter(
                fund, min_roe=min_roe, max_de=max_de, allow_missing=allow_missing_fund
            )
            r_copy = dict(r)
            r_copy["재무 등급"] = f_grade
            r_copy["_fund_pass"] = f_pass
            r_copy["적합도"] = round(min(100.0, r["적합도"] + (f_bonus if enable_fund_filter else 0.0)), 1)
            enriched_results.append(r_copy)

        all_raw_df = pd.DataFrame(enriched_results).sort_values(["우선순위_점수", "중복 수", "적합도"], ascending=[False, False, False]).reset_index(drop=True)
        raw_df = all_raw_df[all_raw_df["_fund_pass"]].reset_index(drop=True) if enable_fund_filter else all_raw_df

        # 구버전 캐시 호환: 손익비_T1_수치 / 손익비 등급이 없을 경우 즉시 보강
        if "손익비_T1_수치" not in raw_df.columns or "손익비 등급" not in raw_df.columns:
            _rr_calc = raw_df["_sig"].apply(lambda s: compute_plan_rr(s.get("plan") if isinstance(s, dict) else None))
            raw_df = raw_df.copy()
            raw_df["손익비_T1_수치"] = [x[0] for x in _rr_calc]
            raw_df["T1 손익비"] = [f"1 : {x[0]:.2f}" for x in _rr_calc]
            raw_df["손익비_수치"] = [x[1] for x in _rr_calc]
            raw_df["예상 손익비"] = [f"1 : {x[1]:.2f}" for x in _rr_calc]
            raw_df["손익비 등급"] = [x[2] for x in _rr_calc]

        # 종목 단위 요약 데이터프레임 생성 (2개 이상 중복 · A+/A/B+ 우선순위 · 최고 손익비 통합)
        grouped_rows = []
        for ticker, grp in raw_df.groupby("티커", sort=False):
            top_r = grp.iloc[0]
            best_rr_idx = grp["손익비_수치"].idxmax()
            best_rr_row = grp.loc[best_rr_idx]
            best_rr = float(best_rr_row["손익비_수치"])
            best_rr_t1 = float(best_rr_row["손익비_T1_수치"])
            best_rr_badge = str(best_rr_row["손익비 등급"])
            best_rr_sig_type = str(best_rr_row["포착 조건"])
            avg_score = round(float(grp["적합도"].mean()), 1)
            max_score = round(float(grp["적합도"].max()), 1)
            cnt = int(top_r["중복 수"])
            badge = f"💎 {cnt}개 중복" if cnt >= 3 else (f"🔥 {cnt}개 중복" if cnt == 2 else "1개")
            grouped_rows.append({
                "소속 섹터": top_r.get("소속 섹터", "일반/기타"),
                "종목명": top_r["종목명"],
                "티커": ticker,
                "캔들·이평 신호": top_r.get("캔들·이평 신호", "⚪ 중립 (추세 관찰)"),
                "우선순위 등급": top_r.get("우선순위 등급", "⚪ C (단일신호)"),
                "우선순위_점수": int(top_r.get("우선순위_점수", 50)),
                "우선순위 전략": top_r.get("우선순위 전략", ""),
                "중복 수": cnt,
                "중복 등급": badge,
                "재무 등급": top_r["재무 등급"],
                "ROE(%)": top_r["ROE(%)"],
                "부채비율(%)": top_r["부채비율(%)"],
                "동시 포착 조건": top_r["동시 포착 조건"],
                "최고손익비 조건": best_rr_sig_type,
                "현재가": top_r["현재가"],
                "등락률(%)": top_r["등락률(%)"],
                "거래대금(억)": top_r["거래대금(억)"],
                "RSI(14)": top_r["RSI(14)"],
                "최고_손익비_수치": best_rr,
                "T1_손익비_수치": best_rr_t1,
                "최고 손익비": f"1 : {best_rr:.2f}",
                "T1 손익비": f"1 : {best_rr_t1:.2f}",
                "손익비 등급": best_rr_badge,
                "최고 적합도": max_score,
                "평균 적합도": avg_score,
                "대표 해석 요약": top_r["해석 요약"],
                "_sig": top_r["_sig"],
                "_best_rr_sig": best_rr_row["_sig"],
                "_all_sigs": top_r["_all_sigs"],
                "_fund": top_r["_fund"],
            })

        stock_df = (
            pd.DataFrame(grouped_rows).sort_values(["우선순위_점수", "중복 수", "최고_손익비_수치", "최고 적합도"], ascending=[False, False, False, False]).reset_index(drop=True)
            if grouped_rows else pd.DataFrame()
        )

        total_before_fund = all_raw_df["티커"].nunique()
        total_stocks = len(stock_df)
        multi2_stocks = int((stock_df["중복 수"] >= 2).sum()) if not stock_df.empty else 0
        multi3_stocks = int((stock_df["중복 수"] >= 3).sum()) if not stock_df.empty else 0
        top_prio_cnt = int((stock_df["우선순위_점수"] >= 82).sum()) if not stock_df.empty else 0
        rr3_stocks = int((stock_df["최고_손익비_수치"] >= 3.0).sum()) if not stock_df.empty else 0
        multi2_rr3_stocks = int(((stock_df["중복 수"] >= 2) & (stock_df["최고_손익비_수치"] >= 3.0)).sum()) if not stock_df.empty else 0

        fund_badge_txt = (
            f" · 재무 필터 ON (ROE ≥ {min_roe:.0f}%, 부채 ≤ {max_de:.0f}%: {total_before_fund} → **{total_stocks}종목**)"
            if enable_fund_filter else " · 재무 필터 OFF (전체 표시)"
        )
        st.success(
            f"분석 완료 — 총 **{total_stocks}종목** ({len(raw_df)}건 신호) 포착 · "
            f"**손익비 1:3+ : {rr3_stocks}종목** · "
            f"**기준봉 A+/A/B+ 우량: {top_prio_cnt}종목** · "
            f"**2개 이상 중복: {multi2_stocks}종목**{fund_badge_txt}"
        )

        # 상단 다중 필터 컨트롤 바 (캔들·이평 4대 신호 + 최소 손익비 슬라이더 + 정렬 우선 옵션)
        cm_filter_choice = st.radio(
            "🕯️ 캔들 · 이동평균선 4대 신호 필터",
            [
                "전체 신호",
                "🟢 매수! (반전캔들·골든크로스)",
                "🛡️ 매도 금지! (장기선 상승 눌림목)",
                "🔴 매도! (천장캔들·데드크로스)",
                "⛔ 매수 금지! (장기선 하락 반등)",
            ],
            index=0,
            horizontal=True,
        )

        rrc1, rrc2, rrc3 = st.columns([1.45, 1.05, 1.4])
        with rrc1:
            min_rr_filter = st.slider(
                "⚖️ 최소 손익비 필터 (1 : N 이상)",
                min_value=0.0,
                max_value=10.0,
                value=3.0,
                step=0.5,
                format="1 : %.1f",
                help="손익비 = (목표가 - 1차 진입가) / (1차 진입가 - 손절가). 기본값 1 : 3.0 이상만 표시합니다. 전체를 보려면 0.0으로 낮추세요.",
                key="res_min_rr_slider",
            )
        with rrc2:
            rr_basis_choice = st.radio(
                "🎯 손익비 필터 기준",
                ["T2 (2차 목표)", "T1 (1차 목표)"],
                index=0,
                horizontal=True,
                key="res_rr_basis_radio",
            )
        with rrc3:
            sort_priority = st.selectbox(
                "🔃 정렬 우선 옵션",
                [
                    "⚖️ 손익비 높은 순 → 우선순위 → 적합도",
                    "🏅 우선순위 등급 → 중복 수 → 손익비",
                    "🔥 중복 수 많은 순 → 손익비 → 적합도",
                    "⭐ 적합도 높은 순 → 손익비 → 중복 수",
                    "💰 거래대금 상위 → 손익비 → 적합도",
                ],
                index=0,
                key="res_sort_priority_sel",
            )

        fc1, fc2, fc3, fc4, fc5 = st.columns([1.25, 1.15, 1.15, 1.05, 1.2])
        with fc1:
            overlap_mode = st.radio(
                "🎯 조건 중복 필터",
                ["🔥 2개 이상 중복만 보기", "전체 (1개 이상)", "💎 3개 이상 중복만 보기"],
                index=0 if multi2_rr3_stocks > 0 else 1,
                horizontal=True,
            )
        with fc2:
            prio_filter = st.selectbox(
                "🏅 기준봉 우선순위 등급",
                [
                    "전체 등급",
                    "🏆 A+/A/B+ (기준봉+추세 중복)",
                    "🏆 A+ (1순위·골든크로스+기준봉)",
                    "🥇 A 이상 (A+ / A)",
                ],
            )
        with fc3:
            view_mode = st.radio(
                "📋 결과 표 보기 방식",
                ["종목별 통합 요약 (중복 묶음)", "신호별 전체 펼치기"],
                index=0,
                horizontal=True,
            )
        with fc4:
            sec_tokens = set()
            if not raw_df.empty and "소속 섹터" in raw_df.columns:
                for val in raw_df["소속 섹터"].dropna().unique():
                    for part in str(val).split(" / "):
                        sec_tokens.add(part.strip())
            sec_options = ["전체 섹터"] + sorted(sec_tokens)
            selected_sec_filter = st.selectbox("🧭 소속 섹터 필터", sec_options)
        with fc5:
            cond_list = sorted(raw_df["포착 조건"].unique().tolist()) if not raw_df.empty else []
            cond_options = ["전체 (포함 조건 무관)"] + cond_list
            selected_cond = st.selectbox("📐 특정 차트 조건 필터", cond_options)

        min_cnt = 2 if "2개 이상" in overlap_mode else (3 if "3개 이상" in overlap_mode else 1)

        def _apply_prio_filter(df_in: pd.DataFrame) -> pd.DataFrame:
            out = df_in
            if not out.empty and cm_filter_choice != "전체 신호" and "캔들·이평 신호" in out.columns:
                if "🟢 매수!" in cm_filter_choice:
                    out = out[out["캔들·이평 신호"].str.contains("🟢 매수!", regex=False)]
                elif "🛡️ 매도 금지!" in cm_filter_choice:
                    out = out[out["캔들·이평 신호"].str.contains("🛡️ 매도 금지!", regex=False)]
                elif "🔴 매도!" in cm_filter_choice:
                    out = out[out["캔들·이평 신호"].str.contains("🔴 매도!", regex=False)]
                elif "⛔ 매수 금지!" in cm_filter_choice:
                    out = out[out["캔들·이평 신호"].str.contains("⛔ 매수 금지!", regex=False)]
            if out.empty or prio_filter == "전체 등급":
                return out
            if "A+/A/B+" in prio_filter:
                return out[out["우선순위_점수"] >= 82]
            if "A+ (1순위" in prio_filter:
                return out[out["우선순위_점수"] >= 100]
            if "A 이상" in prio_filter:
                return out[out["우선순위_점수"] >= 90]
            return out

        is_grouped_view = view_mode == "종목별 통합 요약 (중복 묶음)"
        if stock_df.empty:
            view_df = pd.DataFrame()
            display_cols = []
        elif is_grouped_view:
            view_df = stock_df[stock_df["중복 수"] >= min_cnt].copy()
            view_df = _apply_prio_filter(view_df)
            if selected_sec_filter != "전체 섹터":
                view_df = view_df[view_df["소속 섹터"].str.contains(selected_sec_filter, regex=False)]
            if selected_cond != "전체 (포함 조건 무관)":
                view_df = view_df[view_df["동시 포착 조건"].str.contains(selected_cond, regex=False)]
            view_df = apply_rr_filter_and_sort(
                view_df,
                min_rr=min_rr_filter,
                rr_basis=rr_basis_choice,
                sort_priority=sort_priority,
                is_grouped=True,
            )
            display_cols = [
                "소속 섹터", "종목명", "티커", "손익비 등급", "최고 손익비", "T1 손익비",
                "우선순위 등급", "중복 등급", "캔들·이평 신호", "재무 등급", "ROE(%)", "부채비율(%)",
                "동시 포착 조건", "최고손익비 조건", "현재가", "등락률(%)", "거래대금(억)", "RSI(14)",
                "최고 적합도", "대표 해석 요약"
            ]
        else:
            view_df = raw_df[raw_df["중복 수"] >= min_cnt].copy()
            view_df = _apply_prio_filter(view_df)
            if selected_sec_filter != "전체 섹터":
                view_df = view_df[view_df["소속 섹터"].str.contains(selected_sec_filter, regex=False)]
            if selected_cond != "전체 (포함 조건 무관)":
                view_df = view_df[view_df["포착 조건"] == selected_cond]
            view_df = apply_rr_filter_and_sort(
                view_df,
                min_rr=min_rr_filter,
                rr_basis=rr_basis_choice,
                sort_priority=sort_priority,
                is_grouped=False,
            )
            display_cols = [
                "소속 섹터", "종목명", "티커", "손익비 등급", "예상 손익비", "T1 손익비",
                "우선순위 등급", "중복 수", "캔들·이평 신호", "재무 등급", "ROE(%)", "부채비율(%)",
                "포착 조건", "현재가", "등락률(%)", "거래대금(억)", "RSI(14)",
                "적합도", "해석 요약"
            ]

        if view_df.empty:
            st.warning(
                f"현재 선택한 조건(**최소 손익비 {rr_basis_choice} `1 : {min_rr_filter:.1f}` 이상** / **{overlap_mode}** / **{selected_cond}**)에 해당하는 종목이 없습니다. "
                "**'최소 손익비 필터'** 슬라이더를 낮추거나 **'조건 중복 필터'**를 **'전체 (1개 이상)'**으로 변경해 보세요."
            )
        else:
            st.caption(
                f"표시 결과: **{len(view_df)}건** | "
                f"손익비 기준: **{rr_basis_choice} `1 : {min_rr_filter:.1f}` 이상** | "
                f"정렬 우선: `{sort_priority}`"
            )
            st.dataframe(
                view_df[display_cols],
                use_container_width=True,
                hide_index=True,
            )

            st.divider()
            st.subheader("📊 추세선 & 일목균형표 차트 검증")
            if is_grouped_view:
                chart_choices = [
                    f"[{r['소속 섹터']}] {r['종목명']} ({r['티커']}) — [손익비 {r['최고 손익비']} · {r['중복 등급']}] {r['동시 포착 조건']}"
                    for _, r in view_df.iterrows()
                ]
            else:
                chart_choices = [
                    f"[{r['소속 섹터']}] {r['종목명']} ({r['티커']}) — [손익비 {r['예상 손익비']}] {r['포착 조건']}"
                    for _, r in view_df.iterrows()
                ]

            selected_label = st.selectbox("상세 분석할 종목 선택", chart_choices)
            sel_idx = chart_choices.index(selected_label)
            sel_row = view_df.iloc[sel_idx]
            sel_ticker = sel_row["티커"]
            sel_df = data_store[sel_ticker]
            all_sigs = sel_row["_all_sigs"]

            # 다중 조건 포착 종목일 경우 차트에 그릴 기준 신호 선택 가능 (손익비 우선 정렬 시 최고 손익비 신호를 기본 선택)
            if len(all_sigs) > 1:
                sig_labels = []
                sig_rr2_list = []
                for s in all_sigs:
                    _sr1, _sr2, _ = compute_plan_rr(s.get("plan"))
                    sig_rr2_list.append(_sr2)
                    sig_labels.append(f"{s['type']} (적합도 {s['score']} · 손익비 1:{_sr2:.2f})")
                default_sig_idx = int(np.argmax(sig_rr2_list)) if ("손익비 높은 순" in sort_priority and sig_rr2_list) else 0
                sig_radio_key = f"multi_sig_sel_{sel_ticker}_{'rr' if '손익비 높은 순' in sort_priority else 'sc'}"
                chosen_sig_label = st.radio(
                    f"✨ 이 종목은 **{len(all_sigs)}개 조건**이 동시 포착되었습니다 — 차트·매매계획 기준 선택:",
                    sig_labels,
                    index=default_sig_idx,
                    horizontal=True,
                    key=sig_radio_key,
                )
                sel_sig = all_sigs[sig_labels.index(chosen_sig_label)]
            else:
                sel_sig = sel_row["_sig"]

            if "우선순위 등급" in sel_row and sel_row.get("우선순위 전략"):
                st.info(f"**🏅 매수·매도 우선순위 판정:** `{sel_row['우선순위 등급']}` — {sel_row['우선순위 전략']}")

            if sel_ticker in warn_store:
                for w in warn_store[sel_ticker]:
                    st.warning(w)

            default_ichi = bool(sel_sig.get("show_ichimoku", False)) or any(
                s.get("show_ichimoku", False) for s in all_sigs
            )
            show_ichi = st.checkbox(
                "☁️ 차트에 일목균형표 구름대 · 전환선(9) · 기준선(26) 표시",
                value=default_ichi,
                key=f"ichi_chk_{sel_ticker}_{sel_sig['type']}",
            )

            fig = plot_trend_chart_v25(sel_df, sel_row["종목명"], sel_ticker, sel_sig, show_ichimoku=show_ichi, holding_info=HOLDINGS_LEVEL_MAP.get(sel_ticker))
            st.plotly_chart(fig, use_container_width=True)

            plan = sel_sig["plan"]
            _p_rr1, _p_rr2, _p_rr_badge = compute_plan_rr(plan)
            st.markdown(
                f"#### 🧭 자동 매매 계획 — `{sel_sig['type']}` 기준 "
                f"(손익비 {_p_rr_badge} · T2 `1 : {_p_rr2:.2f}` / T1 `1 : {_p_rr1:.2f}`)"
            )
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("1차 진입가", f"{plan['entry']:,.2f}")
            c2.metric("2차 분할 지지", f"{plan['split2']:,.2f}")
            c3.metric("손절 기준", f"{plan['stop']:,.2f}")
            c4.metric("1차 목표(중단)", f"{plan['target1']:,.2f}", f"손익비 1 : {_p_rr1:.2f}")
            c5.metric("2차 목표(상단)", f"{plan['target2']:,.2f}", f"손익비 1 : {_p_rr2:.2f}")

            first_budget = total_seed * 0.25
            if "1 : 1 : 2" in split_mode:
                s1, s2, s3 = first_budget * 0.25, first_budget * 0.25, first_budget * 0.50
                ratio_txt = "1 : 1 : 2"
            else:
                s1, s2, s3 = first_budget * (1 / 6), first_budget * (2 / 6), first_budget * (3 / 6)
                ratio_txt = "1 : 2 : 3"

            st.info(
                f"**13장 시드 관리 가이드 (총 시드 {total_seed:,}만 원 기준)** — "
                f"최초 투입 상한(25%): **{first_budget:,.0f}만 원** (현금 75% 보유) | "
                f"분할 비율({ratio_txt}): 1차 **{s1:,.1f}만 원** → 2차 지지 **{s2:,.1f}만 원** → 3차 지지 **{s3:,.1f}만 원**"
            )

            st.divider()
            _held_info_scan = HOLDINGS_LEVEL_MAP.get(sel_ticker)
            render_semi_auto_order_panel(
                panel_key=f"scan_{sel_ticker}",
                stock_name=sel_row["종목명"],
                yf_ticker=sel_ticker,
                default_side="BUY",
                default_entry_price=float(plan["entry"]),
                default_stop_price=float(plan["stop"]),
                default_tp1_price=float(plan["target1"]),
                default_tp2_price=float(plan["target2"]),
                signal_label=str(sel_sig["type"]),
                held_qty=float(_held_info_scan["보유수량"]) if _held_info_scan else None,
                toss_client_id=toss_client_id,
                safety_cfg=safety_cfg,
            )

            # 🏦 yfinance 재무 건전성 리포트 (ROE · 부채비율 · 영업이익률 · PER/PBR)
            st.divider()
            st.markdown("#### 🏦 재무 건전성 지표 (yfinance 기반 ROE · 부채비율)")
            sel_fund = sel_row.get("_fund", {}) or {}
            f1, f2, f3, f4, f5 = st.columns(5)

            f_roe = sel_fund.get("roe_pct")
            f_de = sel_fund.get("de_pct")
            f_opm = sel_fund.get("opm_pct")
            f_pe = sel_fund.get("pe")
            f_pbr = sel_fund.get("pbr")

            f1.metric(
                "ROE (자기자본이익률)",
                f"{f_roe:.2f}%" if f_roe is not None else "미조회",
                f"기준 {min_roe:.0f}% 이상" if f_roe is not None else "데이터 없음",
            )
            f2.metric(
                "부채비율 (Debt/Equity)",
                f"{f_de:.2f}%" if f_de is not None else "미조회",
                f"기준 {max_de:.0f}% 이하" if f_de is not None else "데이터 없음",
            )
            f3.metric(
                "영업이익률 (OPM)",
                f"{f_opm:.2f}%" if f_opm is not None else "N/A",
            )
            f4.metric(
                "PER / PBR",
                f"{f_pe:.1f}배 / {f_pbr:.2f}배" if (f_pe is not None and f_pbr is not None) else (
                    f"PER {f_pe:.1f}배" if f_pe is not None else (f"PBR {f_pbr:.2f}배" if f_pbr is not None else "N/A")
                ),
            )
            f5.metric(
                "재무 건전성 판정",
                sel_row.get("재무 등급", "⚪ 미조회"),
                sel_fund.get("source", ""),
            )

            # 15장: 미국 주식 숏-커버링 지표 & Fintel 바로가기
            if not (sel_ticker.endswith(".KS") or sel_ticker.endswith(".KQ")):
                st.divider()
                st.markdown("#### 📉 15장. 숏-커버링 지표 (미국 주식 공매도 현황)")
                s_info = fetch_short_info(sel_ticker)
                sc1, sc2, sc3, sc4 = st.columns([1.2, 1.2, 1.2, 1.4])

                sp = s_info.get("short_pct")
                sr = s_info.get("short_ratio")
                ss = s_info.get("shares_short")

                if sp is not None:
                    if sp >= 30.0:
                        sp_delta = "🔥 30% 이상 (함박 미소 / 강력 주목)"
                    elif sp >= 10.0:
                        sp_delta = "🙂 10% 이상 (옅은 미소 / 관심)"
                    else:
                        sp_delta = "10% 미만 (일반 구간)"
                    sc1.metric("유통주식 대비 공매 비율", f"{sp:.2f}%", sp_delta)
                else:
                    sc1.metric("유통주식 대비 공매 비율", "조회 불가", "Fintel에서 확인")

                sc2.metric("상환 소요 기간 (Days to Cover)", f"{sr:.2f}일" if sr is not None else "N/A")
                sc3.metric("공매도 잔고 (Short Interest)", f"{ss:,}주" if ss is not None else "N/A")

                with sc4:
                    st.write("")
                    st.link_button(
                        "🔗 Fintel 상세 지표 열기",
                        s_info.get("fintel_url", "https://fintel.io/"),
                        use_container_width=True,
                    )
                st.caption("※ 장외/다크풀 공매 비중(50%↑), 대차 가능 수량(0 근접), 대차 이자율(100↑/300↑)은 Fintel 링크에서 바로 확인하세요.")
else:
    st.markdown(
        """
        ### v25 업그레이드: 23대 차트 이론 완성 (볼린저 스퀴즈·박스권/전고점 돌파·S/R 전환·20선 눌림·엘리어트 4파 엄격)
        1. **📊 볼린저 밴드(`20, 2σ`) 스퀴즈 확장 & 하단 반등 (`detect_bollinger_band_signals` · `㉑`):**
           * `BB_UPPER`, `BB_LOWER`, `BB_MID`, `BB_WIDTH` 지표 추가 — 60봉 하위 20% 수축(스퀴즈) 후 거래량 동반 상방 돌파, 장기 역배열이 아닐 때 하단 터치 후 종가 복귀 반등, 상승 중심선 지지 안착 탐지 (`⛔` 하단 이탈 밴드 워킹 시 매수 금지)
        2. **📦 수평 박스권 상단 돌파 & 전고점 돌파·안착 (`detect_box_and_prev_high_breakout` · `㉒`):**
           * `20~45봉` 횡보 박스(폭 `4~16%`, 상·하단 각 2회 이상 터치) 상단 `1.5배` 거래량 돌파 및 전고점 돌파 후 `1~3봉` 종가 안착 확인으로 가짜 돌파 차단
        3. **🔄 저항→지지 전환(S/R Flip) & 정배열 20일선 눌림 (`detect_sr_flip_and_ma20_pullback` · `㉓`):**
           * 과거 저항선 돌파 후 첫/둘째 되돌림 확인 캔들(양봉·긴 아래꼬리) 지지와 정배열 우상향 중 일반 2·3차 20일선 눌림목(거래량 감소) 포착
        4. **🌊 엘리어트 4파 원전 엄격 기준 반영 (`strict_elliott_w4`):**
           * 사이드바 기본 ON: **`4파 저점 > 1파 고점`** (`low > p_w1`) 엄격 검증 *(해제 시 종가 유지 완화 모드)*
        5. **⚖️ 기존 `v24` 손익비(`1:3+`) 필터·정렬 · `v23` a16z 2027 11개 섹터 · `v22` 개별종목 검색 · `v21` 국내 반자동 매매 콘솔 그대로 유지**
        """
    )
