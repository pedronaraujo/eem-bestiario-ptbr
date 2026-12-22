# Land of Eem — Bestiário Vol. 1 (PT-BR) para Foundry VTT

Módulo **de uso privado** da mesa semanal. Contém o conteúdo do *Bestiário Vol. 1* (edição brasileira, Tria Editora; © Ben Costa e James Parks), extraído do PDF comprado pelo dono do repositório. **Não distribua este módulo nem torne o repositório público.**

Requer Foundry VTT v14 e o sistema **Land of Eem (Unofficial)** `land-of-eem-rpg` 2.2+.

## O que vem no módulo

| Compêndio | Conteúdo |
|---|---|
| **Bestiário: Adversários** (`eem-bestiario-ptbr.adversarios`) | 190 adversários em pastas *Criaturas* (86), *Bichos* (73) e *Rastejantes* (31), com a arte do livro como retrato e token. |
| **Bestiário: Tabelas Aleatórias** (`eem-bestiario-ptbr.tabelas`) | Maldições (1d100), Mutações (1d20), Feitiços (1d100) e as 8 Tabelas de Terreno (1d100), cujos resultados apontam para os adversários do compêndio. |

Cada ficha traz Nível, Classe, Negociar/Domar, Ataque, Defesa, Bloqueio, Pavor, Ações e palavras-chave nos campos do sistema, e a descrição completa (texto, Nomes, Habilidades com as tabelas internas, Vulnerabilidades, Social, Combate, Derrota, Vitória, Manufatura) com a página do livro.

## A janela do Bestiário
Abra pelo botão **Abrir o Bestiário** no topo da aba Atores, pelas Ferramentas do Mestre (módulo do Patreon) ou por macro com `api.abrir()`. Só o Mestre vê.

- **Filtros:** nome ou palavra-chave, tipo, Nível do grupo, terreno e Classe.
- **Sortear do terreno:** rola a tabela 1d100 do livro e repete se cair fora dos outros filtros. Sem terreno, sorteia entre os que estão à mostra.
- **Colocar na cena:** escolha Nível e Classe (a Coragem e o Brio acompanham) e clique no mapa. Botão direito desiste. Também dá para arrastar a carta para o mapa, com os valores do compêndio.
- **Mostrar arte:** abre a imagem para todos os jogadores, sem o nome.

O desenho é o mesmo dos outros módulos de Eem; a base fica em `styles/eem-livro.css`, igual em todos.

### Valores padrão (ajuste ao importar)
O livro dá uma **faixa de Nível** e várias **Classes** possíveis. A ficha do compêndio usa:
- **Nível** = o menor da faixa (a faixa completa aparece no topo da descrição);
- **Classe** = Bruto quando disponível, senão a única listada;
- **Coragem** = valor médio da tabela do livro para essa classe e nível; **Brio** conforme a classe.

Rastejantes não têm Classe nem Coragem, como no livro.

## API (macros e mestre Claude)
```js
const bestiario = game.modules.get('eem-bestiario-ptbr').api
await bestiario.listar({ tipo: 'critter' })        // índice leve
await bestiario.buscar('dragão')                    // documento do compêndio
await bestiario.importar('abobrino', { nivel: 3, classe: 'goon' }) // cria no mundo com Coragem/Brio recalculados
bestiario.abrir()                                   // abre a janela
await bestiario.rolar('florestas')                  // rola a tabela de terreno e mostra no chat
await bestiario.rolar('Maldições', { mostrar: false })
```
O módulo dispara o hook `eemBestiarioReady` com a API quando o mundo fica pronto.

## Instalação no servidor
Em *Configuração → Módulos de Complemento → Instalar Módulo*, cole no campo **URL do Manifesto**:

```
https://raw.githubusercontent.com/pedronaraujo/eem-bestiario-ptbr/main/module.json
```

Depois ative o módulo em *Gerenciar Módulos* no mundo. O manifesto lê o branch `main`, então o conteúdo precisa estar mergeado lá. Para atualizar, use *Atualizar* na lista de módulos depois de cada merge (a versão sobe a cada mudança).

Sem manifesto, também dá para copiar a pasta inteira para `Data/modules/eem-bestiario-ptbr/` no servidor.

## Regerar os compêndios
Os dados editáveis estão em `packs/_source/` (JSON). Depois de editar:
```bash
cd tools && npm install && npm run packs
```
`tools/extracao/` tem os scripts que leram o PDF (PyMuPDF) e geraram os JSON e as artes; eles precisam do PDF localmente, que **não** fica no repositório.

### Alternativa: compêndios de mundo pelo navegador
`tools/instalar-no-mundo.cjs` (Playwright) entra no mundo como GM, envia as artes para `Data/eem-bestiario-ptbr/` e cria os compêndios de mundo `world.bestiario-adversarios` e `world.bestiario-tabelas`. Foi assim que o bestiário foi instalado no mundo `land-of-eem` em 2026-11-28. Nesse modo a API do módulo não existe; use os compêndios diretamente.
