import time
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
    page_title="차트 이론 통합 검색기 v10 (유망 섹터별 검색기 + CHoCH·피보나치 + 일목·추세선 + ROE·부채 필터)",
    page_icon="📈",
    layout="wide",
)

st.title("📈 차트 이론 통합 검색기 v10")
st.caption("2027 유망 섹터별 맞춤 검색 & 1차 200종목 고속 압축 → 2차 차트 이론 분석(⑩ CHoCH·피보나치 · 일목 · 20일선 · 7~15장) + 3차 ROE·부채비율 필터")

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
    for p in [5, 20, 60, 120]:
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


@st.cache_data(ttl=1800)
def fetch_ohlcv(ticker: str, days: int = 120) -> pd.DataFrame:
    """일봉 데이터 수집 (이평선·일목균형표 계산을 위해 여유 기간 확보 후 슬라이싱)"""
    end_dt = datetime.now() + timedelta(days=1)
    fetch_days = max(days + 150, 320)
    start_dt = end_dt - timedelta(days=int(fetch_days * 1.55))
    try:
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


# ---------------------------------------------------------
# 2단계: 일목균형표 + 4장·7~13장 통합 신호 탐지 & 매매 계획 산출 엔진
# ---------------------------------------------------------
def analyze_stock_v10(df: pd.DataFrame, vol_mult: float = 1.5, near_pct: float = 0.04, ma20_max_gap: float = 0.08):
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

    return signals, warnings


# ---------------------------------------------------------
# Plotly 인터랙티브 차트 (일목균형표 구름대 + 추세선 + 이평선 + RSI)
# ---------------------------------------------------------
def plot_trend_chart_v10(df: pd.DataFrame, name: str, ticker: str, sig: dict, show_ichimoku: bool = False):
    n = len(df)
    dates = df.index
    x_idx = np.arange(n)
    vp_levels = compute_volume_profile_levels(df)
    is_ma20_sig = (sig.get("ma20_break_idx") is not None)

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
    for ma_col, color in [("MA20", "#ff9800"), ("MA60", "#4caf50"), ("MA120", "#9c27b0")]:
        if ma_col in df.columns and df[ma_col].notna().any():
            lw = 2.4 if (ma_col == "MA20" and is_ma20_sig) else 1.0
            op = 0.95 if (ma_col == "MA20" and is_ma20_sig) else (0.35 if show_ichimoku else 0.65)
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
    st.header("⚙️ 3단계 통합 검색 설정")
    market_choice = st.selectbox(
        "대상 시장 / 섹터",
        [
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

    if "유망 섹터별" in market_choice:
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

    progress_bar = st.progress(0, text=f"🔍 2단계: 압축된 {len(target_dict)}종목 일봉 차트 이론 정밀 분석 중...")
    total = len(target_dict)
    completed = 0

    def process_one(item):
        name, ticker = item
        df = fetch_ohlcv(ticker, days=period_days)
        if df.empty:
            return name, ticker, df, [], [], {}
        sigs, warns = analyze_stock_v10(df, vol_mult=vol_mult, near_pct=near_pct, ma20_max_gap=ma20_max_gap)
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
    st.session_state["scan_results_v10"] = results
    st.session_state["data_store_v10"] = data_store
    st.session_state["warn_store_v10"] = warn_store
    st.session_state["stage1_summary_v10"] = stage1_summary


# ---------------------------------------------------------
# 결과 출력 (다중 필터 중복 추출 + 13장 매매 계획 카드)
# ---------------------------------------------------------
if "scan_results_v10" in st.session_state:
    results = st.session_state["scan_results_v10"]
    data_store = st.session_state["data_store_v10"]
    warn_store = st.session_state.get("warn_store_v10", {})
    s1_msg = st.session_state.get("stage1_summary_v10", "")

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

        all_raw_df = pd.DataFrame(enriched_results).sort_values(["중복 수", "적합도"], ascending=[False, False]).reset_index(drop=True)
        raw_df = all_raw_df[all_raw_df["_fund_pass"]].reset_index(drop=True) if enable_fund_filter else all_raw_df

        # 종목 단위 요약 데이터프레임 생성 (2개 이상 중복 필터 추출용)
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
            pd.DataFrame(grouped_rows).sort_values(["중복 수", "최고 적합도"], ascending=[False, False]).reset_index(drop=True)
            if grouped_rows else pd.DataFrame()
        )

        total_before_fund = all_raw_df["티커"].nunique()
        total_stocks = len(stock_df)
        multi2_stocks = int((stock_df["중복 수"] >= 2).sum()) if not stock_df.empty else 0
        multi3_stocks = int((stock_df["중복 수"] >= 3).sum()) if not stock_df.empty else 0

        fund_badge_txt = (
            f" · 재무 필터 ON (ROE ≥ {min_roe:.0f}%, 부채 ≤ {max_de:.0f}%: {total_before_fund} → **{total_stocks}종목**)"
            if enable_fund_filter else " · 재무 필터 OFF (전체 표시)"
        )
        st.success(
            f"분석 완료 — 총 **{total_stocks}종목** ({len(raw_df)}건 신호) 포착 · "
            f"**2개 이상 중복: {multi2_stocks}종목** / **3개 이상 중복: {multi3_stocks}종목**{fund_badge_txt}"
        )

        # 상단 다중 필터 컨트롤 바 (중복 조건 + 보기 방식 + 섹터 필터 + 차트 조건 필터)
        fc1, fc2, fc3, fc4 = st.columns([1.3, 1.2, 1.1, 1.2])
        with fc1:
            overlap_mode = st.radio(
                "🎯 조건 중복 필터 (핵심 유력주 추출)",
                ["🔥 2개 이상 중복만 보기", "전체 (1개 이상)", "💎 3개 이상 중복만 보기"],
                index=0 if multi2_stocks > 0 else 1,
                horizontal=True,
            )
        with fc2:
            view_mode = st.radio(
                "📋 결과 표 보기 방식",
                ["종목별 통합 요약 (중복 묶음)", "신호별 전체 펼치기"],
                index=0,
                horizontal=True,
            )
        with fc3:
            sec_tokens = set()
            if not raw_df.empty and "소속 섹터" in raw_df.columns:
                for val in raw_df["소속 섹터"].dropna().unique():
                    for part in str(val).split(" / "):
                        sec_tokens.add(part.strip())
            sec_options = ["전체 섹터"] + sorted(sec_tokens)
            selected_sec_filter = st.selectbox("🧭 소속 섹터 필터", sec_options)
        with fc4:
            cond_list = sorted(raw_df["포착 조건"].unique().tolist()) if not raw_df.empty else []
            cond_options = ["전체 (포함 조건 무관)"] + cond_list
            selected_cond = st.selectbox("📐 특정 차트 조건 필터", cond_options)

        min_cnt = 2 if "2개 이상" in overlap_mode else (3 if "3개 이상" in overlap_mode else 1)

        if stock_df.empty:
            view_df = pd.DataFrame()
            display_cols = []
        elif view_mode == "종목별 통합 요약 (중복 묶음)":
            view_df = stock_df[stock_df["중복 수"] >= min_cnt].copy()
            if selected_sec_filter != "전체 섹터":
                view_df = view_df[view_df["소속 섹터"].str.contains(selected_sec_filter, regex=False)]
            if selected_cond != "전체 (포함 조건 무관)":
                view_df = view_df[view_df["동시 포착 조건"].str.contains(selected_cond, regex=False)]
            view_df = view_df.reset_index(drop=True)
            display_cols = [
                "소속 섹터", "종목명", "티커", "중복 등급", "재무 등급", "ROE(%)", "부채비율(%)", "동시 포착 조건",
                "현재가", "등락률(%)", "거래대금(억)", "RSI(14)", "최고 손익비", "최고 적합도", "대표 해석 요약"
            ]
        else:
            view_df = raw_df[raw_df["중복 수"] >= min_cnt].copy()
            if selected_sec_filter != "전체 섹터":
                view_df = view_df[view_df["소속 섹터"].str.contains(selected_sec_filter, regex=False)]
            if selected_cond != "전체 (포함 조건 무관)":
                view_df = view_df[view_df["포착 조건"] == selected_cond]
            view_df = view_df.reset_index(drop=True)
            display_cols = [
                "소속 섹터", "종목명", "티커", "중복 수", "재무 등급", "ROE(%)", "부채비율(%)", "포착 조건",
                "현재가", "등락률(%)", "거래대금(억)", "RSI(14)", "예상 손익비", "적합도", "해석 요약"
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

            fig = plot_trend_chart_v10(sel_df, sel_row["종목명"], sel_ticker, sel_sig, show_ichimoku=show_ichi)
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
        ### v10 핵심 업그레이드: 2027 유망 섹터별 맞춤 검색기 추가
        1. **🔥 6대 유망 섹터별 맞춤 검색 (`PROMISING_SECTORS` 신규):**
           * 사이드바에서 **`🔥 2027 유망 섹터별 맞춤 검색 (국내 · 미국)`**을 선택하면 아래 6대 주도 섹터(총 112개 핵심 종목)를 **단독 또는 복수 선택**하여 10가지 차트 이론 신호와 ROE·부채비율 기준으로 즉시 일괄 스캔합니다.
           * **🤖 휴머노이드 · 산업용 로봇 (국내 25종목):** 레인보우로보틱스, 로보티즈, 삼현, 두산로보틱스, 해성에어로보틱스 등
           * **⚡ AI 전력기기 · 원자력 · ESS (국내 15종목):** HD현대일렉트릭, 효성중공업, LS ELECTRIC, 두산에너빌리티, 한전기술 등
           * **🧬 바이오 · 헬스케어 · 의료기기 (국내 15종목):** 삼성바이오로직스, 알테오젠, 셀트리온, 유한양행, 리가켐바이오, 클래시스 등
           * **💎 AI 반도체 핵심 · 차별화 소부장 (국내 18종목):** 삼성전자, SK하이닉스, 리노공업, 한미반도체, HPSP, 주성엔지니어링, 칩스앤미디어 등
           * **🛡️ K-방산 · 조선 · 고배당 금융 (국내 15종목):** 한화에어로스페이스, LIG넥스원, 현대로템, HD현대중공업, KB금융, 메리츠금융지주 등
           * **🇺🇸 미국 2027 주도 섹터 (24종목):** NVIDIA, Broadcom, TSMC, GE Vernova, Vertiv, Constellation Energy, Tesla, Eli Lilly 등
        2. **🧭 결과 표 `소속 섹터` 자동 태깅 & 섹터 필터 바:**
           * 여러 섹터를 동시에 돌리거나 KOSPI·KOSDAQ 전 종목(200개 압축)을 스캔해도 각 종목의 **소속 섹터**가 자동 표시되며, 결과 상단 드롭다운에서 섹터별로 즉시 좁혀볼 수 있습니다.
        3. **📐 10대 차트 신호 + 🏦 yfinance ROE·부채비율 3단계 통합 파이프라인:**
           * **⑩ CHoCH·피보나치(0.5–0.618) 눌림목 · ⑨ 일목균형표 구름 위 마감 · ⑧ 20일선 돌파 · ② 파란 지붕 돌파** 중복 포착 종목 중 재무 우량주까지 한 번에 선별합니다.
        """
    )
