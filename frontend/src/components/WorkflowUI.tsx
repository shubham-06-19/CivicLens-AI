import {useEffect,useRef,useState,type ReactNode} from 'react';
import type {Job} from '../types/api';

export function AnalysisGuide({title,children,onSubmit,canSubmit,busy=false}:{
  title:string;children:ReactNode;onSubmit:()=>void;canSubmit:boolean;busy?:boolean
}) {
  return <form className="workflow-form" onSubmit={e=>{e.preventDefault();if(canSubmit&&!busy)onSubmit();}}>
    <h2>{title}</h2>{children}<button className="button-primary" disabled={!canSubmit||busy}>{busy?'Submitting…':'Start analysis'}</button>
  </form>;
}
export function DateChoice({label,value,onChange,min,max,disabled=false}:{
  label:string;value:string;onChange:(value:string)=>void;min?:string;max?:string;disabled?:boolean
}) {
  return <label>{label}<input type="date" value={value} min={min} max={max} disabled={disabled} onChange={e=>onChange(e.target.value)}/></label>;
}
export function AdvancedSettings({children}:{children:ReactNode}) {
  return <details className="advanced-settings"><summary>Advanced settings</summary>{children}</details>;
}
export function JobProgress({job,onCancel}:{job:Job;onCancel?:()=>void}) {
  const terminal=['SUCCEEDED','FAILED','CANCELLED'].includes(job.state);
  const labels:Record<Job['state'],string>={QUEUED:'Waiting to start',RUNNING:'Analysis in progress',RETRY_WAIT:'Waiting to retry',
    SUCCEEDED:'Analysis complete',FAILED:'Analysis failed',CANCEL_REQUESTED:'Cancellation requested',CANCELLED:'Cancelled'};
  return <section className="panel" aria-live="polite"><h2>{labels[job.state]}</h2>
    {!terminal&&<progress aria-label="Analysis progress" value={job.progress} max={100}/>}
    {job.error&&<p role="alert">{job.error.detail||job.error.title}</p>}
    {!terminal&&onCancel&&<button type="button" onClick={onCancel}>Cancel analysis</button>}</section>;
}
export function FindingSummary({title,status,observedAt,coverage,children}:{
  title:string;status:'reviewed'|'exploratory'|'suggested'|'insufficient';observedAt?:string;coverage?:number;children?:ReactNode
}) {
  const labels={reviewed:'Reviewed',exploratory:'Exploratory result',suggested:'Suggested for review',insufficient:'Not enough data'};
  return <section className="panel finding-summary"><span className={`status-label status-${status}`}>{labels[status]}</span>
    <h2>{title}</h2>{observedAt&&<p>Observed {observedAt}</p>}
    {coverage!==undefined&&Number.isFinite(coverage)&&<p>{(coverage*100).toFixed(1)}% valid coverage</p>}{children}</section>;
}
export function EvidenceStatus({children}:{children:ReactNode}) {
  return <details className="evidence-details"><summary>Sources and evidence</summary>{children}</details>;
}
export function CompareView({earlier,later,children}:{earlier:string;later:string;children:ReactNode}) {
  return <section className="panel"><h2>Compare observations</h2><p>{earlier} → {later}</p>{children}</section>;
}
export function PhotoInput({file,onFile,maxBytes=10*1024*1024}:{file?:File;onFile:(file?:File)=>void;maxBytes?:number}) {
  const [error,setError]=useState('');
  return <div><label>Authorized JPEG or PNG<input type="file" accept="image/jpeg,image/png" onChange={e=>{
    const next=e.target.files?.[0];setError('');
    if(next&&(!['image/jpeg','image/png'].includes(next.type)||next.size>maxBytes)) {
      setError('Choose a JPEG or PNG within the allowed size.');e.target.value='';onFile(undefined);return;
    }
    onFile(next);
  }}/></label>{file&&<small>Selected: {file.name}</small>}{error&&<p role="alert">{error}</p>}</div>;
}
export function ConfirmDialog({open,title,onConfirm,onClose,children}:{
  open:boolean;title:string;onConfirm:()=>void;onClose:()=>void;children:ReactNode
}) {
  const ref=useRef<HTMLDialogElement>(null);
  useEffect(()=>{const dialog=ref.current;if(!dialog)return;
    if(open&&!dialog.open)dialog.showModal();else if(!open&&dialog.open)dialog.close();
    return()=>{if(dialog.open)dialog.close();};
  },[open]);
  return <dialog ref={ref} className="confirm-dialog" aria-label={title} onCancel={onClose}>
    <h2>{title}</h2>{children}<div className="button-row"><button type="button" onClick={onClose}>Cancel</button>
      <button type="button" className="button-primary" onClick={onConfirm}>Confirm</button></div>
  </dialog>;
}
export function ReportAction({onDownload,available}:{onDownload:()=>void;available:boolean}) {
  return <button type="button" disabled={!available} onClick={onDownload}>Download report</button>;
}
