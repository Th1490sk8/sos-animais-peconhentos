"""Gera v3/dados.js e v3/cidades.js a partir dos PDFs do Ministério da Saúde (um por
estado) e das coordenadas das cidades no IBGE (Localidades do Brasil, 2022).

Uso, na pasta do projeto:  python v3/ferramentas/gerar_dados.py
Precisa de:                pip install pdfplumber

Lê a grade desenhada em cada tabela, então célula mesclada e linha partida entre
páginas são tratadas. Nada é completado por conta própria: o que falta na lista
fica vazio e aparece nos avisos.
"""
import json, re, struct, sys, unicodedata, zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PDFS = RAIZ / "listas-oficiais-2026-07"
ESTADOS = {
    "acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA", "ceara": "CE",
    "distrito-federal": "DF", "espirito-santo": "ES", "goias": "GO", "maranhao": "MA",
    "mato-grosso-do-sul": "MS", "mato-grosso": "MT", "minas-gerais": "MG", "para": "PA", "paraiba": "PB",
    "parana": "PR", "pernambuco": "PE", "piaui": "PI", "rio-de-janeiro": "RJ", "rio-grande-do-norte": "RN",
    "rio-grande-do-sul": "RS", "rondonia": "RO", "roraima": "RR", "santa-catarina": "SC", "sao-paulo": "SP",
    "sergipe": "SE", "tocantins": "TO"}
IBGE = RAIZ / "ibge-localidades-2022" / "Localidades_Brasil_shp.zip"
# Grafias das listas que diferem do nome oficial no IBGE, conferidas uma a uma.
NOMES = {
    ("AM", "Careiro Castanho"): "Careiro", ("AP", "Almerim/Pará"): "PA:Almeirim", ("AP", "Óbidos/Pará"): "PA:Óbidos",
    ("AP", "Pedra Branca"): "Pedra Branca do Amapari", ("BA", "Lagedo do Tabocal"): "Lajedo do Tabocal",
    ("BA", "Santa Teresinha"): "Santa Terezinha", ("CE", "Irapuã Pinheiro"): "Deputado Irapuan Pinheiro",
    ("DF", "Brasília - Asa Norte"): "Brasília", ("DF", "Brasília - Asa Sul"): "Brasília",
    ("GO", "Bom Jesus de Goiás"): "Bom Jesus", ("GO", "Planaltina de Goiás"): "Planaltina",
    ("MA", "ALTO ALEGRE DO MA"): "Alto Alegre do Maranhão", ("MA", "GOV. LUIS ROCHA"): "Governador Luiz Rocha",
    ("MA", "GOV. NUNES FREIRE"): "Governador Nunes Freire", ("MA", "OLINDA NOVA"): "Olinda Nova do Maranhão",
    ("MA", "PORTO RICO"): "Porto Rico do Maranhão", ("MA", "PRES. JUSCELINO"): "Presidente Juscelino",
    ("MA", "SANTA QUITÉRIA"): "Santa Quitéria do Maranhão", ("MA", "SÃO DOMINGOS DO MA"): "São Domingos do Maranhão",
    ("MA", "SÃO MATEUS DO MA"): "São Mateus do Maranhão", ("MA", "SÃO PREDRO DOS CRENTES"): "São Pedro dos Crentes",
    ("MA", "SÃO VICENTE DE FERRER"): "São Vicente Ferrer", ("MA", "URBANOS SANTOS"): "Urbano Santos",
    ("MG", "Ipaiçu"): "Ipiaçu", ("MG", "João Molevade"): "João Monlevade", ("MG", "Martinho Campo"): "Martinho Campos",
    ("MG", "S. Sebastião do Paraíso"): "São Sebastião do Paraíso", ("MG", "Santo Antônio de Jacinto"): "Santo Antônio do Jacinto",
    ("MG", "São José de Safira"): "São José da Safira", ("MS", "Rio Verde"): "Rio Verde de Mato Grosso",
    ("MS", "São Gabriel d'Oeste"): "São Gabriel do Oeste",
    ("MT", "Serra Nova do Norte"): "Serra Nova Dourada",  # o endereço na lista diz Serra Nova Dourada
    ("PA", "Almerim"): "Almeirim", ("PA", "Eldorado dos Carajás"): "Eldorado do Carajás",
    ("PA", "Goianésia"): "Goianésia do Pará", ("PA", "Ipixuna"): "Ipixuna do Pará",  # DDD 91; Nova Ipixuna é 94
    ("PA", "Piçarras"): "Piçarra", ("PI", "Valença"): "Valença do Piauí", ("PR", "Paulo de Frontin"): "Paulo Frontin",
    ("PR", "São Jorge do Oeste"): "São Jorge d'Oeste", ("RO", "Alta Floresta"): "Alta Floresta D'Oeste",
    ("RO", "Campo Novo Ro"): "Campo Novo de Rondônia", ("RO", "Espigão Do Oeste"): "Espigão D'Oeste",
    ("RO", "Gov. Jorge Teixeira"): "Governador Jorge Teixeira", ("RO", "Nova Brasilândia"): "Nova Brasilândia D'Oeste",
    ("RO", "Sao Miguel D Guaporé"): "São Miguel do Guaporé", ("RR", "São Luiz"): "São Luiz do Anauá",
    ("SE", "Canindé do São Francisco"): "Canindé de São Francisco", ("SP", "Ferraz de Vasconcellos"): "Ferraz de Vasconcelos",
    ("SP", "Itapecerica Serra"): "Itapecerica da Serra", ("SP", "São Luis do Paraitinga"): "São Luiz do Paraitinga",
    ("TO", "Miracema"): "Miracema do Tocantins"}
# Data "Atualizado em" mostrada na página de cada estado no gov.br.
DATAS = {uf: "24/07/2026" for uf in ESTADOS.values()} | {"BA": "27/07/2026", "SP": "27/07/2026"}
# Siglas usadas na lista do Maranhão.
SIGLAS = {"SAB": ["botropico"], "SAC": ["crotalico"], "SABC": ["botropico", "crotalico"],
          "SABL": ["botropico", "laquetico"], "SAE": ["elapidico"], "SAAR": ["aracnidico"], "SAESC": ["escorpionico"], "SALON": ["lonomico"]}
# As variações aceitam erros de digitação que existem nas próprias listas (ex.: "Rotálico", "Laquétio").
SOROS = {"botropico": r"botr(?:otr)?[óo]pico", "crotalico": r"c?rot[áa]lico", "elapidico": r"el(?:ap|polo)[íi]dico",
         "laquetico": r"laqu[ée]ti\w+", "escorpionico": r"esc\w*pi[ôo]nico", "foneutrico": r"fon[êe]utrico",
         "loxoscelico": r"loxosc[ée]lico", "aracnidico": r"(?:aracn|aracm|arane|pracn)[íi]d\w*", "lonomico": r"lon[ôo]\w*ico"}
OFIDICO = {"botropico", "crotalico", "elapidico", "laquetico"}


def grupos(valores, tol):
    g = []
    for v in sorted(valores):
        if g and v - g[-1][-1] <= tol:
            g[-1].append(v)
        else:
            g.append([v])
    return g


def cobre(segmentos, a, b):
    x, falta = a, 0
    for ini, fim in sorted(segmentos):
        if fim <= x:
            continue
        if ini > x:
            falta += min(ini, b) - x
        x = max(x, fim)
        if x >= b:
            break
    return falta + max(0, b - x) <= 4


def ler_pagina(palavras, hor, ver):
    """Linhas da tabela; cada linha é uma lista de textos, um por coluna.

    palavras: (texto, x0, x1, topo, base); hor: (y, x0, x1); ver: (x, topo, base).
    """
    if not ver:
        return []
    topo, base = min(v[1] for v in ver), max(v[2] for v in ver)
    xs = []
    for g in grupos({v[0] for v in ver}, 7):
        if sum(b - a for x, a, b in ver if g[0] <= x <= g[-1]) > 0.4 * (base - topo):
            xs.append((g[0] + g[-1]) / 2)
    ys = [(g[0] + g[-1]) / 2 for g in grupos({h[0] for h in hor}, 2)]
    faixas = list(zip(xs, xs[1:]))
    tem = {y: [cobre([(i, f) for t, i, f in hor if abs(t - y) <= 2], a, b) for a, b in faixas] for y in ys}
    # Faltam bordas em algumas células, então a linha vale se aparece em duas colunas ou mais.
    cortes = [y for y in ys if sum(tem[y]) >= 2 and topo + 3 < y < base - 3]
    cortes = [topo - 1] + cortes + [base + 1]
    intervalos = list(zip(cortes, cortes[1:]))
    linhas = [[] for _ in intervalos]
    for n, (a, b) in enumerate(faixas):
        dentro = [w for w in palavras if a <= (w[1] + w[2]) / 2 < b]
        meio = lambda w: (w[3] + w[4]) / 2
        if n:
            for linha, (t, u) in zip(linhas, intervalos):
                linha.append(" ".join(w[0] for w in dentro if t <= meio(w) < u))
            continue
        # Município: a célula pode ser mesclada, e o rótulo vale para todas as linhas dela.
        limites = [topo - 1] + [y for y in cortes[1:-1] if tem[y][0]] + [base + 1]
        for t, u in zip(limites, limites[1:]):
            uma_linha = sum(ti >= t - 2 and ui <= u + 2 for ti, ui in intervalos) == 1
            rotulos = grupos({meio(w) for w in dentro if t <= meio(w) < u}, 1000 if uma_linha else 18)
            textos = [" ".join(w[0] for w in dentro if g[0] <= meio(w) <= g[-1]) for g in rotulos]
            for linha, (ti, ui) in zip(linhas, intervalos):
                if ti < t - 2 or ui > u + 2:
                    continue
                if not rotulos:
                    linha.append("")
                else:  # com dois rótulos, a borda entre eles é que falta no PDF: vale o mais próximo
                    perto = min(range(len(rotulos)), key=lambda k: abs((rotulos[k][0] + rotulos[k][-1]) / 2 - (ti + ui) / 2))
                    linha.append(textos[perto])
    return linhas


def ler_pdf(slug):
    import pdfplumber
    paginas, texto = [], ""
    with pdfplumber.open(PDFS / f"{slug}.pdf") as pdf:
        for p in pdf.pages:
            paginas.append(ler_pagina(
                [(w["text"], w["x0"], w["x1"], w["top"], w["bottom"]) for w in p.extract_words(x_tolerance=1.5, y_tolerance=2)],
                [(e["top"], e["x0"], e["x1"]) for e in p.edges if e["orientation"] == "h"],
                [(e["x0"], e["top"], e["bottom"]) for e in p.edges if e["orientation"] == "v"]))
            texto += (p.extract_text() or "") + "\n"
    return slug, paginas, sorted(set(re.findall(r"(?<![\d-])\d{7}(?![\d-])", texto)))


def chave(nome):
    sem = unicodedata.normalize("NFD", nome.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", sem)


def ler_cidades():
    """{(UF, chave do nome): [nome, UF, latitude, longitude]} das sedes municipais e regiões do DF."""
    b = zipfile.ZipFile(IBGE).read("BR_localidades_2022.dbf")
    total, cabecalho, tamanho = struct.unpack("<IHH", b[4:12])
    campos, p, pos = {}, 32, 1
    while b[p] != 13:
        campos[b[p:p + 11].split(b"\0")[0].decode()] = (pos, pos + b[p + 16])
        pos += b[p + 16]
        p += 32
    cidades = {}
    for i in range(total):
        reg = b[cabecalho + i * tamanho:cabecalho + (i + 1) * tamanho]
        v = lambda c: reg[slice(*campos[c])].decode("utf-8").strip()
        if v("CT_LOCALID") in ("Cidade", "Regiões Administrativas do Distrito Federal") or v("CT_LOCALID").startswith("Distrito Estadual"):
            cidades.setdefault((v("SIGLA_UF"), chave(v("NM_LOCALID"))),
                               [v("NM_LOCALID"), v("SIGLA_UF"), float(v("LAT_LOCALI")), float(v("LONG_LOCAL"))])
    return cidades


def achar_soros(texto):
    achados = {k for k, padrao in SOROS.items() if re.search(padrao, texto, re.I)}
    for sigla in re.findall(r"\bSA[A-Za-z]+\b", texto):
        achados.update(SIGLAS.get(sigla.upper(), []))
    resto = re.sub("|".join(SOROS.values()), "", texto, flags=re.I)
    resto = re.sub(r"\b(soros?|anti|e|" + "|".join(SIGLAS) + r")\b|anti(?=\W|$)|[\s,.;/()-]", "", resto, flags=re.I)
    return [k for k in SOROS if k in achados], resto


def montar(slug, paginas, cnes_no_texto):
    uf, registros, avisos, municipio = ESTADOS[slug], [], [], ""
    for n, linhas in enumerate(paginas, 1):
        for i, c in enumerate(linhas):
            # A Bahia tem uma coluna a mais, "Atendimento" (SIM/NÃO), antes dos soros.
            mun, nome, endereco, fones, cnes, extra, atende = c if len(c) == 7 else c[:5] + ["", c[5]]
            if not any(c) or "CNES" in cnes.upper() or (n == 1 and i <= 2 and not cnes and not atende):
                continue
            if i == 0 and n > 1 and registros and not cnes and not (nome and atende):
                r = registros[-1]  # continuação de linha partida na virada de página
                avisos.append(f"{uf} p{n}: continuação juntada a '{r['nome']}': {[x for x in c if x]}")
                for campo, v in zip(("nome", "endereco", "telefones", "atende"), (nome, endereco, fones, atende)):
                    r[campo] = f"{r[campo]} {v}".strip()
                continue
            if mun:
                municipio = mun
            else:
                avisos.append(f"{uf} p{n} linha {i}: '{nome}' sem município; usado '{municipio}'")
            registros.append(dict(uf=uf, municipio=municipio, nome=nome, endereco=endereco,
                                  telefones="" if set(fones) == {"*"} else fones, cnes=cnes, atende=atende, extra=extra, p=n))
    saida = []
    for r in registros:
        atende, extra, n = r.pop("atende"), r.pop("extra"), r.pop("p")
        onde = f"{uf} p{n}: '{r['nome']}' ({r['municipio']})"
        r["soros"], resto = achar_soros(atende)
        # Unidades que recebem o soro de outro lugar: guarda o texto da própria lista.
        if re.search(r"suprid|rede de frio", atende, re.I):
            r["obs"] = atende
        elif resto:
            avisos.append(f"{onde}: texto não reconhecido: {resto}")
        if extra.upper() == "NÃO":
            avisos.append(f"{onde}: fora do site, a lista diz que não atende")
            continue
        if not r["soros"] and "obs" not in r:
            avisos.append(f"{onde}: SEM SORO na lista: '{atende}'")
        if not re.fullmatch(r"\d{4,7}", r["cnes"]):
            avisos.append(f"{onde}: CNES incomum '{r['cnes']}'")
        falta = [k for k in ("nome", "endereco", "telefones") if not r[k]]
        if falta:
            avisos.append(f"{onde}: falta {falta}")
        saida.append(r)
    lidos = " ".join(r["cnes"] for r in registros)
    fora = [c for c in cnes_no_texto if c not in lidos]
    if fora:
        avisos.append(f"{uf}: números de 7 dígitos fora da coluna CNES: {fora}")
    return saida, avisos


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor() as ex:
        lidos = list(ex.map(ler_pdf, sorted(ESTADOS, key=lambda s: -(PDFS / f"{s}.pdf").stat().st_size)))
    todos, avisos = [], []
    for item in lidos:
        r, a = montar(*item)
        todos += r
        avisos += a
    unicos = {json.dumps(r, sort_keys=True): r for r in todos}  # a lista repete algumas linhas idênticas
    avisos.append(f"linhas idênticas repetidas removidas: {len(todos) - len(unicos)}")
    todos = list(unicos.values())
    cidades = ler_cidades()
    for r in todos:
        nome = NOMES.get((r["uf"], r["municipio"]), r["municipio"])
        uf = r["uf"]
        if nome[2:3] == ":":  # unidade listada em um estado e situada em outro
            uf, nome = nome.split(":")
        c = cidades.get((uf, chave(nome)))
        if not c:
            raise SystemExit(f"Município sem correspondência no IBGE: {r['uf']} {r['municipio']}. Acrescente em NOMES.")
        r["cidade"], r["cidadeUf"], r["lat"], r["lon"] = c
    todos.sort(key=lambda r: (r["uf"], r["municipio"].casefold()))
    (RAIZ / "v3" / "dados.js").write_text(
        "// Arquivo gerado por ferramentas/gerar_dados.py. Não edite à mão.\n"
        f"window.DATAS = {json.dumps(DATAS)};\n"
        "window.HOSPITAIS = [\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in todos) + "\n];\n",
        encoding="utf-8")
    (RAIZ / "v3" / "cidades.js").write_text(
        "// Arquivo gerado por ferramentas/gerar_dados.py. Fonte: IBGE, Localidades do Brasil 2022.\n"
        "window.CIDADES = " + json.dumps(sorted(cidades.values()), ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    print("cidades do IBGE", len(cidades))
    total, ofid = Counter(r["uf"] for r in todos), Counter(r["uf"] for r in todos if OFIDICO & set(r["soros"]))
    print("unidades", len(todos), "| com soro antiofídico", sum(ofid.values()))
    print({uf: (total[uf], ofid[uf]) for uf in total})
    print("recebem o soro sob demanda", sum(1 for r in todos if "obs" in r and not r["soros"]))
    print("\n".join(avisos))


if __name__ == "__main__":
    main()
