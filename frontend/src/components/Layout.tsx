import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import type { ReactNode } from 'react';
import { clearToken, getUsername } from '../config/api';

/** Ikon SVG stroke — mengikuti warna teks induknya lewat currentColor. */
const icon = (path: ReactNode) => (
  <svg
    className="w-5 h-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"
  >
    {path}
  </svg>
);

const IconMonitor = icon(
  <>
    <path d="M4 18a8 8 0 1 1 16 0" />
    <path d="M12 18l4.2-5" />
    <circle cx="12" cy="18" r="1.3" fill="currentColor" stroke="none" />
  </>
);
const IconControl = icon(
  <>
    <path d="M5 21v-7M5 10V3M12 21v-10M12 7V3M19 21v-4M19 13V3" />
    <path d="M2.5 14h5M9.5 11h5M16.5 17h5" />
  </>
);
const IconCalendar = icon(
  <>
    <rect x="3" y="5" width="18" height="16" rx="2" />
    <path d="M3 10h18M8 3v4M16 3v4" />
    <circle cx="12" cy="15" r="1.3" fill="currentColor" stroke="none" />
  </>
);
const IconLogout = icon(
  <>
    <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
    <path d="M16 17l5-5-5-5M21 12H9" />
  </>
);
const IconWave = (
  <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="white"
       strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M2 7c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2" />
    <path d="M2 13c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2" />
    <path d="M2 19c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2" />
  </svg>
);

const NAV = [
  { to: '/monitoring',     label: 'Monitoring',   desc: 'Kondisi air',     icon: IconMonitor },
  { to: '/control',        label: 'Kontrol',      desc: 'Jaring & motor',  icon: IconControl },
  { to: '/input_schedule', label: 'Input Jadwal', desc: 'Siklus budidaya', icon: IconCalendar },
];

export default function Layout({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const username = getUsername() ?? 'pengguna';

  const logout = () => {
    clearToken();
    navigate('/login', { replace: true });
  };

  /**
   * Item aktif diberi TIGA penanda sekaligus — latar terang, batang putih di tepi
   * kiri, dan tebal huruf — bukan warna saja, supaya tetap terbaca di layar redup
   * maupun oleh mata yang sulit membedakan warna.
   */
  const navClass = ({ isActive }: { isActive: boolean }) =>
    [
      'group relative flex items-center gap-3 mx-3 px-3 py-2.5 rounded-xl transition-all duration-200',
      isActive
        ? 'bg-white/15 text-white font-semibold shadow-sm'
        : 'text-teal-50/80 hover:bg-white/10 hover:text-white',
    ].join(' ');

  return (
    <div className="flex flex-col md:flex-row min-h-screen">
      {/*
        `md:sticky md:h-screen` penting: tanpa itu sidebar ikut memanjang setinggi
        halaman, sehingga kartu user & tombol Logout (yang memakai mt-auto) terdorong
        ke dasar halaman dan baru terlihat setelah scroll sampai bawah.
      */}
      <aside
        className="w-full md:w-64 md:sticky md:top-0 md:h-screen md:shrink-0
                   text-white flex flex-col overflow-y-auto
                   bg-gradient-to-b from-teal-700 via-teal-600 to-emerald-600
                   md:shadow-xl md:shadow-teal-900/20"
      >
        {/* Bar atas — hanya mobile */}
        <div className="flex items-center justify-between px-5 py-4 md:hidden">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-white/15 ring-1 ring-white/25 grid place-items-center">
              {IconWave}
            </div>
            <h1 className="text-2xl font-bold tracking-tight">SeaGrow</h1>
          </div>
          <button
            onClick={() => setOpen(o => !o)}
            aria-label="Buka menu" aria-expanded={open}
            className="p-2 rounded-lg hover:bg-white/15 transition"
          >
            <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              {open
                ? <path strokeLinecap="round" d="M6 6l12 12M18 6L6 18" />
                : <path strokeLinecap="round" d="M4 6h16M4 12h16M4 18h7" />}
            </svg>
          </button>
        </div>

        <nav className={`${open ? 'block' : 'hidden'} md:flex md:flex-col flex-1 pb-4`}>
          {/* Brand — hanya desktop */}
          <div className="hidden md:flex flex-col items-center px-6 pt-7 pb-6">
            <div className="w-16 h-16 rounded-2xl bg-white/15 ring-1 ring-white/25
                            grid place-items-center shadow-lg shadow-teal-900/20">
              <div className="scale-125">{IconWave}</div>
            </div>
            <h2 className="mt-3 text-2xl font-bold tracking-tight">SeaGrow</h2>
            <p className="text-xs text-teal-50/70">Sistem Monitoring Budidaya</p>
          </div>

          <div className="hidden md:block h-px mx-5 bg-white/15" />

          <p className="hidden md:block px-6 pt-5 pb-2 text-[11px] font-semibold
                        tracking-widest uppercase text-teal-50/50">
            Menu
          </p>

          <ul className="space-y-1 mt-1 md:mt-0">
            {NAV.map(({ to, label, desc, icon }) => (
              <li key={to}>
                <NavLink to={to} className={navClass} onClick={() => setOpen(false)}>
                  {({ isActive }) => (
                    <>
                      {/* Batang penanda aktif */}
                      <span
                        className={`absolute left-0 top-1/2 -translate-y-1/2 w-1 rounded-r-full bg-white
                                    transition-all duration-200 ${isActive ? 'h-7' : 'h-0'}`}
                      />
                      {icon}
                      <span className="flex flex-col leading-tight">
                        <span className="text-[15px]">{label}</span>
                        <span className={`text-[11px] ${isActive ? 'text-teal-50/80' : 'text-teal-50/50'}`}>
                          {desc}
                        </span>
                      </span>
                    </>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>

          {/* Bawah: identitas user + logout */}
          <div className="mt-auto px-3 pt-5">
            <div className="h-px mx-2 mb-4 bg-white/15" />

            <div className="flex items-center gap-3 mx-1 mb-2 px-3 py-2.5 rounded-xl bg-white/10">
              <div className="w-9 h-9 rounded-full bg-white/20 ring-1 ring-white/25
                              grid place-items-center font-bold uppercase shrink-0">
                {username.charAt(0)}
              </div>
              <div className="min-w-0">
                <p className="text-sm font-semibold truncate">{username}</p>
                <p className="text-[11px] text-teal-50/60 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-300 animate-pulse" />
                  Terhubung
                </p>
              </div>
            </div>

            <button
              onClick={logout}
              className="w-full flex items-center gap-3 px-3 py-2.5 mx-1 rounded-xl
                         text-teal-50/80 hover:bg-red-500/25 hover:text-white transition-colors duration-200"
            >
              {IconLogout}
              <span className="text-[15px] font-medium">Logout</span>
            </button>

            <p className="hidden md:block mt-4 px-3 text-[11px] text-teal-50/40">
              © 2024 SeaGrow
            </p>
          </div>
        </nav>
      </aside>

      <main className="flex-1 p-6 bg-slate-200">{children}</main>
    </div>
  );
}
