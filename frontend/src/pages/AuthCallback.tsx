import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { completeSignIn } from '../services/auth';
import { safeReturnPath } from '../services/authNavigation';
import { State } from '../components/States';

export function AuthCallback() {
  const navigate = useNavigate();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    void completeSignIn().then(user => {
      if (active) navigate(safeReturnPath((user.state as { returnTo?: unknown } | undefined)?.returnTo), { replace: true });
    }).catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [navigate]);
  if (failed) return <State kind="error" title="Sign in could not be completed"><Link to="/">Return to the dashboard</Link></State>;
  return <State kind="loading" title="Completing sign in">Validating the identity provider response.</State>;
}
