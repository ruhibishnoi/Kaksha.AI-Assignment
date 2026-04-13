import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';

export default function OverviewPage({ apiBase, config }) {
  const [students, setStudents] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetch(`${apiBase}/students`)
      .then((res) => res.json())
      .then((data) => {
        if (active) {
          setStudents(data);
          setLoading(false);
        }
      })
      .catch(() => {
        if (active) {
          setError('Could not load students.');
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [apiBase]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return students;
    return students.filter((student) => student.name.toLowerCase().includes(term));
  }, [students, search]);

  return (
    <main className="page">
      <div className="card">
        <div className="row-between">
          <h2>Students</h2>
          <input
            type="text"
            placeholder="Search by name"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="search-input"
          />
        </div>

        {loading && <p>Loading students...</p>}
        {error && <p className="error-text">{error}</p>}

        {!loading && !error && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Grade</th>
                  <th>Average Score</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((student) => (
                  <tr key={student.id}>
                    <td>
                      <Link to={`/students/${student.id}`}>{student.name}</Link>
                    </td>
                    <td>{student.grade_level}</td>
                    <td>{student.average_score.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </main>
  );
}
