import {useEffect, useRef, useState} from 'react';
import {NavLink, Outlet, useLocation} from 'react-router-dom';
import {AuthControl} from '../components/AuthControl';
import {CivicIcon} from '../components/CivicIcon';
import {WorkspaceAreaProvider} from '../hooks/WorkspaceAreaProvider';
import {useWorkspaceArea} from '../hooks/workspaceAreaContext';
import {investigations, routeLabel} from './navigation';

export function AppShell() {
  return <WorkspaceAreaProvider><ShellContent/></WorkspaceAreaProvider>;
}
function ShellContent() {
  const {pathname} = useLocation();
  const {area} = useWorkspaceArea();
  const [menuOpen, setMenuOpen] = useState(false);
  const toggleRef=useRef<HTMLButtonElement>(null);
  useEffect(()=>{
    if(!menuOpen)return;
    const close=(event:KeyboardEvent)=>{if(event.key==='Escape'){setMenuOpen(false);toggleRef.current?.focus();}};
    window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close);
  },[menuOpen]);
  useEffect(() => { setMenuOpen(false); }, [pathname]);
  return <div className="shell civic-shell">
    <a href="#main-content" className="skip-link">Skip to content</a>
    <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`} id="app-navigation">
      <NavLink to="/" className="brand" aria-label="CivicLens home">
        <span className="brand-mark" aria-hidden="true"><CivicIcon name="explore" width={26} height={26}/></span>
        <span><strong>CivicLens</strong><small>Civic intelligence</small></span>
      </NavLink>
      <nav aria-label="Main navigation" onClick={()=>setMenuOpen(false)}>
        <NavLink to="/" end className="nav-item"><CivicIcon name="explore"/>Explore</NavLink>
        <div className="nav-heading">Investigate</div>
        {(['Environment','Community'] as const).map(group => <div className="nav-group" key={group}>
          <div className="nav-subheading">{group}</div>
          {investigations.filter(item => item.group === group).map(item =>
            <NavLink key={item.path} to={'/'+item.path} className="nav-item"><CivicIcon name={item.icon}/>{item.label}</NavLink>)}
        </div>)}
        <NavLink to="/intelligence" className="nav-item ask-nav"><CivicIcon name="intelligence"/>Ask CivicLens</NavLink>
      </nav>
    </aside>
    <div className="main">
      <header className="topbar">
        <button ref={toggleRef} className="menu-toggle" type="button" aria-label="Toggle navigation" aria-expanded={menuOpen}
          aria-controls="app-navigation" onClick={() => setMenuOpen(v => !v)}><CivicIcon name="menu"/></button>
        <div className="crumb"><NavLink to="/">CivicLens</NavLink><span aria-hidden="true">/</span><b>{routeLabel(pathname)}</b>{area&&<><span aria-hidden="true">/</span><b>{area.name}</b></>}</div>
        <div className="top-actions"><AuthControl/></div>
      </header>
      <main className="content" id="main-content" tabIndex={-1}><Outlet/></main>
    </div>
  </div>;
}
