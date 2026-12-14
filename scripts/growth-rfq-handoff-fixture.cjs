'use strict';
// Synthetic contract sample only, not an SSW API or a customer export path.
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {writeFileSync} = require('node:fs');
const allowed = Object.freeze(['company','name','email','country','grade','standard','form','size',
  'condition','qty','application','certificate','origin','approval','notes']);
const required = Object.freeze(['country','grade','size','qty','application']);
const schema = 'tongjun.growth.rfq-review-fixture/1';
const sourceSystem = 'tongjun-website-rfq-pilot';

function fromStoredRecord(row) {
  assert.ok(/^TJ-PILOT-[0-9a-f-]{36}$/i.test(row.id), 'pilot submission ID required');
  assert.equal(row.inquiry.company,'Synthetic Buyer');
  assert.equal(row.inquiry.email,'buyer@example.invalid');
  assert.ok(Number.isFinite(Date.parse(row.received_at)));
  const fields = Object.fromEntries(allowed.map(k=>[k,row.inquiry[k] ?? null]));
  assert.ok(Object.values(fields).every(v=>v===null || typeof v==='string'));
  const missing = required.filter(k=>fields[k]===null);
  const status = missing.length ? 'NEEDS_DETAILS' : 'PENDING_REVIEW';
  assert.deepEqual(row.missing,missing);
  assert.equal(row.status,status);
  return {
    schema, synthetic:true, target:'SSW_ISOLATED_REVIEW_ONLY',
    source:{
      system:sourceSystem, direction:'INBOUND_BUYER_RFQ',
      submission_id:row.id, received_at:row.received_at,
      entry_locale:row.attribution.entry_locale,
      form_locale:row.attribution.form_language,
      attribution_verified:false,
      idempotency_key:createHash('sha256').update(sourceSystem+'\0'+row.id).digest('hex')
    },
    status, missing_fields:missing, fields,
    approval:{human_required:true, consent_evidence:null},
    execute:false
  };
}

function capture(complete, incomplete, out) {
  const a=fromStoredRecord(complete), b=fromStoredRecord(incomplete);
  assert.equal(a.status,'PENDING_REVIEW');
  assert.equal(b.status,'NEEDS_DETAILS');
  assert.deepEqual(b.missing_fields,['size','qty']);
  assert.equal(a.source.entry_locale,'ja');
  assert.deepEqual(a,fromStoredRecord(structuredClone(complete)));
  assert.notEqual(a.source.idempotency_key,b.source.idempotency_key);
  assert.throws(()=>fromStoredRecord({...complete,inquiry:{...complete.inquiry,email:'real@example.com'}}));
  assert.throws(()=>fromStoredRecord({...complete,id:'arbitrary'}));
  assert.throws(()=>fromStoredRecord({...incomplete,status:'PENDING_REVIEW'}));
  assert.ok([a,b].every(x=>x.execute===false && x.approval.consent_evidence===null));
  const report={
    real_ssw_import:'NOT_CONNECTED',
    provenance:'Complete record from real browser POST to the loopback pilot; incomplete variant from the isolation test API.',
    tests:['field mapping and missingness','same source identity stable','different identity distinct',
      'non-fixture contact rejected','invalid pilot ID rejected','incorrect ready status rejected'],
    specimens:[a,b]
  };
  if(out)writeFileSync(out,JSON.stringify(report,null,2)+'\n',{mode:0o600});
  return report;
}
module.exports={capture};
