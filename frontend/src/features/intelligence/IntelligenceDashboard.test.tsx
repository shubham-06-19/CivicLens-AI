import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {afterEach,describe,expect,it,vi} from 'vitest';
import {IntelligenceDashboard} from './IntelligenceDashboard';
import {intelligenceRequest} from './intelligenceClient';

vi.mock('../../services/auth',()=>({auth:{getUser:async()=>({expired:false,access_token:'test-token'})}}));
afterEach(()=>vi.unstubAllGlobals());
const answer={id:'query',question:'Summarize heat',mode:'DETERMINISTIC',answer:'Mean land surface temperature is 38 °C.',
  abstained:false,claims:[{text:'Mean land surface temperature is 38 °C.',findingId:'finding'}],
  limitations:['Land surface temperature is not air temperature.'],
  citations:[{findingId:'finding',jobId:'job',areaId:'area-a',domain:'heat',status:'exploratory',
    coverage:0.8,algorithm:'heat',version:'1',sources:[{evidenceId:'evidence',observationId:'obs',sourceId:'scene',observedAt:'2025-03-09'}]}]};
function stub(result:unknown=answer) {
  const fetcher=vi.fn(async(path:string,init?:RequestInit)=>{
    if(path.endsWith('/areas'))return {ok:true,json:async()=>[{id:'area-a',name:'Area A'},{id:'area-b',name:'Area B'}]} as Response;
    if(path.endsWith('/queries')&&init?.method==='POST')return {ok:true,json:async()=>result} as Response;
    if(path.endsWith('/report'))return {ok:true,blob:async()=>({text:async()=> 'Authorized report'})} as Response;
    return {ok:true,json:async()=>[]} as Response;
  });
  vi.stubGlobal('fetch',fetcher);return fetcher;
}
async function ask() {
  await screen.findByRole('option',{name:'Area A'});
  fireEvent.change(screen.getByLabelText('Question'),{target:{value:'Summarize heat'}});
  fireEvent.click(screen.getByRole('button',{name:'Ask question'}));
}
describe('Intelligence dashboard',()=>{
  it('submits authorized scope and presents linked citations, limits and fallback',async()=>{
    const fetcher=stub();render(<IntelligenceDashboard/>);
    await screen.findByRole('option',{name:'Area A'});
    fireEvent.click(screen.getByText('Areas, topics and dates'));
    fireEvent.click(screen.getByRole('checkbox',{name:'Area B'}));
    fireEvent.click(screen.getByRole('checkbox',{name:'Heat'}));
    await ask();
    await screen.findByRole('link',{name:'Go to source 1'});
    expect(screen.getByText('Deterministic summary')).toBeTruthy();
    expect(screen.getByText('Land surface temperature is not air temperature.')).toBeTruthy();
    expect(screen.getByText('scene · 2025-03-09')).toBeTruthy();
    expect(screen.getByText('Exploratory · 80.00% observed coverage')).toBeTruthy();
    const post=fetcher.mock.calls.find(([,init])=>init?.method==='POST');
    expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({areaId:'area-a',additionalAreaIds:['area-b'],domains:['heat'],question:'Summarize heat'});
  });
  it('uses suggested questions as editable drafts and sends date filters',async()=>{
    const fetcher=stub();render(<IntelligenceDashboard/>);
    await screen.findByRole('option',{name:'Area A'});
    fireEvent.click(screen.getByRole('button',{name:'How has the observed water area changed?'}));
    expect(screen.getByLabelText('Question')).toHaveValue('How has the observed water area changed?');
    fireEvent.click(screen.getByText('Areas, topics and dates'));
    fireEvent.change(screen.getByLabelText('From'),{target:{value:'2025-01-01'}});
    fireEvent.change(screen.getByLabelText('To'),{target:{value:'2025-03-31'}});
    fireEvent.click(screen.getByRole('button',{name:'Ask question'}));
    await screen.findByText('Deterministic summary');
    const post=fetcher.mock.calls.find(([,init])=>init?.method==='POST');
    expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({domains:['water'],from:'2025-01-01',to:'2025-03-31'});
  });
  it('shows abstention without inventing sources',async()=>{
    stub({...answer,abstained:true,answer:'Insufficient comparable authorized evidence.',claims:[],citations:[],limitations:['No authorized evidence.']});
    render(<IntelligenceDashboard/>);await ask();
    expect(await screen.findByText(/Not enough evidence/)).toBeTruthy();
    expect(screen.getByText('No matching sources were returned.')).toBeTruthy();
    expect(screen.queryByRole('link',{name:/Go to source/})).toBeNull();
  });
  it('rejects malformed answers and handles authorization failures',async()=>{
    stub({id:'invalid',answer:'unverified'});render(<IntelligenceDashboard/>);await ask();
    expect(await screen.findByRole('alert')).toHaveTextContent('could not be verified');
    vi.stubGlobal('fetch',vi.fn(async()=>({ok:false,status:403})));
    await expect(intelligenceRequest('/queries','test-token')).rejects.toMatchObject({kind:'auth'});
  });
  it('renders untrusted answer text without executing HTML',async()=>{
    const unsafe='<img src=x onerror=alert(1)><script>alert(1)</script>';
    stub({...answer,claims:[{text:unsafe,findingId:'finding'}]});
    const {container}=render(<IntelligenceDashboard/>);await ask();
    expect(await screen.findByText(unsafe)).toBeTruthy();
    expect(container.querySelector('script')).toBeNull();
    expect(container.querySelector('img')).toBeNull();
  });
  it('previews the existing authorized report endpoint',async()=>{
    const fetcher=stub();render(<IntelligenceDashboard/>);await ask();
    await screen.findByText('Deterministic summary');
    fireEvent.click(screen.getByRole('button',{name:'Preview report'}));
    expect(await screen.findByText('Authorized report')).toBeTruthy();
    const call=fetcher.mock.calls.find(([path])=>path.endsWith('/report'));
    expect(call?.[0]).toBe('/api/v1/intelligence/queries/query/report');
    expect(call?.[1]?.headers).toMatchObject({Authorization:'Bearer test-token'});
  });
  it('shows service errors without fabricated results',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(path:string)=>path.endsWith('/areas')?
      {ok:true,json:async()=>[{id:'area',name:'Area'}]}:{ok:false,status:503}));
    render(<IntelligenceDashboard/>);await screen.findByRole('option',{name:'Area'});
    await waitFor(()=>expect(screen.getByRole('alert')).toHaveTextContent('unavailable'));
    expect(screen.queryByRole('region',{name:'Evidence summary'})).toBeNull();
  });
  it('reports a timeout without automatically resubmitting',async()=>{
    vi.useFakeTimers();
    try {
      const fetcher=vi.fn((_path:string,init:RequestInit)=>new Promise<Response>((_resolve,reject)=>{
        init.signal?.addEventListener('abort',()=>reject(new Error('aborted')));
      }));
      vi.stubGlobal('fetch',fetcher);
      const result=intelligenceRequest('/queries','test-token',{question:'Summarize water'});
      const check=expect(result).rejects.toMatchObject({kind:'timeout'});
      await vi.advanceTimersByTimeAsync(90000);await check;
      expect(fetcher).toHaveBeenCalledTimes(1);
    } finally {vi.useRealTimers();}
  });
  it('opens an authorized saved answer from history',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(path:string)=>{
      const data=path.endsWith('/areas')?[{id:'area-a',name:'Area A'}]:
        path.includes('/queries?')?[{id:'query',question:'Earlier question',createdAt:'2025-03-09'}]:answer;
      return {ok:true,json:async()=>data} as Response;
    }));
    render(<IntelligenceDashboard/>);
    fireEvent.click(await screen.findByRole('button',{name:'Earlier question'}));
    expect(await screen.findByText('Deterministic summary')).toBeTruthy();
  });
});
