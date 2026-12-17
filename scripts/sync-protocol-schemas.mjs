#!/usr/bin/env node
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import process from 'node:process'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const SOURCE_DIR = path.join(ROOT, 'docs', 'protocols', 'schemas')
const TARGET_DIR = path.join(ROOT, 'packages', 'protocol', 'schemas')
const CHECK_ONLY = process.argv.includes('--check')

if (!fs.existsSync(SOURCE_DIR)) {
  console.error(`Missing canonical schema directory: ${path.relative(ROOT, SOURCE_DIR)}`)
  process.exit(2)
}

const sourceFiles = fs
  .readdirSync(SOURCE_DIR)
  .filter((name) => name.endsWith('.schema.json'))
  .sort()

if (sourceFiles.length === 0) {
  console.error('No canonical schema files found.')
  process.exit(1)
}

if (!CHECK_ONLY) {
  fs.mkdirSync(TARGET_DIR, { recursive: true })
}

const existing = fs.existsSync(TARGET_DIR)
  ? fs.readdirSync(TARGET_DIR).filter((name) => name.endsWith('.schema.json')).sort()
  : []

const errors = []
const expectedSet = new Set(sourceFiles)
for (const name of existing) {
  if (!expectedSet.has(name)) {
    if (CHECK_ONLY) {
      errors.push(`Unexpected generated schema file: packages/protocol/schemas/${name}`)
    } else {
      fs.unlinkSync(path.join(TARGET_DIR, name))
    }
  }
}

for (const name of sourceFiles) {
  const sourcePath = path.join(SOURCE_DIR, name)
  const targetPath = path.join(TARGET_DIR, name)
  const sourceContent = fs.readFileSync(sourcePath, 'utf8')
  const targetContent = fs.existsSync(targetPath) ? fs.readFileSync(targetPath, 'utf8') : null
  if (targetContent !== sourceContent) {
    if (CHECK_ONLY) {
      errors.push(`Generated schema is out of sync: packages/protocol/schemas/${name}`)
    } else {
      fs.writeFileSync(targetPath, sourceContent, 'utf8')
    }
  }
}

if (errors.length > 0) {
  console.error('Protocol schema mirror check failed:')
  for (const message of errors) console.error(`- ${message}`)
  console.error('Run: npm run protocol:sync')
  process.exit(1)
}

console.log(
  CHECK_ONLY
    ? `Protocol schema mirror verified: ${sourceFiles.length} files match docs/protocols/schemas.`
    : `Protocol schema mirror synced: ${sourceFiles.length} files -> packages/protocol/schemas.`,
)
