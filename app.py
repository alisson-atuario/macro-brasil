"""
╔══════════════════════════════════════════════════════════════╗
║         PAINEL MACRO BRASIL — Dashboard ao Vivo              ║
║  Indicadores macroeconômicos brasileiros em tempo real       ║
╚══════════════════════════════════════════════════════════════╝
Fontes: Banco Central do Brasil (SGS/BACEN) + Yahoo Finance
"""

import time
import warnings
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# CONFIGURAÇÃO DA PÁGINA
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Painel Macro Brasil",
    page_icon="🇧🇷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# ESTILOS CUSTOMIZADOS (tema escuro clean)
# ─────────────────────────────────────────────
st.markdown(
    """
    <style>
    .stApp { background-color: #0e1117; }

    .kpi-card {
        background: linear-gradient(135deg, #1a1f2e 0%, #16213e 100%);
        border: 1px solid #2d3561;
        border-radius: 12px;
        padding: 20px 24px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.4);
        margin-bottom: 8px;
    }
    .kpi-label {
        color: #7b8cde;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 6px;
    }
    .kpi-value {
        color: #ffffff;
        font-size: 1.8rem;
        font-weight: 700;
        line-height: 1.1;
    }
    .kpi-delta { font-size: 0.78rem; margin-top: 6px; }
    .kpi-delta.pos { color: #00d4a1; }
    .kpi-delta.neg { color: #ff6b6b; }
    .kpi-delta.neu { color: #7b8cde; }

    .section-title {
        color: #7b8cde;
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 2px;
        text-transform: uppercase;
        border-left: 3px solid #7b8cde;
        padding-left: 10px;
        margin: 24px 0 12px 0;
    }

    /* Badge de fonte no card customizado */
    .badge-custom {
        display: inline-block;
        background: #2d3561;
        color: #7b8cde;
        font-size: 0.6rem;
        padding: 1px 6px;
        border-radius: 4px;
        margin-top: 4px;
        letter-spacing: 0.5px;
    }

    [data-testid="stSidebar"] {
        background-color: #0d1117;
        border-right: 1px solid #21262d;
    }

    #MainMenu, footer { visibility: hidden; }

    .footer-ts {
        color: #444c56;
        font-size: 0.7rem;
        text-align: center;
        margin-top: 40px;
        padding-top: 16px;
        border-top: 1px solid #21262d;
    }

    /* Caixa de ajuda na sidebar */
    .help-box {
        background: #111827;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 10px 12px;
        font-size: 0.72rem;
        color: #7b8cde;
        line-height: 1.6;
        margin-top: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────
# CATÁLOGO DE INDICADORES PRÉ-DEFINIDOS
# ─────────────────────────────────────────────
# Cada entrada: (label_display, fonte, id, coluna_df, sufixo, cor, decimais, prefixo)
CATALOGO_SGS = {
    "SELIC diária":           (4189,  "%",   "#7b8cde", 2, ""),
    "IPCA mensal":            (13522, "%",   "#00d4a1", 2, ""),
    "Câmbio USD/BRL":         (1,     " R$", "#ffd166", 4, ""),
    "Inadimplência PF":       (21082, "%",   "#ff9f1c", 2, ""),
    "IGP-M mensal":           (189,   "%",   "#c77dff", 2, ""),
    "Dívida Pública / PIB":   (13762, "%",   "#f72585", 2, ""),
    "Crédito Total / PIB":    (20616, "%",   "#4cc9f0", 2, ""),
    "IBC-Br (proxy PIB)":     (24363, "",    "#90e0ef", 2, ""),
    "Inadimplência PJ":       (21083, "%",   "#ff6b6b", 2, ""),
    "Reservas Internacionais":(13621, " bi", "#06d6a0", 1, "US$"),
    "Resultado Primário":     (5793,  " bi", "#ef476f", 1, "R$"),
    "Concessões de Crédito PF":(20623,"%",   "#b5e48c", 2, ""),
}

CATALOGO_YF = {
    "IBOVESPA":   ("^BVSP",     " pts", "#ef476f", 0, ""),
    "Dólar (BRL=X)": ("BRL=X",  " R$",  "#ffd166", 4, ""),
    "IMAB11 (ETF IMA-B)": ("IMAB11.SA", " R$", "#06d6a0", 2, ""),
    "SMALL11 (Small Caps)":("SMALL11.SA"," R$","#c77dff", 2, ""),
    "BOVA11 (ETF Ibov)":  ("BOVA11.SA", " R$","#ef476f", 2, ""),
    "VALE3":              ("VALE3.SA",  " R$","#4cc9f0", 2, ""),
    "PETR4":              ("PETR4.SA",  " R$","#f72585", 2, ""),
    "ITUB4":              ("ITUB4.SA",  " R$","#90e0ef", 2, ""),
    "Bitcoin (BTC-USD)":  ("BTC-USD",   " US$","#ffd166",0, ""),
    "S&P 500":            ("^GSPC",     " pts","#00d4a1",0, ""),
}

PERIODOS = {
    "6 meses": 180,
    "1 ano":   365,
    "2 anos":  730,
    "5 anos":  1825,
}

CORES_EXTRA = [
    "#a8dadc","#e63946","#457b9d","#2a9d8f","#e9c46a",
    "#f4a261","#264653","#e76f51","#8ecae6","#219ebc",
]

# ─────────────────────────────────────────────
# FUNÇÕES DE COLETA
# ─────────────────────────────────────────────

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_sgs(codigo: int, dias: int) -> pd.DataFrame:
    """Busca série SGS/BACEN. Tenta python-bcb; fallback para API REST."""
    inicio = (datetime.today() - timedelta(days=dias)).strftime("%d/%m/%Y")
    fim    = datetime.today().strftime("%d/%m/%Y")

    try:
        from bcb import sgs
        df = sgs.get(codigo, start=inicio, end=fim)
        if isinstance(df, pd.DataFrame):
            df.columns = ["valor"]
        else:
            df = df.to_frame(name="valor")
        df.index = pd.to_datetime(df.index)
        return df.dropna()
    except Exception:
        pass

    try:
        import requests
        url = (
            f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
            f"?formato=json&dataInicial={inicio}&dataFinal={fim}"
        )
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        raw = r.json()
        df = pd.DataFrame(raw)
        df["data"]  = pd.to_datetime(df["data"], format="%d/%m/%Y")
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
        return df.set_index("data")[["valor"]].dropna()
    except Exception as e:
        return pd.DataFrame(columns=["valor"])


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_yfinance(ticker: str, dias: int) -> pd.DataFrame:
    """
    Busca histórico de preços via yfinance.

    Correção de timezone: yfinance retorna índices em UTC para ativos 24h
    (cripto, forex). Convertemos para America/Sao_Paulo e normalizamos para
    date-only, evitando que um dado de 22/06 às 23h UTC apareça como 23/06.
    Também descartamos qualquer data futura em relação a hoje (BRT).
    """
    try:
        p = {180: "6mo", 365: "1y", 730: "2y", 1825: "5y"}.get(dias, "1y")
        df = yf.download(ticker, period=p, auto_adjust=True, progress=False)
        if df.empty:
            return pd.DataFrame(columns=["Close"])
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # ── Normalização de timezone ──────────────────────────────────────
        idx = pd.to_datetime(df.index)
        if idx.tz is not None:
            # Converte UTC → BRT (America/Sao_Paulo) e remove tz
            idx = idx.tz_convert("America/Sao_Paulo").tz_localize(None)
        # Normaliza para meia-noite (elimina componente de hora)
        idx = idx.normalize()
        df.index = idx

        # Remove datas futuras (proteção contra artefatos de timezone)
        hoje_brt = pd.Timestamp.now().normalize()
        df = df[df.index <= hoje_brt]

        return df[["Close"]].dropna()
    except Exception:
        return pd.DataFrame(columns=["Close"])


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_sgs_custom(codigo: int, dias: int) -> pd.DataFrame:
    """Wrapper para séries SGS customizadas (cache separado por código)."""
    return fetch_sgs(codigo, dias)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_yf_custom(ticker: str, dias: int) -> pd.DataFrame:
    """Wrapper para tickers yfinance customizados (cache separado por ticker)."""
    return fetch_yfinance(ticker, dias)


# ─────────────────────────────────────────────
# UTILITÁRIOS
# ─────────────────────────────────────────────

def ultimo_valor(df: pd.DataFrame, coluna: str = "valor") -> float | None:
    if df.empty or coluna not in df.columns:
        return None
    return df[coluna].dropna().iloc[-1]


def variacao_pct(df: pd.DataFrame, coluna: str = "valor", janela: int = 1) -> float | None:
    s = df[coluna].dropna() if not df.empty and coluna in df.columns else pd.Series(dtype=float)
    if len(s) < janela + 1:
        return None
    return ((s.iloc[-1] / s.iloc[-(janela + 1)]) - 1) * 100


def ipca_acumulado_12m(df_ipca: pd.DataFrame) -> float | None:
    if df_ipca.empty:
        return None
    s = df_ipca["valor"].dropna().tail(12)
    if len(s) == 0:
        return None
    return (np.prod(1 + s / 100) - 1) * 100


def fmt_num(val, decimais=2, prefixo="", sufixo="") -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "—"
    return f"{prefixo}{val:,.{decimais}f}{sufixo}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_kpi(label, valor, delta=None, delta_tipo="neu", badge=None):
    badge_html = f'<div class="badge-custom">{badge}</div>' if badge else ""
    delta_html = f'<div class="kpi-delta {delta_tipo}">{delta}</div>' if delta else ""
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{valor}</div>
            {delta_html}{badge_html}
        </div>""",
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────
# GRÁFICOS
# ─────────────────────────────────────────────

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#111827",
    font=dict(color="#c9d1d9", family="Inter, sans-serif", size=12),
    margin=dict(l=10, r=10, t=36, b=10),
    hovermode="x unified",
    xaxis=dict(gridcolor="#21262d", showgrid=True, zeroline=False),
    yaxis=dict(gridcolor="#21262d", showgrid=True, zeroline=False),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#21262d"),
)


def grafico_linha(df, coluna, titulo, cor="#7b8cde", sufixo_y="", fill=True):
    fig = go.Figure()
    if df.empty or coluna not in df.columns:
        fig.add_annotation(text="Dados indisponíveis", x=0.5, y=0.5, showarrow=False,
                           font=dict(color="#444c56"))
        fig.update_layout(**PLOTLY_LAYOUT, title=titulo)
        return fig
    s = df[coluna].dropna()
    if fill:
        margem = (s.max() - s.min()) * 0.05
        y_base = s.min() - margem
        fig.add_trace(go.Scatter(
            x=s.index, y=[y_base] * len(s),
            mode="lines", line=dict(width=0),
            showlegend=False, hoverinfo="skip",
        ))
    fig.add_trace(go.Scatter(
        x=s.index, y=s.values, mode="lines", name=titulo,
        line=dict(color=cor, width=2),
        fill="tonexty" if fill else None,
        fillcolor=("rgba({},{},{},0.12)".format(int(cor[1:3],16),int(cor[3:5],16),int(cor[5:7],16))) if fill else None,
        hovertemplate=f"%{{x|%d/%m/%Y}}<br><b>%{{y:.2f}}{sufixo_y}</b><extra></extra>",
    ))
    fig.update_layout(**PLOTLY_LAYOUT, title=dict(text=titulo, font=dict(size=13, color="#e6edf3")))
    return fig


def heatmap_correlacao(dados: dict) -> go.Figure:
    df = pd.DataFrame(dados).dropna()
    fig = go.Figure()
    if df.empty or df.shape[1] < 2:
        fig.add_annotation(text="Dados insuficientes (mín. 2 indicadores ativos)",
                           x=0.5, y=0.5, showarrow=False, font=dict(color="#444c56"))
        fig.update_layout(**PLOTLY_LAYOUT, title="Correlação entre Indicadores")
        return fig
    corr = df.corr()
    labels = corr.columns.tolist()
    fig.add_trace(go.Heatmap(
        z=corr.values, x=labels, y=labels,
        colorscale=[[0.0,"#ff6b6b"],[0.5,"#1a1f2e"],[1.0,"#00d4a1"]],
        zmid=0, zmin=-1, zmax=1,
        text=np.round(corr.values, 2), texttemplate="%{text}",
        hovertemplate="%{x} × %{y}<br>Correlação: <b>%{z:.2f}</b><extra></extra>",
        showscale=True,
        colorbar=dict(tickfont=dict(color="#c9d1d9"), thickness=14),
    ))
    fig.update_layout(**PLOTLY_LAYOUT,
        title=dict(text="Matriz de Correlação — Indicadores Macro",
                   font=dict(size=13, color="#e6edf3")))
    return fig


# ─────────────────────────────────────────────
# PARSER DE ENTRADAS CUSTOMIZADAS
# ─────────────────────────────────────────────

def parse_custom_entries(texto: str) -> tuple[list[dict], list[str]]:
    """
    Lê o campo de texto livre e retorna listas de indicadores customizados.

    Formatos aceitos (uma entrada por linha):
      SGS:4390:Nome do indicador
      SGS:4390               ← nome gerado automaticamente
      PETR4.SA               ← ticker yfinance (detectado automaticamente)
      ^GSPC
      BTC-USD:Bitcoin

    Retorna:
      entries  — lista de dicts com chaves: tipo, id, label
      erros    — lista de mensagens de erro de parsing
    """
    entries, erros = [], []
    if not texto.strip():
        return entries, erros

    for linha in texto.strip().splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue

        partes = [p.strip() for p in linha.split(":")]

        # Formato SGS:codigo ou SGS:codigo:nome
        if partes[0].upper() == "SGS":
            if len(partes) < 2:
                erros.append(f'Linha inválida: "{linha}" — use SGS:CODIGO ou SGS:CODIGO:Nome')
                continue
            try:
                codigo = int(partes[1])
            except ValueError:
                erros.append(f'Código SGS inválido: "{partes[1]}"')
                continue
            label = partes[2] if len(partes) >= 3 else f"SGS {codigo}"
            entries.append({"tipo": "sgs", "id": codigo, "label": label})

        # Formato ticker:Nome ou só ticker (yfinance)
        else:
            ticker = partes[0]
            label  = partes[1] if len(partes) >= 2 else ticker
            entries.append({"tipo": "yf", "id": ticker, "label": label})

    return entries, erros


# ─────────────────────────────────────────────
# ══ SIDEBAR ══
# ─────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🇧🇷 Macro Brasil")
    st.markdown("---")

    # ── Período ──────────────────────────────
    periodo_label = st.radio(
        "📅 Período de análise",
        options=list(PERIODOS.keys()),
        index=1,
    )
    dias = PERIODOS[periodo_label]

    st.markdown("---")

    # ── Seletor de indicadores SGS ────────────
    st.markdown("**📡 Indicadores BACEN (SGS)**")
    sgs_ativos = st.multiselect(
        label="Séries ativas",
        options=list(CATALOGO_SGS.keys()),
        default=["SELIC diária", "IPCA mensal", "Câmbio USD/BRL", "Inadimplência PF"],
        help="Selecione quais séries do BACEN exibir no dashboard.",
        label_visibility="collapsed",
    )

    st.markdown("**📈 Indicadores Yahoo Finance**")
    yf_ativos = st.multiselect(
        label="Tickers ativos",
        options=list(CATALOGO_YF.keys()),
        default=["IBOVESPA", "Dólar (BRL=X)", "IMAB11 (ETF IMA-B)"],
        help="Selecione quais tickers de mercado exibir.",
        label_visibility="collapsed",
    )

    st.markdown("---")

    # ── Campo de indicadores customizados ─────
    st.markdown("**➕ Adicionar indicadores**")
    st.markdown(
        '<div class="help-box">'
        '<b>Formatos aceitos</b> (um por linha):<br>'
        '<code>SGS:4390</code> — série BACEN<br>'
        '<code>SGS:4390:Meu Nome</code> — com rótulo<br>'
        '<code>MGLU3.SA</code> — ação (yfinance)<br>'
        '<code>^GSPC:S&P 500</code> — ticker com nome<br>'
        '<code>BTC-USD</code> — criptomoeda<br>'
        '<span style="color:#444c56">Linhas com # são ignoradas</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    texto_custom = st.text_area(
        label="Indicadores customizados",
        placeholder="SGS:4390\nMGLU3.SA\n^GSPC:S&P 500",
        height=130,
        label_visibility="collapsed",
        key="custom_input",
    )

    custom_entries, parse_erros = parse_custom_entries(texto_custom)

    if parse_erros:
        for e in parse_erros:
            st.warning(f"⚠️ {e}")

    if custom_entries:
        st.success(f"✅ {len(custom_entries)} indicador(es) customizado(s) detectado(s)")

    st.markdown("---")

    # ── Auto-refresh ──────────────────────────
    auto_refresh = st.checkbox("🔄 Atualização automática (60s)", value=True)

    st.markdown("---")
    st.markdown(
        "<small style='color:#444c56'>Painel Macro Brasil<br>"
        "Dados com atraso de até 1h.</small>",
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.caption("Contato")
    st.markdown(":material/language: [Portfolio](https://alisson-atuario.github.io/)")
    st.markdown(":material/person: [LinkedIn](https://www.linkedin.com/in/alisson-ursulino-a746471a4/)")
    st.markdown(":material/alternate_email: [alisson.atuario@gmail.com](mailto:alisson.atuario@gmail.com)")


# ─────────────────────────────────────────────
# CABEÇALHO
# ─────────────────────────────────────────────

col_t1, col_t2 = st.columns([3, 1])
with col_t1:
    total_ind = len(sgs_ativos) + len(yf_ativos) + len(custom_entries)
    st.markdown(
        "<h1 style='color:#e6edf3; font-size:1.8rem; margin:0; font-weight:700'>"
        "📊 Painel Macroeconômico Brasil</h1>"
        f"<p style='color:#7b8cde; font-size:0.85rem; margin:4px 0 0 0'>"
        f"{total_ind} indicadores ativos · BACEN (SGS) + Yahoo Finance</p>",
        unsafe_allow_html=True,
    )
with col_t2:
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    st.markdown(
        f"<div style='text-align:right; color:#444c56; font-size:0.75rem; margin-top:8px'>"
        f"Atualizado em<br><b style='color:#7b8cde'>{ts}</b></div>",
        unsafe_allow_html=True,
    )

st.markdown("<hr style='border-color:#21262d; margin:12px 0 20px 0'>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# COLETA DE DADOS — ATIVOS
# ─────────────────────────────────────────────

# Monta lista unificada de indicadores a buscar
# Cada item: dict com chaves tipo, label, id_fetch, coluna, sufixo, cor, decimais, prefixo, fonte

def build_indicadores() -> list[dict]:
    ind = []
    cor_idx = 0

    for label in sgs_ativos:
        cod, suf, cor, dec, pref = CATALOGO_SGS[label]
        ind.append(dict(tipo="sgs", label=label, id_fetch=cod,
                        coluna="valor", sufixo=suf, cor=cor,
                        decimais=dec, prefixo=pref, fonte="BACEN SGS"))

    for label in yf_ativos:
        ticker, suf, cor, dec, pref = CATALOGO_YF[label]
        ind.append(dict(tipo="yf", label=label, id_fetch=ticker,
                        coluna="Close", sufixo=suf, cor=cor,
                        decimais=dec, prefixo=pref, fonte="Yahoo Finance"))

    for entry in custom_entries:
        cor = CORES_EXTRA[cor_idx % len(CORES_EXTRA)]
        cor_idx += 1
        if entry["tipo"] == "sgs":
            ind.append(dict(tipo="sgs", label=entry["label"], id_fetch=entry["id"],
                            coluna="valor", sufixo="", cor=cor,
                            decimais=2, prefixo="", fonte=f"SGS {entry['id']}"))
        else:
            ind.append(dict(tipo="yf", label=entry["label"], id_fetch=entry["id"],
                            coluna="Close", sufixo="", cor=cor,
                            decimais=2, prefixo="", fonte=entry["id"]))

    return ind


indicadores = build_indicadores()

# Aviso se nada selecionado
if not indicadores:
    st.info("👈 Selecione ao menos um indicador na sidebar para começar.")
    st.stop()

# Busca dados com spinner
dados_cache: dict[str, pd.DataFrame] = {}
with st.spinner(f"🔄 Carregando {len(indicadores)} indicadores..."):
    for ind in indicadores:
        chave = f"{ind['tipo']}_{ind['id_fetch']}"
        if chave not in dados_cache:
            if ind["tipo"] == "sgs":
                dados_cache[chave] = fetch_sgs(int(ind["id_fetch"]), dias)
            else:
                dados_cache[chave] = fetch_yfinance(str(ind["id_fetch"]), dias)
        ind["df"] = dados_cache[chave]


# ─────────────────────────────────────────────
# LINHA 1 — KPIs AO VIVO (grade dinâmica)
# ─────────────────────────────────────────────

st.markdown('<div class="section-title">KPIs ao vivo</div>', unsafe_allow_html=True)

N_COLS = 4
rows = [indicadores[i:i+N_COLS] for i in range(0, len(indicadores), N_COLS)]

for row in rows:
    cols = st.columns(N_COLS)
    for col, ind in zip(cols, row):
        with col:
            df  = ind["df"]
            val = ultimo_valor(df, ind["coluna"])

            # IPCA acumulado 12m especial
            if ind["id_fetch"] == 13522 and ind["tipo"] == "sgs":
                val = ipca_acumulado_12m(df)
                label_display = "IPCA Acum. 12m"
            else:
                label_display = ind["label"]

            delta = variacao_pct(df, ind["coluna"], janela=1)
            if delta is not None:
                d_tipo = "pos" if delta > 0 else "neg"
                d_str  = fmt_num(delta, sufixo="% hoje")
            else:
                d_tipo, d_str = "neu", None

            render_kpi(
                label=label_display,
                valor=fmt_num(val, ind["decimais"], ind["prefixo"], ind["sufixo"]),
                delta=d_str,
                delta_tipo=d_tipo,
                badge=ind["fonte"] if ind in custom_entries else None,
            )
    # Preenche colunas vazias no final da linha
    for col in cols[len(row):]:
        with col:
            st.empty()


# ─────────────────────────────────────────────
# LINHA 2 — GRÁFICOS HISTÓRICOS (grade 2 colunas)
# ─────────────────────────────────────────────

st.markdown('<div class="section-title">Evolução Histórica</div>', unsafe_allow_html=True)

grafico_pairs = [indicadores[i:i+2] for i in range(0, len(indicadores), 2)]

for pair in grafico_pairs:
    cols = st.columns(2)
    for col, ind in zip(cols, pair):
        with col:
            titulo = f"{ind['label']} — {periodo_label}"
            st.plotly_chart(
                grafico_linha(ind["df"], ind["coluna"], titulo,
                              ind["cor"], ind["sufixo"]),
                use_container_width=True,
            )
    if len(pair) == 1:
        cols[1].empty()


# ─────────────────────────────────────────────
# LINHA 3 — HEATMAP DE CORRELAÇÃO
# ─────────────────────────────────────────────

st.markdown('<div class="section-title">Correlação entre Indicadores</div>', unsafe_allow_html=True)


def alinhar_series_corr(indicadores: list[dict]) -> dict:
    resultado = {}
    for ind in indicadores:
        df = ind["df"]
        col = ind["coluna"]
        if df.empty or col not in df.columns:
            continue
        s = df[col].dropna().resample("ME").last().dropna()
        if len(s) >= 3:
            # Trunca label para o heatmap não ficar largo demais
            lbl = ind["label"][:20] + "…" if len(ind["label"]) > 20 else ind["label"]
            resultado[lbl] = s
    return resultado


series_corr = alinhar_series_corr(indicadores)

col_hm, col_exp = st.columns([2, 1])

with col_hm:
    st.plotly_chart(heatmap_correlacao(series_corr), use_container_width=True)

with col_exp:
    st.markdown(
        """
        <div style='background:#1a1f2e; border:1px solid #2d3561; border-radius:10px; padding:20px'>
        <p style='color:#7b8cde; font-size:0.7rem; font-weight:700; letter-spacing:1.5px;
           text-transform:uppercase; margin:0 0 12px 0'>Como interpretar</p>
        <p style='color:#c9d1d9; font-size:0.82rem; line-height:1.7'>
        <b style='color:#00d4a1'>+1,0</b> → correlação positiva perfeita<br>
        <b style='color:#ff6b6b'>−1,0</b> → correlação negativa perfeita<br>
        <b style='color:#7b8cde'>0,0</b> → sem correlação linear
        </p>
        <hr style='border-color:#2d3561; margin:12px 0'>
        <p style='color:#c9d1d9; font-size:0.82rem; line-height:1.7'>
        📌 Séries reamostradas <b>mensalmente</b> para compatibilizar frequências diferentes.<br><br>
        📌 Necessário mínimo de <b>3 pontos</b> por série para entrar na matriz.
        </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────
# TABELA DE DADOS BRUTOS (expansível)
# ─────────────────────────────────────────────

with st.expander("📋 Dados brutos recentes (últimos 30 registros por indicador)"):
    tab_labels = [ind["label"] for ind in indicadores]
    tabs = st.tabs(tab_labels)

    for tab, ind in zip(tabs, indicadores):
        with tab:
            df  = ind["df"]
            col = ind["coluna"]
            if not df.empty and col in df.columns:
                exibir = df[[col]].tail(30).sort_index(ascending=False).copy()
                exibir.index = exibir.index.strftime("%d/%m/%Y")
                exibir.columns = [ind["label"]]
                st.dataframe(exibir, use_container_width=True)
            else:
                st.info(f"Sem dados disponíveis para {ind['label']}.")


# ─────────────────────────────────────────────
# RODAPÉ
# ─────────────────────────────────────────────

st.markdown(
    "<div class='footer-ts'>"
    "Painel Macro Brasil · Dados: BACEN (SGS) + Yahoo Finance · "
    "Cache renovado a cada 60 min · "
    f"Build: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    "</div>",
    unsafe_allow_html=True,
)

if auto_refresh:
    time.sleep(60)
    st.rerun()
