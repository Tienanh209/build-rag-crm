#!/usr/bin/env node

const fs   = require('fs')
const path = require('path')

const SRC      = path.resolve(__dirname, 'src')
const OVERRIDE = path.resolve(__dirname, 'src_override')

if (!fs.existsSync(OVERRIDE)) {
  console.log('[merge-overrides] No src_override/ found — skipping.')
  process.exit(0)
}

let copied = 0
let failed = 0

function copyDir(srcDir, destDir) {
  fs.mkdirSync(destDir, { recursive: true })

  for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
    const srcPath  = path.join(srcDir,  entry.name)
    const destPath = path.join(destDir, entry.name)

    if (entry.isDirectory()) {
      copyDir(srcPath, destPath)
    } else {
      try {
        const content = fs.readFileSync(srcPath)
        fs.writeFileSync(destPath, content)
        console.log(`  [override] ${path.relative(__dirname, destPath)}`)
        copied++
      } catch (err) {
        console.error(`  [FAILED]   ${path.relative(__dirname, destPath)} — ${err.message}`)
        failed++
      }
    }
  }
}

console.log('[merge-overrides] Applying src_override → src ...')
copyDir(OVERRIDE, SRC)

if (failed > 0) {
  console.error(`\n[merge-overrides]  ${failed} file(s) failed. Build aborted.`)
  process.exit(1)
}

console.log(`[merge-overrides] . Done. ${copied} file(s) copied.\n`)