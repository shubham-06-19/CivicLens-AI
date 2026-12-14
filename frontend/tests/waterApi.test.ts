import {afterEach,describe,expect,it,vi} from 'vitest';
import {waterApi} from '../src/services/api';

afterEach(()=>vi.unstubAllGlobals());
describe('Water API client',()=>{
 it('submits AOI/date selection to the Water-owned async endpoint',async()=>{
  const fetchMock=vi.fn().mockResolvedValue(new Response(JSON.stringify({jobId:'water-job',state:'QUEUED',statusUrl:'/api/v1/water/analysis-requests/water-job',correlationId:'corr'}),{status:202}));
  vi.stubGlobal('fetch',fetchMock);
  await waterApi.submit({areaId:'area-1',startDate:'2025-03-12',endDate:'2025-03-22',threshold:0,maxCloudCover:20},'bearer','water-idempotency-key');
  expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/water/analysis-requests');
  expect(fetchMock.mock.calls[0][1].headers).toMatchObject({Authorization:'Bearer bearer','Idempotency-Key':'water-idempotency-key'});
 });
 it('uses authenticated artifact retrieval rather than public URLs',async()=>{
  const fetchMock=vi.fn().mockResolvedValue(new Response(new Blob(['{}']),{status:200}));
  vi.stubGlobal('fetch',fetchMock);
  await waterApi.artifact('artifact-1','bearer');
  expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/artifacts/artifact-1/content');
  expect(fetchMock.mock.calls[0][1].headers).toEqual({Authorization:'Bearer bearer'});
 });
});
