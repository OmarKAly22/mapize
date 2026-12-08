// mapize: Finish node. Parses the provider answer, validates it strictly, returns {status, body}.
const ctx = $('Dispatch').first().json.ctx;
const r = $input.first().json;
const status = Number(r.statusCode || 0);
const out = (s, b) => [{ json: { status: s, body: b } }];
const fail = (s, msg) => out(s, { ok: false, error: msg });
const str = (v, max) => (typeof v === 'string' ? v : v == null ? '' : String(v)).slice(0, max);

let data = r.body;
if (typeof data === 'string') { try { data = JSON.parse(data); } catch (e) { data = {}; } }
data = data || {};

if (status < 200 || status >= 300) {
  let m = (data.error && (data.error.message || data.error)) || data.message || '';
  if (typeof m !== 'string') m = JSON.stringify(m);
  m = m.replace(/(sk-|key=|AIza)[A-Za-z0-9_\-]{6,}/g, '[hidden]').slice(0, 300);
  if (status === 401 || status === 403) return fail(502, 'The AI provider rejected the API key or model (' + status + '). ' + m);
  if (status === 429) return fail(502, 'The AI provider rate limit was reached (free tiers are limited). Wait a minute or use another provider. ' + m);
  return fail(502, 'The AI provider returned an error (' + (status || 'no response') + '). ' + m);
}

let text = '';
try {
  if (ctx.kind === 'openai') text = data.choices[0].message.content;
  else if (ctx.kind === 'gemini') text = data.candidates[0].content.parts.map(p => p.text || '').join('');
  else text = data.content.filter(c => c.type === 'text').map(c => c.text).join('');
} catch (e) { return fail(502, 'The AI provider returned an unexpected response'); }

let obj;
try {
  const a = text.indexOf('{'), b = text.lastIndexOf('}');
  obj = JSON.parse(text.slice(a, b + 1));
} catch (e) { return fail(502, 'The AI answer was not valid JSON. Try again or use another model.'); }
if (!obj || typeof obj !== 'object') return fail(502, 'The AI answer was not valid JSON.');

const TYPES = ['measure', 'count', 'score', 'category'];
const MAPS = ['choropleth', 'bubble', 'points'];
const slug = s => str(s, 40).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'metric';

if (ctx.action === 'propose') {
  const mappable = obj.mappable === true;
  const metrics = (Array.isArray(obj.metrics) ? obj.metrics : []).slice(0, 3).map(m => ({
    id: slug(m.id || m.name), name: str(m.name, 80), type: TYPES.includes(m.type) ? m.type : 'score',
    how: str(m.how, 300), needs: str(m.needs, 200), weakness: str(m.weakness, 200), map: MAPS.includes(m.map) ? m.map : 'choropleth',
  })).filter(m => m.name);
  const places = (Array.isArray(obj.places) ? obj.places : []).slice(0, 300).map(p => ({ name: str(p.name, 80), code: /^[A-Za-z]{2,3}$/.test(str(p.code, 3)) ? str(p.code, 3).toUpperCase() : '' })).filter(p => p.name);
  const ok = mappable && metrics.length > 0;
  return out(200, { ok: true, step: 'propose', mappable: ok, reason: str(obj.reason, 500), places, metrics: ok ? metrics : [] });
}

// build
const srcText = str($('Webhook API').first().json.body && $('Webhook API').first().json.body.input, 60001);
const flat = srcText.replace(/[\s,  ]/g, '');
const BASIS = ['reported', 'calculated', 'judged'];
const CONF = ['high', 'medium', 'low'];
const warnings = [];
const rows = [];
for (const x of (Array.isArray(obj.rows) ? obj.rows : []).slice(0, 300)) {
  if (!x || typeof x !== 'object') continue;
  const place = str(x.place, 80).trim();
  const code = /^[A-Za-z]{2,3}$/.test(str(x.code, 3)) ? str(x.code, 3).toUpperCase() : '';
  let lat = typeof x.lat === 'number' && isFinite(x.lat) && Math.abs(x.lat) <= 90 ? x.lat : null;
  let lon = typeof x.lon === 'number' && isFinite(x.lon) && Math.abs(x.lon) <= 180 ? x.lon : null;
  if (lat === null || lon === null) { lat = null; lon = null; }
  if (!place && !code && lat === null) continue;
  let value = x.value;
  if (typeof value === 'number') { if (!isFinite(value)) value = null; }
  else if (typeof value === 'string') { value = value.trim().slice(0, 40) || null; }
  else value = null;
  const basis = BASIS.includes(x.basis) ? x.basis : '';
  let confidence = CONF.includes(x.confidence) ? x.confidence : '';
  let note = str(x.note, 160);
  if (basis === 'reported' && typeof value === 'number') {
    const v = String(value), cands = [v, v.replace(/\.0+$/, '')];
    if (!cands.some(c => c && flat.includes(c))) { confidence = 'low'; note = (note ? note + ' | ' : '') + 'number not found in your text, check it'; warnings.push(place + ': ' + value); }
  }
  rows.push({ place: place || code, code, lat, lon, time: str(x.time, 16), value, unit: str(x.unit || obj.unit, 24), basis, confidence, source: str(x.source, 120), note });
}
if (!rows.length) return fail(502, 'The AI returned no usable rows. Try a different metric.');
const meta = {
  title: str(obj.title, 120) || 'Map', subtitle: str(obj.subtitle, 200), type: MAPS.includes(obj.map_type) ? obj.map_type : 'choropleth',
  rubric: str(obj.rubric, 2000), metric: str(obj.title, 120) || 'Map',
};
if (rows.some(r => r.basis === 'judged') && !meta.rubric) warnings.push('Some values are judged but no rubric was provided');
return out(200, { ok: true, step: 'build', meta, rows, warnings });
