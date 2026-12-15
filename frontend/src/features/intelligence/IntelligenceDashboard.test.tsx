import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {afterEach,describe,expect,it,vi} from 'vitest';
import {IntelligenceDashboard} from './IntelligenceDashboard';

vi.mock('../../services/auth',()=>({auth:{getUser:async()=>({expired:false,access_token:'test-token'})}}));
afterEach(()=>vi.unstubAllGlobals());
describe('Intelligence dashboard',()=>{
  it('submits scoped questions and renders citations and limitations',async()=>{
    const fetcher=vi.fn(async(path:string,init?:RequestInit)=>{
      let data:unknown=[];
      if(path.endsWith('/areas'))data=[{id:'area-a',name:'Area A'},{id:'area-b',name:'Area B'}];
      else if(path.endsWith('/queries')&&init?.method==='POST')data={
        id:'query',mode:'DETERMINISTIC',answer:'Mean land surface temperature is 38 °C.',abstained:false,
        limitations:['Land surface temperature is not air temperature.'],
        citations:[{findingId:'finding',jobId:'job',areaId:'area-a',domain:'heat',status:'exploratory',
          coverage:0.8,algorithm:'heat',version:'1',sources:[{evidenceId:'evidence',observationId:'obs',sourceId:'scene',observedAt:'2025-03-09'}]}]
      };
      return {ok:true,json:async()=>data} as Response;
    });
    vi.stubGlobal('fetch',fetcher);
    render(<IntelligenceDashboard/>);
    await screen.findByRole('option',{name:'Area A'});
    fireEvent.click(screen.getByRole('checkbox',{name:'Area B'}));
    fireEvent.change(screen.getByLabelText('Question'),{target:{value:'Summarize heat'}});
    fireEvent.click(screen.getByRole('button',{name:'Ask question'}));
    await screen.findByText('Mean land surface temperature is 38 °C.');
    expect(screen.getByText('Deterministic summary')).toBeTruthy();
    expect(screen.getByText('Land surface temperature is not air temperature.')).toBeTruthy();
    expect(screen.getByRole('button',{name:'Download report'})).toBeTruthy();
    const post=fetcher.mock.calls.find(([,init])=>init?.method==='POST');
    expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({areaId:'area-a',additionalAreaIds:['area-b'],question:'Summarize heat'});
  });
  it('shows request failures without displaying fabricated results',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(path:string)=>path.endsWith('/areas')?
      {ok:true,json:async()=>[{id:'area',name:'Area'}]}:{ok:false,status:503}));
    render(<IntelligenceDashboard/>);
    await screen.findByRole('option',{name:'Area'});
    await waitFor(()=>expect(screen.getByRole('alert').textContent).toContain('503'));
    expect(screen.queryByText('Evidence summary')).toBeNull();
  });
});
