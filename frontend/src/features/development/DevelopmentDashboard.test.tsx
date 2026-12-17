import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {afterEach,describe,expect,it,vi} from 'vitest';
import {DevelopmentDashboard} from './DevelopmentDashboard';
vi.mock('../../services/auth',()=>({auth:{getUser:async()=>({expired:false,access_token:'test-token'})}}));
vi.mock('./DevelopmentMap',()=>({DevelopmentMap:()=> <div>Map</div>}));
afterEach(()=>vi.unstubAllGlobals());
describe('Development dashboard',()=>{
  it('creates a project and submits a dated comparison',async()=>{
    let projects:{id:string;areaId:string;name:string}[]=[];
    const fetcher=vi.fn(async(path:string,init?:RequestInit)=>{
      let body:unknown=[];
      if(path.endsWith('/areas'))body=[{id:'area',name:'Powai'}];
      else if(path.endsWith('/projects')&&init?.method==='POST'){
        projects=[{id:'project',areaId:'area',name:'Site project'}];body=projects[0];
      }else if(path.endsWith('/projects'))body=projects;
      else if(path.endsWith('/analyses')&&init?.method==='POST')body={jobId:'job',state:'QUEUED'};
      else if(path.endsWith('/analyses/job'))body={jobId:'job',state:'FAILED',artifacts:[],reviews:[]};
      return {ok:true,json:async()=>body} as Response;
    });
    vi.stubGlobal('fetch',fetcher);
    render(<DevelopmentDashboard/>);
    await screen.findByRole('option',{name:'Powai'});
    fireEvent.change(screen.getByLabelText('Area for new project'),{target:{value:'area'}});
    fireEvent.change(screen.getByLabelText('Project name'),{target:{value:'Site project'}});
    fireEvent.click(screen.getByRole('button',{name:'Create project'}));
    await screen.findByRole('option',{name:'Site project'});
    fireEvent.click(screen.getByRole('button',{name:'Start comparison'}));
    await waitFor(()=>expect(fetcher.mock.calls.some(([p,i])=>p.endsWith('/analyses')&&i?.method==='POST')).toBe(true));
    const post=fetcher.mock.calls.find(([p,i])=>p.endsWith('/analyses')&&i?.method==='POST');
    expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({projectId:'project',baselineDate:'2025-03-12',eventDate:'2025-03-22'});
  });
});
