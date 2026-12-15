import { StrictMode } from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthCallback } from '../src/pages/AuthCallback';

const complete = vi.hoisted(() => vi.fn());
vi.mock('../src/services/auth', () => ({ completeSignIn: complete }));

function renderCallback() {
  return render(<StrictMode><MemoryRouter initialEntries={['/auth/callback']}><Routes>
    <Route path="/auth/callback" element={<AuthCallback />} />
    <Route path="/water" element={<p>Water workspace</p>} />
    <Route path="/" element={<p>Overview workspace</p>} />
  </Routes></MemoryRouter></StrictMode>);
}

describe('OIDC callback', () => {
  beforeEach(() => { complete.mockReset(); });
  it('returns to the requested workspace after sign-in', async () => {
    complete.mockResolvedValue({ state: { returnTo: '/water' } });
    renderCallback();
    expect(await screen.findByText('Water workspace')).toBeInTheDocument();
  });
  it('falls back to the dashboard for an unsafe return target', async () => {
    complete.mockResolvedValue({ state: { returnTo: '//evil.example' } });
    renderCallback();
    expect(await screen.findByText('Overview workspace')).toBeInTheDocument();
  });
  it('shows a recoverable error when callback validation fails', async () => {
    complete.mockRejectedValue(new Error('invalid response'));
    renderCallback();
    expect(await screen.findByRole('link', { name: 'Return to the dashboard' })).toBeInTheDocument();
  });
});
