import {render,screen,waitFor,fireEvent} from '@testing-library/react';
import {describe,it,expect,vi} from 'vitest';
import {SanitationDashboard} from '../src/features/sanitation/SanitationDashboard';
const mocks=vi.hoisted(()=>({findings:vi.fn().mockResolvedValue([]),areas:vi.fn().mockResolvedValue([{id:'a',name:'Test area'}]),runs:vi.fn().mockResolvedValue([]),search:vi.fn().mockResolvedValue({runId:'r',jobId:'j'}),run:vi.fn().mockResolvedValue({runId:'r',jobId:'j',observations:[]})}));
vi.mock('../src/services/auth',()=>({auth:{getUser:async()=>({access_token:'test',expired:false})}}));
vi.mock('../src/components/AoiSelector',()=>({AoiSelector:()=>null}));
vi.mock('../src/features/sanitation/SanitationMap',()=>({SanitationMap:()=>null}));
vi.mock('../src/features/sanitation/sanitationApi',()=>({api:{...mocks}}));
describe('Sanitation dashboard',()=>{
 it('requires an authorized area before searching',async()=>{
  render(<SanitationDashboard/>);await waitFor(()=>expect(screen.getByText('Test area')).toBeInTheDocument());
  expect(screen.getByRole('button',{name:/Search licensed/})).toBeDisabled();
  fireEvent.change(screen.getByLabelText('Authorized area'),{target:{value:'a'}});
  fireEvent.click(screen.getByRole('button',{name:/Search licensed/}));
  await waitFor(()=>expect(mocks.search).toHaveBeenCalledWith(expect.objectContaining({areaId:'a',maxImages:25}),'test',expect.any(String)));
 });
 it('discloses the limits of photographic evidence',()=>{
  render(<SanitationDashboard/>);expect(screen.getByText(/cannot establish disease risk/)).toBeInTheDocument();
 });
});
