// Omar 2 board relay: one POST, creates the GitHub issue server-side.
// Secrets: GH_TOKEN (GitHub PAT), RELAY_KEY (hex, also inside the encrypted board payload).
const REPO = 'RoidNet-Ai/omar2-audit';
const LABEL = 'قرار-عمر';
const ALLOWED_ORIGIN = 'https://roidnet-ai.github.io';

const seen = new Map();           // item|action -> ts (per isolate, best effort)
const hits = new Map();           // ip -> [ts]

const json = (o, s = 200) => new Response(JSON.stringify(o), {
  status: s, headers: { 'content-type': 'application/json', 'access-control-allow-origin': ALLOWED_ORIGIN }
});

function hexToBytes(h) {
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(h.substr(i * 2, 2), 16);
  return out;
}
async function hmac(keyHex, msg) {
  const key = await crypto.subtle.importKey('raw', hexToBytes(keyHex), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(msg));
  return [...new Uint8Array(sig)].map(b => b.toString(16).padStart(2, '0')).join('');
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: {
      'access-control-allow-origin': ALLOWED_ORIGIN,
      'access-control-allow-headers': 'content-type',
      'access-control-allow-methods': 'POST' } });
    if (url.pathname === '/health') return json({ ok: true });
    if (url.pathname !== '/submit') return json({ error: 'not found' }, 404);
    if (req.method !== 'POST') return json({ error: 'post only' }, 405);

    const origin = req.headers.get('origin') || '';
    if (origin !== ALLOWED_ORIGIN) return json({ error: 'origin' }, 403);

    const ip = req.headers.get('cf-connecting-ip') || 'x';
    const now = Date.now();
    const list = (hits.get(ip) || []).filter(t => now - t < 3600e3);
    if (list.length >= 40) return json({ error: 'rate' }, 429);
    list.push(now); hits.set(ip, list);

    const text = await req.text();
    if (text.length > 8192) return json({ error: 'too big' }, 413);
    let b;
    try { b = JSON.parse(text); } catch { return json({ error: 'json' }, 400); }
    const { item, action, title, body, ts, sig } = b || {};
    if (!item || !action || !title || !body || !ts || !sig) return json({ error: 'fields' }, 400);
    if (Math.abs(now - Number(ts)) > 5 * 60e3) return json({ error: 'stale' }, 400);

    const expect = await hmac(env.RELAY_KEY, [item, action, ts].join('|'));
    if (expect !== sig) return json({ error: 'sig' }, 403);

    const key = item + '|' + action;
    const prev = seen.get(key);
    if (prev && now - prev < 10 * 60e3) return json({ error: 'dup', issue: prev.issue || null }, 409);
    seen.set(key, now);

    const r = await fetch(`https://api.github.com/repos/${REPO}/issues`, {
      method: 'POST',
      headers: {
        authorization: `Bearer ${env.GH_TOKEN}`,
        accept: 'application/vnd.github+json',
        'user-agent': 'omar2-relay',
        'content-type': 'application/json'
      },
      body: JSON.stringify({ title, body, labels: [LABEL] })
    });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) return json({ error: 'github', status: r.status, detail: d.message || '' }, 502);
    seen.set(key, { at: now, issue: d.number });
    return json({ ok: true, number: d.number, url: d.html_url });
  }
};
