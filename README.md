# SOS Animais Peçonhentos

Site para encontrar rápido o hospital com soro mais perto, em caso de picada de cobra, escorpião, aranha ou lagarta. Reúne 2.274 unidades de saúde de todos os estados, a partir das listas do Ministério da Saúde.

**Acesse:** [sos-animais-peconhentos.vercel.app](https://sos-animais-peconhentos.vercel.app)

> **Em emergência, ligue 192 (SAMU).** O site não mostra o estoque em tempo real. Ligue para a unidade antes ou durante o trajeto e confirme se há soro.

![Busca por animal e cidade, com as unidades mais próximas de Petrópolis](docs/tela-busca.png)

## O que ele faz

- Busca pelo animal e pela cidade, ou pela localização do aparelho.
- Permite escolher o tipo de cobra, para procurar o soro certo.
- Mostra as unidades mais próximas primeiro, com telefone para ligar e link para o mapa.
- Avisa quando o soro fica em outro local ou quando a unidade pode ser de difícil acesso.
- Traz orientações de primeiros socorros do Ministério da Saúde.
- Usa a localização só no aparelho, sem enviá-la ao site.

## Como foi feito

O site usa HTML, CSS e JavaScript puros, sem banco de dados nem etapa de build. A busca e o cálculo de distância rodam no navegador.

O Ministério da Saúde publica as listas em PDF, um por estado. Um script em Python lê as tabelas dos PDFs, junta com as coordenadas das cidades no IBGE e gera os arquivos que o site usa.

```mermaid
flowchart LR
    A[27 PDFs do Ministério da Saúde] --> C[gerar_dados.py]
    B[Coordenadas das cidades, IBGE] --> C
    C --> D[dados.js e cidades.js]
    D --> E[Site]
```

O script não completa nada por conta própria: o que falta na lista fica vazio no site, e os casos incomuns aparecem em uma lista de avisos para conferir.

| Arquivo | Função |
|---|---|
| `index.html`, `style.css`, `app.js` | Página e busca |
| `dados.js`, `cidades.js` | Dados gerados pelo script; não edite à mão |
| `ferramentas/gerar_dados.py` | Leitura dos PDFs e geração dos dados |

## Rodar no computador

Baixe o projeto e abra o `index.html` no navegador. Para testar a localização, use um servidor local:

```bash
python -m http.server 8000
```

Depois abra `http://localhost:8000`.

## Atualizar os dados

O script espera estas pastas, com este projeto dentro de `v3`:

```
pasta-principal/
├── listas-oficiais-2026-07/    PDFs, um por estado (ex.: rio-de-janeiro.pdf)
├── ibge-localidades-2022/      Localidades_Brasil_shp.zip
└── v3/                         este projeto
```

Na pasta principal, rode:

```bash
pip install pdfplumber
python v3/ferramentas/gerar_dados.py
```

Antes, atualize no script a pasta das listas (`PDFS`) e as datas (`DATAS`). Leia os avisos que aparecem no fim.

## Limitações

- As listas são de 24/07/2026 (Bahia e São Paulo, 27/07/2026). Telefones e soros podem ter mudado.
- A distância é em linha reta, até a cidade e não até a unidade.

## Fontes

- [Hospitais de referência, Ministério da Saúde](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/a/animais-peconhentos/hospitais-de-referencia/hospitais-de-referencia-para-atendimento)
- IBGE, Localidades do Brasil 2022

Projeto informativo e independente, sem vínculo com o Ministério da Saúde. Não substitui atendimento médico.
