'use strict';
// Isolated Growth OS candidate only. Not imported by the production website.
const {DatabaseSync} = require('node:sqlite');
const {createHash, randomUUID} = require('node:crypto');
const {mkdtempSync, chmodSync} = require('node:fs');
const {join} = require('node:path');
const {tmpdir} = require('node:os');

const limit = 24000;
const day = 86400000;
const groups = {
  120: 'name country form procurement_stage buyer_gate',
  180: 'company grade standard qty certificate_responsibility inspection_responsibility',
  240: 'email size condition destination',
  300: 'certificate origin approval source',
  500: 'packing',
  80: 'incoterm delivery_target deviation_status release_status route_ref decision_ref offer_ref',
  2500: 'application quote_assumptions release_checklist technical_review_plan',
  3500: 'deviation_register notes',
  1200: 'alternate_route_permission'
};
const fields = Object.fromEntries(Object.entries(groups).flatMap(([n, names]) =>
  names.split(' ').map(name => [name, Number(n)])));
const locale = { 'locale-zh': 'zh-CN', 'locale-ja': 'ja', 'locale-ko': 'ko', 'locale-de': 'de' };
const core = ['company','name','email'];
const review = ['country','grade','size','qty','application'];

function makePilot({now = Date.now} = {}) {
  const dir = mkdtempSync(join(tmpdir(),'growth-rfq-pilot-'));
  const file = join(dir,'inbox.sqlite');
  const db = new DatabaseSync(file);
  chmodSync(file,0o600);
  db.exec(`CREATE TABLE lead(id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
    time_ms INTEGER NOT NULL, content TEXT NOT NULL);
    CREATE INDEX lead_replay ON lead(fingerprint,time_ms);
    CREATE TABLE audit(id TEXT NOT NULL, event TEXT NOT NULL, time_ms INTEGER NOT NULL);`);
  const find = db.prepare('SELECT id, content FROM lead WHERE fingerprint=? AND time_ms>=? ORDER BY time_ms DESC LIMIT 1');
  const insert = db.prepare('INSERT INTO lead VALUES(?,?,?,?)');
  const audit = db.prepare('INSERT INTO audit VALUES(?,?,?)');

  function submit(raw, attribution) {
    if (!raw || Array.isArray(raw) || typeof raw !== 'object') return [400,{error:'invalid_object'}];
    if (raw.website) return [202,{ok:true}]; // Existing form honeypot contract.
    const data = {};
    for (const [key,max] of Object.entries(fields)) {
      const v = raw[key];
      if (v == null || v === '') continue;
      if (typeof v !== 'string' || v.length > max || v.includes('\u0000')) return [400,{error:'invalid_field',field:key}];
      const trimmed = v.trim();
      if (trimmed) data[key] = trimmed;
    }
    const absent = core.filter(k=>!data[k]);
    if (absent.length) return [400,{error:'missing_contact',missing:absent}];
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) return [400,{error:'invalid_email'}];
    const missing = review.filter(k=>!data[k]);
    const status = missing.length ? 'NEEDS_DETAILS' : 'PENDING_REVIEW';
    const {source,...commercial} = data;
    const fingerprint = createHash('sha256').update(JSON.stringify(commercial)).digest('hex');
    const t = now();
    db.exec('BEGIN IMMEDIATE');
    try {
      const existing = find.get(fingerprint,t-day);
      if (existing) {
        audit.run(existing.id,'duplicate',t);
        db.exec('COMMIT');
        const prior = JSON.parse(existing.content);
        return [202,{ok:true,request_id:existing.id,status:prior.status,duplicate:true}];
      }
      const id = 'TJ-PILOT-' + randomUUID();
      const lead = {
        id, status, missing, received_at:new Date(t).toISOString(),
        attribution:{form_language:'en', entry_locale:attribution, landing_source:source ?? null, verified:false},
        inquiry:commercial
      };
      insert.run(id,fingerprint,t,JSON.stringify(lead));
      audit.run(id,'accepted',t);
      db.exec('COMMIT');
      return [202,{ok:true,request_id:id,status,duplicate:false}];
    } catch {
      db.exec('ROLLBACK');
      return [503,{error:'isolated_store_unavailable'}];
    }
  }

  async function endpoint(req,res,origin) {
    const reply = (code,body) => {
      res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'no-store'});
      res.end(JSON.stringify(body));
    };
    if (req.method !== 'POST') return reply(405,{error:'method_not_allowed'});
    if (req.headers.origin !== origin) return reply(403,{error:'origin_not_allowed'});
    if (req.headers['content-type']?.split(';')[0] !== 'application/json') return reply(415,{error:'unsupported_media_type'});
    let count=0; const chunks=[];
    for await (const chunk of req) {
      count+=chunk.length;
      if (count<=limit) chunks.push(chunk);
    }
    if (count>limit) return reply(413,{error:'payload_too_large'});
    let data;
    try { data=JSON.parse(Buffer.concat(chunks).toString('utf8')); }
    catch { return reply(400,{error:'invalid_json'}); }
    let entryLocale=null;
    try {
      const ref=new URL(req.headers.referer);
      const tag=ref.searchParams.get('source');
      if (ref.origin===origin && ref.pathname==='/rfq' && Object.hasOwn(locale,tag)) entryLocale=locale[tag];
    } catch { /* No verified referring page. */ }
    try { return reply(...submit(data,entryLocale)); }
    catch { return reply(503,{error:'isolated_store_unavailable'}); }
  }
  return {dir,file,db,endpoint};
}
module.exports={makePilot};
