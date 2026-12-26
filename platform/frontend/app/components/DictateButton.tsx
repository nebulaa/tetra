import type { useSpeechToText } from "../lib/useSpeechToText";

/** Only where the browser can turn speech into text. */
export default function DictateButton({ speech, disabled }: { speech: ReturnType<typeof useSpeechToText>; disabled: boolean }) {
  if (!speech.supported) return null;
  return (
    <button type="button" onClick={speech.listening ? speech.stop : speech.start} disabled={disabled} aria-pressed={speech.listening} title="Your browser may send the audio to its vendor" className="btn-quiet">
      {speech.listening ? "Stop" : "Dictate"}
    </button>
  );
}
