import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import type { JSX } from 'react';
import { getToken } from './config/api';
import Login from './pages/Login';
import Monitoring from './pages/Monitoring';
import Control from './pages/Control';
import InputSchedule from './pages/InputSchedule';

/** Halaman terlindungi: tanpa JWT, lempar ke /login. */
function RequireAuth({ children }: { children: JSX.Element }) {
  return getToken() ? children : <Navigate to="/login" replace />;
}

function LoginRoute() {
  const navigate = useNavigate();
  if (getToken()) return <Navigate to="/monitoring" replace />;
  return <Login onLogin={() => navigate('/monitoring', { replace: true })} />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginRoute />} />
        <Route path="/monitoring"     element={<RequireAuth><Monitoring /></RequireAuth>} />
        <Route path="/control"        element={<RequireAuth><Control /></RequireAuth>} />
        <Route path="/input_schedule" element={<RequireAuth><InputSchedule /></RequireAuth>} />
        <Route path="*" element={<Navigate to={getToken() ? '/monitoring' : '/login'} replace />} />
      </Routes>
    </BrowserRouter>
  );
}
