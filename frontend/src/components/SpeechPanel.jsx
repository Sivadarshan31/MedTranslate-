import { useRef, useState } from "react";
import { api } from "../api/client";

export default function SpeechPanel({ sessionId, languages, onTranscribed, onUseInTranslator, onAddToNotes, notify }) {
  const [languageCode, setLanguageCode] = useState("hi-IN");
  const [selectedFile, setSelectedFile] = useState(null);
  const [recordedBlob, setRecordedBlob] = useState(null);
  const [recording, setRecording] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const fileInputRef = useRef(null);

  async function toggleRecording() {
    if (recording && recorderRef.current) {
      recorderRef.current.stop();
      setRecording(false);
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      notify("Microphone recording is not supported in this browser.", "error");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        setRecordedBlob(new Blob(chunksRef.current, { type: "audio/webm" }));
        setSelectedFile(null);
        if (fileInputRef.current) fileInputRef.current.value = "";
        stream.getTracks().forEach((t) => t.stop());
        notify("Recording captured. Click 'Transcribe Audio'.", "success");
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch (err) {
      notify(`Mic error: ${err.message}`, "error");
    }
  }

  async function handleTranscribe() {
    const file =
      selectedFile ||
      (recordedBlob ? new File([recordedBlob], "recording.webm", { type: "audio/webm" }) : null);
    if (!file) {
      notify("Upload an audio file or record from microphone first.", "error");
      return;
    }
    setLoading(true);
    try {
      const data = await api.speechToText({ file, languageCode, sessionId });
      setResult(data);
      setRecordedBlob(null);
      notify("Speech transcribed.", "success");
      onTranscribed?.();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <h2>1. Speech-to-Text</h2>
        <span className="badge">Sarvam Saaras v4</span>
      </div>
      <div className="card-body">
        <div className="form-row">
          <div className="field">
            <label htmlFor="stt-lang">Speaker Language</label>
            <select id="stt-lang" value={languageCode} onChange={(e) => setLanguageCode(e.target.value)}>
              {languages.map((l) => (
                <option key={l.regionCode} value={l.regionCode}>
                  {l.name} ({l.regionCode})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="stt-file">Upload Audio (max 30s)</label>
            <input
              ref={fileInputRef}
              id="stt-file"
              type="file"
              accept=".wav,.mp3,.m4a,.ogg,.opus,.flac,.aac,.webm,.amr,.aiff,audio/*"
              onChange={(e) => {
                setSelectedFile(e.target.files?.[0] || null);
                setRecordedBlob(null);
              }}
            />
          </div>
        </div>

        <div className="action-row">
          <button className="btn btn-outline" type="button" onClick={toggleRecording}>
            {recording ? "Stop Recording" : "Record Mic"}
          </button>
          <button className="btn btn-primary" type="button" disabled={loading} onClick={handleTranscribe}>
            {loading ? "Transcribing..." : "Transcribe Audio"}
          </button>
          {recording && <span className="record-indicator">Recording...</span>}
          {!recording && recordedBlob && <span className="muted-text">Mic recording ready</span>}
        </div>

        {result && (
          <div className="result-box">
            <div className="result-header">
              <span>Transcribed ({result.original_language})</span>
              <div className="mini-actions">
                <button
                  className="btn-link"
                  type="button"
                  onClick={() => onUseInTranslator(result.transcribed_text, result.original_language)}
                >
                  Use in Translator
                </button>
                <button
                  className="btn-link"
                  type="button"
                  onClick={() => onAddToNotes(result.transcribed_text)}
                >
                  Add to Doctor Notes
                </button>
              </div>
            </div>
            <p className="result-text">{result.transcribed_text}</p>
          </div>
        )}
      </div>
    </div>
  );
}
