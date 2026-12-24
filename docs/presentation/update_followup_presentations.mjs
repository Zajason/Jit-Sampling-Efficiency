// Update the two current project decks from the complete, checksummed December archive.
// Dated historical decks and experiment files are inputs only.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
import {FileBlob, PresentationFile} from '@oai/artifact-tool';
const root=process.env.JIT_PROJECT_ROOT||process.cwd();
const sourceRoot=process.env.JIT_PRESENTATION_SOURCE_ROOT||root;
const build=process.env.JIT_DELIVERABLE_BUILD;
const skill=process.env.JIT_PRESENTATIONS_SKILL_DIR;
const python=process.env.JIT_PRESENTATIONS_PYTHON;
if(!build||!skill||!python)throw Error('Set private build, presentation skill and bundled Python paths');
const archiveDir=path.join(root,'docs/experiment-artifacts/followup-20261220-complete');
const receipt=JSON.parse(await fs.readFile(archiveDir+'/archive.json','utf8'));
if(receipt.status!=='complete')throw Error('Complete archive required');
for(const [file,expected] of Object.entries(receipt.files)){
 const actual=createHash('sha256').update(await fs.readFile(path.join(archiveDir,file))).digest('hex');
 if(actual!==expected)throw Error('Archive hash differs: '+file);
}
const summary=JSON.parse(await fs.readFile(archiveDir+'/followup-summary.json','utf8'));
if(summary.pending.length||summary.measurements.length!==22||summary.measurements.reduce((n,r)=>n+r.samples,0)!==106000)throw Error('Complete 106000-image follow-up required');
const main=summary.measurements.filter(r=>r.stage==='comparison');
const sched=summary.measurements.filter(r=>r.stage==='schedule-validation'&&r.method==='ab2h');
const get=name=>main.find(r=>r.configuration===name);
const base=sched.find(r=>r.configuration==='ab2h_24').fid;
const helpers=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const {finalizePresentation,makeSpeakerNotesParagraphs}=helpers;
const publicReport='https://github.com/Zajason/Jit-Sampling-Efficiency/blob/main/docs/followup-results.md';
const dataSource='https://github.com/Zajason/Jit-Sampling-Efficiency/blob/main/docs/experiment-artifacts/followup-20261220-complete/followup-summary.json';
const labels={'heun_50':'Heun-50 reference','euler_25':'Euler-25','ab2_25':'AB2-25','dpmpp2m_25':'DPM++-25'};
const compact={'ab2h_24':'Uniform','ab2h_24_a0.1':'Uniform, anchor','ab2h_24_p0.5_a0.1':'p = 0.5, anchor','ab2h_24_p0.75_a0.1':'p = 0.75, anchor','ab2h_24_p1.5_a0.1':'p = 1.5, anchor','ab2h_24_p2_a0.1':'p = 2, anchor'};
const mainFull=[['Method','Passes','ms/image','Speedup','FID','FID/reference'],...main.map(r=>[labels[r.configuration],String(r.network_passes_per_image),Number(r.amortized_ms_per_image).toFixed(3),r.measured_speedup.toFixed(3)+'×',r.fid.toFixed(3),r.fid_ratio.toFixed(4)])];
const mainShort=[['Method','FID','Ratio','Speedup'],...main.map(r=>[labels[r.configuration].replace(' reference',''),r.fid.toFixed(3),r.fid_ratio.toFixed(4),r.measured_speedup.toFixed(3)+'×'])];
const scheduleFull=[['AB2h grid','FID','Δ vs uniform','Off/25'],...sched.map(r=>[compact[r.configuration],r.fid.toFixed(3),(r.fid-base>=0?'+':'')+(r.fid-base).toFixed(3),String(r.evaluations_at_or_below_guidance_lower)])];
const scheduleShort=[['AB2h grid','FID'],...sched.map(r=>[compact[r.configuration],r.fid.toFixed(3)])];
await fs.mkdir(build+'/candidate',{recursive:true});await fs.mkdir(build+'/output',{recursive:true});
await fs.writeFile(build+'/expected-tables.json',JSON.stringify({mainFull,mainShort,scheduleFull,scheduleShort},null,2));
function fontPt(px){return (Math.round(px*.75*2)/2)+'pt';}
function text(slide,name,value,x,y,w,h,{font='Arial',size=18,color='#1B2430',bold=false,align='left'}={}){
 const sh=slide.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
 sh.text=value;sh.text.style={typeface:font,fontSize:size+'pt',color,bold,alignment:align,autoFit:'none',wrap:'word',insets:0};return sh;
}
function nativeTable(slide,values,frame,widths,font,size=16){
 const table=slide.tables.add({rows:values.length,columns:values[0].length,left:frame[0],top:frame[1],width:frame[2],height:frame[3],columnWidths:widths,values});
 table.borders.assign({style:'solid',fill:'#D8DDD9',width:.6});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const cell=table.getCell(r,c);cell.fill=r===0?'#17324D':r%2?'#FFFFFF':'#F3EEE7';
  cell.text.style={typeface:font,fontSize:size+'pt',bold:r===0||c===0,color:r===0?'#FFFFFF':'#1B2430',alignment:c===0?'left':'right',verticalAlignment:'middle',autoFit:'none',wrap:'word',insets:{left:8,right:8,top:4,bottom:4}};
 }
 return table;
}
function notes(slide,cues,sources=[publicReport,dataSource]){slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
for(const [key,sourceFile,count,font] of [
 ['full','docs/presentation/jit-sampling-efficiency-presentation.pptx',20,'Arial'],
 ['short','docs/Accelerating JiT Sampling.pptx',7,'Source Sans 3']]){
 const source=path.join(sourceRoot,sourceFile);
 const p=await PresentationFile.importPptx(await FileBlob.load(source));
 if(p.slides.items.length!==count)throw Error('Unexpected original slide count');
 const snap=await p.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.kind','elements.text','elements.position','elements.style']});
 const slideSnap=snap.records;
 const update=(number,old,value)=>{
  const hits=slideSnap[number-1].elements.filter(e=>e.kind==='textbox'&&e.text===old);
  if(hits.length!==1)throw Error('Expected one source text anchor: '+number+' '+old);
  const r=hits[0],sh=p.resolve(r.id);sh.text=value;
  sh.text.style={...r.style,fontSize:fontPt(r.style.fontSize),autoFit:'none'};
  return sh;
 };
 const tableAt=number=>p.resolve(slideSnap[number-1].elements.find(e=>e.kind==='table').id);
 const cell=(table,r,c,value)=>table.cells.set(r,c,value);
 const clear=number=>{for(const e of slideSnap[number-1].elements)p.delete(e.id);};
 const frame=(number,title,kicker,dark=false)=>{
  const slide=p.slides.items[number-1];slide.background.fill=dark?'#17324D':'#FBFAF6';
  text(slide,'Panel heading',kicker,85.44,85.44,1109,28.8,{font,size:12,color:dark?'#F0A57C':'#B8460E',bold:true});
  text(slide,'Title',title,85.44,115.2,1109,57.6,{font,size:32,color:dark?'#FBFAF6':'#17324D',bold:true});
  text(slide,'Page number',String(number),1137,657.6,57.6,28.8,{font,size:12,color:dark?'#8FA3B8':'#7D8590',align:'right'});return slide;
 };
 if(key==='full'){
  update(5,'A fixed uneven time grid t = up (p = ½ or 2) beats uniform spacing for the same solver and budget.','A fixed nonuniform grid beats uniform spacing for the same solver and realized budget. The follow-up tests anchored AB2h powers 0.5, 0.75, 1.5 and 2.');
  update(6,'Five stages, finalists frozen before held-out data','Frozen finalists and a predeclared follow-up');
  const t=tableAt(6);t.insertRows({index:6,count:1});
  const vals=['6. December','DPM++ main/budgets and AB2h grids','10k / 2k / 5k','new per stage'];
  for(let c=0;c<4;c++){cell(t,6,c,vals[c]);t.getCell(6,c).fill='#EFE6DC';t.getCell(6,c).text.style={typeface:font,fontSize:'13pt',color:'#17324D',verticalAlignment:'middle',wrap:'word',autoFit:'none',insets:4};}
  for(let r=0;r<7;r++)t.rows[r].height=r===6?47:38;
  const total=update(6,'172,384 images in total, all on one RTX 5080.','278,384 benchmark images in total, including 106,000 new December outputs.');total.position={left:85.44,top:532,width:1109,height:60};
  update(7,'1.34–1.40 ms per pass per image, so time tracks passes','1.29–1.46 ms per pass per image, so time tracks passes');
  update(8,'AB2 wins at every budget and in every repeat. The 10% quality target is met only at the margin.','AB2 retains its advantage in the tested comparisons. DPM++ and the powered-grid follow-ups give negative results.');
  const old=tableAt(12);cell(old,3,0,'t = u², more steps near noise');cell(old,4,0,'t = u^0.5, more steps near image');
  update(12,'H2 is not supported as tested, but the next section shows why this was not a clean test of step placement.','This early grid screen motivated a separate anchored, Heun-start follow-up. Its completed H2 result appears on slide 17.');
  update(14,'STAGES 2–5 · EFFECT OF IMAGE COUNT','STAGES 2–5, SEPARATE COHORTS');
  update(14,'The FID ratio grows with the number of images','FID ratios differ across the earlier cohorts');
  update(14,'Small-sample FID is biased upwards for every sampler, which pushes ratios towards 1.','Finite-sample FID bias depends on the model. Equal counts control comparisons but do not remove that bias.');
  update(14,'A 2,000-image screen is too lenient to judge a 10% target on its own.','These cohorts change both count and seeds. They do not isolate a causal sample-count effect.');
  clear(16);const a=frame(16,'AB2 beats the tested DPM++ adaptation','DECEMBER MAIN COMPARISON, 10,000 IMAGES PER METHOD',true);
  nativeTable(a,mainFull,[85.44,215,1109,235],[285,150,165,165,150,194],font,15);
  text(a,'Interpretation','AB2 meets the target at 4.005× speedup and FID/reference 1.0946.\nDPM++ FID is 1.948 higher than AB2.',85.44,480,1109,68,{font,size:18,color:'#FBFAF6'});
  text(a,'Method scope','This DPM++ adaptation uses exact 1 − t near the endpoint, unlike the official clamped ODE. One repeat gives no repeat SD or confidence interval.',85.44,561,1109,60,{font,size:14,color:'#C9D4E0'});
  notes(a,['The main predeclared win requires AB2 FID minus DPM++ FID > 0.1. Actual gap is -1.9482050758938954. The protocol otherwise-tied label is not equivalence. Endpoint first-order fallbacks and the unclamped update are declared adaptations.','The separate 2000-image screen favors AB2 at matched 10/20/50 passes. DPM++-50 ratio 1.0778359306140048 passes quality but speedup 1.9788513024062295 misses 2. No AB2-50 was measured there. Keep counts/cohorts separate.'],[publicReport,dataSource,'DPM-Solver++: https://arxiv.org/abs/2211.01095','Authors’ interior update: https://github.com/LuChengTHU/dpm-solver/blob/main/dpm_solver_pytorch.py']);
  clear(17);const b=frame(17,'No tested powered AB2h grid supports H2','DECEMBER SCHEDULE STUDY, 5,000 IMAGES PER CONDITION');
  nativeTable(b,scheduleFull,[85.44,220,705,305],[300,115,180,110],font,15);
  text(b,'Panel heading','Fixed before generation',825,220,370,38,{font,size:19,bold:true,color:'#17324D'});
  text(b,'Decision rule','Help requires more than 0.2 lower FID than uniform AB2h-24. Every powered grid is worse by more than 0.2.',825,272,370,131,{font,size:17});
  text(b,'Method context','Heun start-up, 24 intervals, 25 velocities and 50 passes. Off/25 counts evaluations with guidance off at t ≤ 0.1.',825,426,370,125,{font,size:16,color:'#4A5568'});
  text(b,'Interpretation','H2 is complete and unsupported for these settings. Anchoring alone changes FID by +0.106, within the operational margin. One cohort gives no confidence interval.',85.44,563,1109,60,{font,size:15});
  notes(b,['All ten configurations remain in the report. Powered AB2h FIDs: 15.162608336584071, 10.977630499284828, 10.457481734291434, 10.844764116480974; uniform 9.529910542432845. None is lower by more than 0.2.','AB2-25 versus AB2h-24 changes interval count at fixed cost. Powered anchored AB2 versus unanchored uniform changes both power and anchoring. Uniform AB2h versus anchored uniform isolates anchoring. Comparing powered anchored AB2h against anchored uniform holds the anchor fixed.','Actual guidance-off counts vary despite the anchor; this is not a pure one-variable ablation across every pair. No new finalist selection, retuning or universal claim about nonuniform grids.']);
  update(18,'Single seed sets','Single follow-up repeats');
  update(18,'Screen and schedule stages used one seed set each: differences below ≈0.2 FID there are noise.','Each December stage has one noise repeat. The 0.1/0.2 FID margins are decision rules, not estimated confidence bounds.');
  update(18,'Plain AB2','DPM++ scope');
  update(18,'Velocity-space Adams–Bashforth, not DPM-Solver++(2M) in its exponential form, which may differ.','The tested DPM++ adaptation changes the end-region ODE. Its result does not rank solver families in general.');
  update(19,'Change the solver, not the schedule','AB2 helps on this checkpoint');
  update(19,'The 2× speed target is met easily. The 10% quality target is met only at the margin and gets harder as more images are used.','The quality target remains near its limit. New single-repeat results add evidence without a population guarantee or a new finalist.');
  update(19,'Next steps','Completed follow-up');
  update(19,'50,000-image FID for the three finalists (≈5.7 GPU-hours)\nA schedule test with a grid point at t = 0.1 and a better start-up step\nCompare with DPM-Solver++(2M)','DPM++: no win over AB2\nH2: no tested powered grid helps\nFuture: held-out replication or 50,000-image evaluation');
  for(const n of [5,6,8,12,14,18,19])notes(p.slides.items[n-1],['The original finalist selection remains frozen. December adds 106000 audited outputs to 172384 earlier benchmark outputs, total 278384.','Historical five-repeat results remain separately labeled. The December main comparison, budget screen and schedule study are separate cohorts; do not pool them or interpret different sample counts causally.'],[publicReport,dataSource,'FID bias depends on model: https://arxiv.org/abs/1911.07023']);
 }else{
  const t=tableAt(4);cell(t,2,2,'Follow-up: >0.2 lower FID than uniform AB2h-24 at 5,000 images. One cohort is exploratory.');
  for(const e of slideSnap[3].elements.filter(e=>e.kind==='textbox'&&e.position?.top>500&&e.position?.top<600))p.resolve(e.id).position={...e.position,top:551,height:65};
  for(const e of slideSnap[4].elements.filter(e=>e.kind==='textbox'&&e.position?.top>400&&e.position?.top<550))p.resolve(e.id).position={...e.position,top:455,height:145};
  update(3,'Why it is open: guidance switches on at t = 0.1 and 1 − t is clipped at 0.05, so the path is not smooth and higher order may not help.','Follow-up: AB2h starts with Heun. DPM++ uses data prediction and an exact 1 − t update, so its endpoint ODE differs from the official clamp.');
  const t5=tableAt(5);
  const vs=[['A. Original','16-solver screen, grids and frozen finalists','2k screen; 2 × 5k and 3 × 10k'],['B. DPM++','Heun, Euler, AB2, DPM++ at 50-pass candidate cost','10k main; separate 2k budget screen'],['C. H2','AB2 and AB2h; uniform and anchored powered grids','10 configurations × 5k; new seeds']];
  for(let r=0;r<3;r++)for(let c=0;c<3;c++)cell(t5,r+1,c,vs[r][c]);
  const setup=update(5,'Setup. Official JiT-B/16, ImageNet 256×256, first EMA weights. CFG 3.0, bf16, batch 4, one RTX 5080. Same labels and noise everywhere.','Setup. JiT-B/16, first EMA, CFG 3, bf16, batch 4, RTX 5080. Pair noise/labels within each run; use disjoint stage seeds.');
  setup.text.bold=false;setup.text.get('Setup.').bold=true;
  clear(6);const a=p.slides.items[5];a.background.fill='#FBFAF6';
  text(a,'Title','Follow-up results for DPM++ and H2',85.33,58.67,1143,58,{font,size:30,bold:true});
  text(a,'Panel heading','Main comparison, 10,000 images/method',85.33,141,650,34,{font,size:17,bold:true,color:'#17324D'});
  nativeTable(a,mainShort,[85.33,189,650,225],[245,125,125,155],font,15);
  text(a,'Panel heading','AB2h schedules, 5,000 images',785,141,414,34,{font,size:17,bold:true,color:'#17324D'});
  nativeTable(a,scheduleShort,[785,189,414,265],[290,124],font,14.5);
  text(a,'Main finding','DPM++ FID is 1.948 higher than AB2. All candidates use 50 passes; Heun uses 198. AB2 meets the observed target.',85.33,439,650,85,{font,size:16});
  text(a,'Budget finding','Separate 2k screen: DPM++-50 has ratio 1.07784 but speedup 1.97885×, below 2×.',85.33,538,650,65,{font,size:15,color:'#566070'});
  text(a,'Schedule finding','H2 requires >0.2 lower FID than uniform. None helps. Each powered grid is worse by more than 0.2.',785,479,414,92,{font,size:16});
  text(a,'Scope note','Single repeats, no repeat SD or CI. DPM++ has a different endpoint ODE. No new finalist selection.',785,585,414,44,{font,size:11.5,color:'#566070'});
  text(a,'Page number','6',1109.33,654.94,85.33,25.06,{font,size:12,color:'#566070',align:'right'});
  notes(a,['AB2 FID/reference 1.0945676695155786 at 4.0050742567967905x speedup in the 10000-image main cohort. DPM++ main ratio 1.4156817196788034 misses quality. Its unclamped update and endpoint fallbacks are part of the method.','All 22 configuration/cohort measurements are retained in the complete report. Schedule uniform AB2h is 9.529910542432845, anchored uniform 9.636329639117491. Uniform minus powered grid differences are negative and exceed .2 in adverse magnitude for all four powers.','Heun-start AB2h-24 holds pass cost fixed against AB2-25 while changing interval count. Anchor does not equalize guidance-off allocation. One cohort yields no repeat SD or CI.','The original held-out November study had AB2 target passes 4/5, separate from this follow-up. These outcomes do not replace or pool those repeats.'],[publicReport,dataSource,'DPM-Solver++: https://arxiv.org/abs/2211.01095']);
  const lit=tableAt(7);cell(lit,2,2,'JiT-path adaptation tested here. Endpoint ODE differs.');cell(lit,4,2,'Lower pass budgets and fixed grids.');
  update(7,'New: JiT below 50 evaluations, with solver and schedule tested separately.','Contribution: controlled low-budget JiT tests, including a DPM++ adaptation and anchored AB2h grids.');
  for(let r=0;r<5;r++)lit.rows[r].height=r===0?44:76;
  for(const e of slideSnap[6].elements){if(e.kind==='shape'&&e.position?.top>440&&e.position?.height<10)p.resolve(e.id).position={...e.position,top:491};}
  for(const e of slideSnap[6].elements.filter(e=>e.kind==='textbox'&&e.position?.top>470&&e.position?.top<550))p.resolve(e.id).position={...e.position,top:511,height:94};
  update(7,'Not claimed: a new solver. The contribution is a controlled measurement.','No new solver or finalist. Report negative results and preserve method-specific limits.');
  for(const n of [3,4,5,7])notes(p.slides.items[n-1],['The complete follow-up uses 106000 new outputs with fixed controls. Earlier results and the frozen finalists remain unchanged.','DPM++ comparison is implementation-specific; the schedule study is complete and negative for these grids. Preserve the difference between pass counts, velocity evaluations and solver intervals.'],[publicReport,dataSource,'JiT: https://arxiv.org/abs/2511.13720','DPM-Solver++: https://arxiv.org/abs/2211.01095','FDS, Table 1: https://arxiv.org/html/2604.04646v2']);
 }
 // Save independent previews and the candidate before finalization.
 for(let i=0;i<count;i++){
  const blob=await p.export({slide:p.slides.items[i],format:'png',scale:1});
  await fs.writeFile(build+`/candidate/${key}-${i+1}.png`,new Uint8Array(await blob.arrayBuffer()));
 }
 const candidate=build+`/candidate/${key}.pptx`;
 await (await PresentationFile.exportPptx(p)).save(candidate);
 // Keep every original chart value/formula, changing only the retained workbook font.
 execFileSync(python,[path.join(root,'docs/presentation/normalize_chart_workbook_fonts.py'),candidate]);
 const final=build+`/output/${key}.pptx`;
 const native=key==='full'?[4,6,12,13,15,16,17]:[4,5,6,7];
 const result=await finalizePresentation({workspaceDir:build,candidatePath:candidate,finalPath:final,pythonExecutable:python,
  integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--cover-role','preserve','--validate-bullet-geometry',...native.flatMap(n=>['--require-native-table-slide',String(n)])],
  sourcePresentationPath:source,explicitTotalSlideCount:count,requiredNativeTableOwnerSlides:native,requiredNativeChartOwnerSlides:key==='full'?[9]:[],verifyArtifactToolImport:true,
  fontPolicy:{basis:'reference',families:key==='full'?['Arial']:['Source Sans 3','Source Serif 4'],referencePath:source,referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},
  receiptPath:build+`/${key}-validation.json`});
 const imported=await PresentationFile.importPptx(await FileBlob.load(final));
 await fs.mkdir(build+`/${key}-final-preview`,{recursive:true});
 for(let i=0;i<count;i++){
  const blob=await imported.export({slide:imported.slides.items[i],format:'png',scale:1});
  await fs.writeFile(build+`/${key}-final-preview/slide-${i+1}.png`,new Uint8Array(await blob.arrayBuffer()));
 }
 console.log(JSON.stringify({deck:key,finalPath:result.finalPath,sha256:result.finalSha256,slideCount:count,validation:'passed'}));
}
