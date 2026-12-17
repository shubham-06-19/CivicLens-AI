import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {MemoryRouter,Route,Routes} from 'react-router-dom';
import {describe,expect,it,vi} from 'vitest';
import {AppShell} from './AppShell';
import {investigations} from './navigation';
import {safeReturnPath} from '../services/authNavigation';
vi.mock('../services/auth',()=>({auth:null,authEnabled:false,signIn:vi.fn()}));

describe('shared shell',()=>{
  it('provides named links for every existing route and marks the active page',()=>{
    render(<MemoryRouter initialEntries={['/water']}><Routes><Route element={<AppShell/>}>
      <Route path="water" element={<h1>Water screen</h1>}/>
    </Route></Routes></MemoryRouter>);
    expect(screen.getByRole('navigation',{name:'Main navigation'})).toBeInTheDocument();
    for(const item of investigations)expect(screen.getByRole('link',{name:item.label})).toHaveAttribute('href','/'+item.path);
    expect(screen.getByRole('link',{name:'Water bodies'})).toHaveAttribute('aria-current','page');
    expect(screen.getByRole('link',{name:'Ask CivicLens'})).toHaveAttribute('href','/intelligence');
    expect(screen.getByRole('main')).toContainElement(screen.getByRole('heading',{name:'Water screen'}));
  });
  it('exposes the navigation toggle state',async()=>{
    render(<MemoryRouter><Routes><Route element={<AppShell/>}><Route index element={<p>Home</p>}/></Route></Routes></MemoryRouter>);
    const toggle=screen.getByRole('button',{name:'Toggle navigation'});
    fireEvent.click(toggle);await waitFor(()=>expect(toggle).toHaveAttribute('aria-expanded','true'));
    fireEvent.click(toggle);expect(toggle).toHaveAttribute('aria-expanded','false');
  });
  it('restricts authentication returns to registered local routes',()=>{
    expect(safeReturnPath('/water?view=map')).toBe('/water?view=map');
    expect(safeReturnPath('//example.org')).toBe('/');
    expect(safeReturnPath('/unknown')).toBe('/');
  });
});
