// Janela do Bestiário: filtrar por tipo, Nível, terreno e Classe, sortear e colocar na cena.
import { comJanela } from './janela.mjs'

const MOD = 'eem-bestiario-ptbr'
const { ApplicationV2, HandlebarsApplicationMixin } = foundry.applications.api
const tpl = (n) => `modules/${MOD}/templates/${n}.hbs`

const TIPOS = { creature: 'Criatura', critter: 'Bicho', creeper: 'Rastejante' }
const CLASSES = { goon: 'Capanga', bruiser: 'Bruto', champion: 'Campeão' }
const SIGLA = { Cp: 'goon', B: 'bruiser', Cm: 'champion' }

const norm = (s) => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim()
const vazios = () => ({ busca: '', tipos: new Set(Object.keys(TIPOS)), nivel: 0, terreno: '', classes: new Set() })

/** Primeiro parágrafo de texto da descrição (pula a linha de Nível, a página do livro e os Nomes). */
function resumo(html) {
  const div = document.createElement('div')
  div.innerHTML = String(html ?? '').split(/<h3/i)[0]
  return [...div.querySelectorAll('p')].map((p) => p.textContent.trim()).find((t) => t && !/^(Nível \d|Bestiário Vol|Nomes:)/.test(t)) ?? ''
}

/** Nível médio dos personagens que têm jogador, para começar o filtro perto do grupo. */
function nivelDoGrupo() {
  const pjs = game.actors.filter((a) => a.type === 'player' && a.hasPlayerOwner)
  const media = pjs.reduce((n, a) => n + (Number(a.system.level) || 1), 0) / (pjs.length || 1)
  return Math.clamp(Math.round(media) || 1, 1, 10)
}

export class JanelaBestiario extends comJanela(HandlebarsApplicationMixin(ApplicationV2)) {
  static DEFAULT_OPTIONS = {
    id: 'eem-bestiario',
    classes: ['eem-livro', 'eem-bes'],
    position: { width: 1328, height: 760 },
    window: { title: 'Bestiário', icon: 'fas fa-paw', resizable: true },
    actions: {
      classe: JanelaBestiario.#classe,
      nivelGrupo: JanelaBestiario.#nivelGrupo,
      escolher: function (_ev, alvo) { return this.escolher(alvo.dataset.uuid) },
      limpar: JanelaBestiario.#limpar,
      sortear: JanelaBestiario.#sortear,
      nivel: function (_ev, alvo) { this.nivel += Number(alvo.dataset.delta); return this.render({ parts: ['detalhe'] }) },
      colocar: JanelaBestiario.#colocar,
      importar: JanelaBestiario.#importar,
      ficha: async function () { return (await fromUuid(this.atual.uuid))?.sheet.render({ force: true }) },
      arte: JanelaBestiario.#arte,
    },
  }

  static PARTS = {
    lateral: { template: tpl('lateral') },
    lista: { template: tpl('lista'), scrollable: ['.eem-bes-grade'] },
    detalhe: { template: tpl('detalhe'), scrollable: ['.eem-bes-leitura'] },
  }

  /** @param {object} api  A API do módulo (listar, tabela, preparar, TERRENOS). */
  constructor(api, options = {}) {
    super(options)
    this.api = api
    this.f = vazios()
    this.atual = null
    this.nivel = 1
    this.classe = ''
    this.sorteio = ''
    this.porTerreno = new Map()
  }

  async #carregar() {
    const lista = await this.api.listar()
    this.lista = lista.map((a) => {
      const n = String(a.niveis).match(/\d+/g)?.map(Number) ?? []
      return { ...a, tipoNome: TIPOS[a.tipo] ?? a.tipo, min: n[0] ?? 0, max: n[1] ?? n[0] ?? 0, classes: a.classes.map((c) => SIGLA[c]).filter(Boolean), chave: norm(`${a.nome} ${a.palavras.join(' ')}`) }
    }).sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'))
  }

  /** Endereços dos adversários de um terreno, pela tabela do livro. */
  async #doTerreno(id) {
    if (!this.porTerreno.has(id)) {
      const t = await this.api.tabela(id)
      this.porTerreno.set(id, new Set(t?.results.map((r) => r.documentUuid).filter(Boolean)))
    }
    return this.porTerreno.get(id)
  }

  async _prepareContext() {
    if (!this.lista) await this.#carregar()
    const { f, atual: a } = this
    const doc = a ? await fromUuid(a.uuid) : null
    return {
      f, a, lista: this.lista, nivel: this.nivel, sorteio: this.sorteio, temCena: !!canvas?.ready,
      tipos: Object.entries(TIPOS).map(([id, nome]) => ({ id, nome, sel: f.tipos.has(id), total: this.lista.filter((x) => x.tipo === id).length })),
      terrenos: Object.entries(this.api.TERRENOS).map(([id, nome]) => ({ id, nome, sel: f.terreno === id })),
      classes: Object.entries(CLASSES).map(([id, nome]) => ({ id, nome, sel: f.classes.has(id) })),
      classesDele: a?.classes.map((id) => ({ id, nome: CLASSES[id], sel: id === this.classe })) ?? [],
      palavras: a?.palavras.map((p) => p.split('/').join(' ou ')) ?? [],
      texto: doc ? resumo(doc.system.description) : '',
    }
  }

  async _onRender(context, options) {
    await super._onRender(context, options)
    this.element.dataset.capa = 'critter'
    await this.#filtrar()
  }

  _attachPartListeners(parte, el, options) {
    super._attachPartListeners(parte, el, options)
    if (parte === 'lateral') {
      el.querySelector('[name=busca]').addEventListener('input', (ev) => { this.f.busca = ev.target.value; this.#filtrar() })
      for (const c of el.querySelectorAll('[name=tipo]')) c.addEventListener('change', () => { this.f.tipos[c.checked ? 'add' : 'delete'](c.value); this.#filtrar() })
      el.querySelector('[name=terreno]').addEventListener('change', (ev) => { this.f.terreno = ev.target.value; this.render({ parts: ['lateral'] }) })
    }
    if (parte === 'lista') {
      el.addEventListener('dragstart', (ev) => {
        const uuid = ev.target.closest?.('[data-uuid]')?.dataset.uuid
        if (uuid) ev.dataTransfer.setData('text/plain', JSON.stringify({ type: 'Actor', uuid }))
      })
      el.addEventListener('dblclick', async (ev) => {
        const uuid = ev.target.closest('[data-uuid]')?.dataset.uuid
        if (uuid) (await fromUuid(uuid))?.sheet.render({ force: true })
      })
    }
    if (parte === 'detalhe') el.querySelector('[name=classe]')?.addEventListener('change', (ev) => { this.classe = ev.target.value })
  }

  /** Mostra só as cartas que passam nos filtros, sem redesenhar a lista. */
  async #filtrar() {
    const { f } = this
    const busca = norm(f.busca)
    const terreno = f.terreno ? await this.#doTerreno(f.terreno) : null
    this.visiveis = this.lista.filter((a) => f.tipos.has(a.tipo) && (!busca || a.chave.includes(busca)) && (!terreno || terreno.has(a.uuid))
      && (!f.nivel || !a.min || (a.min <= f.nivel && f.nivel <= a.max)) && (!f.classes.size || a.classes.some((c) => f.classes.has(c))))
    const passa = new Set(this.visiveis.map((a) => a.uuid))
    const el = this.element?.querySelector('.eem-bes-lista')
    if (!el) return
    for (const c of el.querySelectorAll('.eem-bes-carta')) {
      c.hidden = !passa.has(c.dataset.uuid)
      c.classList.toggle('sel', c.dataset.uuid === this.atual?.uuid)
    }
    el.querySelector('.eem-vazio').hidden = passa.size > 0
    el.querySelector('h2').textContent = f.terreno ? this.api.TERRENOS[f.terreno] : 'Todos os adversários'
    el.querySelector('[data-conta]').textContent = passa.size === this.lista.length ? `${passa.size} no livro` : `${passa.size} de ${this.lista.length}`
  }

  async escolher(uuid, sorteio = '') {
    const a = this.lista.find((x) => x.uuid === uuid)
    if (!a) return
    this.atual = a
    this.sorteio = sorteio
    this.nivel = Math.clamp(this.f.nivel || a.min, a.min, a.max)
    this.classe = a.classes.find((c) => this.f.classes.has(c)) ?? (a.classes.includes('bruiser') ? 'bruiser' : a.classes[0] ?? '')
    await this.render({ parts: ['detalhe'] })
  }

  static #classe(_ev, alvo) {
    const c = alvo.dataset.classe
    if (!this.f.classes.delete(c)) this.f.classes.add(c)
    return this.render({ parts: ['lateral'] })
  }

  static #nivelGrupo(_ev, alvo) {
    this.f.nivel = this.f.nivel ? Math.min(10, this.f.nivel + Number(alvo.dataset.delta)) : nivelDoGrupo()
    return this.render({ parts: ['lateral'] })
  }

  static #limpar() {
    this.f = vazios()
    return this.render({ parts: ['lateral'] })
  }

  /** Com um terreno, rola a tabela do livro (de novo, se cair fora dos outros filtros); sem ele, sorteia entre os que estão à mostra. */
  static async #sortear() {
    const { visiveis, f } = this
    if (!visiveis?.length) return ui.notifications.warn('Nenhum adversário com esses filtros para sortear.')
    let uuid, texto, roll
    if (f.terreno) {
      const t = await this.api.tabela(f.terreno)
      const passa = new Set(visiveis.map((a) => a.uuid))
      for (let i = 0; i < 200 && !uuid; i++) {
        roll = await new Roll(t.formula).evaluate()
        uuid = t.getResultsForRoll(roll.total).map((r) => r.documentUuid).find((u) => passa.has(u))
      }
      texto = `Saiu ${roll.total} no ${t.formula} de ${this.api.TERRENOS[f.terreno]}`
    }
    if (!uuid) {
      roll = await new Roll(`1d${visiveis.length}`).evaluate()
      uuid = visiveis[roll.total - 1].uuid
      texto = `Sorteado entre ${visiveis.length}`
    }
    if (game.dice3d) game.dice3d.showForRoll(roll, game.user, false).catch(() => null)
    await this.escolher(uuid, texto)
    this.element.querySelector(`.eem-bes-carta[data-uuid="${uuid}"]`)?.scrollIntoView({ block: 'nearest' })
  }

  /** O adversário nesse Nível e Classe em Atores: usa o que já veio do Bestiário ou importa. */
  async #ator() {
    const { atual: a, nivel, classe } = this
    const igual = game.actors.find((x) => x._stats.compendiumSource === a.uuid && (!a.min || (x.system.level === nivel && x.system.class === classe)))
    return igual ? { ator: igual, novo: false } : { ator: await this.api.importar(a.nome, a.min ? { nivel, classe } : {}), novo: true }
  }

  static async #importar() {
    const { ator, novo } = await this.#ator()
    ui.notifications.info(novo ? `${ator.name} está em Atores.` : `${ator.name} já estava em Atores.`)
  }

  /** O ícone acompanha o mouse até o clique no mapa; botão direito desiste. */
  static async #colocar() {
    const { ator, novo } = await this.#ator()
    if (!ator) return
    const token = await ator.getTokenDocument({ level: canvas.level?.id, sort: Math.max(canvas.tokens.getMaxSort() + 1, 0) }, { parent: canvas.scene })
    await this.minimize()
    try {
      const postos = await canvas.tokens.placeTokens([token.toObject()])
      if (!postos.length && novo) await ator.delete()
    } finally { await this.maximize() }
  }

  static async #arte() {
    const a = this.atual
    const app = new foundry.applications.apps.ImagePopout({ src: a.img, uuid: a.uuid, window: { title: a.nome }, showTitle: false })
    await app.render({ force: true })
    app.shareImage()
  }
}
