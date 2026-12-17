#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';

const root = process.cwd();
const policyPath = path.join(root, 'config/dependency-policy.json');
const errors = [];
const warnings = [];
if (!fs.existsSync(policyPath)) {
  console.error('Missing config/dependency-policy.json');
  process.exit(2);
}
const policy = JSON.parse(fs.readFileSync(policyPath, 'utf8'));
const names = (pkg) => ({ ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}) });

for (const [key, app] of Object.entries(policy.apps || {})) {
  const manifestPath = path.join(root, app.path, 'package.json');
  if (!fs.existsSync(manifestPath)) {
    warnings.push(`[${key}] package.json not found: ${app.path}; skipped (adjust config/dependency-policy.json if path differs).`);
    continue;
  }
  const pkg = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
  const all = names(pkg);
  for (const dep of app.requiredDependencies || []) {
    if (!(dep in (pkg.dependencies || {}))) errors.push(`[${key}] required runtime dependency missing: ${dep}`);
  }
  for (const dep of app.requiredDevDependencies || []) {
    if (!(dep in (pkg.devDependencies || {})) && !(dep in (pkg.dependencies || {}))) errors.push(`[${key}] required dependency missing: ${dep}`);
  }
  for (const dep of app.forbiddenDependencies || []) {
    if (dep in all) errors.push(`[${key}] forbidden dependency declared: ${dep}`);
  }
  if (policy.enforceApprovedList) {
    const approved = new Set(policy.approvedDependencies?.[key] || []);
    for (const dep of Object.keys(all)) if (!approved.has(dep)) errors.push(`[${key}] dependency is not allowlisted: ${dep}`);
  }
  console.log(`[${key}] checked ${Object.keys(all).length} declared dependencies.`);
}

const backend = policy.backend || {};
const pomPath = path.join(root, backend.pom || 'backend/pom.xml');
if (fs.existsSync(pomPath)) {
  const pom = fs.readFileSync(pomPath, 'utf8');
  const hasArtifact = ({groupId, artifactId}) => {
    const escaped = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const re = new RegExp(`<dependency>[\\s\\S]*?<groupId>\\s*${escaped(groupId)}\\s*</groupId>[\\s\\S]*?<artifactId>\\s*${escaped(artifactId)}\\s*</artifactId>[\\s\\S]*?</dependency>`);
    return re.test(pom);
  };
  for (const item of backend.requiredArtifacts || []) if (!hasArtifact(item)) errors.push(`[backend] required Maven artifact missing: ${item.groupId}:${item.artifactId}`);
  for (const item of backend.forbiddenArtifacts || []) if (hasArtifact(item)) errors.push(`[backend] forbidden Maven artifact declared: ${item.groupId}:${item.artifactId}`);
  console.log(`[backend] checked Maven dependencies in ${backend.pom}.`);
} else {
  warnings.push(`[backend] pom.xml not found: ${backend.pom || 'backend/pom.xml'}; skipped. Adjust config if needed.`);
}

for (const w of warnings) console.warn(`WARNING: ${w}`);
if (errors.length) {
  console.error('\nSTACK POLICY FAILED:');
  for (const e of errors) console.error(`- ${e}`);
  process.exit(1);
}
console.log('\nStack policy passed.');
