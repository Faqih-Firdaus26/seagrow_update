import { useState } from 'react';
import { getToken, clearToken } from './config/api';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!getToken());

  const handleLogin  = () => setLoggedIn(true);
  const handleLogout = () => { clearToken(); setLoggedIn(false); };

  return loggedIn
    ? <Dashboard onLogout={handleLogout} />
    : <Login onLogin={handleLogin} />;
}
