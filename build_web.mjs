import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const root = process.cwd();
const godotBin = path.join(root, '.local_tools', 'bin', 'godot');
const localTemplates = path.join(root, '.local_tools', 'export_templates', '4.8.stable');
const userTemplates = path.join(os.homedir(), '.local', 'share', 'godot', 'export_templates', '4.8.stable');
const outDir = path.join(root, '.web_build');

if (!fs.existsSync(godotBin)) {
  console.error('Godot binary not found at .local_tools/bin/godot');
  process.exit(1);
}

// Ensure export templates are available in Godot's user data path
if (fs.existsSync(localTemplates) && !fs.existsSync(path.join(userTemplates, 'web_nothreads_release.zip'))) {
  fs.mkdirSync(userTemplates, { recursive: true });
  for (const file of fs.readdirSync(localTemplates)) {
    fs.copyFileSync(path.join(localTemplates, file), path.join(userTemplates, file));
  }
}

fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(outDir, '.gdignore'), '');

function runGodot(args) {
  const res = spawnSync(godotBin, args, {
    cwd: root,
    stdio: 'inherit',
    env: process.env,
  });
  if (res.status !== 0) {
    process.exit(res.status ?? 1);
  }
}

const checkOnly = process.argv.includes('--check');

if (!fs.existsSync(path.join(root, '.godot', 'global_script_class_cache.cfg'))) {
  console.log('Importing Godot project resources...');
  runGodot(['--headless', '--path', root, '--import', '--quit']);
}

if (checkOnly) {
  console.log('Validating all GDScript files with Godot 4.8...');
  const scriptsDir = path.join(root, 'scripts');
  const gdFiles = fs.readdirSync(scriptsDir).filter((f) => f.endsWith('.gd')).sort();
  for (const file of gdFiles) {
    runGodot(['--headless', '--path', root, '--check-only', '--script', `res://scripts/${file}`]);
  }
  console.log(`Validated ${gdFiles.length} GDScript files with 0 errors.`);
  process.exit(0);
}

console.log('Exporting Color of the Sea for Web (WebGL2)...');
runGodot(['--headless', '--path', root, '--export-release', 'Web', path.join(outDir, 'index.html')]);
console.log('Web export complete: .web_build/index.html');
