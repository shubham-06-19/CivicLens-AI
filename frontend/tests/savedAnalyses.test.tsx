import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {describe,expect,it,vi} from 'vitest';
import {SavedAnalyses} from '../src/components/SavedAnalyses';
const mocks=vi.hoisted(()=>({areaFindings:vi.fn(),finding:vi.fn()}));
vi.mock('../src/services/api',()=>({api:mocks}));

describe('saved analyses',()=>{
 it('opens only matching authorized findings without submitting a job',async()=>{
  mocks.areaFindings.mockResolvedValue({features:[
   {id:'f1',properties:{domain:'water'}},{id:'f2',properties:{domain:'heat'}}]});
  mocks.finding.mockResolvedValue({id:'f1',jobId:'job-1',createdAt:'2025-03-12T00:00:00Z'});
  const open=vi.fn();
  render(<SavedAnalyses areaId="area" token="token" domain="water" onOpen={open}/>);
  await waitFor(()=>expect(screen.getByLabelText('Saved analyses')).toBeInTheDocument());
  fireEvent.change(screen.getByLabelText('Saved analyses'),{target:{value:'job-1'}});
  expect(mocks.areaFindings).toHaveBeenCalledWith('area','token');
  expect(mocks.finding).toHaveBeenCalledWith('f1','token');
  expect(mocks.finding).not.toHaveBeenCalledWith('f2','token');
  expect(open).toHaveBeenCalledWith('job-1','f1');
 });
});
