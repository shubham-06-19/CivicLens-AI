import { useEffect, useState } from 'react';
import { auth, authEnabled, signIn } from '../services/auth';

export function AuthControl() {
  const [signedIn, setSignedIn] = useState(false);
  const [error, setError] = useState(false);
  useEffect(() => {
    void auth?.getUser().then(user => setSignedIn(Boolean(user && !user.expired))).catch(() => setError(true));
  }, []);
  if (!authEnabled) return <span className="auth-status" role="status">Sign-in not configured</span>;
  return <>
    {signedIn
      ? <button className="chip" onClick={() => void auth?.signoutRedirect().catch(() => setError(true))}>Sign out</button>
      : <button className="chip" onClick={() => { setError(false); void signIn()?.catch(() => setError(true)); }}>Sign in</button>}
    {error && <span role="alert">Authentication is unavailable. Please try again.</span>}
  </>;
}
