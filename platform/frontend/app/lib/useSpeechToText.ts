"use client";
import { useCallback, useEffect, useRef, useState } from "react";

// The Web Speech API is not in TypeScript's DOM types.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Recognizer = any;

/**
 * Dictation through the browser's speech recognition. Each finished phrase is
 * passed to `onText`; the caller appends it to an editable text box, so the
 * transcript can be corrected before it is scored.
 */
export function useSpeechToText(onText: (text: string) => void) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const recognizer = useRef<Recognizer>(null);
  const handler = useRef(onText);
  handler.current = onText;

  useEffect(() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const w = window as any;
    setSupported(Boolean(w.SpeechRecognition || w.webkitSpeechRecognition));
    return () => recognizer.current?.abort();
  }, []);

  const stop = useCallback(() => recognizer.current?.stop(), []);

  const start = useCallback(() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const w = window as any;
    const Recognition = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Recognition) return;
    const instance = new Recognition();
    instance.lang = "en-US";
    instance.continuous = true;
    instance.interimResults = false;
    instance.onstart = () => setListening(true);
    instance.onend = () => setListening(false);
    instance.onerror = () => setListening(false);
    instance.onresult = (event: Recognizer) => {
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) handler.current(event.results[i][0].transcript.trim());
      }
    };
    recognizer.current = instance;
    instance.start();
  }, []);

  return { supported, listening, start, stop };
}
