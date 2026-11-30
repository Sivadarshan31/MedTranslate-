import { useEffect, useState } from "react";
import { api } from "../api/client";

const SAMPLE_NOTES =
  "Patient complains of fever and sore throat since 2 days. Diagnosed with acute pharyngitis. Prescribed Paracetamol 650mg twice daily for 3 days after meals, and Azithromycin 500mg once daily for 3 days. Advise warm saline gargles and plenty of fluids.";

export default function PrescriptionPanel({ sessionId, externalNote, selectedPrescription, onActivity, notify }) {
  const [doctorNotes, setDoctorNotes] = useState("");
  const [rx, setRx] = useState(null);
  const [diagnosis, setDiagnosis] = useState("");
  const [medications, setMedications] = useState([]);
  const [adviceText, setAdviceText] = useState("");
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (externalNote?.text) {
      setDoctorNotes((prev) => (prev.trim() ? `${prev.trim()}\n${externalNote.text}` : externalNote.text));
    }
  }, [externalNote]);

  useEffect(() => {
    if (selectedPrescription) {
      syncDraftState(selectedPrescription);
    }
  }, [selectedPrescription]);

  function syncDraftState(data) {
    setRx(data);
    setDiagnosis(data.diagnosis || "");
    setMedications((data.medications || []).map((m) => ({ ...m })));
    setAdviceText((data.advice_and_instructions || []).join("\n"));
  }

  async function handleGenerate() {
    if (!doctorNotes.trim()) {
      notify("Enter doctor consultation notes first.", "error");
      return;
    }
    setGenerating(true);
    try {
      const data = await api.generatePrescription({ sessionId, doctorNotes });
      syncDraftState(data);
      notify("Prescription draft generated (PENDING_REVIEW).", "success");
      onActivity?.();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setGenerating(false);
    }
  }

  function updateMed(idx, field, value) {
    setMedications((prev) => prev.map((m, i) => (i === idx ? { ...m, [field]: value } : m)));
  }

  function addMed() {
    setMedications((prev) => [
      ...prev,
      {
        name: "",
        dosage: "Needs clarification",
        frequency: "Needs clarification",
        duration: "Needs clarification",
        instructions: "None specified",
      },
    ]);
  }

  function removeMed(idx) {
    setMedications((prev) => prev.filter((_, i) => i !== idx));
  }

  async function handleApprove() {
    if (!rx?.id) return;
    setSaving(true);
    try {
      const advice = adviceText
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
      const updated = await api.approvePrescription(rx.id, {
        diagnosis: diagnosis.trim(),
        medications,
        advice_and_instructions: advice,
      });
      syncDraftState(updated);
      notify(`Prescription #${updated.id} approved.`, "success");
      onActivity?.();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setSaving(false);
    }
  }

  async function handleReject() {
    if (!rx?.id) return;
    const reason = window.prompt("Reason for rejecting draft:", "Needs manual revision");
    if (reason === null) return;
    setSaving(true);
    try {
      const updated = await api.rejectPrescription(rx.id, reason.trim() || "Rejected by physician");
      syncDraftState(updated);
      notify(`Prescription #${updated.id} rejected.`, "info");
      onActivity?.();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setSaving(false);
    }
  }

  const isEditable = rx?.approval_status === "PENDING_REVIEW" && rx?.id != null;

  return (
    <div className="card">
      <div className="card-header">
        <h2>3. AI Prescription Draft</h2>
        <span className="badge badge-accent">Ollama &middot; Qwen 2.5</span>
      </div>
      <div className="card-body">
        <div className="field">
          <div className="label-row">
            <label htmlFor="doctor-notes">Doctor Consultation Notes</label>
            <button className="btn-link" type="button" onClick={() => setDoctorNotes(SAMPLE_NOTES)}>
              Load Sample
            </button>
          </div>
          <textarea
            id="doctor-notes"
            rows={4}
            value={doctorNotes}
            onChange={(e) => setDoctorNotes(e.target.value)}
            placeholder="Enter doctor's consultation statements, symptoms, diagnosis, and prescribed medications..."
          />
        </div>

        <div className="action-row">
          <button className="btn btn-primary" type="button" disabled={generating} onClick={handleGenerate}>
            {generating ? "Generating via Ollama..." : "Generate Prescription Draft"}
          </button>
        </div>

        {rx && (
          <div className="rx-card">
            <div className="rx-header">
              <div>
                <span className="rx-id">Draft #{rx.id ?? "Unsaved"}</span>
                <span className={`status-badge ${rx.approval_status}`}>{rx.approval_status}</span>
              </div>
              {rx.approved_at ? (
                <span className="muted-text">Approved: {new Date(rx.approved_at).toLocaleString()}</span>
              ) : (
                rx.created_at && (
                  <span className="muted-text">{new Date(rx.created_at).toLocaleString()}</span>
                )
              )}
            </div>

            <div className="field">
              <label htmlFor="rx-diagnosis">Diagnosis</label>
              <input
                id="rx-diagnosis"
                type="text"
                value={diagnosis}
                disabled={!isEditable}
                onChange={(e) => setDiagnosis(e.target.value)}
              />
            </div>

            <div className="field">
              <label>Symptoms</label>
              <div className="chip-list">
                {rx.symptoms?.length ? (
                  rx.symptoms.map((s, i) => (
                    <span key={i} className="chip">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted-text">None explicitly stated</span>
                )}
              </div>
            </div>

            {rx.clarifications_needed?.length > 0 && (
              <div className="alert-box">
                <strong>Clarifications Needed:</strong>
                <ul>
                  {rx.clarifications_needed.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="field">
              <div className="label-row">
                <label>Medications</label>
                {isEditable && (
                  <button className="btn-link" type="button" onClick={addMed}>
                    + Add Medication
                  </button>
                )}
              </div>
              <div className="table-wrap">
                <table className="med-table">
                  <thead>
                    <tr>
                      <th>Medicine</th>
                      <th>Dosage</th>
                      <th>Frequency</th>
                      <th>Duration</th>
                      <th>Instructions</th>
                      {isEditable && <th></th>}
                    </tr>
                  </thead>
                  <tbody>
                    {medications.map((med, idx) => (
                      <tr key={idx}>
                        {["name", "dosage", "frequency", "duration", "instructions"].map((field) => (
                          <td key={field}>
                            <input
                              type="text"
                              value={med[field] || ""}
                              disabled={!isEditable}
                              onChange={(e) => updateMed(idx, field, e.target.value)}
                            />
                          </td>
                        ))}
                        {isEditable && (
                          <td>
                            <button
                              className="btn-link danger-link"
                              type="button"
                              onClick={() => removeMed(idx)}
                              title="Remove medication"
                            >
                              &times;
                            </button>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="field">
              <label htmlFor="rx-advice">Advice &amp; Instructions (one per line)</label>
              <textarea
                id="rx-advice"
                rows={2}
                value={adviceText}
                disabled={!isEditable}
                onChange={(e) => setAdviceText(e.target.value)}
              />
            </div>

            {rx.disclaimer && <p className="disclaimer">{rx.disclaimer}</p>}

            {isEditable && (
              <div className="action-row">
                <button className="btn btn-success" type="button" disabled={saving} onClick={handleApprove}>
                  Approve &amp; Save
                </button>
                <button className="btn btn-danger-outline" type="button" disabled={saving} onClick={handleReject}>
                  Reject Draft
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
