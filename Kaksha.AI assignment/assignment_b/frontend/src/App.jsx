import React, { useEffect, useMemo, useState } from 'react';
import { Link, Route, Routes } from 'react-router-dom';
import OverviewPage from './pages/OverviewPage';
import StudentDetailPage from './pages/StudentDetailPage';
import ExplorablePage from './pages/ExplorablePage';

const API_BASE = 'http://127.0.0.1:8000';

export default function App() {
  const [config, setConfig] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/config`)
      .then((res) => res.json())
      .then(setConfig)
      .catch(() => setConfig({}));
  }, []);

  const schoolName = useMemo(() => config?.schoolName || 'Teacher Dashboard', [config]);
  const showExplorable = config?.showExplorableExplanation === 'true';

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>{schoolName}</h1>
          <p>Teacher dashboard prototype</p>
        </div>
        <nav className="nav-links">
          <Link to="/">Overview</Link>
          {showExplorable && <Link to="/explorable">Explorable Explanation</Link>}
        </nav>
      </header>

      <Routes>
        <Route path="/" element={<OverviewPage apiBase={API_BASE} config={config || {}} />} />
        <Route path="/students/:id" element={<StudentDetailPage apiBase={API_BASE} config={config || {}} />} />
        {showExplorable && <Route path="/explorable" element={<ExplorablePage />} />}
      </Routes>
    </div>
  );
}
