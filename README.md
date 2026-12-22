# SOS Animais Peçonhentos

Site público para encontrar unidades de saúde com soro antiofídico no Brasil. HTML, CSS e JavaScript puros, sem etapa de build.

- **Unidades e soros:** listas de hospitais de referência do [Ministério da Saúde](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/a/animais-peconhentos/hospitais-de-referencia/hospitais-de-referencia-para-atendimento), atualizadas em 24 e 27/07/2026.
- **Posição das cidades:** IBGE, Localidades do Brasil 2022.

A lista não informa o estoque em tempo real. Em emergência, ligue 192 (SAMU).

`dados.js` e `cidades.js` são gerados por `ferramentas/gerar_dados.py`. O script espera os PDFs em `listas-oficiais-2026-07/` e o arquivo do IBGE em `ibge-localidades-2022/`, na pasta acima desta.
