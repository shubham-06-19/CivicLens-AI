import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {beforeEach,describe,expect,it,vi} from 'vitest';
import {WaterDashboard} from '../src/features/water/WaterDashboard';

const mocks=vi.hoisted(()=>({areas:vi.fn(),submit:vi.fn(),analysis:vi.fn(),artifact:vi.fn()}));
vi.mock('../src/services/auth',()=>({authEnabled:true,auth:{getUser:async()=>({access_token:'test',expired:false})}}));
vi.mock('../src/services/api',()=>({api:{areaFindings:vi.fn().mockResolvedValue({features:[]})},waterApi:{areas:mocks.areas,submit:mocks.submit,analysis:mocks.analysis,artifact:mocks.artifact}}));
vi.mock('../src/components/AoiSelector',()=>({AoiSelector:()=> <div>AOI editor</div>}));
vi.mock('../src/components/States',()=>({State:({title,children}:{title:string;children:unknown})=><div role="status"><strong>{title}</strong>{children as string}</div>}));
vi.mock('../src/features/water/WaterMap',()=>({WaterMap:()=> <div>Water map</div>}));

describe('Water dashboard',()=>{
 beforeEach(()=>{vi.clearAllMocks();mocks.areas.mockResolvedValue([{id:'aoi-1',name:'Powai AOI',geometry:{type:'Polygon',coordinates:[]}}]);mocks.submit.mockResolvedValue({jobId:'job-1',state:'QUEUED',statusUrl:'/api/v1/water/analysis-requests/job-1',correlationId:'corr-1'});mocks.analysis.mockResolvedValue({jobId:'job-1',state:'SUCCEEDED',startDate:'2025-03-12',endDate:'2025-03-22',threshold:0,maxCloudCover:20,summary:{water_area_m2:717600,water_pixels:7176,valid_coverage_percent:99.3,threshold:0,threshold_sensitivity:{'0.0':{water_area_m2:717600}}},comparison:{common_valid_coverage_percent:99.3,net_change_m2:-55800,expansion_area_m2:206700,depletion_area_m2:262500},artifacts:[]})});
 it('submits AOI and date window then renders observed results',async()=>{render(<WaterDashboard/>);await waitFor(()=>expect(screen.getByLabelText('Saved area')).toHaveValue('aoi-1'));expect(screen.getByText('Advanced settings').closest('details')).not.toHaveAttribute('open');fireEvent.click(screen.getByRole('button',{name:'Start water analysis'}));await waitFor(()=>expect(mocks.submit).toHaveBeenCalledWith({areaId:'aoi-1',startDate:'2025-03-12',endDate:'2025-03-22',threshold:0,maxCloudCover:20},'test'));expect(await screen.findAllByText('7,17,600 m²')).toHaveLength(2);expect(screen.getByText(/Net area change/)).toBeInTheDocument()});
});
