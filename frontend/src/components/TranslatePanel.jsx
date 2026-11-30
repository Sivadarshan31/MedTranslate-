import { useEffect, useState } from "react";
import { api } from "../api/client";

export default function TranslatePanel({ sessionId, languages, externalDraft, onActivity, notify }) {
  const [sourceLang, setSourceLang] = useState("en-IN");
  const [targetLang, setTargetLang] = useState("hi-IN");
  const [inputText, setInputText] = useState("");
  const [translated, setTranslated] = useState(null);
  const [audioUrl, setAudioUrl] = useState(null);
  const [translating, setTranslating] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [dictating, setDictating] = useState(false);

  useEffect(() => {
    if (externalDraft?.text) {
      setInputText(externalDraft.text);
      if (externalDraft.lang) {
        setSourceLang(externalDraft.lang);
        setTargetLang(externalDraft.lang === "en-IN" ? "hi-IN" : "en-IN");
      }
    }
  }, [externalDraft]);

  function swapLanguages() {
    setSourceLang(targetLang);
    setTargetLang(sourceLang);
  }

  async function handleTranslate() {
    if (!inputText.trim()) {
      notify("Enter text to translate.", "error");
      return;
    }
    setTranslating(true);
    try {
      const data = await api.translateText({
        text: inputText,
        sourceLanguage: sourceLang,
        targetLanguage: targetLang,
        sessionId,
      });
      setTranslated(data);
      notify("Translation complete.", "success");
      onActivity?.();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setTranslating(false);
    }
  }

  function handleDictate() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      notify("Browser voice dictation is not supported here. Use '1. Speech-to-Text' above.", "error");
      return;
    }
    const recognition = new SpeechRec();
    recognition.lang = sourceLang;
    recognition.interimResults = false;
    recognition.onstart = () => setDictating(true);
    recognition.onend = () => setDictating(false);
    recognition.onerror = (e) => {
      setDictating(false);
      notify(`Dictation error: ${e.error}`, "error");
    };
    recognition.onresult = (e) => {
      const transcript = e.results?.[0]?.[0]?.transcript || "";
      if (transcript) {
        setInputText((prev) => (prev.trim() ? `${prev.trim()} ${transcript}` : transcript));
      }
    };
    recognition.start();
  }

  async function handleSpeak(text, languageCode) {
    if (!text?.trim()) {
      notify("Enter or translate text first before playing speech.", "error");
      return;
    }
    setSpeaking(true);
    try {
      const { blob } = await api.textToSpeech({ text, languageCode, sessionId });
      if (audioUrl) URL.revokeObjectURL(audioUrl);
      setAudioUrl(URL.createObjectURL(blob));
      onActivity?.();
    } catch (err) {
      if (window.speechSynthesis) {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = languageCode;
        window.speechSynthesis.speak(utter);
        notify(`${err.message} Playing via browser speech fallback.`, "info");
      } else {
        notify(err.message, "error");
      }
    } finally {
      setSpeaking(false);
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <h2>2. Translate &amp; Speak</h2>
        <span className="badge">Sarvam Translate + Bulbul TTS</span>
      </div>
      <div className="card-body">
        <div className="lang-swap-row">
          <div className="field">
            <label htmlFor="source-lang">From</label>
            <select id="source-lang" value={sourceLang} onChange={(e) => setSourceLang(e.target.value)}>
              {languages.map((l) => (
                <option key={l.regionCode} value={l.regionCode}>
                  {l.name} ({l.regionCode})
                </option>
              ))}
            </select>
          </div>
          <button className="btn btn-outline btn-icon" type="button" onClick={swapLanguages} title="Swap languages">
            &#8646;
          </button>
          <div className="field">
            <label htmlFor="target-lang">To</label>
            <select id="target-lang" value={targetLang} onChange={(e) => setTargetLang(e.target.value)}>
              {languages.map((l) => (
                <option key={l.regionCode} value={l.regionCode}>
                  {l.name} ({l.regionCode})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="field">
          <label htmlFor="translate-input">Text to Translate</label>
          <textarea
            id="translate-input"
            rows={3}
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Enter doctor or patient statement..."
          />
        </div>

        <div className="action-row">
          <button className="btn btn-primary" type="button" disabled={translating} onClick={handleTranslate}>
            {translating ? "Translating..." : "Translate"}
          </button>
          <button className="btn btn-outline" type="button" disabled={dictating} onClick={handleDictate}>
            {dictating ? "Listening..." : "Dictate Input"}
          </button>
          <button
            className="btn btn-outline"
            type="button"
            disabled={speaking}
            onClick={() => handleSpeak(inputText, sourceLang)}
          >
            {speaking ? "Synthesizing..." : "Listen to Input"}
          </button>
        </div>

        {translated && (
          <div className="result-box">
            <div className="result-header">
              <span>
                Translated ({translated.source_language} &rarr; {translated.target_language})
              </span>
              <div className="mini-actions">
                <button
                  className="btn-link"
                  type="button"
                  disabled={speaking}
                  onClick={() => handleSpeak(translated.translated_text, translated.target_language)}
                >
                  Speak Translation
                </button>
              </div>
            </div>
            <p className="result-text">{translated.translated_text}</p>
          </div>
        )}

        {audioUrl && (
          <div className="audio-box">
            <audio key={audioUrl} src={audioUrl} controls autoPlay />
          </div>
        )}
      </div>
    </div>
  );
}
