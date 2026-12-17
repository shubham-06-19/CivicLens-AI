import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {afterEach,describe,expect,it,vi} from 'vitest';
import {AtmosphereDashboard} from './AtmosphereDashboard';

const area={id:'area-1',name:'Regional area',geometry:{type:'Polygon' as const,coordinates:[]}};
vi.mock('../../services/auth',()=>({auth:{getUser:async()=>({access_token:'test',expired:false})}}));
vi.mock('./useAuthorizedAreas',()=>({useAuthorizedAreas:()=>({areas:[area],setAreas:vi.fn(),loading:false,areaError:''})}));
vi.mock('../../components/AoiSelector',()=>({AoiSelector:()=>null}));
vi.mock('./AtmosphereMap',()=>({AtmosphereMap:()=> <div>Map</div>}));
afterEach(()=>vi.unstubAllGlobals());

describe('Atmosphere investigation',()=>{
 it('submits selected regional area and dates without converting the product',async()=>{
  const fetcher=vi.fn(async(_path:string,init?:RequestInit)=>({ok:true,json:async()=>init?.method==='POST'?{jobId:'job',state:'FAILED'}:{state:'FAILED'}} as Response));
  vi.stubGlobal('fetch',fetcher);
  render(<AtmosphereDashboard/>);
  fireEvent.change(screen.getByLabelText('Saved area'),{target:{value:area.id}});
  await waitFor(()=>expect(screen.getByRole('button',{name:'Start atmosphere analysis'})).not.toBeDisabled());
  fireEvent.click(screen.getByRole('button',{name:'Start atmosphere analysis'}));
  await waitFor(()=>expect(fetcher.mock.calls.some(([,i])=>i?.method==='POST')).toBe(true));
  const post=fetcher.mock.calls.find(([,i])=>i?.method==='POST');
  expect(post?.[0]).toContain('/api/v1/atmosphere/analyses');
  expect(JSON.parse(String(post?.[1]?.body))).toEqual({
   areaId:area.id,product:'AEROSOL_OPTICAL_THICKNESS',observationDate:'2025-10-17',comparisonDate:'2025-10-01'
  });
  expect(screen.getByText(/NO₂, SO₂/)).toHaveTextContent(/AQI/);
 });
});
