import { useState } from 'react';
import { useAuth } from '../hooks/useAuth';

export default function Login({ onLogin }: { onLogin: () => void }) {
  const { login, loading, error } = useAuth();
  const [u, setU] = useState('');
  const [p, setP] = useState('');

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const ok = await login(u, p);
    if (ok) onLogin();
  };

  return (
    <div style={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'linear-gradient(135deg, #e0f2fe 0%, #f0fdf4 50%, #fef9c3 100%)',
      fontFamily: "'Inter', 'Segoe UI', sans-serif",
    }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        @keyframes fadeUp { from{opacity:0;transform:translateY(20px)} to{opacity:1;transform:translateY(0)} }
        .lg-input { background: #f8fafc; border: 1.5px solid #e2e8f0;
          border-radius: 12px; padding: 14px 16px; width: 100%; color: #1e293b; font-size: 15px;
          outline: none; transition: all 0.2s; box-sizing: border-box; font-family: inherit; }
        .lg-input:focus { border-color: #0ea5e9; background: #fff; box-shadow: 0 0 0 3px rgba(14,165,233,0.1); }
        .lg-input::placeholder { color: #94a3b8; }
        .lg-btn { width: 100%; padding: 15px; border: none; border-radius: 12px; cursor: pointer;
          font-size: 15px; font-weight: 700; transition: all 0.2s; font-family: inherit;
          background: linear-gradient(135deg, #0ea5e9, #06b6d4);
          color: white; box-shadow: 0 4px 16px rgba(14,165,233,0.3); }
        .lg-btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(14,165,233,0.35); }
        .lg-btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
      `}</style>

      <div style={{
        width: '100%', maxWidth: 420, padding: '0 24px',
        animation: 'fadeUp 0.5s ease',
      }}>
        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: 36 }}>
          <div style={{
            width: 72, height: 72, borderRadius: 22, margin: '0 auto 16px',
            background: 'linear-gradient(135deg, #0ea5e9, #06b6d4)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 32, boxShadow: '0 8px 32px rgba(14,165,233,0.3)',
          }}>🌊</div>
          <h1 style={{ color: '#0f172a', fontSize: 28, fontWeight: 800, margin: '0 0 6px' }}>
            SeaGrow
          </h1>
          <p style={{ color: '#64748b', fontSize: 14, margin: 0 }}>
            Sistem Monitoring Budidaya Rumput Laut
          </p>
        </div>

        {/* Card */}
        <div style={{
          background: '#ffffff', borderRadius: 20, padding: '36px 32px',
          boxShadow: '0 4px 24px rgba(0,0,0,0.06), 0 1px 4px rgba(0,0,0,0.04)',
          border: '1px solid #e2e8f0',
        }}>
          <h2 style={{ color: '#334155', fontSize: 18, fontWeight: 700, margin: '0 0 24px' }}>
            Masuk ke Dashboard
          </h2>

          <form onSubmit={submit}>
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', color: '#475569', fontSize: 13,
                fontWeight: 600, marginBottom: 8 }}>Username</label>
              <input className="lg-input" placeholder="Masukkan username" value={u}
                onChange={e => setU(e.target.value)} required autoFocus />
            </div>

            <div style={{ marginBottom: 24 }}>
              <label style={{ display: 'block', color: '#475569', fontSize: 13,
                fontWeight: 600, marginBottom: 8 }}>Password</label>
              <input className="lg-input" type="password" placeholder="Masukkan password"
                value={p} onChange={e => setP(e.target.value)} required />
            </div>

            {error && (
              <div style={{
                background: '#fef2f2', border: '1px solid #fecaca',
                borderRadius: 10, padding: '12px 14px', marginBottom: 20,
                color: '#dc2626', fontSize: 13, fontWeight: 500,
              }}>⚠️ {error}</div>
            )}

            <button className="lg-btn" type="submit" disabled={loading}>
              {loading ? 'Masuk...' : 'Masuk'}
            </button>
          </form>
          

          <p style={{ textAlign: 'center', color: '#94a3b8', fontSize: 12,
            marginTop: 20, marginBottom: 0 }}>
            Default: admin / admin123
          </p>
        </div>
      </div>
    </div>
  );
}
