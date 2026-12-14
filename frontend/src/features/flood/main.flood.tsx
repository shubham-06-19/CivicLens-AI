import React from 'react';
import ReactDOM from 'react-dom/client';
import {BrowserRouter,Navigate,Route,Routes} from 'react-router-dom';
import {AppShell} from '../../layouts/AppShell';
import {AuthCallback} from '../../pages/AuthCallback';
import {FloodDashboard} from './FloodDashboard';
import '../../styles/tokens.css';
import '../../styles/app.css';
import '../../styles/responsive.css';

ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><BrowserRouter><Routes><Route path="/auth/callback" element={<AuthCallback/>}/><Route element={<AppShell/>}><Route index element={<Navigate to="/flood" replace/>}/><Route path="flood" element={<FloodDashboard/>}/></Route></Routes></BrowserRouter></React.StrictMode>);
