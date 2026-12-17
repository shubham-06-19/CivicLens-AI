import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {afterEach,describe,expect,it,vi} from 'vitest';
import {FloodDashboard} from './FloodDashboard';

const area={id:'area-1',name:'Dibrugarh',geometry:{type:'Polygon' as const,coordinates:[[[94.85,27.35],[94.98,27.35],[94.98,27.50],[94.85,27.35]]]}};
vi.mock('../../services/auth',()=>({authEnabled:true,auth:{getUser:async()=>({access_token:'test',expired:false})}}));
vi.mock('./useAuthorizedAreas',()=>({useAuthorizedAreas:()=>({areas:[area],setAreas:vi.fn(),loading:false,areaError:''})}));
vi.mock('../../components/AoiSelector',()=>({AoiSelector:()=>null}));
vi.mock('./FloodMap',()=>({FloodMap:()=> <div>Map</div>}));
afterEach(()=>vi.unstubAllGlobals());

describe('Flood investigation',()=>{
 it('submits the fixed observation pair and default settings for the selected area',async()=>{
  const fetcher=vi.fn(async(_path:string,init?:RequestInit)=>({ok:true,json:async()=>init?.method==='POST'?{jobId:'job'}:{job:{jobId:'job',state:'FAILED'}}} as Response));
  vi.stubGlobal('fetch',fetcher);
  render(<FloodDashboard/>);
  // Select the authorized area after the signed-in state has loaded.
  fireEvent.change(screen.getByLabelText('Saved area'),{target:{value:area.id}});
  await waitFor(()=>expect(screen.getByRole('button',{name:'Start flood comparison'})).not.toBeDisabled());
  fireEvent.click(screen.getByRole('button',{name:'Start flood comparison'}));
  await waitFor(()=>expect(fetcher).toHaveBeenCalled());
  const post=fetcher.mock.calls.find(([,init])=>init?.method==='POST');
  expect(post?.[0]).toContain('/api/v1/flood/runs');
  expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({
   areaId:area.id,incidenceToleranceDeg:2,speckleFilter:'median3-db',
   waterThresholdOffsetDb:0,changePercentile:95,acquireBaseline:false,
   baselineSceneId:expect.stringContaining('22MAY2024'),eventSceneId:expect.stringContaining('25JUN2024')
  });
  expect(await screen.findByRole('alert')).toHaveTextContent(/comparison failed/i);
 });
});
