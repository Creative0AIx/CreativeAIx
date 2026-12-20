import { describe, expect, it } from "vitest";
import { mcpPromptArgument, modelId } from "./chatResponse";

describe("fontes de resposta", () => {
  it("preserva o provedor ao escolher modelos com nomes iguais", () => {
    expect(modelId("ollama", "qwen3")).toBe("ollama:qwen3");
    expect(modelId("openrouter", "qwen/qwen3")).toBe("openrouter:qwen/qwen3");
    expect(modelId("openai", "openai:gpt-5-mini")).toBe("openai:gpt-5-mini");
  });
  it("não confunde leitura de arquivo ou servidor não autorizado com resposta MCP", () => {
    const tool = { name: "chat", permitted: true, inputSchema: { type: "object", properties: { prompt: { type: "string" } }, required: ["prompt"] } };
    expect(mcpPromptArgument(tool)).toBe("prompt");
    expect(mcpPromptArgument({ ...tool, permitted: false })).toBe("");
    expect(mcpPromptArgument({ ...tool, name: "read_file" })).toBe("");
    expect(mcpPromptArgument({ ...tool, resources: { prompt: ["C:/private"] } })).toBe("");
    expect(mcpPromptArgument({ ...tool, inputSchema: { ...tool.inputSchema, required: ["prompt", "path"] } })).toBe("");
  });
});
