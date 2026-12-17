import {readable} from './reviewLabels';
import {SuggestionPanel,BoxFields} from './ReviewTools';
import {useEffect,useRef,useState,type PointerEvent as Pointer} from 'react';
import {auth} from '../../services/auth';
import {AoiSelector} from '../../components/AoiSelector';
import type {Area as CoreArea} from '../../types/api';
import {api,type Area,type Box,type Candidate,type Finding,type History,type Observation,type Run} from './sanitationApi';
import {SanitationMap} from './SanitationMap';
import './sanitation.css';

function EvidenceImage({item,token,onBox,box,boxes=[]}:{item:Observation;token:string;onBox?:(b:Box)=>void;box?:Box|null;boxes?:Box[]}){
 const [url,setUrl]=useState(''),[error,setError]=useState('');const start=useRef<[number,number]|null>(null);
 useEffect(()=>{let active=true,object='';setUrl('');setError('');
  void api.image(item.id,item.imageId,token).then(b=>{object=URL.createObjectURL(b);if(active)setUrl(object);else URL.revokeObjectURL(object)}).catch(e=>{if(active)setError(e.message)});
  return()=>{active=false;if(object)URL.revokeObjectURL(object)};
 },[item.id,item.imageId,token]);
 const point=(e:Pointer<HTMLDivElement>):[number,number]=>{const r=e.currentTarget.getBoundingClientRect();return [Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))]};
 return <>{error&&<p role="alert" className="community-error">{error}</p>}{url&&<div className="sanitation-image" onPointerDown={e=>{if(onBox){start.current=point(e);e.currentTarget.setPointerCapture(e.pointerId)}}}
  onPointerMove={e=>{if(start.current&&onBox){const [x,y]=point(e),[a,b]=start.current;onBox({x:Math.min(x,a),y:Math.min(y,b),width:Math.abs(x-a),height:Math.abs(y-b)})}}}
  onPointerUp={()=>{start.current=null}} onPointerCancel={()=>{start.current=null}}>
  <img src={url} alt="Sanitation observation evidence" draggable={false}/>{boxes.map((b,i)=><span key={i} className="sanitation-box" style={{left:b.x*100+'%',top:b.y*100+'%',width:b.width*100+'%',height:b.height*100+'%'}}/>)}{box&&<span className="sanitation-box" style={{left:box.x*100+'%',top:box.y*100+'%',width:box.width*100+'%',height:box.height*100+'%'}}/>}
 </div>}</>;
}

export function SanitationDashboard(){
 const [token,setToken]=useState(''),[areas,setAreas]=useState<Area[]>([]),[area,setArea]=useState('');
 const [drawing,setDrawing]=useState(false),[points,setPoints]=useState<number[][]>([]),[history,setHistory]=useState<History[]>([]);
 const [run,setRun]=useState<Run>(),[runId,setRunId]=useState(''),[selected,setSelected]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 const [start,setStart]=useState('2020-01-01'),[end,setEnd]=useState(new Date().toISOString().slice(0,10));
 const [file,setFile]=useState<File>(),[captured,setCaptured]=useState(''),[lon,setLon]=useState(''),[lat,setLat]=useState(''),[basis,setBasis]=useState(''),[attribution,setAttribution]=useState(''),[confirmed,setConfirmed]=useState(false);
 const [report,setReport]=useState(''),[notice,setNotice]=useState('');
 const [status,setStatus]=useState('UNCERTAIN'),[type,setType]=useState<Candidate['type']>('WASTE_ACCUMULATION'),[priority,setPriority]=useState<Candidate['priority']>('UNASSESSED');
 const [confidence,setConfidence]=useState(''),[box,setBox]=useState<Box|null>(null),[candidates,setCandidates]=useState<Candidate[]>([]),[reason,setReason]=useState('');
 const [findings,setFindings]=useState<Finding[]>([]);
 const [pair,setPair]=useState<Observation[]>([]),[comparison,setComparison]=useState(''),[subject,setSubject]=useState('');
 const key=useRef(crypto.randomUUID());const item=run?.observations.find(o=>o.id===selected);
 const reviewRef=useRef(item?.reviews[0]);reviewRef.current=item?.reviews[0];const itemId=item?.id,reviewVersion=item?.reviews[0]?.version;
 useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:''))},[]);
 useEffect(()=>{if(token)void api.areas(token).then(setAreas).catch(e=>setError(e.message))},[token]);
 useEffect(()=>{if(!token||!area){setHistory([]);return}let active=true;const refresh=()=>void api.runs(area,token).then(h=>{if(active)setHistory(h)}).catch(e=>{if(active)setError(e.message)});
  refresh();const timer=window.setInterval(refresh,4000);return()=>{active=false;clearInterval(timer)};
 },[token,area]);
 useEffect(()=>{if(!token||!runId)return;let active=true;const refresh=()=>void api.run(runId,token).then(r=>{if(active){setRun(r);setSelected(old=>old||r.observations[0]?.id||'')}}).catch(e=>{if(active)setError(e.message)});
  refresh();const timer=window.setInterval(refresh,4000);return()=>{active=false;clearInterval(timer)};
 },[token,runId]);
 useEffect(()=>{if(!token||!area){setFindings([]);return}let active=true;const refresh=()=>void api.findings(area,token).then(f=>{if(active)setFindings(f)}).catch(e=>{if(active)setError(e.message)});
  refresh();const timer=window.setInterval(refresh,5000);return()=>{active=false;clearInterval(timer)};
 },[token,area,reviewVersion]);
 useEffect(()=>{const review=reviewRef.current;setStatus(review?.status||'UNCERTAIN');setCandidates(review?.candidates||[]);setBox(null);setReason('');setConfidence('');setReport('')},[itemId,reviewVersion]); // retain edits during polling
 async function action(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn()}catch(e){setError(e instanceof Error?e.message:'Request failed')}finally{setBusy(false)}}
 function chooseArea(id:string){setArea(id);setRun(undefined);setRunId('');setSelected('');setPair([]);setComparison('');key.current=crypto.randomUUID()}
 function open(id:string){setRun(undefined);setSelected('');setRunId(id)}
 function addArea(a:CoreArea){setAreas(old=>[a as Area,...old.filter(x=>x.id!==a.id)]);chooseArea(a.id)}
 function changed(){key.current=crypto.randomUUID()}
 async function search(){const r=await api.search({areaId:area,startDate:start,endDate:end,maxImages:25},token,key.current);changed();setNotice('Analysis submitted. Check observation history for progress.');open(r.runId)}
 async function upload(){if(!file)return;const r=await api.upload({areaId:area,capturedAt:new Date(captured).toISOString(),longitude:Number(lon),latitude:Number(lat),authorizedNoPeople:confirmed,authorizationBasis:basis,attribution},file,token,key.current);changed();setFile(undefined);setConfirmed(false);setNotice('Photograph submitted for review.');open(r.runId)}
 function addCandidate(){const c=confidence===''?null:Number(confidence);if(!box||box.width<=0||box.height<=0||(c!==null&&(!Number.isFinite(c)||c<0||c>1))){setError('Draw a box and use a confidence between 0 and 1.');return}
  setCandidates(old=>[...old,{type,priority,box,confidence:c}]);setStatus('CANDIDATE');setBox(null);setConfidence('');
 }
 async function save(){if(!item)return;await api.review(item.id,{status,candidates:status==='CANDIDATE'?candidates:[],expectedVersion:item.reviews[0]?.version||0,reason},token);
  const updated=await api.observation(item.id,token);setRun(old=>old?{...old,observations:old.observations.map(o=>o.id===updated.id?updated:o)}:old);setReason('');setNotice('Review saved.');
 }
 async function compare(){const c=await api.compare(pair[0].id,pair[1].id,token);setComparison(c.earlier+' → '+c.later+' · '+c.distanceMetres.toFixed(1)+' m · '+c.status+' · '+c.limitation)}
 return <main className="sanitation-page"><header><h1>Sanitation inspections</h1><p>Review dated imagery for visible waste candidates. Images cannot establish disease risk, chemical hazards or waste quantity.</p></header>
 {error&&<p role="alert" className="community-error">{error}</p>}{notice&&<p role="status">{notice}</p>}
 <section className="panel sanitation-form"><h2>1. Choose an area and source</h2><label>Authorized area<select value={area} onChange={e=>chooseArea(e.target.value)}><option value="">Choose area</option>{areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
 <details><summary>Create an area</summary><AoiSelector token={token} onSaved={addArea} drawing={drawing} onDrawing={setDrawing} points={points} onPoints={setPoints}/>
 {drawing&&<SanitationMap items={[]} drawing points={points} onPoint={p=>setPoints(old=>[...old,p])} onSelect={()=>{}}/>}</details>
 <label>From<input type="date" value={start} onChange={e=>{setStart(e.target.value);changed()}}/></label><label>To<input type="date" value={end} onChange={e=>{setEnd(e.target.value);changed()}}/></label>
 <button disabled={!token||!area||busy||end<start} onClick={()=>void action(search)}>Search licensed Mapillary imagery</button>
 <details><summary>Grant reviewer access</summary><label>Reviewer subject<input value={subject} onChange={e=>setSubject(e.target.value)}/></label><button disabled={!area||!subject||busy} onClick={()=>void action(async()=>{await api.grant(area,subject,token);setSubject('')})}>Grant access</button></details></section>
 <section className="panel sanitation-form"><h2>Or submit an authorized photograph</h2><label>Capture time<input type="datetime-local" value={captured} onChange={e=>{setCaptured(e.target.value);changed()}}/></label>
 <label>Longitude<input type="number" step="any" value={lon} onChange={e=>{setLon(e.target.value);changed()}}/></label><label>Latitude<input type="number" step="any" value={lat} onChange={e=>{setLat(e.target.value);changed()}}/></label>
 <label>Authorization basis<input value={basis} onChange={e=>{setBasis(e.target.value);changed()}}/></label><label>Attribution and license<input value={attribution} onChange={e=>{setAttribution(e.target.value);changed()}}/></label>
 <label>JPEG or PNG<input type="file" accept="image/jpeg,image/png" onChange={e=>{setFile(e.target.files?.[0]);setConfirmed(false);changed()}}/></label>
 <label><input type="checkbox" checked={confirmed} onChange={e=>{setConfirmed(e.target.checked);changed()}}/> I have permission and checked that no identifiable people are visible.</label>
 <button disabled={!area||!file||!captured||!lon||!lat||!basis||!attribution||!confirmed||busy} onClick={()=>void action(upload)}>Submit for review</button></section>
 <section className="panel sanitation-form"><h2>Observation history</h2><label>Analysis<select value={runId} onChange={e=>open(e.target.value)}><option value="">Choose analysis</option>{history.map(h=><option key={h.runId} value={h.runId}>{h.createdAt.slice(0,10)} · {readable(h.sourceMode)} · {readable(h.state)}</option>)}</select></label>
 {history.find(h=>h.runId===runId)&&<p role="status">Analysis · {readable(history.find(h=>h.runId===runId)!.state)}</p>}
 <SanitationMap area={areas.find(a=>a.id===area)} items={run?.observations||[]} selected={selected} onSelect={setSelected}/><p>Points indicate camera positions.</p>
 <label>Observation<select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Choose observation</option>{run?.observations.map(o=><option key={o.id} value={o.id}>{o.capturedAt} · {o.sourceId}</option>)}</select></label></section>
 <section className="panel sanitation-form"><h2>Reviewed findings</h2><p>Priorities are assigned by reviewers and refer to visible candidates.</p>
 {findings.length===0&&<p>No current reviewed candidates.</p>}{findings.map(f=><div key={f.observationId}><p>{f.capturedAt} · {f.candidates.map(c=>c.type+' ('+c.priority+')').join(', ')} · {f.reason}</p>
 <button onClick={()=>{setRun(undefined);setRunId(f.runId);setSelected(f.observationId)}}>Inspect finding evidence</button></div>)}</section>
 {item&&<section className="panel sanitation-form"><h2>Human-assisted review</h2><EvidenceImage item={item} token={token} box={box} boxes={candidates.map(c=>c.box)} onBox={setBox}/>
 <p>{item.details.attribution} · {item.details.license} · {item.capturedAt}</p>{item.details.source_url&&<a href={item.details.source_url} target="_blank" rel="noreferrer">Source image</a>}
 <p>Photo check: {readable(item.details.quality.status)}</p><details><summary>Technical image details</summary><p>{item.details.model.id} · {item.details.quality.reasons.join(', ')}</p></details><BoxFields key={item.id} onChange={setBox}/>
 {item.reportId&&<button onClick={()=>void action(async()=>{const blob=await api.image(item.id,item.reportId!,token);setReport(await blob.text())})}>Inspect analysis evidence</button>}
 {report&&<><pre className="sanitation-report">{report}</pre>
 <button onClick={()=>{const url=URL.createObjectURL(new Blob([report],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='sanitation-evidence.json';a.click();URL.revokeObjectURL(url)}}>Download evidence</button></>}
 {item.duplicateAlerts.length>0&&<><p role="status">Possible duplicate photographs need review.</p><details><summary>Similarity details</summary>{item.duplicateAlerts.map(d=><p key={d.observationId}>{d.exact?'Exact copy':d.phashDistance+' pHash distance'} · {d.cosineSimilarity?.toFixed(3)||'no embedding'}</p>)}</details></>}
 <SuggestionPanel analysis={item.details.candidate_analysis} domain="sanitation" onAdd={c=>{if(candidates.length<20){setCandidates(v=>[...v,{type:c.type as Candidate['type'],box:c.box,priority:'UNASSESSED',confidence:null}]);setStatus('CANDIDATE')}}}/>
 <label>Candidate type<select value={type} onChange={e=>setType(e.target.value as Candidate['type'])}><option value="WASTE_ACCUMULATION">Waste accumulation</option><option value="OVERFLOWING_BIN">Overflowing bin</option></select></label>
 <label>Reviewer priority<select value={priority} onChange={e=>setPriority(e.target.value as Candidate['priority'])}><option>UNASSESSED</option><option>LOW</option><option>MEDIUM</option><option>HIGH</option></select></label>
 <label>Reviewer confidence (0–1, optional)<input type="number" min="0" max="1" step=".1" value={confidence} onChange={e=>setConfidence(e.target.value)}/></label>
 <button disabled={!box||candidates.length>=20} onClick={addCandidate}>Add drawn candidate</button>
 <ul>{candidates.map((c,i)=><li key={i}>{readable(c.type)} · {readable(c.priority)} <button onClick={()=>setCandidates(old=>old.filter((_,j)=>i!==j))}>Remove</button></li>)}</ul>
 <label>Disposition<select value={status} onChange={e=>setStatus(e.target.value)}><option value="UNCERTAIN">Not enough evidence</option><option value="UNUSABLE">Image unusable</option><option value="NO_VISIBLE_WASTE">No visible waste</option><option value="CANDIDATE">Visible candidate</option></select></label>
 <label>Review reason<input value={reason} onChange={e=>setReason(e.target.value)}/></label>
 <button disabled={busy||!reason||(status==='CANDIDATE'&&!candidates.length)} onClick={()=>void action(save)}>Save review</button>
 {item.reviews.map(r=><p key={r.version}>Review {r.version} · {readable(r.status)} · {r.reason}</p>)}
 <button disabled={pair.some(o=>o.id===item.id)||pair.length>=2} onClick={()=>{setPair(old=>[...old,item]);setComparison('')}}>Add to historical comparison</button></section>}
 {pair.length>0&&<section className="panel sanitation-form"><h2>Historical comparison</h2><p>Confirm comparable viewpoints and visibility before interpreting differences.</p>
 <div className="sanitation-pair">{pair.map(o=><div key={o.id}><p>{o.capturedAt}</p><EvidenceImage item={o} token={token}/></div>)}</div>
 <button disabled={pair.length!==2||busy} onClick={()=>void action(compare)}>Check comparison context</button><button onClick={()=>{setPair([]);setComparison('')}}>Clear</button><p>{comparison}</p></section>}
 </main>;
}
