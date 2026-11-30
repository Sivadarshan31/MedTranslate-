import { useCallback, useEffect, useState } from "react";
import { api } from "./api/client";
import HistoryPanel from "./components/HistoryPanel";
import PrescriptionPanel from "./components/PrescriptionPanel";
import SpeechPanel from "./components/SpeechPanel";
import TranslatePanel from "./components/TranslatePanel";

const DEFAULT_LANGUAGES = [
  { code: "hi", regionCode: "hi-IN", name: "Hindi" },
  { code: "en", regionCode: "en-IN", name: "English" },
];

export default function App() {
  const [apiOk, setApiOk] = useState(null);
  const [dbOk, setDbOk] = useState(null);
  const [languages, setLanguages] = useState(DEFAULT_LANGUAGES);
  const [sessions, setSessions] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [toasts, setToasts] = useState([]);
  const [translatorDraft, setTranslatorDraft] = useState(null);
  const [noteDraft, setNoteDraft] = useState(null);
  const [selectedRx, setSelectedRx] = useState(null);

  const notify = useCallback((message, type = "info") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  }, []);

  const triggerRefresh = useCallback(() => setRefreshKey((k) => k + 1), []);

  const loadSessions = useCallback(async () => {
    try {
      const list = await api.listSessions();
      setSessions(list);
    } catch {
      setSessions([]);
    }
  }, []);

  useEffect(() => {
    api.getHealth().then(() => setApiOk(true)).catch(() => setApiOk(false));
    api
      .getDbHealth()
      .then((d) => setDbOk(d.status === "connected"))
      .catch(() => setDbOk(false));
    api
      .getLanguages()
      .then((d) => {
        if (d.supported_languages?.length) {
          setLanguages(
            d.supported_languages.map((l) => ({
              code: l.code,
              regionCode: l.code.includes("-") ? l.code : `${l.code}-IN`,
              name: l.name,
            }))
          );
        }
      })
      .catch(() => {});
    loadSessions();
  }, [loadSessions]);

  async function handleCreateSession() {
    const title = window.prompt(
      "Enter consultation title (optional):",
      `Consultation ${new Date().toLocaleTimeString()}`
    );
    if (title === null) return;
    try {
      const created = await api.createSession({ title: title.trim() || null });
      await loadSessions();
      setSessionId(created.id);
      triggerRefresh();
      notify(`Created session #${created.id}`, "success");
    } catch (err) {
      notify(err.message, "error");
    }
  }

  async function handleDeleteSession() {
    if (!sessionId) return;
    if (!window.confirm(`Delete consultation session #${sessionId} and its records?`)) return;
    try {
      await api.deleteSession(sessionId);
      setSessionId(null);
      await loadSessions();
      triggerRefresh();
      notify(`Deleted session #${sessionId}`, "success");
    } catch (err) {
      notify(err.message, "error");
    }
  }

  return (
    <>
      <header className="topbar">
        <div className="topbar-brand">
          <div className="logo-mark" aria-hidden="true">
            +
          </div>
          <div>
            <h1>MediTranslate</h1>
            <p className="subtitle">Multilingual Doctor–Patient Assistant &amp; AI Prescription Drafts</p>
          </div>
        </div>

        <div className="topbar-controls">
          <div className="status-pills">
            <span className={`pill ${apiOk === null ? "pill-muted" : apiOk ? "pill-ok" : "pill-err"}`}>
              API: {apiOk === null ? "Checking..." : apiOk ? "Healthy" : "Offline"}
            </span>
            <span className={`pill ${dbOk === null ? "pill-muted" : dbOk ? "pill-ok" : "pill-err"}`}>
              DB: {dbOk === null ? "Checking..." : dbOk ? "PostgreSQL" : "Disconnected"}
            </span>
          </div>

          <div className="session-bar">
            <select
              aria-label="Consultation Session"
              value={sessionId ?? ""}
              onChange={(e) => setSessionId(e.target.value ? Number(e.target.value) : null)}
            >
              <option value="">No active session (standalone)</option>
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  #{s.id} — {s.title || `Session #${s.id}`} ({s.doctor_language} ↔ {s.patient_language})
                </option>
              ))}
            </select>
            <button className="btn btn-secondary btn-sm" type="button" onClick={handleCreateSession}>
              + New Session
            </button>
            <button
              className="btn btn-danger-outline btn-sm"
              type="button"
              disabled={!sessionId}
              onClick={handleDeleteSession}
            >
              Delete
            </button>
          </div>
        </div>
      </header>

      <div className="toast-container" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.type}`}>
            {t.message}
          </div>
        ))}
      </div>

      <main className="container">
        <div className="grid-2col">
          <section className="stack">
            <SpeechPanel
              sessionId={sessionId}
              languages={languages}
              onTranscribed={triggerRefresh}
              onUseInTranslator={(text, lang) => setTranslatorDraft({ text, lang, key: Date.now() })}
              onAddToNotes={(text) => setNoteDraft({ text, key: Date.now() })}
              notify={notify}
            />
            <TranslatePanel
              sessionId={sessionId}
              languages={languages}
              externalDraft={translatorDraft}
              onActivity={triggerRefresh}
              notify={notify}
            />
          </section>

          <section className="stack">
            <PrescriptionPanel
              sessionId={sessionId}
              externalNote={noteDraft}
              selectedPrescription={selectedRx}
              onActivity={triggerRefresh}
              notify={notify}
            />
          </section>
        </div>

        <HistoryPanel
          sessionId={sessionId}
          refreshKey={refreshKey}
          onSelectPrescription={(rx) => setSelectedRx(rx)}
          notify={notify}
        />
      </main>
    </>
  );
}
