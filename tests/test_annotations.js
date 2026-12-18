const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const { webcrypto } = require("node:crypto");
const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const script = html.slice(html.lastIndexOf("<script>")+8, html.lastIndexOf("</script>"));
new vm.Script(script); // syntax-check entire inline app
const start = script.indexOf("const depthInstruction=");
const end = script.indexOf("async function prepareBrief()", start);
assert(start >= 0 && end > start);
const sandbox = { crypto: webcrypto, TextEncoder };
vm.createContext(sandbox);
vm.runInContext(script.slice(start,end), sandbox);
(async () => {
  const code = "a <- 1\nb <- 2\nc <- 3\nd <- 4\n";
  const sha = await sandbox.sourceDigest(code);
  const meta = { file: "synthetic.R", sha, n: 5 };
  const brief = sandbox.buildBrief(meta,"expert");
  assert.match(brief,/expert methods-review/);
  assert.match(brief,/model formula\/link\/offset/);
  assert(brief.includes(sha));
  const direct = sandbox.buildBrief(meta,"technical",true);
  assert.match(direct,/ENTIRE numbered source supplied below/);
  assert.match(direct,/Return ONLY valid JSON in your response/);
  assert(!direct.includes("Save only valid UTF-8 JSON"));
  const example = JSON.parse(brief.split("\n").find(row => row.startsWith('{"schema":')));
  assert.equal(example.source.line_count,5);
  assert.equal(example.schema,"codelabs.annotations.v2");
  assert.equal(example.sections[0].explanation,"Short pipeline overview.");
  assert.equal(example.sections[0].operations.length,2);
  assert.deepEqual(Object.keys(example.sections[0].operations[0]).sort(),["code_refs","end_line","how","implications","start_line","title","what","why"].sort());
  const valid = [1,2,3,4].map((a) => ({a,b:a===4?5:a,title:"Stage",text:"Purpose: test"}));
  sandbox.validateRanges(valid,5,code);
  assert.throws(() => sandbox.validateRanges(valid.slice(1),5,code), /4–6/);
  assert.throws(() => sandbox.validateRanges(valid.map((s,i)=>i===2?{...s,a:4}:s),5,code), /consecutive/);
  assert.throws(() => sandbox.validateRanges(valid.map((s,i)=>i===3?{...s,b:4}:s),5,code), /entire/);
  assert.throws(() => sandbox.validateRanges(valid.map((s,i)=>i===0?{...s,text:""}:s),5,code), /title and technical/);
  assert.notEqual(await sandbox.sourceDigest(code+"# modified"),sha);
  const reqStart=script.indexOf("async function requestWholeSource(");
  const reqEnd=script.indexOf("function parseObject(",reqStart);
  const calls=[];
  Object.assign(sandbox,{wholeReady:true,sourceLimit:300000,rule:"test guard ",fetch:async (url,opts)=>{
   calls.push({url,body:JSON.parse(opts.body)});return {ok:true,json:async()=>({text:"{}"})}
  }});
  vm.runInContext(script.slice(reqStart,reqEnd),sandbox);
  const fullSource="x <- 42\n".repeat(6000);
  const signal=new AbortController().signal;
  await sandbox.requestWholeSource("claude",direct,fullSource,1,signal);
  assert.equal(calls.length,1);
  assert.equal(calls[0].url,"/api/whole-source");
  assert.equal(calls[0].body.source,fullSource);
  assert.equal(calls[0].body.start_line,1);
  await assert.rejects(()=>sandbox.requestWholeSource("claude",direct,"x".repeat(300001),1,signal),/single-session limit/);
  assert.equal(calls.length,1);
  const refStart=script.indexOf("function validStoredRefs(");
  const refEnd=script.indexOf("function scrollToLine(",refStart);
  vm.runInContext(script.slice(refStart,refEnd),sandbox);
  const references=sandbox.agentCodeRefs([
    {start_line:2,end_line:3,label:"Operation"},
    {start_line:2,end_line:3,label:"Duplicate"},
    {start_line:0,end_line:1,label:"Outside section"},
    {start_line:3,end_line:10,label:"Too long"},
  ],1,5);
  assert.deepEqual(JSON.parse(JSON.stringify(references)),[{a:2,b:3,label:"Operation"}]);
  assert.deepEqual(JSON.parse(JSON.stringify(sandbox.parseQuoteRanges("2–3, 4",1,5,references))),[
    {a:2,b:3,label:"Operation"},{a:4,b:4,label:"Manually selected"}
  ]);
  assert.throws(()=>sandbox.parseQuoteRanges("2–9",1,10),/1–6 lines/);
  const found=sandbox.sourceRefs({a:1,b:5,text:"The code at Lines 2–3 performs the operation."},code.split("\n"));
  assert.equal(found[0].a,2);
  assert.equal(found[0].b,3);
  assert.equal(found[0].label,"Referenced in explanation");
  const fallback=sandbox.sourceRefs({a:1,b:5,text:"No specific citation."},code.split("\n"));
  assert.equal(fallback[0].label,"Section excerpt (automatic)");
  assert.equal(fallback[0].a,1);
  assert.equal(fallback[0].b,3);
  assert.match(direct,/code_refs/);
  // Render quotations using a minimal DOM stub; generated label cannot replace source text.
  class Element {
    constructor(tag){this.tag=tag;this.children=[];this.textContent="";}
    append(...items){this.children.push(...items)}
    replaceChildren(){this.children=[]}
    setAttribute(){}
  }
  const box=new Element("div");
  Object.assign(sandbox,{deck:{code},$:()=>box,document:{createElement:t=>new Element(t)}});
  const renderStart=script.indexOf("function renderQuotes("),renderEnd=script.indexOf("function renderExplanation(",renderStart);
  vm.runInContext(script.slice(renderStart,renderEnd),sandbox);
  sandbox.renderQuotes({a:1,b:5,text:"",codeRefs:references});
  const rendered=box.children[0].children[1];
  assert.equal(rendered.tag,"pre");
  assert.equal(rendered.children[0].textContent,"2");
  assert.equal(rendered.children[1],"b <- 2");
  assert.equal(rendered.children[3].textContent,"3");
  assert.equal(rendered.children[4],"c <- 3");
  // Nested operations use original line numbers and all four professor-facing fields.
  const opsStart=script.indexOf("function operationAtLine("),opsEnd=script.indexOf("function navigate(",opsStart);
  vm.runInContext(script.slice(opsStart,opsEnd),sandbox);
  const fields={title:"operation",what:"What happens",how:"Exact implementation",why:"Downstream purpose",implications:"Interpretation"};
  const nested={a:1,b:5,title:"Stage",operations:[
    {a:1,b:2,...fields},{a:3,b:5,...fields}
  ]};
  sandbox.validateOperations(nested,code.split("\n"));
  assert.throws(()=>sandbox.validateOperations({...nested,operations:[{...nested.operations[0],b:3},nested.operations[1]]},code.split("\n")), /non-overlapping/);
  assert.throws(()=>sandbox.validateOperations({...nested,operations:[{...nested.operations[0],why:""},nested.operations[1]]},code.split("\n")), /needs why/);
  assert.throws(()=>sandbox.validateOperations({...nested,operations:[nested.operations[0]]},code.split("\n")), /entire section/);
  assert.equal(sandbox.operationAtLine(nested,4),1);
  assert.equal(sandbox.clampedOperation(nested,9),1);
  assert.match(sandbox.operationText(fields),/Why: Downstream purpose/);
  assert.match(sandbox.operationText(fields),/Implications: Interpretation/);
  const asJSON=x=>JSON.parse(JSON.stringify(x));
  assert.deepEqual(asJSON(sandbox.adjacentPosition([nested,{a:6,b:7}],0,0,1)),[0,1]);
  assert.deepEqual(asJSON(sandbox.adjacentPosition([nested,{a:6,b:7}],0,1,1)),[1,0]);
  assert.deepEqual(asJSON(sandbox.adjacentPosition([nested,{a:6,b:7}],1,0,-1)),[0,1]);
  assert.equal(sandbox.adjacentPosition([nested],0,0,-1),null);
  const imported=sandbox.importOperations([{start_line:1,end_line:2,...fields,code_refs:[{start_line:2,end_line:2,label:"Quote"}]}]);
  assert.deepEqual(asJSON(imported[0].codeRefs),[{a:2,b:2,label:"Quote"}]);
  const annoStart=script.indexOf("function applyAnnotations("),annoEnd=script.indexOf("$('walk').onclick",annoStart);
  const input={file:"synthetic.R",sha,n:5};
  const opened=[];
  const current={file:"synthetic.R",code};
  Object.assign(sandbox,{deck:current,projects:[current],$:()=>({close(){}}),openProject:k=>opened.push(k)});
  vm.runInContext(script.slice(annoStart,annoEnd),sandbox);
  const v2={schema:"codelabs.annotations.v2",source:{name:input.file,sha256:sha,line_count:5},sections:[1,2,3,4].map(a=>({
    start_line:a,end_line:a===4?5:a,title:"Section "+a,explanation:"Overview",operations:[{
      start_line:a,end_line:a===4?5:a,...fields,code_refs:[{start_line:a,end_line:a,label:"Quote"}]
    }]
  }))};
  sandbox.applyAnnotations(v2,{...input,deck:current},true);
  assert.equal(sandbox.projects.length,2);
  assert.equal(sandbox.projects[1].steps[0].operations[0].why,"Downstream purpose");
  const invalid=structuredClone(v2);
  delete invalid.sections[0].operations[0].how;
  assert.throws(()=>sandbox.applyAnnotations(invalid,{...input,deck:current},true),/needs how/);
  const v1={...v2,schema:"codelabs.annotations.v1"};
  assert.throws(()=>sandbox.applyAnnotations(v1,{...input,deck:current},true),/operation-level explanations/);
  sandbox.applyAnnotations(v1,{...input,deck:current});
  assert(!sandbox.projects.at(-1).steps[0].operations);
  // Direct text amendments reopen section approval; separate personal notes do not.
  const editStart=script.indexOf("function applyInlineRevision("),editEnd=script.indexOf("function finishInlineEdit(",editStart);
  vm.runInContext(script.slice(editStart,editEnd),sandbox);
  const section={approved:true},op={what:"Original",how:"Existing"};
  assert(sandbox.applyInlineRevision(section,op,"personalNote","My own observation"));
  assert.equal(op.personalNote,"My own observation");
  assert.equal(section.approved,true);
  assert(sandbox.applyInlineRevision(section,op,"what"," Revised explanation "));
  assert.equal(op.what,"Revised explanation");
  assert.equal(section.approved,false);
  assert.throws(()=>sandbox.applyInlineRevision(section,op,"what"," "),/cannot be empty/);
  section.approved=true;
  assert(!sandbox.applyInlineRevision(section,op,"what","Revised explanation"));
  assert(section.approved);
  assert(sandbox.applyInlineRevision(section,op,"personalNote",""));
  assert(!("personalNote" in op));
  assert(section.approved);
  assert.throws(()=>sandbox.applyInlineRevision(section,op,"invalid","text"),/Unsupported/);
  const finishStart=script.indexOf("function finishInlineEdit("),finishEnd=script.indexOf("function startInlineEdit(",finishStart);
  vm.runInContext(script.slice(finishStart,finishEnd),sandbox);
  let saves=0; const focused={approved:true},editable={how:"Before"};
  const editInput={value:"After",focus(){}},status={textContent:""};
  Object.assign(sandbox,{inlineEdit:{section:focused,item:editable,revisionField:"how",input:editInput,status},persist:()=>saves++});
  assert(sandbox.finishInlineEdit(true,false));
  assert.equal(sandbox.inlineEdit,null);assert.equal(editable.how,"After");assert.equal(saves,1);assert.equal(focused.approved,false);
  sandbox.inlineEdit={section:focused,item:editable,revisionField:"how",input:{value:" ",focus(){}},status};
  assert(!sandbox.finishInlineEdit(true,false));assert(sandbox.inlineEdit);assert.match(status.textContent,/cannot be empty/);
  assert(sandbox.finishInlineEdit(false,false));assert.equal(editable.how,"After");assert.equal(saves,1);
  // Test scroll selection behavior with synthetic positions, including overlap stability.
  const followStart=script.indexOf("function followSource("),followEnd=script.indexOf("function syncSourceScroll(",followStart);
  const rows=Array.from({length:20},(_,k)=>({getBoundingClientRect:()=>({bottom:(k+1)*10-sandbox.scrollTop})}));
  let changed=[];
  const sourceBox={clientHeight:30,scrollHeight:200,get scrollTop(){return sandbox.scrollTop},getBoundingClientRect:()=>({top:0})};
  Object.assign(sandbox,{deck:{steps:[{a:1,b:10},{a:11,b:20}]},i:0,scrollTop:105,selectionMode:false,anchor:0,opIndex:0,inlineEdit:null,
    document:{querySelector:()=>null},getComputedStyle:()=>({paddingTop:"0px",paddingBottom:"0px"}),$:id=>id==="follow"?{checked:true}:id==="source"?sourceBox:{children:rows},
    go:(k,scroll,op)=>changed.push([k,scroll,op]),syncSourceScroll:()=>{}});
  vm.runInContext(script.slice(followStart,followEnd),sandbox);
  sandbox.followSource();
  assert.deepEqual(changed,[[1,false,0]]);
  sandbox.i=1;sandbox.followSource();assert.equal(changed.length,1);
  sandbox.deck.steps[1].operations=[{a:11,b:15},{a:16,b:20}];
  sandbox.scrollTop=151;sandbox.followSource();
  assert.deepEqual(changed.at(-1),[1,false,1]);
  sandbox.opIndex=1;sandbox.followSource();assert.equal(changed.length,2);
  // Regression: with a large viewport, a small scroll can hit the original scrollbar end.
  // Visible lines still determine the operation; reaching the scrollbar maximum alone never jumps to the last section.
  sourceBox.clientHeight=180;sourceBox.scrollHeight=200;
  sandbox.i=0;sandbox.opIndex=0;sandbox.scrollTop=20;
  sandbox.deck.steps=[{a:1,b:5},{a:6,b:10},{a:11,b:20}];
  changed=[];sandbox.followSource();assert.deepEqual(changed,[]);
  assert.equal(sandbox.lineAtReadingPoint(rows,1),3);
  sandbox.scrollTop=50;sandbox.followSource();assert.deepEqual(changed,[[1,false,0]]);
  sandbox.i=1;sandbox.scrollTop=190;sandbox.followSource();assert.deepEqual(changed.at(-1),[2,false,0]);
  // Padding is sized so the final physical line can reach the same reading anchor.
  const tailBox={clientHeight:100,scrollTop:0};
  const tailCode={children:[{getBoundingClientRect:()=>({height:10})}],style:{}};
  Object.assign(sandbox,{getComputedStyle:()=>({paddingTop:"10px",paddingBottom:"10px"}),
    $:id=>id==="source"?tailBox:tailCode,lastVerticalScroll:0});
  sandbox.updateSourceTail();assert.equal(tailCode.style.paddingBottom,"70px");
  tailBox.clientHeight=65;sandbox.updateSourceTail();assert.equal(tailCode.style.paddingBottom,"35px");
  console.log("PASS: syntax, one-session request, annotation validation, exact source quotes, manual citation ranges, nested operations, inline edits and notes, scroll-linked operation selection, no premature end jump, final-line alignment");
})().catch(err=>{console.error(err);process.exitCode=1});
