// Reuse the proposal deck; read measured data rather than embedding result literals.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';
const root=process.env.JIT_PROJECT_ROOT || process.cwd();
const build=process.env.JIT_PRESENTATION_BUILD || path.dirname(fileURLToPath(import.meta.url));
const partial=process.argv.includes('--preview-partial');
const report=process.env.JIT_PRESENTATION_REPORT || root+'/results/presentation-20261129-001';
const study=process.env.JIT_PRESENTATION_STUDY || root+'/results/study-20261129-001';
const summary=JSON.parse(await fs.readFile(report+'/final-summary.json','utf8'));
const manifest=JSON.parse(await fs.readFile(study+'/final-1/manifest.json','utf8'));
const names=['heun_50','euler_25','ab2_25'];
if(names.some(n=>!summary.find(r=>r.configuration===n)))throw Error('Missing finalist measurements');
if(!partial && summary.some(r=>r.repeats!==2 || r.samples_per_repeat!==5000))throw Error('Two completed 5000-image repeats required');
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
const p=await PresentationFile.importPptx(await FileBlob.load(root+'/docs/jit-sampling-efficiency/presentation.pptx'));
const snapshot=await p.inspect({select:'$.slides[*].elements[*]',include:['id','kind','name','text','position','style']});
// Imported fixed line heights can exceed their box by a fraction of a pixel,
// causing automatic fitting to shrink a heading to almost zero. Retain the
// original type size and allow one pixel for rounding; preserve run formatting.
for(const r of snapshot.records.filter(r=>r.kind==='textbox')){
 const s=p.resolve(r.id);s.text.autoFit='none';
 s.position={...r.position,height:r.position.height+1};
}
function replace(old,value){
 const r=snapshot.records.find(r=>r.text===old);
 if(!r)throw Error('Source text anchor missing: '+old);
 p.resolve(r.id).text.replace(old,value);
}
replace('Pinned official files remain unchanged. Euler/Heun parity is checked analytically; AB2 and nonuniform schedules are explicitly identified additions.',
 'Pinned official files stay unchanged. Euler/Heun parity is checked analytically and with pretrained GPU execution; AB2 and nonuniform grids are additions.');
replace('PRELIMINARY EVIDENCE · NOT FINAL RESULTS','PRELIMINARY EVIDENCE · HELD-OUT REPEATS');
replace('Preliminary evidence justifies a larger test','Preliminary held-out evidence');
replace('Uniform-grid screen · 2,000 balanced images per configuration · same seeds and labels',
 partial?'5,000 balanced images per configuration · one repeat complete; second repeat pending':
 'Two independent seeds · 5,000 balanced images per configuration and repeat');
const ab2=summary.find(r=>r.configuration==='ab2_25');
const euler=summary.find(r=>r.configuration==='euler_25');
const passes=ab2.observed_target_met_per_repeat.every(Boolean);
const eulerPasses=euler.observed_target_met_per_repeat.every(Boolean);
replace('AB2 has lower observed FID than Euler at the same pass budget and similar latency.',
 partial?'AB2 meets the observed target in the first repeat; the second repeat is pending.':
 passes&&!eulerPasses?'AB2 meets the observed target in both repeats at about 4× speedup. Euler does not.':
 'Compare each FID/reference ratio with the observed 10% limit; see the paired repeat results.');
replace('Small-sample FID is selection evidence. Final held-out evaluations are deferred; the quality-tolerance target is not established.',
 'Finite-sample FID supports further study; it does not establish a population-level quality guarantee.');
replace('¹ Amortized batch-4 sampler time, bf16, RTX 5080; excludes I/O and metrics. Source: completed uniform-screen and schedule-validation runs, 5 Nov 2026; docs/experiment-results.md.',
 '¹ Mean of repeat median batch-4 sampler times; bf16, RTX 5080; excludes I/O and metrics. FIDs shown per repeat. Held-out: 29 Nov 2026; validation: 5 Nov 2026.');
const oldImage=snapshot.records.find(r=>r.kind==='image'&&r.name==='Presenton Native Image 20');
if(!oldImage)throw Error('Source evidence table image missing');
p.resolve(oldImage.id).delete();
const slide=p.slides.items[5];
const rows=[['Sampler','Passes / image','ms / image¹','Speedup','FID run 1 ↓','FID run 2 ↓']];
for(const n of names){
 const r=summary.find(r=>r.configuration===n);
 rows.push([n==='heun_50'?'Heun-50 reference':n==='euler_25'?'Euler-25':'AB2-25',
 String(manifest.accounting[n].sample_equivalent_passes_per_image),
 mean(r.amortized_ms_per_image_per_repeat).toFixed(2),mean(r.speedup_per_repeat).toFixed(2)+'×',
 r.fid_per_repeat[0].toFixed(3),r.fid_per_repeat[1]?.toFixed(3)??'Pending']);
}
const table=slide.tables.add({rows:4,columns:6,left:58,top:205.14,width:1164,height:237,
 columnWidths:[280,160,180,160,192,192],values:rows});
table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};
table.borders.assign({style:'solid',fill:'#A7C59F',width:0.6});
for(let r=0;r<4;r++){
 table.rows[r].height=r===0?43:194/3;
 for(let c=0;c<6;c++){
  const cell=table.getCell(r,c);cell.fill=r===3?'#E8F0E5':'#F8F5ED';
  cell.text.style={typeface:'Manrope',fontSize:r===0?18:24,bold:r===0||c===0,
   color:r===0?'#54735C':'#252B29',alignment:c===0?'left':'center',verticalAlignment:'middle',
   autoFit:'none',wrap:'none',insets:{top:2,bottom:2,left:4,right:4}};
 }
}
slide.speakerNotes.text+='\nMeasured table source: '+report+'/final-summary.json. Equal count 5000 per configuration and repeat; frozen seeds 20281106 and 20291106. Timing is synchronized sampler only; no inference about population-level FID tolerance. Schedule finding from the separate 2000-image validation set.\n';
const sources=[
 'Background source: https://arxiv.org/abs/2511.13720 . Research question and hypotheses: current project proposal.',
 'Primary literature: https://arxiv.org/abs/2511.13720 ; https://arxiv.org/abs/2211.01095 ; https://proceedings.mlr.press/v235/sabour24a.html . AB2 and the power-grid ablation are this project\'s implementations of existing ideas, not reproductions of DPM-Solver++ or the AYS optimizer.',
 'Official velocity and Euler/Heun steps: https://github.com/LTH14/JiT/blob/cbc743a2ada5e9762697da2c83f8c4f8379e8c17/denoiser.py . AB2: src/jit_pilot/samplers.py. Formula shown uses uniform steps; variable-step coefficients are implemented and tested.',
 'Protocol and frozen seeds: docs/experiment-protocol.md, configs/study.json and the archived selection.json. Controls and accounting are recorded in each run manifest.',
 'Metric limitation context: https://arxiv.org/abs/1911.07023 . Equal sample counts do not remove finite-sample FID bias. The study reports ordinary finite-sample FID and descriptive repeat SD, without an unbiased extrapolation or population-level guarantee.',
 'Metric limitation context: https://arxiv.org/abs/1911.07023 . The displayed FIDs are separate 5000-image estimates; latency and speedup are means across repeat medians. Full measurements and paired ratios are in the dated result archive.'
];
for(let i=0;i<p.slides.items.length;i++){
 const notes=p.slides.items[i].speakerNotes;
 notes.text=[String(notes.text||'').trim(),sources[i]].filter(Boolean).join('\n');
}
const stem=partial?'partial-preview':'candidate';
await fs.mkdir(build+'/'+stem,{recursive:true});
for(let i=0;i<p.slides.items.length;i++){
 const slide=p.slides.items[i];
 await fs.writeFile(`${build}/${stem}/slide-${i+1}.png`,new Uint8Array(await (await p.export({slide,format:'png',scale:1})).arrayBuffer()));
}
await fs.writeFile(build+'/'+stem+'/inspection.ndjson',(await p.inspect({kind:'slide,textbox,table',maxChars:100000})).ndjson);
await (await PresentationFile.exportPptx(p)).save(build+'/'+stem+'/deck.pptx');
console.log(build+'/'+stem+'/deck.pptx');
if(!partial){
 const skill=process.env.JIT_PRESENTATIONS_SKILL_DIR;
 const python=process.env.JIT_PRESENTATIONS_PYTHON;
 if(!skill||!python)throw Error('Set bundled skill and Python paths for finalization; draft is private');
 const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
 await fs.mkdir(build+'/output',{recursive:true});
 const result=await finalizePresentation({workspaceDir:build,candidatePath:build+'/'+stem+'/deck.pptx',
  finalPath:build+'/output/presentation-20261129.pptx',pythonExecutable:python,
  integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','6'],
  explicitTotalSlideCount:6,requiredNativeTableOwnerSlides:[6],
  fontPolicy:{basis:'reference',families:['DM Serif Display','Manrope'],referencePath:root+'/docs/jit-sampling-efficiency/presentation.pptx',
   referenceSha256:createHash('sha256').update(await fs.readFile(root+'/docs/jit-sampling-efficiency/presentation.pptx')).digest('hex')},
  verifyArtifactToolImport:true,receiptPath:build+'/validation.json'});
 console.log(JSON.stringify(result));
}
