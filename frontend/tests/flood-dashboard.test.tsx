import {fireEvent,render,screen} from '@testing-library/react';
import {describe,it,expect,vi} from 'vitest';
import {FloodDashboard} from '../src/features/flood/FloodDashboard';

vi.mock('../src/features/flood/FloodMap',()=>({FloodMap:()=> <div role="img" aria-label="Flood map test surface"/>}));
vi.mock('../src/components/AoiSelector',()=>({AoiSelector:()=> <button type="button">Draw and save AOI</button>}));

describe('Flood dashboard',()=>{
 it('shows the pinned observation pair and exploratory limitations',()=>{
  render(<FloodDashboard/>);
  expect(screen.getByRole('heading',{name:'Flood monitoring'})).toBeInTheDocument();
  expect(screen.getByText('2024-05-22')).toBeInTheDocument();
  expect(screen.getByText('2024-06-25')).toBeInTheDocument();
  expect(screen.getByText('EXPLORATORY ONLY')).toBeInTheDocument();
  expect(screen.getByText(/Candidate classes are not confirmed flood extent/)).toBeInTheDocument();
 });
 it('offers the bounded geometry and threshold controls',()=>{
  render(<FloodDashboard/>);
  expect(screen.getByRole('combobox',{name:'Baseline observation'})).toBeDisabled();
  expect(screen.getByRole('combobox',{name:'Event observation'})).toBeDisabled();
  expect(screen.getByText('Advanced settings').closest('details')).not.toHaveAttribute('open');
  fireEvent.click(screen.getByText('Advanced settings'));
  expect(screen.getByRole('combobox',{name:'Incidence difference'})).toHaveValue('2');
  expect(screen.getByRole('checkbox',{name:/Refresh May 22 baseline/})).not.toBeChecked();
 });
});
