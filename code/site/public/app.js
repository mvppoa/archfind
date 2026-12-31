// The page of the trails: the modern map, and the panel that trail.js fills.
import * as maplibregl from 'maplibre-gl'
import { initTrail } from './trail.js'

const $ = (s) => document.querySelector(s)
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
const map = new maplibregl.Map({ container: 'map', style: 'https://tiles.openfreemap.org/styles/positron', center: [-3.5, 54.3], zoom: 5, maxPitch: 0, dragRotate: false, attributionControl: { compact: false, customAttribution: 'Places: GeoNames, CC BY 4.0' } })
map.touchZoomRotate.disableRotation()
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
map.addControl(new maplibregl.ScaleControl(), 'bottom-right')
window._app = { map }
map.once('style.load', async () => { const trail = window._app.trail = await initTrail({ map, maplibregl, $, esc }); trail.show() })
