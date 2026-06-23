# 📱 Série LinkedIn — Painel Macro Brasil (6 Posts)

---

## POST 1 — Lançamento / Reveal

**🇧🇷 Construí um dashboard macroeconômico brasileiro ao vivo — e é 100% gratuito**

SELIC. IPCA. Câmbio. IBOVESPA. Inadimplência.

Tudo numa única tela, atualizado automaticamente, com gráficos interativos e heatmap de correlação.

👇 O que tem por dentro:

→ **python-bcb** conectado direto ao SGS/BACEN
→ **yFinance** para cotações de mercado em tempo real
→ **Streamlit** como interface — deploy grátis no Streamlit Cloud
→ **Prefect** orquestrando a extração diária às 8h
→ Tema escuro, visual limpo, pronto para apresentar

Zero custo. Zero API paga. Zero servidor próprio.

Linkei o repositório completo nos comentários 👇

---

**#Python #DataScience #MacroEconomia #Streamlit #FinancasBrasil #OpenSource**

---

## POST 2 — Tutorial Técnico (python-bcb)

**📡 Você sabia que o Banco Central disponibiliza uma API gratuita com +1.000 séries históricas?**

E tem uma biblioteca Python que faz isso em 3 linhas:

```python
from bcb import sgs
from datetime import datetime, timedelta

# SELIC diária — últimos 2 anos
df = sgs.get(4189, start="01/01/2023")
print(df.tail())
```

Pronto. SELIC, IPCA, câmbio, inadimplência — tudo com `pip install python-bcb`.

Os códigos que uso no Painel Macro Brasil:

| Indicador        | Código SGS |
|-----------------|-----------|
| SELIC diária    | 4189      |
| IPCA mensal     | 13522     |
| USD/BRL         | 1         |
| Inadimplência PF| 21082     |

👉 Mais de 1.000 séries disponíveis em: bcb.gov.br/sgspub

Qual série você usaria primeiro?

---

**#Python #BACEN #DataEngineering #MacroEconomia #PythonBrasil**

---

## POST 3 — Por que correlação importa?

**📊 IBOVESPA e SELIC têm correlação negativa. Mas por quê?**

No Painel Macro Brasil, um dos recursos que mais gera dúvidas é o heatmap de correlação.

Deixa eu explicar a lógica:

**↑ SELIC sobe →** renda fixa fica mais atrativa → investidor migra da bolsa → **↓ IBOVESPA cai**

**↑ Dólar sobe →** geralmente sinal de crise ou fuga de capital → **↓ IBOVESPA cai**

**↑ IPCA sobe →** Banco Central reage com alta de juros → ciclo SELIC → impacto na bolsa

Isso não é uma regra infalível. É uma tendência histórica que o heatmap torna **visível**.

E agora você pode monitorar isso ao vivo, de graça, com Python.

Qual correlação te surpreendeu mais no dashboard?

---

**#Investimentos #MacroEconomia #DataScience #IBOVESPA #AnaliseEconomica**

---

## POST 4 — Stack e Arquitetura

**⚙️ A stack completa do Painel Macro Brasil**

Muita gente perguntou sobre a arquitetura. Vou detalhar:

```
📡 COLETA
├── python-bcb    → SGS/BACEN (4 séries)
└── yfinance      → Yahoo Finance (3 tickers)

⚙️ ORQUESTRAÇÃO
└── Prefect 2.x   → flow diário às 08h
    ├── retries automáticos (3x por task)
    └── cache JSON local em /data

🖥️ VISUALIZAÇÃO
└── Streamlit     → dashboard web
    ├── Plotly    → gráficos interativos
    ├── KPIs      → cards com δ do dia
    └── Heatmap   → correlação macro

☁️ DEPLOY
└── Streamlit Cloud (grátis) + GitHub Actions
```

O segredo é o **@st.cache_data** — evita rechamadas às APIs a cada interação do usuário.

Custo total de infraestrutura: **R$ 0,00**

Isso é o poder do ecossistema Python + open source.

---

**#Python #DataEngineering #Streamlit #Prefect #OpenSource #PythonBrasil**

---

## POST 5 — Lição aprendida / Pitfalls

**🧱 3 armadilhas que encontrei ao construir o Painel Macro Brasil**

**1. Séries com frequências diferentes**
SELIC é diária. IPCA é mensal. Para calcular correlação, precisei reamostrar tudo para frequência mensal com `resample("ME").last()`.

**2. yfinance com MultiIndex**
Depois de uma atualização, o yfinance passou a retornar `pd.MultiIndex` nas colunas. Corrigi com:
```python
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)
```

**3. Cache do Streamlit e ttl**
`@st.cache_data(ttl=3600)` é essencial. Sem isso, cada clique na sidebar refaz todas as chamadas às APIs — e você bate em rate limit rapidinho.

Erros de produção ensinam mais que qualquer curso.

Qual pitfall você já caiu em projetos de dados?

---

**#Python #DataScience #LessonsLearned #Streamlit #EngenhariaDeDados**

---

## POST 6 — CTA / Comunidade

**🚀 O Painel Macro Brasil agora é open source**

Repositório público. Código comentado. README completo com:

✅ Instruções de instalação passo a passo
✅ Como configurar o Prefect para rodar às 8h
✅ Deploy grátis no Streamlit Cloud
✅ Estrutura de pastas pronta para fork

Tudo que precisei quando comecei a aprender Python para finanças, mas não encontrei reunido num só lugar.

Se você está estudando:
→ Python aplicado à economia
→ Dashboards de dados financeiros
→ Orquestração com Prefect
→ Integração com APIs do Banco Central

...esse projeto é para você.

⭐ Deixa uma estrela no repo (link nos comentários) e me conta o que adicionaria de novo!

---

**#Python #FinancasBrasil #OpenSource #DataScience #MacroEconomia #Streamlit #Prefect**

---

> 💡 **Dica de publicação:** Poste um post a cada 2 dias. Comece pelo Post 1 com o GIF do dashboard em loop. Posts 2, 3 e 4 são técnicos (mais engajamento da comunidade dev). Posts 5 e 6 são mais pessoais e geram comentários.
