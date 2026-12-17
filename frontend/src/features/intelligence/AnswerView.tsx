import {useState} from 'react';
import {authorizedContent,domains,labelFor,saveFile,type Answer,type Area,type Citation,type Domain} from './intelligenceClient';

function dateLabel(value?:string) { return value ? value.slice(0,10) : 'Date unavailable'; }
function statusLabel(value:string) {
  return ({exploratory:'Exploratory',validated:'Validated',rejected:'Rejected'} as Record<string,string>)[value.toLowerCase()] || value;
}

export function AnswerView({answer,areas,token,onFollowUp}:{answer:Answer;areas:Area[];token:string;onFollowUp:(text:string)=>void}) {
  const [preview,setPreview]=useState<string>(),[error,setError]=useState(''),[loading,setLoading]=useState(false);
  const areaName=(id?:string)=>areas.find(a=>a.id===id)?.name || 'Authorized area';
  async function file(path:string,name:string,show=false) {
    setLoading(true);setError('');
    try {
      const blob=await authorizedContent(path,token);
      if(show) setPreview(await blob.text()); else saveFile(blob,name);
    } catch(e) {setError(e instanceof Error?e.message:'File unavailable.');}
    finally {setLoading(false);}
  }
  const groups=new Map<string,Citation[]>();
  for(const c of answer.citations) groups.set(c.domain,[...(groups.get(c.domain)||[]),c]);
  const report='/api/v1/intelligence/queries/'+encodeURIComponent(answer.id)+'/report';
  return <section className="intelligence-answer" aria-label="Evidence summary">
    <div className="intelligence-answer-heading"><div><p className="intelligence-kicker">Evidence summary</p>
      <h2>{answer.question || 'Your answer'}</h2></div>
      <span className="intelligence-mode">{answer.mode==='DETERMINISTIC'?'Deterministic summary':
        answer.mode==='LOCAL_MODEL_ORDERED'?'Local model ordering':'Processing mode: '+answer.mode}</span>
    </div>
    <p className="intelligence-muted">{answer.mode==='DETERMINISTIC'
      ? 'This summary uses stored findings directly. The local model was not used to order this answer.'
      : answer.mode==='LOCAL_MODEL_ORDERED'?'The local model ordered verified claims from stored findings.':''}</p>
    {answer.abstained&&<p className="intelligence-notice" role="status">Not enough evidence to answer this question. Try a supported topic, date or area.</p>}
    {answer.claims?.length ? <div className="intelligence-claims">
      <h3>What the observations say</h3>
      {answer.claims.map((claim,i)=>{
        const index=answer.citations.findIndex(c=>c.findingId===claim.findingId);
        return <p key={i}>{claim.text} {index>=0&&<a href={'#source-'+answer.id+'-'+index} aria-label={'Go to source '+(index+1)}>[{index+1}]</a>}</p>;
      })}
    </div>:<p className="intelligence-answer-text">{answer.answer}</p>}
    <h3>Limits and uncertainty</h3>
    {answer.limitations.length?<ul className="intelligence-limits">{answer.limitations.map((l,i)=><li key={i}>{l}</li>)}</ul>:
      <p>Review the source details for observation limitations.</p>}
    <h3>Sources by topic</h3>
    {!groups.size&&<p>No matching sources were returned.</p>}
    {[...groups].map(([domain,items])=><section key={domain} className="intelligence-source-group">
      <h4>{labelFor(domain)}</h4>
      {items.map(c=>{
        const index=answer.citations.indexOf(c);
        return <article key={c.findingId} id={'source-'+answer.id+'-'+index} className="intelligence-source">
          <strong>Source {index+1} · {areaName(c.areaId)}</strong>
          <p>{statusLabel(c.status)} · {(c.coverage*100).toFixed(2)}% observed coverage</p>
          <p className="intelligence-muted">Finding status does not establish human review. Check the recorded review in the topic workspace.</p>
          {domains.includes(c.domain as Domain)&&<a href={'/'+c.domain}>Open {labelFor(c.domain)} workspace</a>}
          <p className="intelligence-muted">Method {c.algorithm} {c.version}</p>
          {c.sources.map(s=><div className="intelligence-source-detail" key={s.evidenceId}>
            <span>{s.sourceId || 'Observation'} · {dateLabel(s.observedAt)}</span>
            {s.license&&<small>{s.license}{s.attribution?' · '+s.attribution:''}</small>}
            <div className="intelligence-actions">
              <button type="button" disabled={loading} onClick={()=>void file('/api/v1/evidence/'+encodeURIComponent(s.evidenceId),'evidence.json',true)}>Inspect evidence</button>
              {s.artifactId&&<button type="button" disabled={loading} onClick={()=>void file('/api/v1/artifacts/'+encodeURIComponent(s.artifactId!)+'/content','artifact-'+s.artifactId)}>Download artifact</button>}
            </div>
          </div>)}
          <div className="intelligence-actions"><button type="button" disabled={loading} onClick={()=>void file('/api/v1/findings/'+encodeURIComponent(c.findingId),'finding-'+c.findingId+'.json')}>Download finding</button></div>
          {c.uncertainty!=null&&<details><summary>Technical uncertainty details</summary><pre>{JSON.stringify(c.uncertainty,null,2)}</pre></details>}
        </article>;
      })}
    </section>)}
    <div className="intelligence-actions">
      <button type="button" disabled={loading} onClick={()=>void file(report,'civiclens-'+answer.id+'.txt',true)}>Preview report</button>
      <button type="button" disabled={loading} onClick={()=>void file(report,'civiclens-'+answer.id+'.txt')}>Download report</button>
      <button type="button" onClick={()=>onFollowUp('')}>Ask a follow-up</button>
    </div>
    {loading&&<p role="status">Loading authorized file…</p>}
    {error&&<p role="alert" className="intelligence-error">{error}</p>}
    {preview!==undefined&&<section className="intelligence-preview" aria-label="Authorized file preview">
      <div className="intelligence-actions"><h3>File preview</h3><button type="button" onClick={()=>setPreview(undefined)}>Close preview</button></div>
      <pre>{preview}</pre>
    </section>}
  </section>;
}
