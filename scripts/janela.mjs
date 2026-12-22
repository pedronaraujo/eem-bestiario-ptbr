// Janela em forma de livro: cabe na tela, guarda lugar para as fitas do lado de fora e marca a capa.
const FITA = 178 // largura da fita aberta
const FITA_SO = 76 // só o ícone, em telas estreitas

export function comJanela(Base) {
  return class JanelaLivro extends Base {
    #fitas = false

    async _onFirstRender(context, options) {
      await super._onFirstRender(context, options)
      const p = {}
      const max = window.innerWidth - (this.#fitas ? FITA_SO : 0) - 20
      if (this.position.width > max) p.width = max
      if (this.position.height > window.innerHeight - 20) p.height = window.innerHeight - 20
      if (Object.keys(p).length) this.setPosition(p)
    }

    async _onRender(context, options) {
      await super._onRender(context, options)
      this.element.dataset.theme = 'default'
      this.#fitas = !!this.element.querySelector('.eem-fitas')
      if (this.#fitas) this.#ajustar()
    }

    _updatePosition(position) {
      const p = super._updatePosition(position)
      if (!this.#fitas || this.minimized || typeof p.width !== 'number') return p
      const fita = window.innerWidth - p.width >= FITA ? FITA : FITA_SO
      p.left = Math.max(0, Math.min(p.left, window.innerWidth - p.width - fita))
      return p
    }

    setPosition(position) {
      const p = super.setPosition(position)
      if (this.#fitas) this.#ajustar()
      return p
    }

    #ajustar() {
      this.element?.querySelector('.eem-fitas')?.classList.toggle('so', window.innerWidth - this.element.offsetWidth < FITA)
    }
  }
}
