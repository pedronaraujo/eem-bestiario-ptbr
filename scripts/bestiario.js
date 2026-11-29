/**
 * Bestiário Vol. 1 (PT-BR) para Land of Eem.
 * Expõe uma API pequena para macros e para o mestre Claude (eem-mestre-claude):
 *   game.modules.get('eem-bestiario-ptbr').api
 */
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

/** Importa um adversário para o mundo, ajustando Nível e Classe (goon|bruiser|champion). */
async function importar(nome, { nivel, classe } = {}) {
  const doc = await buscar(nome)
  if (!doc) return null
  const data = game.actors.fromCompendium(doc)
  if (classe) data.system.class = classe
  if (nivel) data.system.level = nivel
  const stats = CONFIG.LANDOFEEM?.adversaryStats?.[data.system.class]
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

Hooks.once('init', () => {
  game.modules.get(MOD).api = { listar, buscar, importar, tabela, rolar, TERRENOS }
})

Hooks.once('ready', () => {
  Hooks.callAll('eemBestiarioReady', game.modules.get(MOD).api)
})
