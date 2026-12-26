export type ChatResponse = { mode: "platform" } | { mode: "api"; model: string } | { mode: "cli"; tool: "claude" | "codex" }
  | { mode: "mcp"; server: string; tool: string };
export interface McpResponseTool {
  name: string;
  permitted?: boolean;
  resources?: Record<string, unknown>;
  inputSchema?: { type?: string; properties?: Record<string, { type?: string }>; required?: string[] };
}
export function modelId(provider: string, model: string): string {
  return provider === "anthropic" || model.startsWith(provider + ":") ? model : `${provider}:${model}`;
}
/** Mesmo contrato de core/chat_response.py; o host revalida antes de cada despacho. */
export function mcpPromptArgument(tool: McpResponseTool): string {
  if (!tool.permitted || Object.keys(tool.resources ?? {}).length || !/chat|ask|respond|answer|complete|completion|generate|message/i.test(tool.name)) return "";
  const schema = tool.inputSchema;
  if (schema?.type !== "object") return "";
  return ["prompt", "message", "question", "text", "query"].find((key) =>
    schema.properties?.[key]?.type === "string" && (schema.required ?? []).every((required) => required === key)) ?? "";
}
