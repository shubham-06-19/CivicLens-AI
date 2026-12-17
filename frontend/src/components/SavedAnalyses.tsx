import {useEffect,useState} from 'react';
import {api} from '../services/api';
import type {Domain} from '../types/api';

type SavedRun={jobId:string;findingId:string;createdAt:string};

/** Lists authorized persisted runs for the selected area without starting processing. */
export function SavedAnalyses({areaId,token,domain,onOpen}:{areaId?:string;token?:string;domain:Domain;onOpen:(jobId:string,findingId:string)=>void}){
  const [runs,setRuns]=useState<SavedRun[]>([]),[selected,setSelected]=useState(''),[error,setError]=useState('');
  useEffect(()=>{
    let active=true;setRuns([]);setSelected('');setError('');
    if(!areaId||!token)return;
    void api.areaFindings(areaId,token).then(async collection=>{
      const ids=collection.features.filter(f=>f.properties?.domain===domain&&typeof f.id==='string').map(f=>String(f.id));
      const findings=await Promise.all(ids.map(id=>api.finding(id,token) as Promise<{id:string;jobId?:string;createdAt?:string}>));
      const unique=new Map<string,SavedRun>();
      for(const f of findings)if(f.jobId&&!unique.has(f.jobId))unique.set(f.jobId,{jobId:f.jobId,findingId:f.id,createdAt:f.createdAt||''});
      if(active)setRuns([...unique.values()].sort((a,b)=>b.createdAt.localeCompare(a.createdAt)));
    }).catch(()=>{if(active)setError('Saved analyses could not be loaded.');});
    return()=>{active=false;};
  },[areaId,token,domain]);
  if(!areaId||!token)return null;
  return <div className="saved-analyses">
    {runs.length>0&&<label>Saved analyses<select value={selected} onChange={e=>{
      setSelected(e.target.value);const run=runs.find(r=>r.jobId===e.target.value);if(run)onOpen(run.jobId,run.findingId);
    }}><option value="">Choose a saved run</option>{runs.map(r=><option key={r.jobId} value={r.jobId}>Run saved {r.createdAt?new Date(r.createdAt).toLocaleDateString():'date unavailable'} · {r.jobId.slice(0,8)}</option>)}</select></label>}
    {error&&<p role="status">{error}</p>}
  </div>;
}
