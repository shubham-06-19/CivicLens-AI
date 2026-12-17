import {useState} from 'react';
import {readable} from './reviewLabels';
import {validSuggestions,type CandidateAnalysis,type VisualCandidate,type VisualDomain,type SuggestionBox} from '../../components/visualSuggestionTypes';


export function SuggestionPanel({analysis,domain,onAdd}:{analysis?:CandidateAnalysis|null;domain:VisualDomain;onAdd:(candidate:VisualCandidate)=>void}){
 const candidates=validSuggestions(analysis,domain);
 return <section className="community-suggestions" aria-label="Visual suggestions">
  <h3>Suggestions for review</h3>
  {candidates.length?<><p>Check each suggestion against the photograph before adding it to your draft.</p>
   <ul>{candidates.map((c,i)=><li key={i}><span>{readable(c.type)} · Unconfirmed</span>{' '}
    <button type="button" onClick={()=>onAdd(c)}>Add to review draft</button>
    <details><summary>Model details</summary><p>Uncalibrated score: {c.score.toFixed(3)}</p></details>
   </li>)}</ul></>:<p role="status">No suggestion is available. Review the photograph manually.</p>}
 </section>;
}

export function BoxFields({onChange}:{onChange:(box:SuggestionBox|null)=>void}){
 const [values,setValues]=useState(['','', '', '']),[message,setMessage]=useState('');
 function apply(){
  const [x,y,width,height]=values.map(Number);
  if(values.some(v=>!v.trim())||![x,y,width,height].every(Number.isFinite)||x<0||y<0||width<=0||height<=0||x+width>100||y+height>100){
   setMessage('Enter a box within the image, using percentages from 0 to 100.');return;
  }
  onChange({x:x/100,y:y/100,width:width/100,height:height/100});setMessage('Box applied to the image.');
 }
 return <details className="community-box-fields"><summary>Enter a box using the keyboard</summary>
  <div>{['Left (%)','Top (%)','Width (%)','Height (%)'].map((label,i)=><label key={label}>{label}
   <input type="number" min="0" max="100" step="any" value={values[i]} onChange={e=>setValues(v=>v.map((x,j)=>j===i?e.target.value:x))}/>
  </label>)}</div>
  <button type="button" onClick={apply}>Apply box</button><p role="status">{message}</p>
 </details>;
}
