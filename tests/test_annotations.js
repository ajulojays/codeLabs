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
  assert.equal(example.sections[0].explanation,"Purpose: ...\n\nImplementation: ...");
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
  // Test scroll selection behavior with synthetic positions, including overlap stability.
  const followStart=script.indexOf("function followSource("),followEnd=script.indexOf("function syncSourceScroll(",followStart);
  const rows=Array.from({length:20},(_,k)=>({getBoundingClientRect:()=>({bottom:(k+1)*10-sandbox.scrollTop})}));
  let changed=[];
  const sourceBox={clientHeight:30,scrollHeight:200,get scrollTop(){return sandbox.scrollTop},getBoundingClientRect:()=>({top:0})};
  Object.assign(sandbox,{deck:{steps:[{a:1,b:10},{a:11,b:20}]},i:0,scrollTop:105,selectionMode:false,anchor:0,
    document:{querySelector:()=>null},$:id=>id==="follow"?{checked:true}:id==="source"?sourceBox:{children:rows},
    go:(k,scroll)=>changed.push([k,scroll]),syncSourceScroll:()=>{}});
  vm.runInContext(script.slice(followStart,followEnd),sandbox);
  sandbox.followSource();
  assert.deepEqual(changed,[[1,false]]);
  sandbox.i=1;sandbox.followSource();assert.equal(changed.length,1);
  console.log("PASS: syntax, one-session request, annotation validation, exact source quotes, manual citation ranges, and scroll-linked slide selection");
})().catch(err=>{console.error(err);process.exitCode=1});
