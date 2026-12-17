import {readable} from './reviewLabels';
import {SuggestionPanel} from './ReviewTools';
import {useCallback,useEffect,useRef,useState} from 'react';
import {auth} from '../../services/auth';
import {AoiSelector} from '../../components/AoiSelector';
import {CivicMap} from '../../maps/CivicMap';
import type {Area} from '../../types/api';
import {nutritionApi,type Institution,type Observation,type Similar} from './nutritionApi';
import './nutrition.css';

const split=(s:string)=>s.split(',').map(x=>x.trim()).filter(Boolean);
export function NutritionDashboard(){
 const [token,setToken]=useState<string>(),[institutions,setInstitutions]=useState<Institution[]>([]),[institution,setInstitution]=useState('');
 const [institutionOpen,setInstitutionOpen]=useState(false),[focused,setFocused]=useState<Observation>(),[report,setReport]=useState('');
 const [area,setArea]=useState<Area>(),[drawing,setDrawing]=useState(false),[points,setPoints]=useState<number[][]>([]),[name,setName]=useState('');
 const [date,setDate]=useState(new Date().toISOString().slice(0,10)),[menu,setMenu]=useState(''),[basis,setBasis]=useState(''),[attribution,setAttribution]=useState('');
 const [file,setFile]=useState<File>(),[confirmed,setConfirmed]=useState(false),[observations,setObservations]=useState<Observation[]>([]);
 const [selected,setSelected]=useState<string>(),[similar,setSimilar]=useState<Similar[]>([]),[preview,setPreview]=useState(''),[visible,setVisible]=useState('');
 const [disposition,setDisposition]=useState('CORRECT'),[reason,setReason]=useState(''),[subject,setSubject]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 const [notice,setNotice]=useState('');
 const submissionKey=useRef(crypto.randomUUID());
 useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:undefined))},[]);
 useEffect(()=>{if(token)void nutritionApi.institutions(token).then(setInstitutions).catch(e=>setError(String(e.message)))},[token]);
 const refresh=useCallback(async()=>{if(token&&institution)setObservations(await nutritionApi.observations(institution,token))},[token,institution]);
 useEffect(()=>{if(!institution){setObservations([]);return}void refresh().catch(e=>setError(e.message));const timer=window.setInterval(()=>void refresh().catch(e=>setError(e.message)),5000);return()=>window.clearInterval(timer)},[institution,refresh]);
 const inHistory=observations.some(o=>o.id===selected);
 const current=observations.find(o=>o.id===selected)||(focused?.id===selected?focused:undefined);
 useEffect(()=>{setFocused(undefined);if(!token||!selected||inHistory)return;let alive=true;
  void nutritionApi.observation(selected,token).then(o=>{if(alive)setFocused(o)}).catch(e=>{if(alive)setError(e.message)});
  return()=>{alive=false};
 },[token,selected,inHistory]);
 const imageId=current?.imageId, state=current?.state;
 useEffect(()=>{setPreview('');setSimilar([]);setReport('');if(!token||!selected||!imageId)return;let alive=true,url='';
  void nutritionApi.artifact(selected,imageId,token).then(b=>{url=URL.createObjectURL(b);if(alive)setPreview(url);else URL.revokeObjectURL(url)}).catch(e=>{if(alive)setError(e.message)});
  if(state==='SUCCEEDED')void nutritionApi.similar(selected,token).then(s=>{if(alive)setSimilar(s)}).catch(()=>{});
  return()=>{alive=false;if(url)URL.revokeObjectURL(url)};
 },[token,selected,imageId,state]);
 async function action(fn:()=>Promise<void>){setError('');setBusy(true);try{await fn()}catch(e){setError(e instanceof Error?e.message:'Request failed')}finally{setBusy(false)}}
 function changed(){submissionKey.current=crypto.randomUUID()}
 return <main className="nutrition-page"><header><h1>School meals</h1><p>Review authorized food-only evidence against declared menus. Images cannot establish consumption, safety or nutritional sufficiency.</p></header>
 {error&&<p role="alert" className="community-error">{error}</p>}{notice&&<p role="status">{notice}</p>}
 <section className="panel nutrition-form"><h2>1. Choose a school</h2><label>Institution<select value={institution} onChange={e=>{setInstitution(e.target.value);setSelected(undefined);changed()}}><option value="">Select institution</option>{institutions.map(i=><option key={i.id} value={i.id}>{i.name}</option>)}</select></label>
 <details onToggle={e=>setInstitutionOpen(e.currentTarget.open)}><summary>Register institution</summary><p>Save an area to associate with this institution.</p><AoiSelector token={token} onSaved={setArea} drawing={drawing} onDrawing={setDrawing} points={points} onPoints={setPoints}/>{institutionOpen&&<CivicMap drawing={drawing} points={points} layers={{}} onPoint={p=>setPoints(old=>[...old,p])}/>}{area&&<small>{area.name}</small>}
 <label>Institution name<input value={name} onChange={e=>setName(e.target.value)}/></label><button disabled={!token||!area||!name||busy} onClick={()=>void action(async()=>{const i=await nutritionApi.createInstitution(area!.id,name,token!);setInstitutions(old=>[...old,i]);setInstitution(i.id)})}>Register</button></details>
 <details><summary>Grant reviewer access</summary><label>Reviewer subject<input value={subject} onChange={e=>setSubject(e.target.value)}/></label><button disabled={!token||!institution||!subject||busy} onClick={()=>void action(async()=>{await nutritionApi.grant(institution,subject,token!);setSubject('')})}>Grant access</button></details></section>
 <section className="panel nutrition-form"><h2>2. Submit a meal photograph</h2><label>Service date<input type="date" value={date} max={new Date().toISOString().slice(0,10)} onChange={e=>{setDate(e.target.value);changed()}}/></label>
 <label>Declared menu items, separated by commas<input value={menu} onChange={e=>{setMenu(e.target.value);changed()}}/></label>
 <label>Authorization basis<input value={basis} onChange={e=>{setBasis(e.target.value);changed()}}/></label><label>Image attribution and license<input value={attribution} onChange={e=>{setAttribution(e.target.value);changed()}}/></label>
 <label>Food-only JPEG or PNG<input type="file" accept="image/jpeg,image/png" onChange={e=>{setFile(e.target.files?.[0]);setConfirmed(false);changed()}}/></label>
 <label className="nutrition-check"><input type="checkbox" checked={confirmed} onChange={e=>{setConfirmed(e.target.checked);changed()}}/> I have checked that the image contains only food and have authorization to submit it.</label>
 <button disabled={!token||!institution||!file||!confirmed||!basis||!attribution||!menu||busy} onClick={()=>void action(async()=>{await nutritionApi.submit({institutionId:institution,serviceDate:date,declaredMenu:split(menu),authorizationBasis:basis,attribution,foodOnlyConfirmed:confirmed},file!,token!,submissionKey.current);changed();setFile(undefined);setConfirmed(false);setNotice('Photograph submitted for review.');await refresh()})}>Submit for review</button></section>
 <section className="panel nutrition-form"><h2>Observation history</h2>{observations.length===0&&<p>No observations for this institution.</p>}<div className="nutrition-history">{observations.map(o=><button key={o.id} onClick={()=>{setSelected(o.id);const r=o.reviews[0];setVisible(r?.visibleItems.join(', ')||'');setDisposition(r?.disposition||'CORRECT');setReason('')}} aria-pressed={selected===o.id}>{o.serviceDate} · {readable(o.state)}{o.duplicateAlerts.length?' · Duplicate review alert':''}</button>)}</div></section>
 {current&&<section className="panel nutrition-form"><h2>Evidence inspection</h2>{preview&&<img className="nutrition-preview" src={preview} alt="Authorized meal evidence"/>}<p>{current.attribution}</p><p>Menu version {current.menuVersion} · {current.declaredMenu.join(', ')}</p>
 <p>Photo check: {current.analysis?.quality.status?readable(current.analysis.quality.status):'Waiting for analysis'} {current.analysis?.quality.reasons.join(', ')}</p><p>Food recognition requires human review. Confidence is unavailable.</p>
 <details><summary>Technical image details</summary><p>Similarity processing: {current.analysis?.embedding_model.status||'Pending'} · {current.analysis?.embedding_model.id}</p></details>
 {current.artifacts.filter(a=>a.mediaType==='application/json').map(a=><button key={a.id} onClick={()=>void action(async()=>{const blob=await nutritionApi.artifact(current.id,a.id,token!);setReport(await blob.text())})}>Inspect {a.name}</button>)}
 {report&&<><pre className="nutrition-report">{report}</pre>
 <button onClick={()=>{const url=URL.createObjectURL(new Blob([report],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='meal-evidence.json';a.click();URL.revokeObjectURL(url)}}>Download evidence</button></>}
 {current.duplicateAlerts.map(a=><p key={a.observationId}>Similarity alert · {a.exact?'Exact image':`pHash distance ${a.phashDistance}`} · <button onClick={()=>setSelected(a.observationId)}>Inspect related observation</button></p>)}
 {similar.length>0&&<div><h3>Similar observations</h3>{similar.map(s=><button key={s.observationId} onClick={()=>setSelected(s.observationId)}>Inspect · {s.cosineSimilarity===null?`pHash ${s.phashDistance}`:s.cosineSimilarity.toFixed(3)}</button>)}</div>}
 {current.reviews.map((r,i)=><p key={i}>Reviewed · {readable(r.disposition)} · {r.visibleItems.join(', ')} · {r.reason} · {r.createdAt}<br/>Menu comparison · {r.comparison?.status?readable(r.comparison.status):'Not available'} · Matched: {r.comparison?.matched?.join(', ')||'None recorded'} · Not observed: {r.comparison?.notObserved?.join(', ')||'None recorded'}</p>)}
 {current.state==='SUCCEEDED'&&<><SuggestionPanel analysis={current.analysis?.candidate_analysis} domain="nutrition" onAdd={c=>setVisible(v=>[...new Set([...split(v),readable(c.type)])].join(', '))}/><h3>Record human review</h3><label>Disposition<select value={disposition} onChange={e=>setDisposition(e.target.value)}><option>CONFIRM</option><option>CORRECT</option><option>DEFER</option></select></label><label>Visible items, separated by commas<input value={visible} onChange={e=>setVisible(e.target.value)}/></label><label>Reason<input value={reason} onChange={e=>setReason(e.target.value)}/></label><button disabled={!token||!reason||busy} onClick={()=>void action(async()=>{await nutritionApi.review(current.id,{disposition,visibleItems:split(visible),reason},token!);await refresh();if(!inHistory)setFocused(await nutritionApi.observation(current.id,token!));setReason('');setNotice('Human review saved.')})}>Save review</button></>}
 </section>}</main>;
}
