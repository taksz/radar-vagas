# radar-vagas

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/requests-HTTP-2C5BB4?style=flat" alt="requests" />
  <img src="https://img.shields.io/badge/PyYAML-config-CB171E?style=flat" alt="PyYAML" />
  <img src="https://img.shields.io/badge/GitHub_Actions-coleta_di%C3%A1ria-2088FF?style=flat&logo=githubactions&logoColor=white" alt="GitHub Actions" />
  <img src="https://img.shields.io/badge/GitHub_Pages-p%C3%A1gina-222222?style=flat&logo=github&logoColor=white" alt="GitHub Pages" />
  <img src="https://img.shields.io/badge/tests-pytest-0A9EDC?style=flat&logo=pytest&logoColor=white" alt="pytest" />
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-green?style=flat" alt="Licença MIT" />
  <a href="https://github.com/taksz/radar-vagas/actions/workflows/coleta.yml"><img src="https://github.com/taksz/radar-vagas/actions/workflows/coleta.yml/badge.svg" alt="Status da coleta diária" /></a>
</p>

Robô em Python que **procura todo dia vagas de estágio e júnior** em Dados, Automação, Python e TI, com foco em vagas **remotas e no Distrito Federal**. Ele roda sozinho no GitHub Actions, guarda o histórico em um JSON, atualiza o bloco abaixo e publica uma página com busca e filtros. Cada execução gera um commit com o dado do dia.

**Demonstração ao vivo:** [taksz.github.io/radar-vagas](https://taksz.github.io/radar-vagas/)

<p align="center">
  <img src="imgs/pagina-claro.png" alt="Página do radar-vagas no tema claro, com a lista de vagas e os filtros" width="48%" />
  <img src="imgs/pagina-escuro.png" alt="Página do radar-vagas no tema escuro" width="48%" />
</p>

## Vagas de hoje

<!-- VAGAS:INICIO -->

Atualizado em 16/12/2026 às 17:16 · 64 vagas abertas · [ver todas na página](https://taksz.github.io/radar-vagas/)

**Novas hoje (8):**

| Vaga | Empresa | Local | Modelo | Nível | Fonte |
|---|---|---|---|---|---|
| [Estágio em Dados Mestres - São Paulo](https://vigoralimentos.gupy.io/job/eyJqb2JJZCI6MTMwNDIxNTAsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Vigor Alimentos | São Paulo/SP | hibrido | estagio | gupy |
| [CTIC - Estágio em Suporte de TI](https://inatel.gupy.io/job/eyJqb2JJZCI6MTI5NjY3MzksInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Inatel | Santa Rita do Sapucaí/MG | presencial | estagio | gupy |
| [Analista de Ciência de Dados Júnior](https://casadosventos.gupy.io/job/eyJqb2JJZCI6MTI5OTE1OTgsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Casa dos Ventos | Fortaleza/CE | hibrido | junior | gupy |
| [Analista de Engenharia de Dados Júnior](https://casadosventos.gupy.io/job/eyJqb2JJZCI6MTI5OTE3NjgsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Casa dos Ventos | Fortaleza/CE | hibrido | junior | gupy |
| [PDI HW/FW - Estágio em Desenvolvimento de Hardware/Software Embarcado (Não Remunerado)](https://inatel.gupy.io/job/eyJqb2JJZCI6MTMwMDg0NjAsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Inatel | Santa Rita do Sapucaí/MG | presencial | estagio | gupy |
| [Analista de Dados Júnior](https://deltaenergia.gupy.io/job/eyJqb2JJZCI6MTMwMzU5NzMsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Grupo Delta Energia | São Paulo/SP | presencial | junior | gupy |
| [Estágio no Setor de Desenvolvimento Web](https://petros.gupy.io/job/eyJqb2JJZCI6MTMwMzc1MzYsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Oportunidades Petros | Rio de Janeiro/RJ | hibrido | estagio | gupy |
| [Estágio no Setor de Desenvolvimento, Dados e Portfólio de TI](https://petros.gupy.io/job/eyJqb2JJZCI6MTMwMzc2NzMsInNvdXJjZSI6Imd1cHlfcG9ydGFsIn0=?jobBoardSource=gupy_portal) | Oportunidades Petros | Rio de Janeiro/RJ | hibrido | estagio | gupy |

**Últimos 7 dias:**

| Dia | Novas | Encerradas |
|---|---|---|
| 16/12 | 8 | 8 |
| 15/12 | 2 | 4 |
| 14/12 | 0 | 0 |
| 13/12 | 0 | 1 |
| 12/12 | 0 | 1 |
| 11/12 | 1 | 2 |
| 10/12 | 0 | 0 |

**Fontes:**

| Fonte | Status | Abertas | Coletadas hoje | Última coleta OK |
|---|---|---|---|---|
| backend-br | ok | 2 | 35 | 16/12 |
| dotnetdevbr | desativada | 0 | 0 | — |
| frontendbr | desativada | 0 | 0 | — |
| gupy | ok | 62 | 161 | 16/12 |
| qa-brasil | ok | 0 | 2 | 16/12 |
| react-brasil | desativada | 0 | 0 | — |

<!-- VAGAS:FIM -->

## Como funciona

```text
config.yml ─► para cada fonte ativa (isolada: se uma falha, as outras seguem)
                coletar ─► normalizar ─► classificar ─► filtrar
           ─► mesclar com o histórico (novas, atualizadas, ausências, encerradas)
           ─► gravar docs/dados/vagas.json
           ─► regerar o bloco do README (só entre os marcadores)
           ─► mensagem de commit montada a partir do resumo do dia
           ─► o workflow faz o commit e publica a pasta docs/ no GitHub Pages
```

- **Agendamento:** o workflow `coleta.yml` roda todo dia às 8h17 de Brasília e também pode ser disparado à mão (`workflow_dispatch`). Antes de coletar, ele roda os testes.
- **Commit diário:** o dado do dia (JSON e README) é o próprio conteúdo do commit, feito com o autor do projeto. A mensagem sai do resumo, por exemplo `vagas 04/12: 3 novas, 1 encerrada (27 abertas)`, ou `vagas 04/12: sem novidades (27 abertas)` quando nada mudou. Não há commit vazio nem arquivo "carimbo".
- **Nível e área:** o nível (estágio, trainee, júnior) e a área vêm do título e das labels, por palavra inteira. Vagas sênior ou pleno, bancos de talentos e áreas fora do foco são descartados.
- **Vaga encerrada:** uma vaga é marcada como encerrada quando some da busca por 3 coletas seguidas em que a fonte respondeu, ou quando o prazo de inscrição vence. Se a fonte falha, as vagas dela não são marcadas como ausentes.
- **Falhas:** uma fonte que falha aparece como "falhou" na tabela de fontes e o resto segue. O job só fica vermelho se todas falharem ou se uma falhar 3 dias seguidos. Os dados são gravados mesmo assim.
- **Página:** HTML, CSS e JS puros, sem etapa de build, lendo `dados/vagas.json`. Os filtros ficam na URL e os textos entram na tela só como texto, nunca como HTML.

## Fontes e respeito aos sites

| Fonte | O que é | Como é lida |
|---|---|---|
| Gupy | portal de vagas de várias empresas | endpoint JSON usado pelo próprio portal de busca, **não documentado** e sujeito a mudança |
| `backend-br/vagas`, `qa-brasil/vagas` | repositórios públicos em que cada vaga é uma issue | API REST pública do GitHub |
| `frontendbr`, `react-brasil`, `dotnetdevbr` | idem | adaptador pronto, mas **desativado** (fora do foco) |

- Nada de login, de LinkedIn ou de Indeed: o projeto só lê dados públicos.
- O `User-Agent` identifica o projeto (`radar-vagas/1.0 (+https://github.com/taksz/radar-vagas)`), sem e-mail.
- Há uma pausa de 1,5 s entre requisições (o mesmo cliente atende todas as fontes, então a pausa vale entre quaisquer duas requisições), timeout de 20 s e uma única nova tentativa, só em timeout, falha de conexão ou erro 5xx. Em HTTP 429 (ou 403 da API do GitHub) a fonte falha, sem insistir.
- O volume é pequeno: algumas dezenas de requisições por dia.
- Se o endpoint da Gupy mudar, o robô avisa em vez de gravar lixo: um campo obrigatório ausente ou uma busca que volta toda vazia marca a fonte como "falhou".

## Estrutura

```text
radar-vagas/
├── .github/workflows/coleta.yml   # testes, coleta diária, commit e publicação
├── src/
│   ├── cli.py            # linha de comando: coletar, readme, mensagem
│   ├── coleta.py         # orquestra uma execução e define o código de saída
│   ├── config.py         # lê e valida o config.yml
│   ├── modelo.py         # dataclass Vaga e valores válidos
│   ├── cliente_http.py   # requests com User-Agent, timeout, pausa e uma retentativa
│   ├── normalizar.py     # texto sem acento, UF, modelo de trabalho, datas
│   ├── classificar.py    # inferência de nível e de área
│   ├── filtrar.py        # aplica os filtros do config
│   ├── historico.py      # carrega, mescla, encerra e grava o vagas.json
│   ├── resumo.py         # números do dia, últimos 7 dias e por fonte
│   ├── readme.py         # gera o bloco do README entre os marcadores
│   ├── commit.py         # mensagem de commit
│   └── fontes/           # adaptadores: gupy.py, github_issues.py (interface em base.py)
├── docs/                 # publicado no GitHub Pages
│   ├── index.html  style.css  app.js
│   └── dados/vagas.json  # única cópia do histórico
├── tests/                # pytest, sem internet (respostas gravadas em fixtures/)
├── imgs/                 # capturas da página
├── config.yml
├── requirements.txt  requirements-dev.txt  pytest.ini
└── LICENSE
```

## Como executar localmente

```bash
pip install -r requirements.txt
python src/cli.py coletar --seco     # coleta e mostra o resumo, sem gravar nada
python src/cli.py coletar            # coleta e grava o JSON e o bloco do README
python src/cli.py readme             # só regera o bloco do README, a partir do JSON (sem rede)
python src/cli.py mensagem           # imprime a mensagem de commit do histórico
python -m http.server -d docs 8000   # página em http://localhost:8000
```

Código de saída da coleta: `0` quando pelo menos uma fonte respondeu e nenhuma está falhando há 3 execuções ou mais; `1` quando todas falharam ou alguma está falhando há 3 ou mais execuções (os arquivos são gravados mesmo assim); `2` para config inválido ou JSON corrompido (nada é gravado). A API do GitHub aceita 60 requisições por hora sem token; no Actions o `GITHUB_TOKEN` é usado automaticamente.

## Configuração

Tudo fica no `config.yml`. Trecho resumido:

```yaml
pagina: https://taksz.github.io/radar-vagas/
fontes:
  gupy:
    tipo: gupy
    ativa: true
    termos: [estagio dados, estagio python, estagio automacao, estagio ti,
             estagio analista de dados, estagio desenvolvimento, junior dados, junior python]
    por_pagina: 100
    max_paginas: 2
    # buscas extras com filtro da própria Gupy, para não perder vagas remotas e do DF
    termos_focados: [estagio, junior, trainee]
    focos:
      - { workplaceType: remote }
      - { state: Distrito Federal }
  backend-br: { tipo: github_issues, repo: backend-br/vagas, ativa: true }
  qa-brasil:  { tipo: github_issues, repo: qa-brasil/vagas, ativa: true }
  # frontendbr, react-brasil, dotnetdevbr: prontas, mas desativadas (fora do foco)
filtros:
  niveis: [estagio, trainee, junior]
  aceitar_nivel_nao_informado: false
  excluir_titulos: [senior, pleno, especialista, coordenador, gerente, lead, staff, aprendiz]
  areas:
    dados: [dados, data, bi, power bi, analytics, sql, etl]
    automacao: [automacao, rpa, automation]
    python: [python, django, fastapi, flask, pandas]
    ti: [ti, tecnologia da informacao, suporte, infraestrutura, redes, help desk, sistemas,
         desenvolvimento, desenvolvedor, programacao, software]
historico:
  ausencias_para_encerrar: 3   # coletas seguidas sem ver a vaga até marcá-la como encerrada
  falhas_para_alertar: 3       # falhas seguidas de uma fonte até avisar
readme:
  max_novas: 15                # linhas da tabela "Novas hoje"
```

Para acompanhar outro tema, basta trocar os termos de busca e as palavras-chave de cada área.

## Formato dos dados

`docs/dados/vagas.json` guarda o estado de cada fonte e a lista de vagas, ordenada por `id`:

```json
{
  "id": "gupy:8123456",
  "fonte": "gupy",
  "titulo": "Estágio em Análise de Dados",
  "empresa": "Empresa Exemplo",
  "cidade": "Brasília",
  "uf": "DF",
  "modelo": "hibrido",
  "nivel": "estagio",
  "areas": ["dados", "python"],
  "link": "https://empresa.gupy.io/jobs/8123456",
  "publicada_em": "2026-12-02",
  "prazo": "2026-12-20",
  "vista_em": "2026-12-04",
  "encerrada_em": null,
  "ausencias": 0
}
```

(Exemplo ilustrativo; os dados reais estão no arquivo.)

- `vista_em`: dia em que a vaga apareceu pela primeira vez. É ela que define "nova hoje".
- `ausencias`: quantas coletas seguidas, com a fonte respondendo, não trouxeram a vaga. Volta a 0 quando ela reaparece. Ao chegar em 3, a vaga recebe `encerrada_em`.
- `encerrada_em`: dia em que a vaga foi dada como encerrada (por ausência ou por prazo vencido); `null` enquanto está aberta. Se ela reaparece, volta a `null` e não conta como nova.
- `nivel`: `estagio`, `trainee`, `junior` ou `nao_informado`. `modelo`: `remoto`, `hibrido`, `presencial` ou `nao_informado`.
- Não se guardam descrição, autor de issue nem e-mails. Datas no formato `AAAA-MM-DD`, no horário de Brasília.

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest              # sem internet, usa respostas gravadas
python -m pytest --cov=src    # com cobertura
```

A suíte tem 218 testes e roda sem rede. Eles cobrem a normalização, a classificação, o filtro, o histórico (inclusive a regra de encerramento e vagas reabertas), cada fonte, o bloco do README (com títulos com `|`, quebras de linha e `<script>`), a mensagem de commit, a linha de comando e o próprio workflow. Há também um teste marcado como `rede`, que consulta as fontes de verdade e só roda com `pytest -m rede`. O mesmo `pytest` roda no Actions antes de cada coleta.

## Tecnologias

- Python 3.11+, `requests` e `PyYAML`
- `pytest` e `pytest-cov`
- GitHub Actions (testes, coleta agendada, commit e publicação) e GitHub Pages
- HTML, CSS e JavaScript puros na página, sem dependências nem build

## Aviso

A página e os dados apenas **agregam links públicos** de vagas. A candidatura acontece sempre no site de origem, e o projeto não tem vínculo com a Gupy nem com os repositórios de vagas citados. Confira os detalhes e o prazo da vaga no site de origem antes de se candidatar. Código sob licença MIT (veja `LICENSE`).
