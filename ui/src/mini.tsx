import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { applyAppearance, wirePageVisibility, type Appearance } from "./lib/appearance";
import { taskStore, wireTaskEvents, wireVoiceEvents } from "./lib/stores";
import { core, demoMode, inApp } from "./lib/host";
import { wireMiniWindow } from "./lib/windowing";
import { useCoreStatus } from "./lib/useCore";
import { Companion } from "./views/mini/Companion";
import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "@fontsource-variable/atkinson-hyperlegible-mono/wght.css";
import "./styles/index.css";

// Janela do mascote companheiro: a conversa continua no canto enquanto o agente usa outro app.

wireVoiceEvents();
if (inApp) wireMiniWindow((s) => taskStore.set(s));
else if (demoMode) wireTaskEvents();

function Mini() {
  const status = useCoreStatus();

  // É usada justamente com o foco em outro app: parada, pareceria travada
  useEffect(() => wirePageVisibility(document, document.documentElement, window, false), []);

  useEffect(() => {
    if (status !== "open") return;
    core().call("appearance").then((a) => applyAppearance(a as Appearance)).catch(() => {});
  }, [status]);

  return <Companion />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Mini />
  </StrictMode>,
);
