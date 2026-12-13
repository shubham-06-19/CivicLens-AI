import {useEffect} from 'react';import {auth} from '../services/auth';import {State} from '../components/States';
export function AuthCallback(){useEffect(()=>{void auth?.signinCallback().then(()=>{location.replace('/')}).catch(()=>{})},[]);return <State kind="loading" title="Completing sign in">Validating the identity provider response.</State>}
