"""
╔══════════════════════════════════════════════════════════════╗
║          MACRO BRASIL — Prefect Flow                         ║
║  Extração diária de dados BACEN + yFinance com cache local   ║
╚══════════════════════════════════════════════════════════════╝
Agendamento: diário às 08h (BRT = UTC-3)
Execução:    prefect worker start --pool "macro-pool"
"""

import json
import os
import warnings
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf
from prefect import flow, get_run_logger, task
from prefect.schedules import CronSchedule

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# CONFIGURAÇÕES
# ─────────────────────────────────────────────

CACHE_DIR = Path(__file__).parent.parent / "data"
CACHE_DIR.mkdir(exist_ok=True)

SGS_SERIES = {
    "selic":        4189,
    "ipca":         13522,
    "cambio_usd":   1,
    "inadimplencia": 21082,
}

YFINANCE_TICKERS = {
    "ibovespa": "^BVSP",
    "dolar":    "BRL=X",
    "imab11":   "IMAB11.SA",
}

JANELA_ANOS = 5  # anos de histórico mantidos no cache


# ─────────────────────────────────────────────
# TASKS — BACEN
# ─────────────────────────────────────────────

@task(
    name="fetch-bacen-sgs",
    retries=3,
    retry_delay_seconds=30,
    description="Extrai série histórica do SGS/BACEN via API REST",
)
def fetch_bacen_series(nome: str, codigo: int, anos: int = JANELA_ANOS) -> dict:
    """
    Faz requisição à API REST do BACEN e retorna dict serializável.

    Args:
        nome:   identificador amigável da série (ex: 'selic')
        codigo: código SGS da série
        anos:   quantidade de anos retroativos

    Returns:
        dict com keys 'nome', 'codigo', 'dados' (list de {data, valor})
    """
    import requests

    logger = get_run_logger()
    inicio = (datetime.today() - timedelta(days=anos * 365)).strftime("%d/%m/%Y")
    fim    = datetime.today().strftime("%d/%m/%Y")

    url = (
        f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
        f"?formato=json&dataInicial={inicio}&dataFinal={fim}"
    )

    logger.info(f"📡 Buscando série {nome} (cód. {codigo}) de {inicio} até {fim}")

    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        dados = r.json()
        logger.info(f"✅ {nome}: {len(dados)} registros recebidos")
        return {"nome": nome, "codigo": codigo, "dados": dados, "status": "ok"}
    except Exception as e:
        logger.error(f"❌ Falha ao buscar {nome}: {e}")
        return {"nome": nome, "codigo": codigo, "dados": [], "status": "erro", "msg": str(e)}


@task(
    name="fetch-yfinance",
    retries=2,
    retry_delay_seconds=15,
    description="Extrai histórico de preços via yfinance",
)
def fetch_yfinance_task(nome: str, ticker: str, anos: int = JANELA_ANOS) -> dict:
    """
    Baixa histórico de preço de fechamento via Yahoo Finance.

    Args:
        nome:   identificador amigável (ex: 'ibovespa')
        ticker: símbolo no Yahoo Finance (ex: '^BVSP')
        anos:   quantidade de anos retroativos

    Returns:
        dict com keys 'nome', 'ticker', 'dados' (list de {data, valor})
    """
    logger = get_run_logger()

    periodo_map = {1: "1y", 2: "2y", 5: "5y"}
    periodo = periodo_map.get(anos, "5y")

    logger.info(f"📡 Buscando {nome} ({ticker}), período={periodo}")

    try:
        df = yf.download(ticker, period=periodo, auto_adjust=True, progress=False)

        if df.empty:
            raise ValueError(f"DataFrame vazio para {ticker}")

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        s = df["Close"].dropna()
        dados = [
            {"data": d.strftime("%d/%m/%Y"), "valor": round(float(v), 4)}
            for d, v in zip(s.index, s.values)
        ]
        logger.info(f"✅ {nome}: {len(dados)} registros")
        return {"nome": nome, "ticker": ticker, "dados": dados, "status": "ok"}

    except Exception as e:
        logger.error(f"❌ Falha ao buscar {nome} ({ticker}): {e}")
        return {"nome": nome, "ticker": ticker, "dados": [], "status": "erro", "msg": str(e)}


# ─────────────────────────────────────────────
# TASKS — CACHE LOCAL
# ─────────────────────────────────────────────

@task(
    name="save-cache",
    description="Persiste dados extraídos em JSON no diretório /data",
)
def save_cache(resultado: dict) -> str:
    """
    Salva resultado em JSON local com timestamp.

    Args:
        resultado: dict retornado pelo task de extração

    Returns:
        caminho do arquivo gravado
    """
    logger = get_run_logger()
    nome = resultado.get("nome", "desconhecido")

    payload = {
        "atualizado_em": datetime.now().isoformat(),
        **resultado,
    }

    path = CACHE_DIR / f"{nome}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    logger.info(f"💾 Cache salvo: {path}")
    return str(path)


@task(
    name="load-cache",
    description="Carrega cache JSON e converte para DataFrame pandas",
)
def load_cache(nome: str) -> pd.DataFrame:
    """
    Lê arquivo de cache e converte para DataFrame.

    Args:
        nome: chave do indicador (ex: 'selic', 'ibovespa')

    Returns:
        DataFrame com índice datetime e coluna 'valor'
    """
    path = CACHE_DIR / f"{nome}.json"
    if not path.exists():
        return pd.DataFrame(columns=["valor"])

    with open(path) as f:
        payload = json.load(f)

    dados = payload.get("dados", [])
    if not dados:
        return pd.DataFrame(columns=["valor"])

    df = pd.DataFrame(dados)
    df["data"]  = pd.to_datetime(df["data"], format="%d/%m/%Y", dayfirst=True)
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df = df.set_index("data")[["valor"]].dropna().sort_index()
    return df


# ─────────────────────────────────────────────
# TASKS — RELATÓRIO DE STATUS
# ─────────────────────────────────────────────

@task(name="gerar-relatorio-status")
def gerar_relatorio(resultados: list[dict]) -> None:
    """
    Loga resumo da execução para monitoramento.

    Args:
        resultados: lista de dicts retornados pelos tasks de extração
    """
    logger = get_run_logger()
    logger.info("=" * 55)
    logger.info("📊 RELATÓRIO DE EXTRAÇÃO — MACRO BRASIL")
    logger.info(f"🕐 Data/hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    logger.info("-" * 55)

    ok  = [r for r in resultados if r.get("status") == "ok"]
    err = [r for r in resultados if r.get("status") != "ok"]

    for r in ok:
        qtd = len(r.get("dados", []))
        logger.info(f"  ✅ {r['nome']:20s} → {qtd:>6} registros")

    for r in err:
        logger.warning(f"  ❌ {r['nome']:20s} → ERRO: {r.get('msg', '?')}")

    logger.info("-" * 55)
    logger.info(f"  Total: {len(resultados)} séries | OK: {len(ok)} | Erros: {len(err)}")
    logger.info("=" * 55)

    # Grava log de execução
    log_path = CACHE_DIR / "last_run.json"
    log_path.write_text(
        json.dumps(
            {
                "executado_em": datetime.now().isoformat(),
                "total": len(resultados),
                "ok": len(ok),
                "erros": len(err),
                "detalhes": [
                    {"nome": r["nome"], "status": r["status"], "registros": len(r.get("dados", []))}
                    for r in resultados
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


# ─────────────────────────────────────────────
# FLOW PRINCIPAL
# ─────────────────────────────────────────────

@flow(
    name="macro-brasil-daily",
    description="Extração diária de indicadores macroeconômicos brasileiros",
    # Agendamento: diário às 08h BRT (11h UTC)
    # Ativar com: prefect deployment apply flows/macro_flow.py:macro_brasil_flow
)
def macro_brasil_flow(anos: int = JANELA_ANOS) -> None:
    """
    Flow principal de extração e cache.

    Etapas:
    1. Extrai todas as séries do BACEN em paralelo
    2. Extrai todos os tickers do yfinance em paralelo
    3. Persiste resultados no cache local (/data)
    4. Gera relatório de status

    Args:
        anos: janela histórica em anos (padrão: 5)
    """
    logger = get_run_logger()
    logger.info(f"🚀 Iniciando flow Macro Brasil — janela de {anos} anos")

    # ── Extração BACEN (paralelo) ─────────────────
    resultados_bacen = []
    for nome, codigo in SGS_SERIES.items():
        res = fetch_bacen_series(nome, codigo, anos)
        resultados_bacen.append(res)

    # ── Extração yFinance (paralelo) ──────────────
    resultados_yf = []
    for nome, ticker in YFINANCE_TICKERS.items():
        res = fetch_yfinance_task(nome, ticker, anos)
        resultados_yf.append(res)

    # ── Persistência em cache ─────────────────────
    todos = resultados_bacen + resultados_yf
    for r in todos:
        save_cache(r)

    # ── Relatório de status ───────────────────────
    gerar_relatorio(todos)

    logger.info("✅ Flow concluído com sucesso!")


# ─────────────────────────────────────────────
# ENTRYPOINT LOCAL (para testes)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    macro_brasil_flow()
