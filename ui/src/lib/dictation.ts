// O que fazer com o que foi ditado: inserir no cursor (sem enviar) ou avisar. Sem React nem DOM, testável.

export type DictationOrigin = "principal" | "mini";
export type Heard = { origin?: string; text?: string; reason?: string };
export type DraftField = { value: string; selectionStart: number | null };

/** Devolve o aviso a mostrar ("" quando o texto entrou) ou null quando o ditado é de outra janela. */
export function applyDictation(
  heard: Heard,
  origin: DictationOrigin,
  device: string,
  field: DraftField | null,
  insert: (text: string) => boolean,
): string | null {
  if (heard.origin !== origin) return null;
  if (!heard.text) {
    return heard.reason === "error"
      ? "Não consegui transcrever. O rascunho continua aqui; tente de novo."
      : `Não ouvi nada. Confira o microfone${device ? ` “${device}”` : ""}.`;
  }
  // separa do que já estava escrito antes do cursor
  const before = field?.value.slice(0, field.selectionStart ?? field.value.length) ?? "";
  const inserted = !!field && insert(before && !/\s$/.test(before) ? ` ${heard.text}` : heard.text);
  // sem caixa agora (tarefa em andamento): o que foi ouvido não se perde
  return inserted ? "" : `Ouvi: “${heard.text}”`;
}
