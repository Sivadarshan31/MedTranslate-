async function request(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }
  return res;
}

async function requestJson(url, options = {}) {
  const res = await request(url, options);
  if (res.status === 204) return null;
  return res.json();
}

function buildQuery(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== null && v !== undefined && v !== "") {
      qs.set(k, String(v));
    }
  });
  const str = qs.toString();
  return str ? `?${str}` : "";
}

export const api = {
  // General & Health
  getHealth: () => requestJson("/health"),
  getDbHealth: () => requestJson("/health/db"),
  getLanguages: () => requestJson("/api/languages"),

  // Speech-to-Text
  speechToText: ({ file, languageCode, sessionId }) => {
    const form = new FormData();
    form.append("file", file);
    form.append("language_code", languageCode);
    if (sessionId) form.append("session_id", String(sessionId));
    return requestJson("/api/speech-to-text", { method: "POST", body: form });
  },

  // Translation
  translateText: ({ text, sourceLanguage, targetLanguage, sessionId }) =>
    requestJson("/api/translate/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        source_language: sourceLanguage,
        target_language: targetLanguage,
        session_id: sessionId || null,
      }),
    }),

  // Text-to-Speech (returns Blob + X-Request-ID)
  textToSpeech: async ({ text, languageCode, sessionId }) => {
    const res = await request("/api/text-to-speech", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        language_code: languageCode,
        session_id: sessionId || null,
      }),
    });
    const blob = await res.blob();
    return {
      blob,
      requestId: res.headers.get("X-Request-ID"),
    };
  },

  // Consultation Sessions
  createSession: ({ title, doctorLanguage = "en-IN", patientLanguage = "hi-IN" }) =>
    requestJson("/api/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: title || null,
        doctor_language: doctorLanguage,
        patient_language: patientLanguage,
      }),
    }),

  listSessions: ({ limit = 50, offset = 0 } = {}) =>
    requestJson(`/api/sessions${buildQuery({ limit, offset })}`),

  getSessionDetail: (sessionId) => requestJson(`/api/sessions/${sessionId}`),

  deleteSession: (sessionId) =>
    requestJson(`/api/sessions/${sessionId}`, { method: "DELETE" }),

  // Activity History
  listTranscriptions: ({ sessionId, limit = 25, offset = 0 } = {}) =>
    requestJson(`/api/history/transcriptions${buildQuery({ session_id: sessionId, limit, offset })}`),

  listTranslations: ({ sessionId, limit = 25, offset = 0 } = {}) =>
    requestJson(`/api/history/translations${buildQuery({ session_id: sessionId, limit, offset })}`),

  listTtsRecords: ({ sessionId, limit = 25, offset = 0 } = {}) =>
    requestJson(`/api/history/tts${buildQuery({ session_id: sessionId, limit, offset })}`),

  // AI Prescription (Ollama / Qwen 2.5)
  generatePrescription: ({ sessionId, doctorNotes }) =>
    requestJson("/api/prescription/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: sessionId || null,
        doctor_notes: doctorNotes,
      }),
    }),

  approvePrescription: (prescriptionId, payload) =>
    requestJson(`/api/prescription/${prescriptionId}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  rejectPrescription: (prescriptionId, rejectionReason) =>
    requestJson(`/api/prescription/${prescriptionId}/reject`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rejection_reason: rejectionReason }),
    }),

  getPrescription: (prescriptionId) =>
    requestJson(`/api/prescription/${prescriptionId}`),

  getPrescriptionsBySession: (sessionId, includePending = true) =>
    requestJson(`/api/prescription/session/${sessionId}${buildQuery({ include_pending: includePending })}`),
};
