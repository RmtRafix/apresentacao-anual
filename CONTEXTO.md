# Apresentação anual Droga Clara

Documento de handoff. Leia isto antes de alterar o projeto.

A apresentação é um app Streamlit local (e preparado para Streamlit Community Cloud) que compara o faturamento da área trabalhada, janeiro a outubro de 2026 contra o mesmo período de 2025. O público da tela não conhece apresentações anteriores. Não cite PPT, “como estava antes” ou nomes antigos de linha na interface, nos textos ou no PDF.

Repositório público: https://github.com/RmtRafix/apresentacao-anual  
Branch: `master`. Conta GitHub: `RmtRafix`.

## Como rodar

```bat
run.bat
```

Ou:

```bat
py -3.12 -m streamlit run app.py
```

Python usado no desenvolvimento: 3.12. Dependências em `requirements.txt`. Tema claro fixo em `.streamlit/config.toml` (`base = "light"`). O Streamlit só lê esse arquivo na subida do processo.

O cabeçalho padrão do Streamlit fica visível de propósito, só com o botão de reabrir a barra lateral. Esconder `header[data-testid="stHeader"]` faz sumir a seta de expandir a sidebar.

## De onde vêm os números

A base publicada no GitHub é `VENDA_ANO_BRICK.csv.gz` (cerca de 58 MB). O CSV aberto tem cerca de 400 MB e o GitHub recusa arquivo acima de 100 MB. Quem clona o repositório ou abre no Streamlit Community Cloud lê o gzip. Se `VENDA_ANO_BRICK.csv` estiver na pasta, ele tem prioridade: é o arquivo local de atualização. Separador `;`, decimal com vírgula. O usuário substitui o CSV pelo mesmo nome quando chegam meses novos (11, 12, …), gera de novo o `.csv.gz` e envia ao repositório. O botão **Atualizar dados** apaga `cache/vendas.pkl` e o cache do Streamlit e relê o arquivo que estiver na pasta.

Colunas fixas, com underscore no CSV. A leitura devolve o nome canônico:

- `Ean`
- `Produto_Desc_Longa` → `Produto Desc Longa`
- `Setor_nec_Aberto` → `Setor nec Aberto`
- `Areas_da_Farmacia` → `Areas da Farmacia`
- `Laboratorio`
- `Brick_rpe` → brick do filtro. Ex.: `615-MG_BH_STO. AGOSTINHO_BARRO PRETO`

A coluna `*Row*` é descartada.

Colunas de valor, repetidas por mês e bandeira. No arquivo: `Mes_AAAAMM_Bandeira_{CONCORRENTES|DROGA_CLARA}_{Real_CPP|Unidades}`. Depois da leitura, o código usa `Mes AAAAMM Bandeira {DROGA CLARA|CONCORRENTES} {Real CPP|Unidades}`.

`Real CPP` é o faturamento em reais. `Unidades` é a quantidade. Mercado = Droga Clara + concorrentes. Os meses não estão fixos em 1–10: `months_present()` lê os `AAAAMM` que existirem nas colunas. O rótulo do período (`Janeiro a outubro · 2026 vs 2025`, etc.) sai disso.

Anos comparados hoje: 2025 e 2026 (`YEARS` em `analytics.py`).

Cache: `cache/vendas.pkl` é ignorado pelo git. A primeira leitura do CSV é lenta; as seguintes usam o pickle se ele for mais novo que o CSV e tiver a coluna `Brick`. Um pickle antigo, sem brick, é ignorado. A mesma linha de produto aparece uma vez por brick. Totais e rankings somam esses bricks. O top de prescrição agrupa por EAN dentro do recorte.

## As cinco linhas

Fonte da verdade: dicionário `LINHAS` em `analytics.py`. As cinco linhas somam 100% do faturamento. `MIP_TRADE` não veio na tabela do usuário; foi colocado em Genérico/Similar, junto com `RX_TRADE`.

| Linha na tela | Setores `Setor nec Aberto` | O que é |
|---|---|---|
| Marca | `RX_PROMOVIDO`, `MIP_MARCA` | Prescrição promovida e MIP de marca |
| Genérico/Similar | `RX_GENERICO`, `MIP_GENERICO`, `RX_TRADE`, `MIP_TRADE` | Genérico e trade |
| Não Medicamento | `NAO_MEDICAMENTO_PEC`, `NAO_MEDICAMENTO_PAC` | Perfumaria, cosméticos e cuidados ao paciente |
| Vitaminas | `NAO_MEDICAMENTO_OTC` | Não medicamento OTC |
| Nutrição | `NAO_MEDICAMENTO_NTR` | Fórmula infantil, alimentos, bebidas e snacks |

Erro antigo, já corrigido: tratar `NAO_MEDICAMENTO_NTR` como vitamina. Nutrição é NTR. Vitamina é OTC.

`MEDICAMENTOS` é a união dos seis setores RX e MIP. `PROMOVIDOS` é só `RX_PROMOVIDO` (a página “Promovidos” não inclui MIP Marca).

## Áreas da farmácia

Campo `Areas da Farmacia`. Rótulos em `AREA_LABEL`.

- Prescrição
- MIP
- Higiene, Perf. e Cosm.
- Alimentos e Conveniência
- Bebê/Infantil
- Dermocosmético
- Cuidados ao Paciente
- Saúde Sexual e Masc.
- Trat. Dermatológicos
- Nutricosméticos
- Não classificado (`N/A`)

No card, o percentual ao lado do faturamento é o peso da área no mercado total e nas vendas da Droga Clara. Share DC é faturamento Droga Clara ÷ mercado daquela área.

O card de Prescrição é o mesmo grid dos outros, só um pouco mais alto. Dentro dele, só RX: Genérico, Trade e Promovido. As colunas são parte do mercado da área, parte da Droga Clara, crescimento do mercado e crescimento da Droga Clara. Cada card tem um ícone SVG em `_icon()` (`app.py`). Prescrição e MIP são pílulas. Infantil é mamadeira.

## O que cada número significa

- Crescimento: 2026 ÷ 2025 − 1, no mesmo conjunto de meses. Sem base em 2025, o texto é “novo” ou “sem comparação”.
- Share DC: faturamento Droga Clara ÷ faturamento do mercado naquele recorte.
- Participação da linha: fatia da linha dentro do mercado, ou dentro da Droga Clara, conforme o gráfico.
- Valores a partir de R$ 1 bilhão aparecem como `bi` (`fmt_mi`). Abaixo disso, `mi`. `R$ 4,47 bi` é cerca de R$ 4,47 bilhões, não 4 milhões.
- SKU de prescrição é o EAN. A mesma descrição pode existir em mais de um fabricante e não é somada.

## Abas

Ordem em `app.py`:

1. Capa
2. Mercado
3. Droga Clara
4. Medicamentos
5. Prescrição
6. Genéricos
7. Promovidos
8. Não medicamentos
9. Ranking NM
10. Vitaminas
11. Nutrição
12. Mensal
13. vs Concorrentes
14. Áreas

## Barra lateral

- Filtro **Brick**, multiselect. Começa com todos marcados: o mercado inteiro. Desmarcar um ou mais tira só esses bricks das abas e do PDF. Nenhum marcado mostra zero, não erro (`_by_area`, `_ranking` e `_top_impacto` tratam frame vazio).
- **Atualizar dados**: apaga o pickle e o cache. Use depois de gravar por cima de `VENDA_ANO_BRICK.csv`.
- **Gerar PDF**: espelha o recorte atual, inclusive o brick filtrado. A capa e o rodapé citam o brick.
- **Gerar Excel de oportunidades**: sempre o mercado inteiro, ignora o filtro de brick.

## Excel de oportunidades

Código em `oportunidades.py`. Uma aba por área da farmácia, mais `Leia-me` e `Marcas próprias`.

Entra como oportunidade quem, ao mesmo tempo:

- faturou pelo menos R$ 100 mil (fabricante) ou R$ 40 mil (SKU) no mercado em 2026
- o mercado cresceu, ou o item é novo no mercado
- a Droga Clara não vende, caiu, ou cresceu pelo menos 10 pontos percentuais abaixo do mercado
- o share da Droga Clara no item é menor que o share dela na área
- não é marca própria de concorrente

Teto: 20 fabricantes e 100 SKUs por área, ordenados por **Oportunidade R$** = faturamento de mercado × share da área − faturamento Droga Clara (só a parte positiva).

Marcas próprias ficam só na última aba, fora das oportunidades: Drogaria Araújo / Mió (`DROGARIA ARAUJO SA`), Pacheco / DPSP (`GRUPO DPSP LAB`), Needs e marcas Raia (`RAIA DROGASIL`), Pague Menos, Ultrafarma, Panvel, Nissei, Farmácia São João, Droga Catarinense. Produto com `NEEDS` no nome, primeiro token `MIO` ou texto `DROGARIA PACHECO` também vai para essa aba.

## Arquivos

| Arquivo | Função |
|---|---|
| `app.py` | Interface, abas, sidebar, cards |
| `analytics.py` | Leitura, linhas, agregações, `assemble`, `dataset_for_bricks` |
| `charts.py` | Gráficos Plotly |
| `pdf_report.py` | PDF de todas as páginas (fpdf2 + matplotlib) |
| `oportunidades.py` | Excel de oportunidades |
| `VENDA_ANO_BRICK.csv.gz` | Base publicada, com brick. O CSV aberto fica só na máquina de quem atualiza e está no `.gitignore` |
| `assets/logo.png` | Logo Droga Clara, fundo transparente |
| `APRESENTAÇÃO_ANTIGA.pptx` | Referência visual mensal antiga. Não é fonte de número |
| `APRESENTACAO_1.pptx` | Rascunho anual antigo. Não é fonte de número |
| `.streamlit/config.toml` | Tema claro |

Paleta: vermelho `#E10600`, azul `#0B2E6B`, texto `#1C2430`, fundo branco.

## O que não fazer

- Não chamar NTR de vitamina, nem OTC de nutrição.
- Não esconder o header do Streamlit.
- Não voltar a citar PPT na tela ou no PDF.
- Não somar SKUs só pela descrição do produto quando a análise é por EAN.
- Não tratar `cache/vendas.pkl` como fonte. A fonte publicada é o `VENDA_ANO_BRICK.csv.gz`. O CSV aberto, quando existe na pasta, substitui o gzip.
- Não recriar o filtro de fabricante. O recorte da tela é o brick.
- O repositório é público e contém a base de vendas. Não adicionar segredo em arquivo commitado. Segredo local, se existir, fica em `.streamlit/secrets.toml`, que está no `.gitignore`.

## Estado em 7 de dezembro de 2026

A base ainda é janeiro a outubro de 2025 e 2026, agora no CSV com brick. Meses 11 e 12 ainda não foram colocados. Quando forem, o arquivo será sobrescrito com o mesmo nome; o botão Atualizar dados deve passar a incluí-los sem mudança de código, desde que as colunas sigam `Mes_AAAAMM_Bandeira_...`.

O filtro da tela é um multiselect de brick, com todos marcados no início. Desmarcar tira só aquele brick. O Excel de oportunidades ignora esse filtro.
