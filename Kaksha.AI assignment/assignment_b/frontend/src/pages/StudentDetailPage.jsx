import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';

export default function StudentDetailPage({ apiBase, config }) {
  const { id } = useParams();
  const [assessments, setAssessments] = useState([]);
  const [notes, setNotes] = useState([]);
  const [assessmentLoading, setAssessmentLoading] = useState(true);
  const [noteLoading, setNoteLoading] = useState(true);
  const [noteText, setNoteText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  useEffect(() => {
    setAssessmentLoading(true);
    fetch(`${apiBase}/students/${id}/assessments`)
      .then((res) => res.json())
      .then((data) => {
        setAssessments(data);
        setAssessmentLoading(false);
      })
      .catch(() => setAssessmentLoading(false));
  }, [apiBase, id]);

  useEffect(() => {
    setNoteLoading(true);
    fetch(`${apiBase}/students/${id}/notes`)
      .then((res) => res.json())
      .then((data) => {
        setNotes(data);
        setNoteLoading(false);
      })
      .catch(() => setNoteLoading(false));
  }, [apiBase, id]);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!noteText.trim() || submitting) return;

    setSubmitting(true);
    setSubmitError('');

    const optimisticNote = {
      id: `temp-${Date.now()}`,
      student_id: Number(id),
      note_text: noteText.trim(),
      timestamp: new Date().toISOString(),
      optimistic: true,
    };

    setNotes((prev) => [optimisticNote, ...prev]);
    const payload = { note_text: noteText };
    const oldText = noteText;
    setNoteText('');

    try {
      const response = await fetch(`${apiBase}/students/${id}/notes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) throw new Error('Failed');

      const saved = await response.json();
      setNotes((prev) => [saved, ...prev.filter((note) => !note.optimistic)]);
    } catch (error) {
      setNotes((prev) => prev.filter((note) => !note.optimistic));
      setNoteText(oldText);
      setSubmitError('Could not save note. Please try again.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="page detail-grid">
      <section className="card">
        <h2>Assessment History</h2>
        {assessmentLoading ? (
          <p>Loading assessments...</p>
        ) : (
          assessments.map((group) => (
            <div key={group.subject} className="subject-block">
              <h3>{group.subject}</h3>
              <ul>
                {group.assessments.map((item) => (
                  <li key={item.id}>
                    <strong>{new Date(item.date).toLocaleDateString()}</strong> — Score: {item.score}
                  </li>
                ))}
              </ul>
            </div>
          ))
        )}
      </section>

      <section className="card">
        <h2>Teacher Notes</h2>
        {config.enableNotes !== 'false' && (
          <form onSubmit={handleSubmit} className="note-form">
            <textarea
              value={noteText}
              onChange={(e) => setNoteText(e.target.value)}
              placeholder="Add a private teacher note"
              rows={4}
            />
            <button type="submit" disabled={submitting || !noteText.trim()}>
              {submitting ? 'Saving...' : 'Save Note'}
            </button>
            {submitError && <p className="error-text">{submitError}</p>}
          </form>
        )}

        {noteLoading ? (
          <p>Loading notes...</p>
        ) : (
          <ul className="notes-list">
            {notes.map((note) => (
              <li key={note.id} className={note.optimistic ? 'note optimistic' : 'note'}>
                <div>{note.note_text}</div>
                <small>{new Date(note.timestamp).toLocaleString()}</small>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
