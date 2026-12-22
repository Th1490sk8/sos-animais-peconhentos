const ESTADOS = {
  AC: 'Acre', AL: 'Alagoas', AP: 'Amapá', AM: 'Amazonas', BA: 'Bahia', CE: 'Ceará', DF: 'Distrito Federal',
  ES: 'Espírito Santo', GO: 'Goiás', MA: 'Maranhão', MT: 'Mato Grosso', MS: 'Mato Grosso do Sul', MG: 'Minas Gerais',
  PA: 'Pará', PB: 'Paraíba', PR: 'Paraná', PE: 'Pernambuco', PI: 'Piauí', RJ: 'Rio de Janeiro', RN: 'Rio Grande do Norte',
  RS: 'Rio Grande do Sul', RO: 'Rondônia', RR: 'Roraima', SC: 'Santa Catarina', SP: 'São Paulo', SE: 'Sergipe', TO: 'Tocantins',
};
const SOROS = {
  botropico: 'Botrópico (jararaca)', crotalico: 'Crotálico (cascavel)', elapidico: 'Elapídico (coral)',
  laquetico: 'Laquético (surucucu)', escorpionico: 'Escorpiônico', foneutrico: 'Fonêutrico (armadeira)',
  loxoscelico: 'Loxoscélico (aranha-marrom)', aracnidico: 'Antiaracnídico', lonomico: 'Lonômico (lagarta)',
};
const ANIMAIS = {
  cobra: { nome: 'cobra', soros: ['botropico', 'crotalico', 'elapidico', 'laquetico'] },
  escorpiao: { nome: 'escorpião', soros: ['escorpionico'] },
  aranha: { nome: 'aranha', soros: ['foneutrico', 'loxoscelico', 'aracnidico'] },
  lagarta: { nome: 'lagarta', soros: ['lonomico'] },
};
const POR_PAGINA = 30;

const $ = (id) => document.getElementById(id);
const semAcento = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const el = (tag, props = {}, ...filhos) => {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...filhos);
  return n;
};

for (const h of HOSPITAIS) h.busca = semAcento(`${h.municipio} ${h.cidade} ${h.nome}`);
const LUGARES = CIDADES.map(([nome, uf, lat, lon]) => ({ nome, uf, lat, lon, busca: semAcento(nome) }));
// Postos indígenas, de fronteira e similares: podem ficar muito longe da sede do município.
const REMOTA = /\b(UBSI|PB|DSEI|CASAI)\b|polo.?base|pelot[ãa]o|ind[íi]gena|companhia especial|^comunidade/i;
let origem = null;

// Distância em linha reta, em km.
function distancia(a, b) {
  const r = Math.PI / 180;
  const x = Math.sin((b.lat - a.lat) * r / 2) ** 2
    + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(x));
}

function textoDistancia(h) {
  const km = distancia(origem, h);
  if (origem.nome === h.cidade && origem.uf === h.cidadeUf) return 'Na sua cidade';
  return km < 10 ? 'Cidade a menos de 10 km' : `Cidade a cerca de ${Math.round(km)} km em linha reta`;
}
for (const [uf, nome] of Object.entries(ESTADOS)) $('uf').append(el('option', { value: uf, textContent: nome }));

// Primeiro telefone completo do texto. Se não houver um claro, não cria link.
function telefone(texto) {
  const m = texto.match(/(?:\(0?(\d{2})\)|^0?(\d{2})(?!\d))[\s-]*((?:9[\s-]*)?\d{4})[\s.-]*(\d{4})(?!\d)/);
  const ddd = m && (m[1] || m[2]);
  const inicio = m && m[3].replace(/\D/g, '');
  return m && { numero: `+55${ddd}${inicio}${m[4]}`, rotulo: `(${ddd}) ${inicio}-${m[4]}` };
}

function cartao(h, animal) {
  const daqui = ANIMAIS[animal].soros;
  const tem = h.soros.filter((s) => daqui.includes(s));
  const c = el('article', { className: 'cartao' });
  c.append(el('h3', { textContent: h.nome }));
  c.append(el('p', { className: 'local', textContent: `${h.cidade}, ${h.cidadeUf}` }));
  if (origem) c.append(el('p', { className: 'distancia', textContent: textoDistancia(h) }));
  if (REMOTA.test(h.nome) || REMOTA.test(h.endereco)) {
    c.append(el('p', { className: 'demanda', textContent: 'Pode ficar em área remota, longe da cidade. Confirme o local e o acesso antes de ir.' }));
  }

  if (h.obs) {
    const aviso = tem.length ? 'Atenção: parte dos soros vem de outro local.' : 'O soro não fica nesta unidade.';
    c.append(el('p', { className: 'demanda' }, el('strong', { textContent: aviso }), ` Texto da lista: “${h.obs}”`));
  }
  if (tem.length) {
    c.append(el('ul', { className: 'soros' }, ...tem.map((s) => el('li', { textContent: SOROS[s] }))));
    if (animal === 'cobra' && tem.length < daqui.length) {
      const falta = daqui.filter((s) => !tem.includes(s)).map((s) => SOROS[s]).join(', ');
      c.append(el('p', { className: 'falta', textContent: `Não constam na lista: ${falta}.` }));
    }
  }
  if (/rede de frio|secretaria/i.test(h.nome)) {
    c.append(el('p', { className: 'demanda', textContent: 'Pelo nome, este local pode guardar o soro sem atender pacientes. Ligue antes de ir.' }));
  }
  c.append(el('p', { textContent: h.endereco || 'Endereço não informado na lista.' }));

  const tel = telefone(h.telefones);
  c.append(el('p', { textContent: h.telefones ? `Telefone na lista: ${h.telefones}` : 'Telefone não informado na lista.' }));
  const acoes = el('div', { className: 'acoes' });
  if (tel) acoes.append(el('a', { className: 'ligar', href: `tel:${tel.numero}`, textContent: `Ligar ${tel.rotulo}` }));
  const destino = [h.nome, h.endereco, h.cidade, h.cidadeUf].filter(Boolean).join(', ');
  acoes.append(el('a', {
    className: 'mapa', target: '_blank', rel: 'noopener', textContent: 'Buscar no mapa',
    href: `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(destino)}`,
  }));
  c.append(acoes);
  c.append(el('p', { className: 'origem', textContent: `Ministério da Saúde, lista de ${DATAS[h.uf]}${h.cnes ? ` · CNES ${h.cnes}` : ''}` }));
  return c;
}

let limite = POR_PAGINA;

function atualizar() {
  const animal = document.querySelector('[name=animal]:checked').value;
  const especie = animal === 'cobra' ? $('especie').value : '';
  const uf = $('uf').value;
  const termos = semAcento($('texto').value).split(/\s+/).filter(Boolean);
  $('campo-especie').hidden = animal !== 'cobra';
  $('lista').replaceChildren();
  $('mais').hidden = true;

  if (!origem && !uf && termos.join('').length < 3) {
    $('resumo').textContent = 'Informe sua cidade ou use sua localização para ver as unidades mais próximas.';
    return;
  }

  const alvo = especie ? [especie] : ANIMAIS[animal].soros;
  const quantos = (h) => h.soros.filter((s) => alvo.includes(s)).length;
  const noLugar = (h) => !uf || h.uf === uf || h.cidadeUf === uf;
  const noMunicipio = (h) => termos.length > 0 && termos.every((t) => semAcento(`${h.municipio} ${h.cidade}`).includes(t));
  const comTexto = (h) => termos.every((t) => h.busca.includes(t));
  // Unidade sem soro no local só entra pela observação da própria lista, sempre com aviso no cartão.
  const serve = (h) => quantos(h) > 0 || Boolean(h.obs);
  const achados = HOSPITAIS.filter((h) => noLugar(h) && comTexto(h) && serve(h)).sort((a, b) =>
    (origem ? distancia(origem, a) - distancia(origem, b) : 0)
    || (quantos(b) > 0) - (quantos(a) > 0)
    || noMunicipio(b) - noMunicipio(a)
    || a.cidadeUf.localeCompare(b.cidadeUf)
    || a.cidade.localeCompare(b.cidade, 'pt-BR')
    || quantos(b) - quantos(a));

  const soro = especie ? `soro ${SOROS[especie].toLowerCase()}` : `soro para ${ANIMAIS[animal].nome}`;
  const onde = uf ? `${ESTADOS[uf]}: ` : '';
  if (!achados.length) {
    $('resumo').textContent = `${onde}nenhuma unidade com ${soro} encontrada${termos.length ? ` para “${$('texto').value.trim()}”` : ''}. `
      + 'Confira a escrita ou apague o município e escolha o estado para ver as cidades vizinhas. Em emergência, ligue 192.';
    return;
  }
  const locais = achados.filter((h) => quantos(h) > 0).length;
  const demanda = achados.length - locais;
  const plural = (n) => `${n} ${n === 1 ? 'unidade' : 'unidades'}`;
  if (origem) {
    const longe = distancia(origem, achados[0]);
    $('resumo').textContent = `${onde}${onde ? 'u' : 'U'}nidades com ${soro} mais próximas de ${origem.nome}${origem.uf ? `, ${origem.uf}` : ''}. `
      + (longe >= 10 ? `A primeira fica em uma cidade a cerca de ${Math.round(longe)} km. ` : '')
      + 'A distância é até a cidade, não até a unidade. O caminho por estrada é maior.';
  } else $('resumo').textContent = onde
    + (locais ? `${plural(locais)} com ${soro}.` : `nenhuma unidade com ${soro} no local.`)
    + (demanda ? ` No fim da lista, ${plural(demanda)} sem esse soro confirmado no local.` : '');
  $('lista').append(...achados.slice(0, limite).map((h) => cartao(h, animal)));
  $('mais').hidden = achados.length <= limite;
}

const reiniciar = () => { limite = POR_PAGINA; atualizar(); };

function definirOrigem(lugar) {
  origem = lugar;
  $('sugestoes').hidden = true;
  $('uf').value = '';
  $('texto').value = '';
  reiniciar();
  $('resumo').scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function sugerir() {
  const t = semAcento($('cidade').value.trim()).replace(/[,-]\s*[a-z]{2}$/, '').trim();
  const achadas = t.length < 2 ? [] : LUGARES.filter((l) => l.busca.includes(t))
    .sort((a, b) => b.busca.startsWith(t) - a.busca.startsWith(t) || a.busca.length - b.busca.length || a.uf.localeCompare(b.uf))
    .slice(0, 8);
  $('sugestoes').replaceChildren(...achadas.map((l) => {
    const b = el('button', { type: 'button', textContent: `${l.nome}, ${l.uf}` });
    b.addEventListener('click', () => { $('cidade').value = `${l.nome}, ${l.uf}`; definirOrigem(l); });
    return el('li', {}, b);
  }));
  $('sugestoes').hidden = !achadas.length;
  $('aviso-local').textContent = t.length >= 2 && !achadas.length ? 'Cidade não encontrada. Confira a escrita.' : '';
}

$('cidade').addEventListener('input', (e) => {
  e.stopPropagation();
  origem = null; // evita mostrar distância de uma cidade que não é mais a digitada
  sugerir();
  reiniciar();
});
$('gps').addEventListener('click', () => {
  const aviso = $('aviso-local');
  const falhou = (motivo) => { aviso.textContent = `Digite sua cidade acima para continuar. ${motivo}`; };
  if (!navigator.geolocation || !window.isSecureContext) { falhou('Este navegador não permite usar a localização nesta página.'); return; }
  aviso.textContent = 'Obtendo sua localização…';
  navigator.geolocation.getCurrentPosition(({ coords }) => {
    $('cidade').value = '';
    aviso.textContent = 'Usando a localização do seu aparelho.';
    definirOrigem({ nome: 'você', uf: '', lat: coords.latitude, lon: coords.longitude });
  }, (erro) => {
    // 1: permissão negada; 2: posição indisponível; 3: demorou demais
    falhou({
      1: 'A localização está bloqueada. Para usar, permita a localização para este site no navegador e confira se ela está ligada nas configurações do aparelho.',
      2: 'O aparelho não informou a localização. Confira se ela está ligada nas configurações do celular ou do Windows.',
    }[erro.code] || 'A localização demorou demais para responder. Você pode tentar de novo.');
  }, { timeout: 15000, maximumAge: 300000 });
});
$('busca').addEventListener('input', reiniciar);
$('busca').addEventListener('submit', (e) => { e.preventDefault(); if (!$('sugestoes').hidden) { $('sugestoes').querySelector('button').click(); return; } $('resumo').scrollIntoView({ behavior: 'smooth' }); });
$('mais').addEventListener('click', () => { limite += POR_PAGINA; atualizar(); });
atualizar();
