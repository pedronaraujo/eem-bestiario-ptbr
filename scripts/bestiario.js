/**
 * Bestiário Vol. 1 (PT-BR) para Land of Eem.
 * Expõe uma API pequena para macros e para o mestre Claude (eem-mestre-claude):
 *   game.modules.get('eem-bestiario-ptbr').api
 */
import { JanelaBestiario } from './navegador.mjs'

const MOD = 'eem-bestiario-ptbr'

const norm = (s) =>
  String(s ?? '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .trim()

const pack = (name) => game.packs.get(`${MOD}.${name}`)

/** Lista os adversários (índice leve). Filtros opcionais: tipo ('creature'|'critter'|'creeper'). */
async function listar({ tipo } = {}) {
  const idx = await pack('adversarios').getIndex({
    fields: ['img', 'system.type', 'system.level', 'system.keywords', 'flags.' + MOD],
  })
  return idx
    .filter((e) => !tipo || e.system?.type === tipo)
    .map((e) => ({
      uuid: e.uuid,
      nome: e.name,
      tipo: e.system?.type,
      niveis: e.flags?.[MOD]?.levelRange ?? '',
      classes: e.flags?.[MOD]?.classes ?? [],
      palavras: e.system?.keywords ?? [],
      pagina: e.flags?.[MOD]?.page,
      img: e.img,
    }))
}

/** Busca um adversário pelo nome (sem acento/maiúsculas). Retorna o documento do compêndio. */
async function buscar(nome) {
  const alvo = norm(nome)
  const idx = await pack('adversarios').getIndex()
  const hit = idx.find((e) => norm(e.name) === alvo) ?? idx.find((e) => norm(e.name).includes(alvo))
  return hit ? pack('adversarios').getDocument(hit._id) : null
}

/** Coragem média e Brio por Classe, da configuração do próprio sistema (que não a publica em CONFIG). */
async function estatisticas() {
  try {
    return (await import('../../../systems/land-of-eem-rpg/system/config.js')).LANDOFEEM.adversaryStats
  } catch (err) {
    console.warn(`${MOD} | não consegui ler a Coragem por Classe do sistema; fica a do compêndio.`, err)
    return null
  }
}

/** Importa um adversário para o mundo, ajustando Nível e Classe (goon|bruiser|champion). */
async function importar(nome, { nivel, classe } = {}) {
  const doc = await buscar(nome)
  if (!doc) return null
  const data = game.actors.fromCompendium(doc)
  if (classe) data.system.class = classe
  if (nivel) data.system.level = nivel
  const stats = (await estatisticas())?.[data.system.class]
  if (stats) {
    const lv = data.system.level
    data.system.courage = { max: stats.averageCourage[lv], value: stats.averageCourage[lv] }
    data.system.skills = { mettle: stats.mettle }
  }
  return Actor.implementation.create(data)
}

const TERRENOS = {
  cidades: 'Cidades e vilas',
  costas: 'Costas e oceanos',
  desertos: 'Desertos e planícies',
  florestas: 'Florestas e campinas',
  masmorras: 'Masmorras e subterras',
  montanhas: 'Montanhas e colinas',
  pantanos: 'Pântanos e brejos',
  rios: 'Rios e lagos',
}

/** Encontra uma tabela do bestiário pelo nome ('Maldições', 'Feitiços', 'florestas'...). */
async function tabela(nome) {
  const alvo = norm(TERRENOS[norm(nome)] ?? nome)
  const idx = await pack('tabelas').getIndex()
  const hit = idx.find((e) => norm(e.name).replace(/^terreno: /, '') === alvo) ?? idx.find((e) => norm(e.name).includes(alvo))
  return hit ? pack('tabelas').getDocument(hit._id) : null
}

/** Rola uma tabela do bestiário. Retorna { total, resultados: [{ nome, texto, uuid }] }. */
async function rolar(nome, { mostrar = true } = {}) {
  const t = await tabela(nome)
  if (!t) return null
  const draw = await t.draw({ displayChat: mostrar })
  return {
    tabela: t.name,
    total: draw.roll.total,
    resultados: draw.results.map((r) => ({ nome: r.name, texto: r.description, uuid: r.documentUuid ?? null })),
  }
}

/** Abre a janela do Bestiário (só para o Mestre). */
let janela = null
function abrir() {
  if (!game.user.isGM) { ui.notifications.warn('O Bestiário é só para o Mestre.'); return null }
  janela ??= new JanelaBestiario(api)
  janela.render({ force: true })
  return janela
}

const api = { listar, buscar, importar, tabela, rolar, TERRENOS, abrir }

Hooks.once('init', () => {
  game.modules.get(MOD).api = api
})

Hooks.once('ready', () => {
  Hooks.callAll('eemBestiarioReady', api)
})

/** Botão no topo da aba Atores. */
Hooks.on('renderActorDirectory', (_app, html) => {
  if (!game.user.isGM || html.querySelector('.eem-bes-abrir')) return
  const b = document.createElement('button')
  b.type = 'button'
  b.className = 'eem-bes-abrir'
  b.innerHTML = '<i class="fas fa-paw" inert></i> Abrir o Bestiário'
  b.addEventListener('click', abrir)
  const linha = html.querySelector('.directory-header .header-actions')
  if (linha) linha.append(b)
  else html.querySelector('.directory-header')?.append(b)
})
