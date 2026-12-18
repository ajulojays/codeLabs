const fs=require('fs'), path=require('path'), vm=require('vm'), assert=require('assert'), {webcrypto}=require('crypto');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const sandbox=vm.createContext({crypto:webcrypto});
const script=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
function load(start,end){const a=script.indexOf(start);assert(a>=0,start);const b=script.indexOf(end,a);assert(b>a,end);vm.runInContext(script.slice(a,b),sandbox)}
load("const projectSchema=", "const diskEntries=");
load("function newProjectId(", "function persist(");
load("function validateRanges(", "function importOperations(");
load("function validStoredRefs(", "function parseQuoteRanges(");
load("function clampedOperation(", "function operationText(");
const makeOp=(a,b)=>({a,b,title:'Operation',what:'Read',how:'Exact code',why:'Reason',implications:'Result',personalNote:'My note',codeRefs:[{a,b,label:'Quote'}]});
const p={file:'synthetic.R',title:'Research review',code:'a <- 1\nb <- 2\nc <- 3\nd <- 4\ne <- 5',technical:true,currentStep:0,currentOperation:1,steps:[
 {a:1,b:2,title:'Setup',text:'Why setup',approved:true,notes:'Private speaker note',operations:[makeOp(1,1),makeOp(2,2)]},
 ...[3,4,5].map(a=>({a,b:a,title:'Stage',text:'Overview',operations:[makeOp(a,a)]}))
]};
const envelope=sandbox.projectEnvelope(p), raw=JSON.parse(JSON.stringify(envelope)), restored=sandbox.decodeProjectEnvelope(raw);
assert.match(envelope.id,/^synthetic-r--[a-f0-9]{32}$/);
assert.equal(sandbox.projectEnvelope(p).id,envelope.id);
assert.equal(restored.code,p.code);
assert.equal(restored.steps[0].approved,true);
assert.equal(restored.steps[0].notes,'Private speaker note');
assert.equal(restored.steps[0].operations[1].personalNote,'My note');
assert.equal(restored.steps[0].operations[1].codeRefs[0].a,2);
assert.equal(restored.currentOperation,1);
assert.equal(restored.currentStep,0);
assert.notEqual(sandbox.newProjectId(p.file),envelope.id);
const corrupt=structuredClone(raw);corrupt.project.steps[0].operations[1].b=999;
assert.throws(()=>sandbox.decodeProjectEnvelope(corrupt),/within the section/);
assert.throws(()=>sandbox.decodeProjectEnvelope({...raw,id:'../unsafe'}),/valid codeLabs/);
assert.equal(sandbox.decodeProjectEnvelope({...raw,project:{...raw.project,currentStep:500,currentOperation:50}}).currentStep,3);
const demo=JSON.parse(html.match(/<script type="application\/json" id="data">([\s\S]+?)<\/script>/)[1]);
assert.equal(sandbox.decodeProjectEnvelope(sandbox.projectEnvelope(demo)).steps[0].chart,1);
console.log('PASS: project identity, lossless annotations and notes, original source, resume position, demo compatibility, invalid project rejection');

// Sidebar visibility is independent of scripts, notes, position, and portable export.
const prefs=new Map(), elements={};
for(const id of ['projectSidebar','studioLayout','toggleProjects','closeSidebar']){
 elements[id]={hidden:false,attrs:{},classList:{toggle(name,value){this[name]=value}},
 setAttribute(name,value){this.attrs[name]=value},focus(){this.focused=true}}
}
Object.assign(sandbox,{$:id=>elements[id],portable:false,sidebarPreferenceKey:'sidebar',
 localStorage:{getItem:k=>prefs.get(k)||null,setItem:(k,v)=>prefs.set(k,v)}});
load("function setProjectSidebarOpen(", "$('refreshProjects').onclick");
sandbox.restoreProjectSidebar();
assert.equal(elements.projectSidebar.hidden,false);
elements.closeSidebar.onclick();
assert.equal(elements.projectSidebar.hidden,true);
assert.equal(elements.studioLayout.classList.libraryHidden,true);
assert.equal(elements.toggleProjects.attrs['aria-expanded'],'false');
assert.equal(elements.toggleProjects.focused,true);
assert.equal(prefs.get('sidebar'),'0');
sandbox.restoreProjectSidebar();
assert.equal(elements.projectSidebar.hidden,true);
elements.toggleProjects.onclick();
assert.equal(elements.projectSidebar.hidden,false);
assert.equal(prefs.get('sidebar'),'1');
sandbox.portable=true;
sandbox.restoreProjectSidebar();
assert.equal(elements.projectSidebar.hidden,true);
elements.toggleProjects.onclick();
assert.equal(elements.projectSidebar.hidden,false);
assert.equal(prefs.get('sidebar'),'1');
console.log('PASS: close and reopen sidebar, full-width layout class, persistent preference, portable focus mode');
