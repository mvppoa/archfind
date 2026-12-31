import { build } from 'esbuild'
import { cpSync } from 'node:fs'
await build({ entryPoints: ['src/allmaps.js'], bundle: true, format: 'esm', external: ['maplibre-gl'], outfile: 'kept/vendor/allmaps.mjs', minify: true, target: 'es2022', loader: { '.wasm': 'binary' } })
for (const f of ['maplibre-gl.mjs', 'maplibre-gl-shared.mjs', 'maplibre-gl-worker.mjs', 'maplibre-gl.css']) cpSync('node_modules/maplibre-gl/dist/' + f, 'public/vendor/maplibre/' + f)
cpSync('node_modules/openseadragon/build/openseadragon/openseadragon.min.js', 'kept/vendor/osd/openseadragon.min.js')
console.log('built')
