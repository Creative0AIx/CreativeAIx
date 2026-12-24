// Inserir texto na caixa de pedido pela ação da pessoa (colar fora do campo, citar, traduzir), sem enviar.

export function composerField(): HTMLTextAreaElement | null {
  return document.querySelector<HTMLTextAreaElement>("textarea[aria-label='Pedido']");
}

/** Insere no cursor (ou no começo) preservando quebras de linha e o desfazer (Ctrl+Z). */
export function insertInComposer(text: string, atStart = false, field = composerField()): boolean {
  if (!field || field.disabled) return false;
  field.focus();
  if (atStart) field.setSelectionRange(0, 0);
  // insertText entra no histórico de desfazer e dispara o input do React; sem ele (testes), troca o valor
  // execCommand escreve no campo com foco: se a caixa está oculta e não o recebeu, não pode cair em outro
  if (document.activeElement !== field || !document.execCommand?.("insertText", false, text)) {
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")?.set;
    const start = field.selectionStart ?? field.value.length;
    setter?.call(field, field.value.slice(0, start) + text + field.value.slice(field.selectionEnd ?? start));
    field.dispatchEvent(new Event("input", { bubbles: true }));
  }
  return true;
}
