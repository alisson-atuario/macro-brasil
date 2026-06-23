# 📊 Painel Macro Brasil

![Preview do Dashboard]({flows,data,assets}/image.png)

🔗 **Acesse o dashboard online:** [macro-brasil.streamlit.app](https://macro-brasil.streamlit.app/)

> Dashboard macroeconômico brasileiro ao vivo, combinando dados do **Banco Central do Brasil (SGS/BACEN)** com cotações de mercado via **Yahoo Finance**, orquestrado com **Prefect** e deployado gratuitamente no **Streamlit Cloud**.

---

## ✨ Funcionalidades

| Feature | Detalhe |
|---|---|
| 📡 **Dados em tempo real** | SELIC, IPCA, USD/BRL, Inadimplência PF, IBOVESPA, IMAB11 |
| 🃏 **KPIs ao vivo** | Cards com valor atual + variação do dia |
| 📈 **Gráficos históricos** | Linha interativa com Plotly — 6m / 1a / 2a / 5a |
| 🔥 **Heatmap de correlação** | Matriz IBOVESPA × indicadores macro |
| 🔄 **Auto-refresh** | `st.rerun()` a cada 60 segundos |
| 🌙 **Tema escuro** | Visual limpo, pensado para GIF do LinkedIn |
| ⚙️ **Orquestração** | Flow Prefect com agendamento diário às 8h |
| ☁️ **Deploy grátis** | 100% compatível com Streamlit Cloud |

---

## 🗂 Estrutura do Repositório

```
macro-brasil/
│
├── app.py                  # Dashboard principal (Streamlit)
│
├── flows/
│   └── macro_flow.py       # Flow Prefect de extração diária
│
├── data/                   # Cache JSON local (gitignore em produção)
│   ├── selic.json
│   ├── ipca.json
│   ├── cambio_usd.json
│   ├── inadimplencia.json
│   ├── ibovespa.json
│   ├── dolar.json
│   ├── imab11.json
│   └── last_run.json
│
├── assets/
│   └── preview.gif         # GIF para LinkedIn / README
│
├── requirements.txt
├── .streamlit/
│   └── config.toml         # Configuração do tema
└── README.md
```

---

## 🚀 Como Rodar Localmente

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/macro-brasil.git
cd macro-brasil
```

### 2. Crie e ative o ambiente virtual

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
# ou
.venv\Scripts\activate           # Windows
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Rode o dashboard

```bash
streamlit run app.py
```

Acesse em: **http://localhost:8501**

---

## ⚙️ Configuração do Prefect (orquestração)

### 1. Inicie o servidor Prefect local

```bash
prefect server start
```

### 2. Crie um work pool

```bash
prefect work-pool create --type process macro-pool
```

### 3. Deploy do flow (agendamento diário às 8h)

```bash
prefect deploy flows/macro_flow.py:macro_brasil_flow \
  --name "macro-diario" \
  --pool "macro-pool" \
  --cron "0 11 * * *"    # 08h BRT = 11h UTC
```

### 4. Inicie o worker

```bash
prefect worker start --pool "macro-pool"
```

### 5. Execute manualmente (teste)

```bash
python flows/macro_flow.py
```

---

## ☁️ Deploy no Streamlit Cloud (gratuito)

1. Suba o repositório para o GitHub
2. Acesse [share.streamlit.io](https://share.streamlit.io)
3. Conecte seu repositório
4. Defina **Main file path**: `app.py`
5. Clique em **Deploy**

> O Streamlit Cloud instala `requirements.txt` automaticamente.

---

## 📊 Fontes de Dados

| Indicador | Fonte | Código |
|---|---|---|
| SELIC diária | BACEN SGS | `4189` |
| IPCA mensal | BACEN SGS | `13522` |
| Câmbio USD/BRL | BACEN SGS | `1` |
| Inadimplência PF | BACEN SGS | `21082` |
| IBOVESPA | Yahoo Finance | `^BVSP` |
| Dólar Futuro | Yahoo Finance | `BRL=X` |
| ETF IMA-B | Yahoo Finance | `IMAB11.SA` |

---

## 🛠 Stack Técnica

```
Python 3.11+  →  pandas + numpy    →  manipulação de dados
python-bcb    →  API BACEN/SGS     →  dados macroeconômicos
yfinance      →  Yahoo Finance     →  cotações de mercado
Streamlit     →  interface web     →  dashboard interativo
Plotly        →  gráficos          →  visualizações
Prefect 2.x   →  orquestração      →  agendamento + retries
```

---

## 📜 Licença

MIT © 2024 — Livre para uso pessoal e comercial.

---

## 👤 Autor

**Alisson Ursulino**

[Portfolio](https://alisson-atuario.github.io/)
[LinkedIn](https://www.linkedin.com/in/alisson-ursulino-a746471a4/)
[Gmail](mailto:alisson.atuario@gmail.com)

---

> **⭐ Se este projeto foi útil, deixe uma estrela no repositório!**
