import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";

const TABS = [
  { id: "session", label: "Session Overview" },
  { id: "transcriptions", label: "Transcriptions" },
  { id: "translations", label: "Translations" },
  { id: "tts", label: "TTS Audio" },
  { id: "prescriptions", label: "Prescriptions" },
];

export default function HistoryPanel({ sessionId, refreshKey, onSelectPrescription, notify }) {
  const [activeTab, setActiveTab] = useState("transcriptions");
  const [includePending, setIncludePending] = useState(true);
  const [loading, setLoading] = useState(false);
  const [rows, setRows] = useState([]);
  const [sessionDetail, setSessionDetail] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      if (activeTab === "session") {
        if (!sessionId) {
          setSessionDetail(null);
        } else {
          setSessionDetail(await api.getSessionDetail(sessionId));
        }
      } else if (activeTab === "transcriptions") {
        setRows(await api.listTranscriptions({ sessionId }));
      } else if (activeTab === "translations") {
        setRows(await api.listTranslations({ sessionId }));
      } else if (activeTab === "tts") {
        setRows(await api.listTtsRecords({ sessionId }));
      } else if (activeTab === "prescriptions") {
        if (!sessionId) {
          setRows([]);
        } else {
          const data = await api.getPrescriptionsBySession(sessionId, includePending);
          setRows(data.prescriptions || []);
        }
      }
    } catch (err) {
      notify(`History error: ${err.message}`, "error");
    } finally {
      setLoading(false);
    }
  }, [activeTab, sessionId, includePending, notify]);

  useEffect(() => {
    loadData();
  }, [loadData, refreshKey]);

  async function handleInspectPrescription(id) {
    try {
      const full = await api.getPrescription(id);
      onSelectPrescription?.(full);
      notify(`Loaded prescription #${id}`, "info");
    } catch (err) {
      notify(err.message, "error");
    }
  }

  return (
    <section className="card history-card">
      <div className="card-header">
        <h2>Session Activity History (PostgreSQL)</h2>
        <div className="action-row">
          {activeTab === "prescriptions" && sessionId && (
            <label className="inline-check">
              <input
                type="checkbox"
                checked={includePending}
                onChange={(e) => setIncludePending(e.target.checked)}
              />
              Include pending/rejected
            </label>
          )}
          <button className="btn btn-secondary btn-sm" type="button" onClick={loadData}>
            Refresh
          </button>
        </div>
      </div>

      <div className="card-body">
        <div className="tabs" role="tablist">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              className={`tab ${activeTab === t.id ? "active" : ""}`}
              onClick={() => setActiveTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="history-content">
          {loading && <p className="muted-text">Loading...</p>}

          {!loading && activeTab === "session" && (
            !sessionId ? (
              <p className="muted-text">Select a consultation session above to inspect its full summary.</p>
            ) : sessionDetail ? (
              <div>
                <p className="muted-text" style={{ marginTop: 0 }}>
                  <strong>{sessionDetail.title || `Session #${sessionDetail.id}`}</strong> &middot;{" "}
                  {sessionDetail.doctor_language} &harr; {sessionDetail.patient_language} &middot; Created{" "}
                  {new Date(sessionDetail.created_at).toLocaleString()}
                </p>
                <div className="summary-grid">
                  <div className="summary-stat">
                    <strong>{sessionDetail.transcriptions?.length || 0}</strong>
                    <span>Transcriptions</span>
                  </div>
                  <div className="summary-stat">
                    <strong>{sessionDetail.translations?.length || 0}</strong>
                    <span>Translations</span>
                  </div>
                  <div className="summary-stat">
                    <strong>{sessionDetail.tts_records?.length || 0}</strong>
                    <span>TTS Clips</span>
                  </div>
                </div>
              </div>
            ) : null
          )}

          {!loading && activeTab === "transcriptions" && (
            <SimpleTable
              headers={["ID", "Session", "Language", "File", "Transcribed Text", "Time"]}
              rows={rows.map((r) => [
                r.id,
                r.session_id ?? "-",
                r.language_code,
                r.filename,
                r.transcribed_text,
                new Date(r.created_at).toLocaleString(),
              ])}
            />
          )}

          {!loading && activeTab === "translations" && (
            <SimpleTable
              headers={["ID", "Session", "Direction", "Original", "Translated", "Time"]}
              rows={rows.map((r) => [
                r.id,
                r.session_id ?? "-",
                `${r.source_language} → ${r.target_language}`,
                r.original_text,
                r.translated_text,
                new Date(r.created_at).toLocaleString(),
              ])}
            />
          )}

          {!loading && activeTab === "tts" && (
            <SimpleTable
              headers={["ID", "Session", "Language", "Speaker", "Text", "Bytes", "Time"]}
              rows={rows.map((r) => [
                r.id,
                r.session_id ?? "-",
                r.language_code,
                r.speaker ?? "-",
                r.input_text,
                r.audio_size_bytes,
                new Date(r.created_at).toLocaleString(),
              ])}
            />
          )}

          {!loading && activeTab === "prescriptions" && (
            !sessionId ? (
              <p className="muted-text">Select a consultation session above to view its prescriptions.</p>
            ) : rows.length === 0 ? (
              <p className="muted-text">No prescriptions found for this session.</p>
            ) : (
              <table className="history-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Status</th>
                    <th>Diagnosis</th>
                    <th>Medications</th>
                    <th>Created</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.id}>
                      <td>{r.id}</td>
                      <td>
                        <span className={`status-badge ${r.approval_status}`}>{r.approval_status}</span>
                      </td>
                      <td>{r.diagnosis}</td>
                      <td>{(r.medications || []).map((m) => `${m.name} (${m.dosage})`).join(", ") || "-"}</td>
                      <td>{r.created_at ? new Date(r.created_at).toLocaleString() : "-"}</td>
                      <td>
                        <button
                          className="btn-link"
                          type="button"
                          onClick={() => handleInspectPrescription(r.id)}
                        >
                          Open / Review
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )
          )}
        </div>
      </div>
    </section>
  );
}

function SimpleTable({ headers, rows }) {
  if (!rows.length) return <p className="muted-text">No records found yet.</p>;
  return (
    <table className="history-table">
      <thead>
        <tr>
          {headers.map((h) => (
            <th key={h}>{h}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((cols, i) => (
          <tr key={i}>
            {cols.map((c, j) => (
              <td key={j}>{c}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
