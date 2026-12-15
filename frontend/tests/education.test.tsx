import {describe,expect,it,vi} from 'vitest';
import {render,screen} from '@testing-library/react';
import {normalizedBox,categories} from '../src/features/education/educationTypes';
import {EducationDashboard} from '../src/features/education/EducationDashboard';

vi.mock('../src/services/auth',()=>({auth:null}));

describe('education observation controls',()=>{
  it('normalizes and bounds annotation boxes',()=>{
    const box=normalizedBox(1.2,.8,.2,.1);
    expect(box?.x).toBe(.2);expect(box?.width).toBeCloseTo(.8);expect(box?.height).toBeCloseTo(.7);
    expect(normalizedBox(NaN,0,1,1)).toBeNull();expect(normalizedBox(0,0,0,1)).toBeNull();
  });
  it('covers all facility observation categories',()=>{
    expect(categories).toEqual(['CLASSROOM','BUILDING','SANITATION','DRINKING_WATER','ACCESSIBILITY']);
  });
  it('requires sign-in and states the limits of photographs',()=>{
    render(<EducationDashboard/>);
    expect(screen.getByText('Sign in to access authorized facilities.')).toBeTruthy();
    expect(screen.getByText(/cannot establish structural safety/)).toBeTruthy();
  });
});
