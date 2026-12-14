import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {beforeEach,describe,expect,it,vi} from 'vitest';
import {HeatDashboard} from './HeatDashboard';

const submit=vi.fn();
vi.mock('../../services/api',()=>({api:{submit:(...args:unknown[])=>submit(...args),job:vi.fn().mockResolvedValue({jobId:'job-heat',state:'QUEUED',progress:0,attempt:1,createdAt:'2025-01-01'}),areaFindings:vi.fn(),finding:vi.fn(),evidence:vi.fn()}}));
vi.mock('./HeatMap',()=>({HeatMap:({layer}:{layer:string})=><div aria-label={`map ${layer}`}/> }));
describe('Heat dashboard',()=>{
 beforeEach(()=>submit.mockReset().mockResolvedValue({jobId:'job-heat',state:'QUEUED',statusUrl:'/api/v1/jobs/job-heat',correlationId:'c'}));
 it('submits AOI and date window using the common heat analysis API',async()=>{
  const area={id:'area-1',name:'Powai',geometry:{type:'Polygon' as const,coordinates:[[[72.89,19.11],[72.93,19.11],[72.93,19.15],[72.89,19.15],[72.89,19.11]]]}};
  render(<HeatDashboard area={area} token="test-token"/>);
  fireEvent.click(screen.getByRole('button',{name:'Run Heat analysis'}));
  await waitFor(()=>expect(submit).toHaveBeenCalledTimes(1));
  const [domain,request,token]=submit.mock.calls[0];
  expect(domain).toBe('heat');expect(token).toBe('test-token');
  expect(request.areaId).toBe('area-1');expect(request.parameters.startDate).toBe('2025-03-01');
  expect(request.parameters.aoiGeoJson).toEqual(area.geometry);
 });
 it('offers thermal, vegetation, hotspot and overlap layer choices',()=>{
  render(<HeatDashboard/>);
  const selector=screen.getByRole('combobox',{name:'Heat map layer'});
  expect(selector.querySelectorAll('option')).toHaveLength(4);
  fireEvent.change(selector,{target:{value:'ndvi-overlay.png'}});
  expect(selector).toHaveValue('ndvi-overlay.png');
 });
});
