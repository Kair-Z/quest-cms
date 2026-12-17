#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';

const root = process.cwd();
const errors = [];

const usage = () => {
  console.error('Usage: node scripts/check-stack.mjs --profile <foundation|full>');
};

const parseProfile = (argv) => {
  let profile = null;
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      usage();
      process.exit(0);
    }
    if (arg === '--profile') {
      if (i + 1 >= argv.length) {
        console.error('Missing value after --profile');
        usage();
        process.exit(2);
      }
      profile = argv[i + 1];
      i += 1;
    } else if (arg.startsWith('--profile=')) {
      profile = arg.slice('--profile='.length);
    } else {
      console.error(`Unknown argument: ${arg}`);
      usage();
      process.exit(2);
    }
  }
  if (!profile) {
    console.error('Missing required argument: --profile <foundation|full>');
    usage();
    process.exit(2);
  }
  return profile;
};

const escapeRegExp = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

const readXmlTag = (xml, tagName) => {
  const match = xml.match(new RegExp(`<${tagName}>\\s*([^<]+?)\\s*</${tagName}>`));
  return match ? match[1].trim() : null;
};

const hasArtifact = (pom, { groupId, artifactId }) => {
  const re = new RegExp(
    `<dependency>[\\s\\S]*?<groupId>\\s*${escapeRegExp(groupId)}\\s*</groupId>[\\s\\S]*?<artifactId>\\s*${escapeRegExp(artifactId)}\\s*</artifactId>[\\s\\S]*?</dependency>`,
  );
  return re.test(pom);
};

const extractMajor = (spec) => {
  if (typeof spec !== 'string') return null;
  const match = spec.trim().match(/(\d+)/);
  return match ? match[1] : null;
};

const profileName = parseProfile(process.argv.slice(2));
const policyPath = path.join(root, 'config', 'dependency-policy.json');
if (!fs.existsSync(policyPath)) {
  console.error('Missing config/dependency-policy.json');
  process.exit(2);
}

let policy;
try {
  policy = JSON.parse(fs.readFileSync(policyPath, 'utf8'));
} catch (error) {
  console.error(`Invalid config/dependency-policy.json: ${error.message}`);
  process.exit(2);
}

const profiles = policy.profiles || {};
const foundation = profiles.foundation;
const full = profiles.full;
if (!profiles[profileName]) {
  console.error(`Unknown profile "${profileName}". Expected one of: ${Object.keys(profiles).join(', ')}`);
  usage();
  process.exit(2);
}
if (!foundation) {
  console.error('Invalid policy: missing profiles.foundation');
  process.exit(2);
}
if (profileName === 'full') {
  if (!full) {
    console.error('Invalid policy: missing profiles.full');
    process.exit(2);
  }
  if (full.extends !== 'foundation') {
    console.error('Invalid policy: profiles.full.extends must be "foundation"');
    process.exit(2);
  }
}

console.log(`Profile: ${profileName}`);

// Foundation checks run for both profiles (full extends foundation).
const foundationRequiredPaths = foundation.requiredPaths || [];
for (const relPath of foundationRequiredPaths) {
  if (!fs.existsSync(path.join(root, relPath))) {
    errors.push(`[foundation] required path missing: ${relPath}`);
  }
}

const aggregator = foundation.mavenAggregator || {};
const aggregatorPomRel = aggregator.pom || 'pom.xml';
const aggregatorPomPath = path.join(root, aggregatorPomRel);
if (!fs.existsSync(aggregatorPomPath)) {
  errors.push(`[foundation] Maven aggregator POM missing: ${aggregatorPomRel}`);
} else {
  const aggregatorPom = fs.readFileSync(aggregatorPomPath, 'utf8');
  const expectedPackaging = aggregator.packaging || 'pom';
  if (!new RegExp(`<packaging>\\s*${escapeRegExp(expectedPackaging)}\\s*</packaging>`).test(aggregatorPom)) {
    errors.push(`[foundation] Maven aggregator packaging must be "${expectedPackaging}": ${aggregatorPomRel}`);
  }
  const modules = [...aggregatorPom.matchAll(/<module>\s*([^<]+?)\s*<\/module>/g)].map((m) => m[1].trim());
  for (const requiredModule of aggregator.requiredModules || []) {
    if (!modules.includes(requiredModule)) {
      errors.push(`[foundation] Maven aggregator missing module: ${requiredModule}`);
    }
  }
  console.log(`[foundation] checked Maven aggregator ${aggregatorPomRel} (packaging, modules: ${modules.join(', ') || 'none'}).`);
}

const foundationBackend = foundation.backend || {};
const foundationBackendPomRel = foundationBackend.pom || 'backend/server/pom.xml';
const foundationBackendPomPath = path.join(root, foundationBackendPomRel);
if (!fs.existsSync(foundationBackendPomPath)) {
  errors.push(`[foundation] backend POM missing: ${foundationBackendPomRel}`);
} else {
  const pom = fs.readFileSync(foundationBackendPomPath, 'utf8');

  const javaVersions = [...pom.matchAll(/<java\.version>\s*([^<]+?)\s*<\/java\.version>/g)].map((m) => m[1].trim());
  if (javaVersions.length === 0) {
    errors.push(`[foundation] backend <java.version> missing in ${foundationBackendPomRel} (expected ${foundationBackend.javaVersion})`);
  } else if (javaVersions.some((version) => version !== String(foundationBackend.javaVersion))) {
    errors.push(`[foundation] backend <java.version> must be ${foundationBackend.javaVersion}; found ${javaVersions.join(', ')}`);
  }

  const parentBlock = pom.match(/<parent>([\s\S]*?)<\/parent>/);
  let springBootVersion = null;
  if (parentBlock) {
    const parentArtifact = readXmlTag(parentBlock[1], 'artifactId');
    const parentVersion = readXmlTag(parentBlock[1], 'version');
    if (parentArtifact === 'spring-boot-starter-parent') {
      springBootVersion = parentVersion;
    }
  }
  if (!springBootVersion) {
    errors.push(`[foundation] Spring Boot parent not found in ${foundationBackendPomRel} (expected spring-boot-starter-parent ${foundationBackend.springBootVersion})`);
  } else if (springBootVersion !== String(foundationBackend.springBootVersion)) {
    errors.push(`[foundation] Spring Boot parent version must be ${foundationBackend.springBootVersion}; found ${springBootVersion}`);
  }

  for (const item of foundation.forbiddenArtifacts || []) {
    if (hasArtifact(pom, item)) {
      errors.push(`[foundation] forbidden Maven artifact declared: ${item.groupId}:${item.artifactId}`);
    }
  }
  console.log(
    `[foundation] checked backend ${foundationBackendPomRel} (java.version=${javaVersions.join(', ') || 'missing'}, Spring Boot parent=${springBootVersion || 'missing'}, forbidden artifacts checked).`,
  );
}

if (profileName === 'full') {
  for (const [key, app] of Object.entries(full.apps || {})) {
    const appPath = app.path || '';
    const manifestPath = path.join(root, appPath, 'package.json');
    if (!fs.existsSync(manifestPath)) {
      errors.push(`[${key}] required project manifest missing: ${appPath}/package.json`);
      continue;
    }

    let pkg;
    try {
      pkg = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    } catch (error) {
      errors.push(`[${key}] invalid package.json at ${appPath}: ${error.message}`);
      continue;
    }

    const dependencies = pkg.dependencies || {};
    const devDependencies = pkg.devDependencies || {};
    const allDeclared = { ...dependencies, ...devDependencies };

    for (const dep of app.requiredDependencies || []) {
      if (!(dep in dependencies)) {
        errors.push(`[${key}] required runtime dependency missing: ${dep}`);
      }
    }
    for (const dep of app.requiredDevDependencies || []) {
      if (!(dep in devDependencies) && !(dep in dependencies)) {
        errors.push(`[${key}] required dependency missing: ${dep}`);
      }
    }
    for (const [dep, expectedMajor] of Object.entries(app.requiredDependencyMajors || {})) {
      if (!(dep in allDeclared)) {
        errors.push(`[${key}] cannot verify version major for missing dependency: ${dep} (expected ${expectedMajor}.x)`);
        continue;
      }
      const actualMajor = extractMajor(allDeclared[dep]);
      if (actualMajor === null) {
        errors.push(`[${key}] cannot determine major version for ${dep}: ${JSON.stringify(allDeclared[dep])}`);
      } else if (actualMajor !== String(expectedMajor)) {
        errors.push(`[${key}] ${dep} must be major ${expectedMajor}.x; declared ${allDeclared[dep]}`);
      }
    }
    for (const dep of app.forbiddenDependencies || []) {
      if (dep in allDeclared) {
        errors.push(`[${key}] forbidden dependency declared: ${dep}`);
      }
    }
    if (policy.enforceApprovedList) {
      const approved = new Set(policy.approvedDependencies?.[key] || []);
      for (const dep of Object.keys(allDeclared)) {
        if (!approved.has(dep)) {
          errors.push(`[${key}] dependency is not allowlisted: ${dep}`);
        }
      }
    }
    console.log(`[${key}] checked ${Object.keys(allDeclared).length} declared dependencies in ${appPath}/package.json.`);
  }

  const fullBackend = full.backend || {};
  const fullBackendPomRel = fullBackend.pom || foundationBackendPomRel;
  const fullBackendPomPath = path.join(root, fullBackendPomRel);
  if (!fs.existsSync(fullBackendPomPath)) {
    errors.push(`[backend] required backend POM missing: ${fullBackendPomRel}`);
  } else {
    const pom = fs.readFileSync(fullBackendPomPath, 'utf8');
    for (const item of fullBackend.requiredArtifacts || []) {
      if (!hasArtifact(pom, item)) {
        errors.push(`[backend] required Maven artifact missing: ${item.groupId}:${item.artifactId}`);
      }
    }
    console.log(`[backend] checked ${fullBackendPomRel} for ${(fullBackend.requiredArtifacts || []).length} required locked-stack artifacts.`);
  }
} else {
  for (const key of Object.keys(full?.apps || {})) {
    console.log(`[${key}] not checked in foundation profile (requires full profile; deferred to later batch).`);
  }
  console.log('[backend] locked-stack artifacts (Web/MyBatis/MySQL/Redis) not checked in foundation profile (deferred to later batch).');
}

if (errors.length > 0) {
  console.error(`\nSTACK POLICY FAILED (profile=${profileName}):`);
  for (const error of errors) {
    console.error(`- ${error}`);
  }
  process.exit(1);
}

if (profileName === 'foundation') {
  console.log('\nFoundation profile passed (partial guard only; full locked-stack profile has NOT been verified).');
} else {
  console.log('\nFull profile passed (all declared projects and locked-stack requirements were actually checked).');
}
