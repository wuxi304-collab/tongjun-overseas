'use strict';
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {createServer} = require('node:http');
const {readFileSync, realpathSync, rmSync, statSync, writeFileSync} = require('node:fs');
const {extname, join} = require('node:path');
const {DatabaseSync} = require('node:sqlite');
const {makePilot} = require('./growth-rfq-pilot.cjs');
const {capture} = require('./growth-rfq-handoff-fixture.cjs');

async function main() {
  const artifact = realpathSync(process.argv[2]);
  assert.equal(JSON.parse(readFileSync(join(artifact,'.well-known/release.json'))).static_overlay,'R15.26-i18n.1');
  const out = process.argv[3];
  const pilot = makePilot();
  let origin;
  const mime = {'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.svg':'image/svg+xml','.webp':'image/webp','.png':'image/png','.json':'application/json','.webmanifest':'application/manifest+json'};
  const server = createServer(async(req,res)=>{
    const path=new URL(req.url,origin).pathname;
    if (path==='/api/rfq') return await pilot.endpoint(req,res,origin);
    try {
      assert.equal(req.method,'GET');
      assert.match(path,/^\/[a-z0-9/._-]*$/i);
      assert.ok(!path.split('/').some(x=>x.startsWith('.')));
      let local=join(artifact,path);
      if(path.endsWith('/')) local=join(local,'index.html');
      else if(!extname(local)) local+='.html';
      local=realpathSync(local);
      assert.ok(local.startsWith(artifact+'/'));
      assert.ok(mime[extname(local)]);
      res.writeHead(200,{'Content-Type':mime[extname(local)]});res.end(readFileSync(local));
    } catch { res.writeHead(404);res.end(); }
  });
  try {
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    origin = 'http://127.0.0.1:'+server.address().port;
    const browser = await new Promise((resolve,reject)=>{
      const child=spawn('python3',[join(__dirname,'test-growth-rfq-browser.py'),origin],{stdio:['ignore','pipe','inherit']});
      let stdout='';child.stdout.on('data',part=>stdout+=part);
      child.on('error',reject);child.on('close',code=>{
        if(code!==0) return reject(new Error('browser_test_failed'));
        try {resolve(JSON.parse(stdout));}catch(err){reject(err);}
      });
    });
    const tests=[];
    function pass(name){tests.push({name,status:'PASS'});}
    const lead = id=>JSON.parse(pilot.db.prepare('SELECT content FROM lead WHERE id=?').get(id).content);
    const count = ()=>pilot.db.prepare('SELECT COUNT(*) AS n FROM lead').get().n;
    const send = (body,headers={})=>fetch(origin+'/api/rfq',{
      method:'POST',headers:{'Content-Type':'application/json',Origin:origin,Referer:origin+'/rfq?source=locale-ja',...headers},
      body:JSON.stringify(body)
    });
    const stored=lead(browser.request_id);
    assert.equal(count(),1);
    assert.equal(stored.status,'PENDING_REVIEW');
    for (const key of ['grade','standard','size','qty','application','certificate','notes'])
      assert.equal(stored.inquiry[key],browser.post[key]);
    assert.equal(stored.attribution.entry_locale,'ja');
    assert.equal(stored.attribution.landing_source,'locale-ja');
    assert.equal(stored.attribution.form_language,'en');
    assert.equal(stored.attribution.verified,false);
    assert.equal(stored.inquiry.structured_body,undefined);
    pass('Japan locale -> existing web form -> local SQLite -> confirmation');
    const replay=await Promise.all(Array.from({length:8},()=>send(browser.post)));
    for(const response of replay){
      assert.equal(response.status,202);
      const body=await response.json();assert.equal(body.duplicate,true);assert.equal(body.request_id,stored.id);
    }
    assert.equal(count(),1);
    assert.equal(pilot.db.prepare("SELECT COUNT(*) AS n FROM audit WHERE event='duplicate'").get().n,8);
    pass('8 parallel retries return the same lead; dedupe recorded');
    let response=await send({...browser.post,qty:'', size:''});
    let result=await response.json();
    assert.equal(result.status,'NEEDS_DETAILS');
    const incomplete=lead(result.request_id);
    assert.deepEqual(incomplete.missing,['size','qty']);
    const handoff=capture(stored,incomplete,process.argv[4]);
    assert.equal(handoff.tests.length,6);
    pass('synthetic portable SSW review fixture checks; not imported');
    pass('incomplete direct intake preserved as needs details; never guessed');
    response=await send({...browser.post,qty:'13 tonnes'});
    result=await response.json();assert.equal(result.duplicate,false);assert.equal(count(),3);
    pass('different quantity creates a distinct review record');
    assert.equal((await send({...browser.post,email:''})).status,400);
    assert.equal((await send({...browser.post,qty:42})).status,400);
    assert.equal((await send(browser.post,{Origin:'https://elsewhere.invalid'})).status,403);
    assert.equal((await send({...browser.post,notes:'z'.repeat(26000)})).status,413);
    await send({...browser.post,website:'bot trap',qty:'26 tonnes'});
    assert.equal(count(),3);
    pass('invalid contact/type, foreign origin, oversized body and honeypot do not insert');
    pilot.db.exec("CREATE TRIGGER isolated_failure BEFORE INSERT ON audit BEGIN SELECT RAISE(ABORT, 'injected failure'); END");
    response=await send({...browser.post,qty:'14 tonnes'});
    assert.equal(response.status,503);
    assert.equal(count(),3);
    pilot.db.exec('DROP TRIGGER isolated_failure');
    response=await send({...browser.post,qty:'14 tonnes'});
    assert.equal(response.status,202);
    assert.equal(count(),4);
    pass('audit write failure rolls back candidate, retry creates exactly one');
    const reopened=new DatabaseSync(pilot.file,{readOnly:true});
    try{
      assert.equal(reopened.prepare('SELECT COUNT(*) AS n FROM lead').get().n,4);
      assert.equal(reopened.prepare('SELECT COUNT(*) AS n FROM audit').get().n,12);
      assert.equal(statSync(pilot.file).mode & 0o777,0o600);
    } finally {reopened.close();}
    pass('on-disk readback and least-privilege file mode');
    const evidence={tested_at:new Date().toISOString(),status:'PASS',browser:browser.browser,synthetic:true,
      boundary:'Actual built website and browser submitting only to a loopback pilot; no SMTP, account, production DB, or actual SSW interface.',
      real_ssw_connection:'NOT_CONNECTED', tests, lead_rows:4, duplicate_attempts:8};
    if(out)writeFileSync(out,JSON.stringify(evidence,null,2)+'\n');
    console.log(JSON.stringify(evidence));
  } finally {
    server.close();pilot.db.close();rmSync(pilot.dir,{force:true,recursive:true});
  }
}
main().catch(err=>{console.error(err);process.exitCode=1;});
