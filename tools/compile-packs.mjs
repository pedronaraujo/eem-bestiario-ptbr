// Compila packs/_source/<pack>/*.json em packs/<pack> (LevelDB) — ou o inverso com --unpack.
import { compilePack, extractPack } from '@foundryvtt/foundryvtt-cli'
import { rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const unpack = process.argv.includes('--unpack')
for (const name of ['adversarios', 'tabelas']) {
  const src = path.join(root, 'packs/_source', name)
  const dst = path.join(root, 'packs', name)
  if (unpack) {
    await extractPack(dst, src, { log: false })
  } else {
    rmSync(dst, { recursive: true, force: true })
    await compilePack(src, dst, { log: false, recursive: false })
  }
  console.log(`${unpack ? 'extraído' : 'compilado'}: ${name}`)
}
