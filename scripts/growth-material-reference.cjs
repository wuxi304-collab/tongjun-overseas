"use strict";
// Read-only lookup for manufacturer references. No grade substitution, stock or suitability assertions.
function lookupMaterialEvidence(db,input) {
  const clean = v => typeof v === "string" ? v.trim().toUpperCase() : "";
  const compact = v => clean(v).replace(/[ -]/g,"");
  const g=compact(input?.grade), uns=clean(input?.uns), form=clean(input?.form);
  const ranks={"PLATE":["PLATE","QUARTO PLATE"],"QUARTO PLATE":["QUARTO PLATE"],"SEAMLESS TUBE":["SEAMLESS TUBE ONLY","SEAMLESS TUBE"]};
  const out=(status,records=[],choices=[])=>({status,records,choices,verified_supply:false,approval:"NOT_VERIFIED"});
  if ((!g&&!uns)||!Object.hasOwn(ranks,form)) return out("NEEDS_GRADE_AND_FORM");
  const sameGrade=db.records.filter(r=>!g||compact(r.grade)===g);
  const sameForm=sameGrade.filter(r=>ranks[form].includes(clean(r.form)));
  const wanted=sameForm.filter(r=>!uns||r.uns.includes(uns));
  const choices=[...new Set(sameForm.flatMap(r=>r.uns))].sort();
  if(!wanted.length) return out("NO_MATCHING_FORM_REFERENCE",[],choices);
  if(!uns&&choices.length>1) return out("NEEDS_EXACT_UNS",[],choices);
  return out("MANUFACTURER_REFERENCE_ONLY",wanted.map(({mill,manufacturer_designation,form,scope,source,source_section})=>({mill:mill??null,manufacturer_designation:manufacturer_designation??null,form,scope,source,source_section:source_section??null})),choices);
}

if(require.main===module) {
  const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
  const db=JSON.parse(fs.readFileSync(path.join(__dirname,"../docs/growth-os/material-evidence.json"),"utf8"));
  if(process.argv[2]==="--self-test") {
    const cases=[[{"grade":"2205","form":"plate"},"NEEDS_EXACT_UNS"],[{"grade":"2205","uns":"S32205","form":"quarto plate"},"MANUFACTURER_REFERENCE_ONLY"],[{"grade":"2507","uns":"S32750","form":"plate"},"MANUFACTURER_REFERENCE_ONLY"],[{"grade":"2507","uns":"S32760","form":"plate"},"NO_MATCHING_FORM_REFERENCE"],[{"grade":"347H","form":"plate"},"NO_MATCHING_FORM_REFERENCE"],[{"grade":"C276","form":"plate"},"MANUFACTURER_REFERENCE_ONLY"],[{"grade":"254SMO"},"NEEDS_GRADE_AND_FORM"],[{"grade":"254SMO","form":"constructor"},"NEEDS_GRADE_AND_FORM"]];
    for(const [input,status] of cases) {
      const result=lookupMaterialEvidence(db,input);
      assert.equal(result.status,status);
      assert.equal(result.verified_supply,false);
    }
    process.stdout.write("PASS: "+cases.length+" exact scope checks\n");
  } else {
    const [grade,form,uns]=process.argv.slice(2);
    process.stdout.write(JSON.stringify(lookupMaterialEvidence(db,{grade,form,uns}),null,2)+"\n");
  }
}
module.exports={lookupMaterialEvidence};
