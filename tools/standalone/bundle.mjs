// Bundles js/app.js + Three.js into one classic script for the single-file build.
// usage: node tools/standalone/bundle.mjs <esbuild-node_modules-dir> <out.js>
import { createRequire } from 'node:module';
import path from 'node:path';
const [nm, out] = process.argv.slice(2);
const esbuild = createRequire(path.join(nm, 'x.js'))('esbuild');
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..');
const three = {
  name: 'three-vendor',
  setup(b) {
    b.onResolve({ filter: /^three$/ }, () => ({ path: path.join(root, 'vendor/three/three.module.min.js') }));
    b.onResolve({ filter: /^three\/addons\// }, (a) => ({ path: path.join(root, 'vendor/three/addons', a.path.slice('three/addons/'.length)) }));
  },
};
await esbuild.build({ entryPoints: [path.join(root, 'js/app.js')], bundle: true, format: 'iife', minify: true, target: 'es2020', legalComments: 'inline', plugins: [three], outfile: out, logLevel: 'warning' });
