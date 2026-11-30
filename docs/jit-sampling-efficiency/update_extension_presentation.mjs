// Update the existing six-slide deck only from a completed audited extension.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {FileBlob, PresentationFile} from '@oai/artifact-tool';

const root=process.env.JIT_PROJECT_ROOT || process.cwd();
const report=process.env.JIT_EXTENSION_REPORT;
const build=process.env.JIT_PRESENTATION_BUILD;
if(!report||!build)throw Error('Set JIT_EXTENSION_REPORT and private JIT_PRESENTATION_BUILD');
const summary=JSON.parse(await fs.readFile(path.join(report,'extension-summary.json'),'utf8'));
if(summary.pending.length||summary.completed.length!==5||summary.primary.length!==3||summary.primary.some(r=>r.repeats!==3||r.samples_per_repeat!==10000)){
 throw Error('Only a complete audited extension can populate the final presentation');
}
const archive=JSON.parse(await fs.readFile(path.join(report,'archive.json'),'utf8'));
if(archive.status!=='complete')throw Error('Completed archive required');
for(const [name,expected] of Object.entries(archive.files)){
 const actual=createHash('sha256').update(await fs.readFile(path.join(report,name))).digest('hex');
 if(actual!==expected)throw Error('Archive payload hash differs: '+name);
}
const source=root+'/docs/jit-sampling-efficiency/presentation-20261129.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(source));
const snapshot=await p.inspect({select:'$.slides[*].elements[*]',include:['id','kind','text','position']});
for(const r of snapshot.records.filter(r=>r.kind==='textbox'))p.resolve(r.id).text.autoFit='none';
function replace(old,value){
 const r=snapshot.records.find(r=>r.text===old);
 if(!r)throw Error('Missing source text anchor: '+old);
 p.resolve(r.id).text.replace(old,value);
}
replace('Separate solver choice from timestep placement','Controlled study and larger-sample replication');
replace('A · Solver comparison','A · Solver and grid tests');
replace('Nominal budgets: 10, 20, 30, 50 and 100 sample-equivalent passes per image. Report the nearest feasible realized count.',
 'Screen uniform pass budgets 10–100. Validate grids t = uᵖ, p ∈ {½, 1, 2}, at fixed AB2-25 cost.');
replace('B · Schedule ablation','B · Larger-sample replication');
replace('Hold the solver and pass budget fixed.','Freeze Heun-50, Euler-25 and AB2-25.');
replace('Compare t = uᵖ with p ∈ {½, 1, 2}. Select on separate validation noise; freeze the grid before final evaluation.',
 'Three fresh 10,000-image repeats per method at CFG 3. Report each paired FID and measured speedup.');
replace('C · Held-out evaluation','C · Guidance stress checks');
replace('Compare frozen finalists with the official Heun reference.','Compare CFG 1 and 5 with the same noise and labels.');
replace('Use larger, equal-sized image sets and independent seed ranges. Report repeatability and the quality–latency frontier.',
 'Use 2,000 images per method and condition, each with a same-CFG Heun reference. These single-repeat checks are exploratory.');
replace('JiT-B/16, ImageNet-256, first EMA · same paired noise and labels · CFG 3.0 · fixed guidance interval and endpoint clamp · bf16 · batch 4 · RTX 5080',
 'JiT-B/16, ImageNet-256, first EMA · paired noise and labels · fixed guidance interval and endpoint clamp · bf16 · batch 4 · RTX 5080');
replace('Protocol: configs/solver-budgets.json and docs/experiment-protocol.md. Separate and disjoint noise ranges prevent tuning on final evaluation seeds.',
 'Protocols: docs/experiment-protocol.md and docs/extension-protocol.md. Freeze methods and seed blocks before evaluation.');
replace('Test the trade-off, not just the step count','Quality, computational cost and repeatability');
replace('What would support the hypotheses?','Evidence and interpretation');
replace('A target to test. Negative results still map useful operating points and the limits of reuse.',
 'Extension: larger independent repeats and paired guidance checks. Repeat SD describes variation.');
replace('Finite-sample FID supports further study; it does not establish a population-level quality guarantee.',
 'Uniform grid favored in validation. Finite-sample results give no population-level quality guarantee.');
replace('PRELIMINARY EVIDENCE · HELD-OUT REPEATS','FOLLOW-UP EVIDENCE · PREDECLARED EXTENSION');
replace('Preliminary held-out evidence','Larger-sample replication and guidance');
replace('Two independent seeds · 5,000 balanced images per configuration and repeat',
 'Three independent repeats · 10,000 balanced images per method at CFG 3');
replace('Encouraging for H1','Primary observed target');
const ab2=summary.primary.find(r=>r.configuration==='ab2_25');
const euler=summary.primary.find(r=>r.configuration==='euler_25');
const count=r=>r.observed_target_met_per_repeat.filter(Boolean).length;
const earlierRoot=root+'/docs/experiment-artifacts/2026-11-29';
const earlierReceipt=JSON.parse(await fs.readFile(earlierRoot+'/archive.json','utf8'));
const earlierBytes=await fs.readFile(earlierRoot+'/figures/final-summary.json');
if(createHash('sha256').update(earlierBytes).digest('hex')!==earlierReceipt.files['figures/final-summary.json'])throw Error('Earlier summary checksum differs');
const earlier=JSON.parse(earlierBytes.toString()).find(r=>r.configuration==='ab2_25');
if(earlier.repeats!==2||earlier.samples_per_repeat!==5000)throw Error('Earlier protocol count differs');
replace('AB2 meets the observed target in both repeats at about 4× speedup. Euler does not.',
 `AB2 target passes: ${count(ab2)}/3 at 10,000 images, ${count(earlier)}/${earlier.repeats} at 5,000. Euler: ${count(euler)}/3 at CFG 3.`);
replace('No support yet for H2','Exploratory guidance checks');
const stress=cfg=>summary.measurements.find(r=>r.kind==='exploratory'&&r.cfg===cfg&&r.configuration==='ab2_25');
replace('Neither tested nonuniform grid beat uniform AB2 on separate validation seeds.',
 `AB2 FID/reference: CFG 1, ${stress(1).fid_ratio.toFixed(3)}; CFG 5, ${stress(5).fid_ratio.toFixed(3)}. Each uses 2,000 paired images.`);
replace('¹ Mean of repeat median batch-4 sampler times; bf16, RTX 5080; excludes I/O and metrics. FIDs shown per repeat. Held-out: 29 Nov 2026; validation: 5 Nov 2026.',
 '¹ Mean of repeat median batch-4 sampler times, bf16, RTX 5080. FID mean ± sample SD across three repeats. Guidance is exploratory. Timing excludes I/O and metrics.');
const table=p.resolve(snapshot.records.find(r=>r.kind==='table').id);
const mean=values=>values.reduce((a,b)=>a+b,0)/values.length;
const values=[['Sampler','Passes / image','ms / image¹','Speedup','Mean FID ± SD','FID / reference']];
for(const name of ['heun_50','euler_25','ab2_25']){
 const r=summary.primary.find(r=>r.configuration===name);
 values.push([name==='heun_50'?'Heun-50 reference':name==='euler_25'?'Euler-25':'AB2-25',
  name==='heun_50'?'198':'50',mean(r.amortized_ms_per_image_per_repeat).toFixed(2),
  mean(r.speedup_per_repeat).toFixed(2)+'×',r.fid_mean.toFixed(3)+' ± '+r.fid_sd.toFixed(3),
  mean(r.fid_ratio_per_repeat).toFixed(4)]);
}
for(let row=0;row<4;row++)for(let col=0;col<6;col++){
 table.cells.set(row,col,values[row][col]);
 table.getCell(row,col).text.style={typeface:'Manrope',fontSize:row===0?18:col===4?22:24,
  bold:row===0||col===0,color:row===0?'#54735C':'#252B29',alignment:col===0?'left':'center',
  verticalAlignment:'middle',autoFit:'none',wrap:'none',insets:{top:2,bottom:2,left:4,right:4}};
}
p.slides.items[3].speakerNotes.text='Original screen and schedule-validation protocol: docs/experiment-protocol.md. Predeclared extension: docs/extension-protocol.md and configs/extension.json. Methods and checkpoint are frozen. Three independent 10000-image primary repeats at CFG 3; paired single-repeat 2000-image guidance stress checks at CFG 1 and 5. These exploratory checks do not establish guidance-wide robustness.';
p.slides.items[4].speakerNotes.text+='\nFinite-sample FID limitation: https://arxiv.org/abs/1911.07023 . More samples and repeats do not remove model-dependent bias. The extension reports descriptive sample SD, without a confidence interval or population-level quality guarantee.';
p.slides.items[5].speakerNotes.text='All extension measurements come from '+report+'/extension-summary.json and its checksummed archive. The table reports means across the three 10000-image primary repeats; FID SD is sample SD across repeats, not a confidence interval. Mean FID/reference is the mean of paired within-repeat ratios. The guidance values are separate 2000-image single-repeat estimates with shared noise/labels and same-condition Heun references. Do not compare raw FID across different counts. Earlier target-pass counts come from the checksum-verified '+earlierRoot+'/figures/final-summary.json. Those two 5000-image repeats are reported separately and never enter the extension means or SD. Both count and noise cohorts differ between the original and extension protocols, so this comparison does not isolate a causal sample-count effect. No tuning or re-selection used extension results. FID bias reference: https://arxiv.org/abs/1911.07023 .';
await fs.mkdir(build+'/candidate',{recursive:true});
await fs.writeFile(build+'/candidate/table-values.json',JSON.stringify(values,null,2));
for(let i=0;i<p.slides.items.length;i++){
 await fs.writeFile(build+`/candidate/slide-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:1})).arrayBuffer()));
}
await (await PresentationFile.exportPptx(p)).save(build+'/candidate/deck.pptx');
const skill=process.env.JIT_PRESENTATIONS_SKILL_DIR;
const python=process.env.JIT_PRESENTATIONS_PYTHON;
if(!skill||!python)throw Error('Bundled presentation skill and Python paths required for finalization');
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
await fs.mkdir(build+'/output',{recursive:true});
const result=await finalizePresentation({workspaceDir:build,candidatePath:build+'/candidate/deck.pptx',
 finalPath:build+'/output/presentation-extension.pptx',pythonExecutable:python,
 integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','6'],
 explicitTotalSlideCount:6,requiredNativeTableOwnerSlides:[6],verifyArtifactToolImport:true,
 fontPolicy:{basis:'reference',families:['DM Serif Display','Manrope'],referencePath:source,
  referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},
 receiptPath:build+'/validation.json'});
// Render a fresh import of the exact validated final file without editing it.
const finalDeck=await PresentationFile.importPptx(await FileBlob.load(build+'/output/presentation-extension.pptx'));
if(finalDeck.slides.items.length!==6)throw Error('Final round-trip slide count differs');
await fs.mkdir(build+'/final-preview',{recursive:true});
for(let i=0;i<6;i++){
 await fs.writeFile(build+`/final-preview/slide-${i+1}.png`,new Uint8Array(await (await finalDeck.export({slide:finalDeck.slides.items[i],format:'png',scale:1})).arrayBuffer()));
}
console.log(JSON.stringify(result));
