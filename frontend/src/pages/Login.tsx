import { useState } from 'react';
import Swal from 'sweetalert2';
import { apiLogin, setToken } from '../config/api';

/**
 * Login SeaGrow.
 *
 * Autentikasi tetap ke backend (POST /api/auth/login → JWT), bukan Firebase Auth:
 * endpoint sensor & kontrol jaring dilindungi @jwt_required() yang memverifikasi
 * JWT terbitan backend. Firebase ID token akan ditolak di sana.
 * Karena itu field-nya username, bukan email.
 */
export default function Login({ onLogin }: { onLogin: () => void }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiLogin(username.trim(), password);
      setToken(res.data.token);
      onLogin();
    } catch (err: any) {
      // Bedakan backend mati dari kredensial salah — keduanya sama-sama "gagal"
      // di mata pengguna, tapi solusinya beda jauh.
      const offline = err instanceof TypeError; // fetch gagal → server tak terjangkau
      Swal.fire({
        title: 'Login Gagal',
        text: offline
          ? 'Tidak bisa menghubungi server. Pastikan backend sudah berjalan di port 5001.'
          : err?.message || 'Username atau password salah.',
        icon: 'error',
        confirmButtonColor: '#0d9488', // teal-600
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-r from-blue-50 to-green-50 p-4">
      <div className="w-full max-w-md bg-white p-8 rounded-lg shadow-lg">
        <div className="text-center mb-8">
          {/* Ganti blok ini dengan <img src={logo} .../> kalau sudah punya file logo */}
          <div className="mx-auto mb-4 w-20 h-20 rounded-full bg-teal-600 flex items-center justify-center">
            <svg
              width="40" height="40" viewBox="0 0 24 24" fill="none"
              stroke="white" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M2 7c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2" />
              <path d="M2 13c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2" />
              <path d="M2 19c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2" />
            </svg>
          </div>

          <h2 className="text-3xl font-bold text-teal-600">SeaGrow</h2>
          <p className="text-gray-600">Sistem Monitoring Budidaya</p>
        </div>

        <form onSubmit={submit} className="space-y-6">
          <div>
            <label htmlFor="username" className="block text-lg font-semibold text-gray-700">
              Username
            </label>
            <input
              id="username"
              type="text"
              required
              autoFocus
              autoComplete="username"
              value={username}
              onChange={e => setUsername(e.target.value)}
              className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-lg font-semibold text-gray-700">
              Password
            </label>
            <input
              id="password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="mt-2 w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {loading ? 'Memproses…' : 'Login'}
          </button>
        </form>

        <p className="text-center text-gray-400 text-sm mt-6">
          Default: admin / admin123
        </p>
      </div>
    </div>
  );
}
