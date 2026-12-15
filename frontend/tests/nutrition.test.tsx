import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {describe,it,expect,vi} from 'vitest';
import {NutritionDashboard} from '../src/features/nutrition/NutritionDashboard';
const mocks=vi.hoisted(()=>({institutions:vi.fn().mockResolvedValue([{id:'i',areaId:'a',name:'Test institution'}]),observations:vi.fn().mockResolvedValue([]),submit:vi.fn().mockResolvedValue({id:'o',jobId:'j',state:'QUEUED'})}));
vi.mock('../src/services/auth',()=>({auth:{getUser:async()=>({access_token:'test',expired:false})}}));
vi.mock('../src/maps/CivicMap',()=>({CivicMap:()=>null}));
vi.mock('../src/components/AoiSelector',()=>({AoiSelector:()=>null}));
vi.mock('../src/features/nutrition/nutritionApi',()=>({nutritionApi:{...mocks}}));
describe('Nutrition dashboard',()=>{
 it('loads authorized institutions and requires a food-only confirmation',async()=>{
  render(<NutritionDashboard/>);await waitFor(()=>expect(screen.getByText('Test institution')).toBeInTheDocument());
  expect(screen.getByRole('button',{name:'Submit for review'})).toBeDisabled();
  expect(screen.getByLabelText(/contains only food/)).not.toBeChecked();
 });
 it('submits an authorized food-only photograph with the declared menu',async()=>{
  render(<NutritionDashboard/>);await waitFor(()=>expect(screen.getByText('Test institution')).toBeInTheDocument());
  fireEvent.change(screen.getByLabelText('Institution'),{target:{value:'i'}});
  fireEvent.change(screen.getByLabelText(/Declared menu items/),{target:{value:'Rice, Dal'}});
  fireEvent.change(screen.getByLabelText('Authorization basis'),{target:{value:'Owner permission'}});
  fireEvent.change(screen.getByLabelText('Image attribution and license'),{target:{value:'Food photo, authorized'}});
  const file=new File(['test image'],'meal.jpg',{type:'image/jpeg'});
  fireEvent.change(screen.getByLabelText(/Food-only JPEG or PNG/),{target:{files:[file]}});
  fireEvent.click(screen.getByLabelText(/contains only food/));
  fireEvent.click(screen.getByRole('button',{name:'Submit for review'}));
  await waitFor(()=>expect(mocks.submit).toHaveBeenCalledWith(expect.objectContaining({institutionId:'i',declaredMenu:['Rice','Dal'],foodOnlyConfirmed:true}),file,'test',expect.any(String)));
 });
});
