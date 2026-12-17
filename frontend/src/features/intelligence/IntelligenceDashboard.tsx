import {useEffect,useRef,useState,type FormEvent} from 'react';
import {auth} from '../../services/auth';
import {AnswerView} from './AnswerView';
import {domains,domainLabels,intelligenceRequest,IntelligenceError,validAnswer,type Answer,type Area,type Domain,type History} from './intelligenceClient';
import './IntelligenceDashboard.css';

const suggestions:Array<{text:string;domains:Domain[]}> = [
  {text:'What civic issues need attention in this area?',domains:[...domains]},
  {text:'How has the observed water area changed?',domains:['water']},
  {text:'Where are the reviewed road damage observations?',domains:['roads']},
  {text:'Which school meal observations differ from their declared menus?',domains:['nutrition']},
  {text:'What sanitation observations need inspection?',domains:['sanitation']},
  {text:'What environmental changes have been detected?',domains:['water','flood','heat','atmosphere','development']}
];
const message=(error:unknown)=>error instanceof Error?error.message:'The request could not be completed.';

export function IntelligenceDashboard() {
  const [token,setToken]=useState<string>(),[areas,setAreas]=useState<Area[]>([]),[area,setArea]=useState('');
  const [additional,setAdditional]=useState<string[]>([]),[selected,setSelected]=useState<Domain[]>([]);
  const [from,setFrom]=useState(''),[to,setTo]=useState(''),[question,setQuestion]=useState('');
  const [answer,setAnswer]=useState<Answer>(),[history,setHistory]=useState<History[]>([]);
  const [error,setError]=useState(''),[historyError,setHistoryError]=useState('');
  const [loadingAreas,setLoadingAreas]=useState(true),[busy,setBusy]=useState(false),[slow,setSlow]=useState(false);
  const input=useRef<HTMLTextAreaElement>(null), scope=useRef('');
  scope.current=token&&area?token+':'+area:'';

  useEffect(()=>{
    let active=true;
    void (auth?.getUser() ?? Promise.resolve(null)).then(u=>{
      if(active) {setToken(u&&!u.expired?u.access_token:undefined);setLoadingAreas(false);}
    }).catch(()=>{if(active){setLoadingAreas(false);setError('Sign-in could not be checked. Please sign in again.');}});
    return()=>{active=false;};
  },[]);
  useEffect(()=>{
    if(!token) {setAreas([]);setArea('');return;}
    let active=true;setLoadingAreas(true);
    void intelligenceRequest<Area[]>('/areas',token).then(rows=>{
      if(!Array.isArray(rows)||rows.some(a=>!a||typeof a.id!=='string'||typeof a.name!=='string'))
        throw new IntelligenceError('invalid','The area list could not be read.');
      if(active) {setAreas(rows);setArea(rows[0]?.id||'');}
    }).catch(e=>{if(active){setAreas([]);setArea('');setError(message(e));}})
      .finally(()=>{if(active)setLoadingAreas(false);});
    return()=>{active=false;};
  },[token]);
  useEffect(()=>{
    setAnswer(undefined);setHistory([]);setHistoryError('');setAdditional([]);
    if(!token||!area)return;
    let active=true;
    void intelligenceRequest<History[]>('/queries?areaId='+encodeURIComponent(area),token)
      .then(rows=>{if(active&&Array.isArray(rows))setHistory(rows);})
      .catch(e=>{if(active)setHistoryError(message(e));});
    return()=>{active=false;};
  },[token,area]);
  useEffect(()=>{
    if(!busy){setSlow(false);return;}
    const timer=window.setTimeout(()=>setSlow(true),8000);
    return()=>window.clearTimeout(timer);
  },[busy]);

  async function submit(e:FormEvent) {
    e.preventDefault();
    if(!token||!area||!question.trim()||busy)return;
    setError('');
    if(from&&to&&from>to){setError('The end date must be on or after the start date.');return;}
    if((from||to)&&/\b\d{4}-\d{2}-\d{2}\b/.test(question)){
      setError('Use dates in the question or the date filters, then try again.');return;
    }
    const current=scope.current;
    setBusy(true);setAnswer(undefined);
    try {
      const result=await intelligenceRequest<unknown>('/queries',token,{
        areaId:area,additionalAreaIds:additional.filter(id=>id!==area),question:question.trim(),
        ...(selected.length?{domains:selected}:{}),...(from?{from}:{}),...(to?{to}:{})
      });
      if(!validAnswer(result))throw new IntelligenceError('invalid','The answer could not be verified. Please try again.');
      if(scope.current!==current)return;
      setAnswer(result);setQuestion('');
      void intelligenceRequest<History[]>('/queries?areaId='+encodeURIComponent(area),token)
        .then(rows=>{if(scope.current===current&&Array.isArray(rows))setHistory(rows);})
        .catch(e=>{if(scope.current===current)setHistoryError(message(e));});
    } catch(e) {if(scope.current===current)setError(message(e));}
    finally {setBusy(false);}
  }
  async function open(id:string) {
    if(!token||busy)return;
    const current=scope.current;setError('');setBusy(true);
    try {
      const result=await intelligenceRequest<unknown>('/queries/'+encodeURIComponent(id),token);
      if(!validAnswer(result))throw new IntelligenceError('invalid','The saved answer could not be read.');
      if(scope.current===current)setAnswer(result);
    } catch(e){if(scope.current===current)setError(message(e));}
    finally{setBusy(false);}
  }
  function followUp(text='') {setQuestion(text);input.current?.focus();}
  return <div className="intelligence-page">
    <header className="intelligence-header"><div><p className="intelligence-kicker">CivicLens assistant</p>
      <h1>Ask CivicLens</h1><p>Explore dated civic observations and inspect the evidence behind each answer.</p></div>
    </header>
    <div className="intelligence-layout">
      <div className="intelligence-main">
        <section className="intelligence-compose" aria-label="Ask a question">
          <form onSubmit={e=>void submit(e)}>
            <label htmlFor="intelligence-area">Current area</label>
            <select id="intelligence-area" value={area} disabled={busy||!token||loadingAreas} onChange={e=>setArea(e.target.value)}>
              {!areas.length&&<option value="">{loadingAreas?'Loading areas…':'No authorized areas available'}</option>}
              {areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
            {!token&&!loadingAreas&&<p role="status">Sign in to access authorized observations.</p>}
            {token&&!loadingAreas&&!areas.length&&<p role="status">No saved areas are available. Create an area in Explore first.</p>}
            <details className="intelligence-filters"><summary>Areas, topics and dates</summary>
              <fieldset><legend>Additional areas (up to three)</legend>
                {areas.filter(a=>a.id!==area).map(a=><label key={a.id}><input type="checkbox" checked={additional.includes(a.id)}
                  disabled={busy||(!additional.includes(a.id)&&additional.length>=3)}
                  onChange={e=>setAdditional(old=>e.target.checked?[...old,a.id]:old.filter(id=>id!==a.id))}/> {a.name}</label>)}
              </fieldset>
              <fieldset><legend>Topics (leave clear to infer from question)</legend>
                <div className="intelligence-topics">{domains.map(d=><label key={d}><input type="checkbox" checked={selected.includes(d)}
                  disabled={busy} onChange={e=>setSelected(old=>e.target.checked?[...old,d]:old.filter(v=>v!==d))}/> {domainLabels[d]}</label>)}</div>
                <small>Selected topics must agree with the question.</small>
              </fieldset>
              <div className="intelligence-dates"><label>From<input type="date" value={from} disabled={busy} onChange={e=>setFrom(e.target.value)}/></label>
                <label>To<input type="date" value={to} disabled={busy} min={from||undefined} onChange={e=>setTo(e.target.value)}/></label></div>
              <small>Optional. Use these dates or dates in your question.</small>
            </details>
            <label htmlFor="intelligence-question">Question</label>
            <textarea ref={input} id="intelligence-question" value={question} maxLength={1000} disabled={busy}
              onChange={e=>setQuestion(e.target.value)} placeholder="Ask about observations in the selected area"/>
            <div className="intelligence-actions"><button className="intelligence-primary" disabled={!token||!area||!question.trim()||busy}>
              {busy?'Reviewing evidence…':'Ask question'}</button></div>
          </form>
          {busy&&<p role="status" aria-live="polite">{slow?'Still reviewing the authorized evidence. This may take a little longer.':'Reviewing authorized evidence…'}</p>}
          {error&&<p role="alert" className="intelligence-error">{error}</p>}
        </section>
        {answer&&token&&<AnswerView key={answer.id} answer={answer} areas={areas} token={token} onFollowUp={followUp}/>}
      </div>
      <aside className="intelligence-side">
        <section><h2>Suggested questions</h2><p>Choose a question to edit before asking.</p>
          <ul>{suggestions.map(s=><li key={s.text}><button type="button" disabled={busy} onClick={()=>{
            setSelected(s.domains);setFrom('');setTo('');followUp(s.text);
          }}>{s.text}</button></li>)}</ul>
        </section>
        <section><h2>Question history</h2>
          {historyError&&<p role="alert" className="intelligence-error">{historyError}</p>}
          {history.length?<ul>{history.map(h=><li key={h.id}><button disabled={busy} onClick={()=>void open(h.id)}>{h.question}</button>
            <small>{h.createdAt?.slice(0,10)}</small></li>)}</ul>:<p>No saved questions for this area.</p>}
        </section>
      </aside>
    </div>
  </div>;
}
