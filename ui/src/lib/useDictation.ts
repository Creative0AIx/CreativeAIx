import { useEffect, useState } from "react";
import { composerField, insertInComposer } from "./composerInsert";
import { applyDictation, type DictationOrigin, type Heard } from "./dictation";
import { core } from "./host";
import { voiceStore } from "./stores";

/** Recebe o texto ditado nesta janela. Devolve o aviso quando ele não entrou na caixa. */
export function useDictation(origin: DictationOrigin): string {
  const [note, setNote] = useState("");
  useEffect(() => {
    const stopHeard = core().on("voiceDictation", (payload: unknown) => {
      const field = composerField();
      const next = applyDictation((payload ?? {}) as Heard, origin, voiceStore.get().device, field,
        (text) => insertInComposer(text, false, field));
      if (next !== null) setNote(next);
    });
    const stopState = core().on("voiceState", (payload: unknown) => {
      if ((payload as { state?: string } | null)?.state === "recording") setNote("");
    });
    return () => { stopHeard(); stopState(); };
  }, [origin]);
  return note;
}
