import os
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
    page_title="차트 이론 통합 검색기 v16 (1.5배량 장대양봉 기준봉 · A+/A/B+ 우선순위 · 5m/15m 분봉 + 토스 API 연동)",
    page_icon="📈",
    layout="wide",
)

st.title("📈 차트 이론 통합 검색기 v16")
st.caption("1.5배량 장대양봉 기준봉(⑮) & A+/A/B+ 중복 우선순위 · 일봉/5분/15분봉 스캔 · 토스증권 API 보유종목 평단·지지·익절선 연동")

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

PROMISING_SECTORS = {
    "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)": {
        "short": "🤖 로봇",
        "tickers": ROBOT_CES_TICKERS,
        "desc": "공장용 로봇 도입 단가 하락(인건비 1.9년치) 및 CES 2027 휴머노이드 상용화 수혜군",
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
        "desc": "HBM·첨단 패키징·테스트 소켓·온디바이스 IP 등 고ROE·저부채 차별화 핵심 장비/부품군",
    },
    "🛡️ K-방산 · 조선 · 고배당 금융 (국내 15종목)": {
        "short": "🛡️ 방산·조선·금융",
        "tickers": DEFENSE_SHIP_FINANCE_TICKERS,
        "desc": "방공·지상무기 해외 수주 잔고 및 5%대 금리·AI 자동화·밸류업 주주환원 수혜군",
    },
    "🇺🇸 미국 2027 주도 섹터 (AI·전력·로봇·헬스 24종목)": {
        "short": "🇺🇸 미국2027주도",
        "tickers": US_2027_LEADERS_TICKERS,
        "desc": "미국 AI 인프라(AVGO/TSM), 전력·원전(GEV/VRT/CEG), 로봇(TSLA/ISRG), 헬스케어(LLY/UNH) 대장주",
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
    for p in [5, 20, 60, 120, 240]:
        df[f"MA{p}"] = df["Close"].rolling(p).mean()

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
    df["Senkou_A"] = ((df["Tenkan"] + df["Kijun"]) / 2.0).shift(26)
    df["Senkou_B"] = ((high_52 + low_52) / 2.0).shift(26)
    df["Cloud_Top"] = np.maximum(df["Senkou_A"], df["Senkou_B"])
    df["Cloud_Bottom"] = np.minimum(df["Senkou_A"], df["Senkou_B"])
    return df


@st.cache_data(ttl=600)
def fetch_ohlcv(ticker: str, days: int = 120, interval: str = "1d") -> pd.DataFrame:
    """일봉(1d) 및 분봉(5m/15m) 데이터 수집 (이평선·일목균형표 계산 여유 기간 확보 후 슬라이싱)"""
    try:
        if interval in ("5m", "15m"):
            # 분봉 스캔: 5분봉은 최근 10일(~780봉), 15분봉은 최근 30일(~780봉) 수집
            yf_period = "10d" if interval == "5m" else "30d"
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
    ⑮ 장대양봉 기준봉 되돌림 조건과 ⑧ 20일선 돌파 · ⑫ 골든크로스 첫눌림 · ⑭ 돌파실패 피보나치 중복 시
    매수·매도 우선순위 등급(A+ / A / B+ / 관망·반등매도) 자동 산출
    Returns: (grade_badge, priority_rank_score, action_note)
    """
    has_breakdown_warn = any("장대양 붕괴" in w for w in warnings)
    has_15 = any("⑮ 장대양봉 기준봉" in t for t in sig_types)
    has_12 = any("⑫ 골든크로스 첫눌림" in t for t in sig_types)
    has_8 = any("⑧ 20일선 돌파" in t for t in sig_types)
    has_14 = any("⑭ 돌파실패" in t for t in sig_types)

    if has_breakdown_warn and not has_15:
        return "⛔ 관망/반등매도", 10, "장대양봉 시가 붕괴 — 신규 매수 금지, 기준봉 시가 반등 시 매도 우선"

    if has_15 and has_12:
        return "🏆 A+ (1순위·최상급)", 100, "골든크로스 첫눌림 + 1.5배량 기준봉 시가 동시 지지 (비중 100% 최우선 진입)"
    if has_15 and has_8:
        return "🥇 A (2순위·추세초입)", 90, "20일선 돌파 상승추세 + 1.5배량 기준봉 시가 지지 안착 (비중 70% 분할 진입)"
    if has_15 and has_14:
        return "🥈 B+ (3순위·바닥반전)", 82, "돌파실패 Fib 0.5-0.618 구간 내 신규 기준봉 시가 지지 (비중 50% 보수적 진입)"
    if has_15:
        return "⭐ A- (기준봉단독)", 75, "1.5배량 장대양봉 시가(빨간점선) 지지 확인 (단독 기준봉 진입)"
    if len(sig_types) >= 3:
        return "💎 B (3중복·유력)", 70, "3개 이상 차트 이론 동시 충족"
    if len(sig_types) == 2:
        return "🔥 B- (2중복·관심)", 62, "2개 차트 이론 동시 충족"
    return "⚪ C (단일신호)", 50, "단일 차트 조건 충족" 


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


def detect_elliott_abc_impulse(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04):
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
                above_w1_overlap = close_now >= p_w1 * 0.97  # 엘리어트 4파는 1파 고점 영역을 크게 침범하지 않음
                if near_ma20_w4 and above_w1_overlap and close_now < p_w3 * 0.99:
                    stage_name = "3차 매수타점 (3파 후 4파 눌림 · 20일선 지지)"
                    stage_badge = "3차 매수(4파·20선)"
                    score += 13.0 + (4.0 if ma20_rising else 0.0)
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
    ⑮ 장대양봉 기준봉 되돌림 조건과 ⑧ 20일선 돌파 · ⑫ 골든크로스 첫눌림 · ⑭ 돌파실패 피보나치 중복 시
    매수·매도 우선순위 등급(A+ / A / B+ / 관망·반등매도) 자동 산출
    Returns: (grade_badge, priority_rank_score, action_note)
    """
    has_breakdown_warn = any("장대양 붕괴" in w for w in warnings)
    has_15 = any("⑮ 장대양봉 기준봉" in t for t in sig_types)
    has_12 = any("⑫ 골든크로스 첫눌림" in t for t in sig_types)
    has_8 = any("⑧ 20일선 돌파" in t for t in sig_types)
    has_14 = any("⑭ 돌파실패" in t for t in sig_types)

    if has_breakdown_warn and not has_15:
        return "⛔ 관망/반등매도", 10, "장대양봉 시가 붕괴 — 신규 매수 금지, 기준봉 시가 반등 시 매도 우선"

    if has_15 and has_12:
        return "🏆 A+ (1순위·최상급)", 100, "골든크로스 첫눌림 + 1.5배량 기준봉 시가 동시 지지 (비중 100% 최우선 진입)"
    if has_15 and has_8:
        return "🥇 A (2순위·추세초입)", 90, "20일선 돌파 상승추세 + 1.5배량 기준봉 시가 지지 안착 (비중 70% 분할 진입)"
    if has_15 and has_14:
        return "🥈 B+ (3순위·바닥반전)", 82, "돌파실패 Fib 0.5-0.618 구간 내 신규 기준봉 시가 지지 (비중 50% 보수적 진입)"
    if has_15:
        return "⭐ A- (기준봉단독)", 75, "1.5배량 장대양봉 시가(빨간점선) 지지 확인 (단독 기준봉 진입)"
    if len(sig_types) >= 3:
        return "💎 B (3중복·유력)", 70, "3개 이상 차트 이론 동시 충족"
    if len(sig_types) == 2:
        return "🔥 B- (2중복·관심)", 62, "2개 차트 이론 동시 충족"
    return "⚪ C (단일신호)", 50, "단일 차트 조건 충족" 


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
def analyze_stock_v16(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04, ma20_max_gap: float = 0.08, is_intraday: bool = False):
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
    # ⑨ 일목균형표: 구름 위 마감 + 전환선 > 기준선
    # -----------------------------------------------------
    if "Cloud_Top" in df.columns and "Tenkan" in df.columns and "Kijun" in df.columns:
        cloud_top = df["Cloud_Top"].values
        tenkan = df["Tenkan"].values
        kijun = df["Kijun"].values

        if not (np.isnan(cloud_top[-1]) or np.isnan(tenkan[-1]) or np.isnan(kijun[-1])):
            ct_now = float(cloud_top[-1])
            tk_now = float(tenkan[-1])
            kj_now = float(kijun[-1])

            is_above_cloud = close_now > ct_now
            is_tk_bullish = tk_now > kj_now

            if is_above_cloud and is_tk_bullish:
                look_slice = slice(max(0, n - 4), n - 1)
                valid_prev = ~np.isnan(cloud_top[look_slice])
                fresh_cloud_break = False
                if np.any(valid_prev):
                    fresh_cloud_break = bool(np.any(closes[look_slice][valid_prev] <= cloud_top[look_slice][valid_prev]))

                fresh_tk_cross = (not np.isnan(tenkan[-2])) and (not np.isnan(kijun[-2])) and (tenkan[-2] <= kijun[-2])
                cloud_gap = (close_now - ct_now) / (ct_now + 1e-9)
                near_cloud_support = (cloud_gap <= max(0.10, near_pct * 2.2)) and (close_now >= open_now)

                if fresh_cloud_break or fresh_tk_cross or near_cloud_support:
                    score = 76.0
                    if fresh_cloud_break:
                        score += 12.0
                        tag_txt = "구름 상단 돌파 마감!"
                    elif fresh_tk_cross:
                        score += 9.0
                        tag_txt = "구름 위 전환선·기준선 골든크로스!"
                    else:
                        tag_txt = f"구름 상단 위 지지 안착(이격 +{cloud_gap*100:.1f}%)"

                    if vol_ratio >= vol_mult:
                        score += min(10.0, vol_ratio * 3.0)
                    score = min(100.0, score)

                    t1 = round(resistances_above[0], 2) if resistances_above else round(close_now * 1.10, 2)
                    t2 = round(resistances_above[1], 2) if len(resistances_above) > 1 else round(close_now * 1.20, 2)
                    split2_lvl = round(max(kj_now, ct_now), 2)
                    stop_lvl = round(ct_now * 0.97, 2)

                    signals.append({
                        "type": "⑨ 일목균형표 구름 위 마감",
                        "score": round(score, 1),
                        "reason": f"{tag_txt} · 전환선({tk_now:,.0f}) > 기준선({kj_now:,.0f}), 구름상단({ct_now:,.0f}) 위 마감",
                        "channel": None, "upper_line": None, "lower_line": None,
                        "show_ichimoku": True,
                        "ichimoku_break_idx": idx_now if (fresh_cloud_break or fresh_tk_cross) else None,
                        "plan": {
                            "entry": close_now, "split2": split2_lvl,
                            "stop": stop_lvl, "target1": t1, "target2": t2,
                        },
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
    el_res = detect_elliott_abc_impulse(df, vol_mult=vol_mult, near_pct=near_pct)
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


def plot_trend_chart_v16(df: pd.DataFrame, name: str, ticker: str, sig: dict, show_ichimoku: bool = False, holding_info: dict | None = None):
    n = len(df)
    # 분봉(5m/15m) 데이터일 경우 야간·주말 빈 공백 없이 연속 표시되도록 포맷된 문자열 축 사용
    is_intraday_df = False
    if isinstance(df.index, pd.DatetimeIndex) and n >= 2:
        delta_sec = (df.index[1] - df.index[0]).total_seconds()
        if 0 < delta_sec < 86400:
            is_intraday_df = True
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

    fig.add_trace(
        go.Candlestick(
            x=dates, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
            name="일봉", increasing_line_color="#ef5350", decreasing_line_color="#1976d2",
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

    if is_ma20_sig:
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
    st.header("⚙️ 3단계 통합 검색 설정")
    market_choice = st.selectbox(
        "대상 시장 / 섹터",
        [
            "🏦 토스증권 내 보유종목 일괄 정밀 스캔",
            "🌊 파동 기반 자동 순환매 검색 (대장주 파동 연동)",
            "🔥 2027 유망 섹터별 맞춤 검색 (국내 · 미국)",
            "KOSPI + KOSDAQ 전 종목 (1차 200개 압축)",
            "KOSPI 전 종목 (1차 200개 압축)",
            "KOSDAQ 전 종목 (1차 200개 압축)",
            "국내 주요 30종목 (빠른 스캔)",
            "미국 주요 테크/성장주",
            "직접 티커 입력",
        ],
    )

    stage1_n = 200
    stage1_criterion = "거래대금 상위 (시장 주도주 · 추천)"
    exclude_noise = True
    min_amount_eok = 10.0
    custom_input = ""
    selected_sectors = list(PROMISING_SECTORS.keys())[:4]

    leader_ticker_input = "005930.KS"
    if "파동 기반 자동 순환매" in market_choice:
        st.markdown("##### 🌊 거시(4개월)·미시(3개월) 파동 기준 대장주")
        leader_ticker_input = st.selectbox(
            "기준 대장주 선택 (반도체·지수 순환 기준점)",
            ["005930.KS", "000660.KS", "SOXX", "NVDA"],
            format_func=lambda x: {
                "005930.KS": "삼성전자 (005930.KS · 코스피/반도체 기준)",
                "000660.KS": "SK하이닉스 (000660.KS · AI 메모리 기준)",
                "SOXX": "SOXX (미국 반도체 지수 ETF 기준)",
                "NVDA": "NVIDIA (NVDA · 글로벌 AI 대장주 기준)",
            }.get(x, x),
        )
        st.caption("대장주의 거시(4개월)·미시(3개월 W/M형) 파동을 먼저 진단한 뒤, 현재 파동 국면에 유리한 순환매 섹터를 자동 선정해 스캔합니다.")
    elif "유망 섹터별" in market_choice:
        st.markdown("##### 🎯 탐색할 2027 유망 섹터 선택 (복수 선택 가능)")
        selected_sectors = st.multiselect(
            "유망 섹터 프리셋",
            list(PROMISING_SECTORS.keys()),
            default=[
                "🤖 휴머노이드 · 산업용 로봇 (국내 25종목)",
                "⚡ AI 전력기기 · 원자력 · ESS (국내 15종목)",
                "💎 AI 반도체 핵심 · 차별화 소부장 (국내 18종목)",
            ],
            help="원하는 섹터를 1개 또는 여러 개 동시에 선택하면 해당 섹터의 핵심 종목군만 빠르게 병렬 스캔합니다.",
        )
        merged_cnt = sum(len(PROMISING_SECTORS[s]["tickers"]) for s in selected_sectors)
        st.caption(f"선택된 **{len(selected_sectors)}개 섹터** (총 {merged_cnt}종목 대상 정밀 분석)")
    elif "전 종목" in market_choice:
        st.markdown("##### ⚡ 1차 1초 고속 필터 설정")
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
        stage1_n = st.slider("1차 압축 종목 수 (2차 정밀 분석 대상)", 100, 300, 200, step=20)
        min_amount_eok = st.number_input("최소 거래대금 기준 (억 원)", min_value=0.0, max_value=500.0, value=10.0, step=5.0)
        exclude_noise = st.checkbox("스팩(SPAC)·우선주·동전주(1,000원 미만) 제외", value=True)
        if not HAS_FDR:
            st.warning("FinanceDataReader 미설치로 기본 30종목으로 대체됩니다.")
    elif market_choice == "직접 티커 입력":
        custom_input = st.text_area(
            "티커 목록 (쉼표 구분)",
            value="437730.KQ, 094360.KQ, 058470.KQ, 267260.KS, 005930.KS, RGTI, GEV",
            help="국내 코스피 .KS / 코스닥 .KQ / 미국 티커 그대로 입력",
        )

    st.divider()
    st.markdown("##### 📐 2차 차트 이론 정밀 설정")
    tf_label = st.radio(
        "⏱️ 캔들 주기 (일봉 · 5분/15분봉 스캔)",
        ["일봉 (1d · 스윙/중장기)", "15분봉 (15m · 당일·단기 파동)", "5분봉 (5m · 장초반 9:30 기준봉)"],
        index=0,
        horizontal=False,
    )
    interval_code = {
        "일봉 (1d · 스윙/중장기)": "1d",
        "15분봉 (15m · 당일·단기 파동)": "15m",
        "5분봉 (5m · 장초반 9:30 기준봉)": "5m",
    }[tf_label]
    is_intraday_mode = interval_code in ("5m", "15m")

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
    total_seed = st.number_input("총 투자 시드 (만 원)", min_value=100, max_value=100000, value=1000, step=100)
    split_mode = st.radio("분할 비중 (13장)", ["1 : 1 : 2 (표준)", "1 : 2 : 3 (방어적)"], horizontal=True)

    run_btn = st.button("🚀 1차 압축 → 2차 정밀 스캔 실행", type="primary", use_container_width=True)


# ---------------------------------------------------------
# 2단계 파이프라인 스캔 실행 (1초 1차 압축 -> 2차 병렬 정밀 분석)
# ---------------------------------------------------------
if run_btn:
    meta_dict = {}
    stage1_summary = ""

    if "전 종목" in market_choice:
        t0 = time.perf_counter()
        with st.spinner("⚡ 1단계: KRX 전 종목 시세 스냅샷 로딩 및 200여 개 고속 압축 중..."):
            scope = "ALL" if "KOSPI + KOSDAQ" in market_choice else ("KOSPI" if "KOSPI" in market_choice else "KOSDAQ")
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
            st.warning("KRX 전 종목 스냅샷 응답 지연 또는 조건 부합 종목 부족으로 기본 30종목으로 대체 스캔합니다.")
            target_dict = DEFAULT_KR_TICKERS
        else:
            stage1_summary = (
                f"⚡ **1단계 고속 압축 완료 ({elapsed_s1:.2f}초):** "
                f"전체 **{s1_stats['total']:,}종목** → 노이즈 제외 **{s1_stats['clean']:,}종목** → "
                f"**[{stage1_criterion}] 기준 상위 {s1_stats['selected']}종목** 압축 완료! (2단계 정밀 분석 진행)"
            )
            st.info(stage1_summary)
    elif "토스증권 내 보유종목" in market_choice:
        h_raw = st.session_state.get("toss_holdings_raw", [])
        if not h_raw:
            st.warning("연동된 토스증권 보유종목이 없어 기본 샘플 보유종목(삼현·칩스앤미디어·리게티)으로 스캔합니다.")
            h_raw, _ = get_sample_toss_holdings()
        target_dict = {h["name"]: h["ticker"] for h in h_raw}
        stage1_summary = f"🏦 **토스증권 내 보유종목 ({len(target_dict)}종목) 14대 차트 이론 & 지지·익절선 일괄 정밀 분석**"
        st.info(stage1_summary)
    elif "파동 기반 자동 순환매" in market_choice:
        wave_info = analyze_leader_wave_cycle(leader_ticker_input)
        target_dict = {}
        for sec_key in wave_info["rec_sectors"]:
            target_dict.update(PROMISING_SECTORS[sec_key]["tickers"])
        short_names = " + ".join([PROMISING_SECTORS[s]["short"] for s in wave_info["rec_sectors"]])
        stage1_summary = (
            f"🌊 **파동 나침반 ({leader_ticker_input}):** {wave_info['macro_phase']} / **{wave_info['micro_pattern']}**\n"
            f"🧭 **매매 호흡 & 자동 순환매 섹터 ({len(target_dict)}종목):** {wave_info['breath']} → **{short_names}**"
        )
        st.info(stage1_summary)
    elif "유망 섹터별" in market_choice:
        target_dict = {}
        if not selected_sectors:
            st.warning("선택된 섹터가 없어 기본 유망 섹터(로봇·전력·반도체소부장)로 스캔합니다.")
            selected_sectors = list(PROMISING_SECTORS.keys())[:3]
        for sec_key in selected_sectors:
            target_dict.update(PROMISING_SECTORS[sec_key]["tickers"])
        short_names = " + ".join([PROMISING_SECTORS[s]["short"] for s in selected_sectors])
        stage1_summary = (
            f"🎯 **2027 유망 섹터 맞춤 스캔 ({len(selected_sectors)}개 섹터 · 총 {len(target_dict)}종목):** {short_names}"
        )
        st.info(stage1_summary)
    elif market_choice == "국내 주요 30종목 (빠른 스캔)":
        target_dict = DEFAULT_KR_TICKERS
    elif market_choice == "미국 주요 테크/성장주":
        target_dict = DEFAULT_US_TICKERS
    else:
        tickers = [t.strip() for t in custom_input.split(",") if t.strip()]
        target_dict = {t: t for t in tickers}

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
        sigs, warns = analyze_stock_v16(
            df, vol_mult=vol_mult, near_pct=near_pct, ma20_max_gap=ma20_max_gap, is_intraday=is_intraday_mode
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

                    roe_val = fund.get("roe_pct")
                    de_val = fund.get("de_pct")
                    opm_val = fund.get("opm_pct")

                    for s in sigs_sorted:
                        plan = s["plan"]
                        risk = max(plan["entry"] - plan["stop"], 1e-6)
                        reward = max(plan["target2"] - plan["entry"], 0.0)
                        rr = round(reward / risk, 2)
                        sec_tag = TICKER_TO_SECTOR_LABEL.get(ticker, "일반/기타")
                        row_item = {
                            "소속 섹터": sec_tag,
                            "종목명": name,
                            "티커": ticker,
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
                            "손익비_수치": rr,
                            "예상 손익비": f"1 : {rr}",
                            "적합도": s["score"],
                            "해석 요약": s["reason"],
                            "_sig": s,
                            "_all_sigs": sigs_sorted,
                            "_fund": fund,
                        }
                        results.append(row_item)

    progress_bar.empty()
    st.session_state["scan_results_v16"] = results
    st.session_state["data_store_v16"] = data_store
    st.session_state["warn_store_v16"] = warn_store
    st.session_state["stage1_summary_v16"] = stage1_summary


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
                    sigs_h, warns_h = analyze_stock_v16(
                        df_h, vol_mult=vol_mult, near_pct=near_pct, ma20_max_gap=ma20_max_gap, is_intraday=is_intraday_mode
                    )
                    lvl_info = compute_holding_support_target(df_h, avg_price=h["avg_price"], sigs=sigs_h)
                    analyzed_dfs[tkr] = (df_h, sigs_h, warns_h)
                else:
                    cur_p = h["api_cur_price"] if h["api_cur_price"] > 0 else h["avg_price"]
                    lvl_info = {
                        "sup1": round(cur_p * 0.94, 2),
                        "sup2": round(cur_p * 0.89, 2),
                        "stop": round(cur_p * 0.87, 2),
                        "tp1": round(cur_p * 1.10, 2),
                        "tp2": round(cur_p * 1.22, 2),
                        "sig_label": "시세 데이터 대기",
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
                    "포착 차트신호": lvl_info["sig_label"],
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
            "1차 핵심지지", "손절·관망선", "1차 목표익절", "2차 목표익절", "포착 차트신호", "대응 상태"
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
            show_ichi_h = st.checkbox(
                "☁️ 보유종목 차트에 일목균형표 구름대 표시",
                value=bool(base_sig_h.get("show_ichimoku", False)),
                key=f"ichi_holding_{sel_h_tkr}",
            )
            fig_h = plot_trend_chart_v16(
                df_h_plot,
                sel_h_row["종목명"],
                sel_h_tkr,
                base_sig_h,
                show_ichimoku=show_ichi_h,
                holding_info=sel_h_row,
            )
            st.plotly_chart(fig_h, use_container_width=True)

# ---------------------------------------------------------
# 결과 출력 (다중 필터 중복 추출 + 13장 매매 계획 카드)
# ---------------------------------------------------------
if "scan_results_v16" in st.session_state:
    results = st.session_state["scan_results_v16"]
    data_store = st.session_state["data_store_v16"]
    warn_store = st.session_state.get("warn_store_v16", {})
    s1_msg = st.session_state.get("stage1_summary_v16", "")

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

        # 종목 단위 요약 데이터프레임 생성 (2개 이상 중복 및 A+/A/B+ 우선순위 등급 추출용)
        grouped_rows = []
        for ticker, grp in raw_df.groupby("티커", sort=False):
            top_r = grp.iloc[0]
            best_rr = float(grp["손익비_수치"].max())
            avg_score = round(float(grp["적합도"].mean()), 1)
            max_score = round(float(grp["적합도"].max()), 1)
            cnt = int(top_r["중복 수"])
            badge = f"💎 {cnt}개 중복" if cnt >= 3 else (f"🔥 {cnt}개 중복" if cnt == 2 else "1개")
            grouped_rows.append({
                "소속 섹터": top_r.get("소속 섹터", "일반/기타"),
                "종목명": top_r["종목명"],
                "티커": ticker,
                "우선순위 등급": top_r.get("우선순위 등급", "⚪ C (단일신호)"),
                "우선순위_점수": int(top_r.get("우선순위_점수", 50)),
                "우선순위 전략": top_r.get("우선순위 전략", ""),
                "중복 수": cnt,
                "중복 등급": badge,
                "재무 등급": top_r["재무 등급"],
                "ROE(%)": top_r["ROE(%)"],
                "부채비율(%)": top_r["부채비율(%)"],
                "동시 포착 조건": top_r["동시 포착 조건"],
                "현재가": top_r["현재가"],
                "등락률(%)": top_r["등락률(%)"],
                "거래대금(억)": top_r["거래대금(억)"],
                "RSI(14)": top_r["RSI(14)"],
                "최고 손익비": f"1 : {best_rr}",
                "최고 적합도": max_score,
                "평균 적합도": avg_score,
                "대표 해석 요약": top_r["해석 요약"],
                "_sig": top_r["_sig"],
                "_all_sigs": top_r["_all_sigs"],
                "_fund": top_r["_fund"],
            })

        stock_df = (
            pd.DataFrame(grouped_rows).sort_values(["우선순위_점수", "중복 수", "최고 적합도"], ascending=[False, False, False]).reset_index(drop=True)
            if grouped_rows else pd.DataFrame()
        )

        total_before_fund = all_raw_df["티커"].nunique()
        total_stocks = len(stock_df)
        multi2_stocks = int((stock_df["중복 수"] >= 2).sum()) if not stock_df.empty else 0
        multi3_stocks = int((stock_df["중복 수"] >= 3).sum()) if not stock_df.empty else 0
        top_prio_cnt = int((stock_df["우선순위_점수"] >= 82).sum()) if not stock_df.empty else 0

        fund_badge_txt = (
            f" · 재무 필터 ON (ROE ≥ {min_roe:.0f}%, 부채 ≤ {max_de:.0f}%: {total_before_fund} → **{total_stocks}종목**)"
            if enable_fund_filter else " · 재무 필터 OFF (전체 표시)"
        )
        st.success(
            f"분석 완료 — 총 **{total_stocks}종목** ({len(raw_df)}건 신호) 포착 · "
            f"**기준봉 A+/A/B+ 우량: {top_prio_cnt}종목** · "
            f"**2개 이상 중복: {multi2_stocks}종목**{fund_badge_txt}"
        )

        # 상단 다중 필터 컨트롤 바 (중복 조건 + 우선순위 등급 + 보기 방식 + 섹터/차트 조건 필터)
        fc1, fc2, fc3, fc4, fc5 = st.columns([1.25, 1.15, 1.15, 1.05, 1.2])
        with fc1:
            overlap_mode = st.radio(
                "🎯 조건 중복 필터",
                ["🔥 2개 이상 중복만 보기", "전체 (1개 이상)", "💎 3개 이상 중복만 보기"],
                index=0 if multi2_stocks > 0 else 1,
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
            if df_in.empty or prio_filter == "전체 등급":
                return df_in
            if "A+/A/B+" in prio_filter:
                return df_in[df_in["우선순위_점수"] >= 82]
            if "A+ (1순위" in prio_filter:
                return df_in[df_in["우선순위_점수"] >= 100]
            if "A 이상" in prio_filter:
                return df_in[df_in["우선순위_점수"] >= 90]
            return df_in

        if stock_df.empty:
            view_df = pd.DataFrame()
            display_cols = []
        elif view_mode == "종목별 통합 요약 (중복 묶음)":
            view_df = stock_df[stock_df["중복 수"] >= min_cnt].copy()
            view_df = _apply_prio_filter(view_df)
            if selected_sec_filter != "전체 섹터":
                view_df = view_df[view_df["소속 섹터"].str.contains(selected_sec_filter, regex=False)]
            if selected_cond != "전체 (포함 조건 무관)":
                view_df = view_df[view_df["동시 포착 조건"].str.contains(selected_cond, regex=False)]
            view_df = view_df.reset_index(drop=True)
            display_cols = [
                "소속 섹터", "종목명", "티커", "우선순위 등급", "중복 등급", "재무 등급", "ROE(%)", "부채비율(%)",
                "동시 포착 조건", "현재가", "등락률(%)", "거래대금(억)", "RSI(14)", "최고 손익비", "최고 적합도", "대표 해석 요약"
            ]
        else:
            view_df = raw_df[raw_df["중복 수"] >= min_cnt].copy()
            view_df = _apply_prio_filter(view_df)
            if selected_sec_filter != "전체 섹터":
                view_df = view_df[view_df["소속 섹터"].str.contains(selected_sec_filter, regex=False)]
            if selected_cond != "전체 (포함 조건 무관)":
                view_df = view_df[view_df["포착 조건"] == selected_cond]
            view_df = view_df.reset_index(drop=True)
            display_cols = [
                "소속 섹터", "종목명", "티커", "우선순위 등급", "중복 수", "재무 등급", "ROE(%)", "부채비율(%)",
                "포착 조건", "현재가", "등락률(%)", "거래대금(억)", "RSI(14)", "예상 손익비", "적합도", "해석 요약"
            ]

        if view_df.empty:
            st.warning(
                f"현재 선택한 조건(**{overlap_mode}** / **{selected_cond}**)에 해당하는 종목이 없습니다. "
                "필터를 **'전체 (1개 이상)'**으로 변경하거나 사이드바 민감도를 조절해 보세요."
            )
        else:
            st.dataframe(
                view_df[display_cols],
                use_container_width=True,
                hide_index=True,
            )

            st.divider()
            st.subheader("📊 추세선 & 일목균형표 차트 검증")
            if view_mode == "종목별 통합 요약 (중복 묶음)":
                chart_choices = [f"[{r['소속 섹터']}] {r['종목명']} ({r['티커']}) — [{r['중복 등급']}] {r['동시 포착 조건']}" for _, r in view_df.iterrows()]
            else:
                chart_choices = [f"[{r['소속 섹터']}] {r['종목명']} ({r['티커']}) — {r['포착 조건']}" for _, r in view_df.iterrows()]

            selected_label = st.selectbox("상세 분석할 종목 선택", chart_choices)
            sel_idx = chart_choices.index(selected_label)
            sel_row = view_df.iloc[sel_idx]
            sel_ticker = sel_row["티커"]
            sel_df = data_store[sel_ticker]
            all_sigs = sel_row["_all_sigs"]

            # 다중 조건 포착 종목일 경우 차트에 그릴 기준 신호 선택 가능
            if len(all_sigs) > 1:
                sig_labels = [f"{s['type']} (적합도 {s['score']})" for s in all_sigs]
                chosen_sig_label = st.radio(
                    f"✨ 이 종목은 **{len(all_sigs)}개 조건**이 동시 포착되었습니다 — 차트·매매계획 기준 선택:",
                    sig_labels,
                    horizontal=True,
                    key=f"multi_sig_sel_{sel_ticker}",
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

            fig = plot_trend_chart_v16(sel_df, sel_row["종목명"], sel_ticker, sel_sig, show_ichimoku=show_ichi, holding_info=HOLDINGS_LEVEL_MAP.get(sel_ticker))
            st.plotly_chart(fig, use_container_width=True)

            plan = sel_sig["plan"]
            st.markdown(f"#### 🧭 자동 매매 계획 — `{sel_sig['type']}` 기준 (13장 원칙: 지지 진입 · 저항 진출)")
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("1차 진입가", f"{plan['entry']:,.2f}")
            c2.metric("2차 분할 지지", f"{plan['split2']:,.2f}")
            c3.metric("손절 기준", f"{plan['stop']:,.2f}")
            c4.metric("1차 목표(중단)", f"{plan['target1']:,.2f}")
            c5.metric("2차 목표(상단)", f"{plan['target2']:,.2f}")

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
        ### v16 핵심 업그레이드: 1.5배 거래량 장대양봉 기준봉(⑮) · A+/A/B+ 우선순위 · 5분·15분봉 스캔
        1. **⑮ 1.5배량 장대양봉 기준봉 시가 지지 진입 & 장대양 붕괴 시 반등 매도 경고 (`detect_marubozu_base_candle_pullback` 신규):**
           * 직전 20봉 평균 대비 **거래량 1.5배 이상(`1.5배량 ↑`)** 터진 꽉 찬 장대양봉의 **시가(빨간 점선)**를 생명선으로 작도합니다.
           * **되돌림 안 깨지면 → 진입!:** 기준봉 출현 후 1–5봉 눌림목에서 장대양봉 시가 위를 지키면 매수 타점으로 포착합니다.
           * **장대양 붕괴 시 → 반등 매도 경고:** 기준봉 시가 아래로 종가가 이탈하면 신규 진입을 차단하고, 무너진 시가 부근으로 반등할 때 **`🚨 장대양 붕괴 → 반등 매도 경고`**를 띄웁니다.
        2. **🏅 ⑧·⑫·⑭ 중복 시 매수·매도 우선순위 등급(`A+` / `A` / `B+`) 자동 계산 (`evaluate_combo_priority`):**
           * **`🏆 A+ (1순위)`:** `⑫ 골든크로스 첫눌림` + `⑮ 기준봉 시가 지지` 동시 충족
           * **`🥇 A (2순위)`:** `⑧ 20일선 돌파 상승 추세` + `⑮ 기준봉 시가 지지` 동시 충족
           * **`🥈 B+ (3순위)`:** `⑭ 돌파실패·피보나치(0.5–0.618)` + `⑮ 신규 기준봉 시가 지지` 동시 충족
        3. **⏱️ 일봉(`1d`) · 15분봉(`15m`) · 5분봉(`5m`) 멀티 타임프레임 & 🏦 토스증권 Open API 계좌 연동 완비:**
           * 장 초반 `9:30` 전후 5분·15분봉 기준봉 스캔과 토스증권 보유종목 평단·지지·익절선 자동 진단까지 한 화면에서 실행됩니다.
        """
    )
