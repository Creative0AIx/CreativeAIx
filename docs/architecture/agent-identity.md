# Identidade Visual Imersiva dos Agentes (PNGs Transparentes, Estilo Grok Bot e Olhos Vivos)

Este documento descreve a arquitetura visual, as camadas de PNG transparente, o sistema de personalização inspirado no Grok Bot (cores, formas e apelido) e o motor de animação de olhos e corpo dos agentes no frontend do Creative AIx (`ui/`).

Os personagens (forma `companion`) são mascotes 3D desenhados em WebGL2 (`ui/src/lib/m3d/`, `Mascot3D.tsx`), com peças
definidas em `ui/src/lib/mascot.ts`. As imagens PNG descritas abaixo valem onde não há personagem 3D ou WebGL2.

## 1. Entrada do AI Research Lab (`LabHub`)

A tela de entrada do **AI Research Lab** (`ui/src/views/lab/LabHub.tsx`, cartões `Agentes`, `Experimentos` e `Memória`) mostra os mesmos mascotes 3D do resto do app; as ilustrações antigas em meio-tom foram removidas junto com o modo Arte. Os mascotes também aparecem:
- Na subpágina interna **`AI Research Lab → Abrir agentes`** (`AgentList`), nas bancadas individuais (`LabView`) e na criação de novos agentes (`NewAgentDialog`);
- Na tela inicial **`Nova conversa`** (`TaskView`), nos cabeçalhos de autoria e etapas da conversa;
- No modal **`Memória dos agentes`**, em **`Histórico`**, **`Atividade`**, **`MiniChat`** e na **`#galeria`**.

## 2. Correspondência de IDs e Camadas em PNG Transparente (`RGBA`)

Os identificadores internos do núcleo (`MAESTRO`, `FILE`, `CODE`, `DATA`, `DESKTOP`, `WEB`) são preservados integralmente em `ui/src/lib/agents.ts`. Todos os arquivos em `ui/public/agents/` são **PNGs RGBA com fundo 100% transparente** (`alpha = 0` nas bordas externas, descontaminação cromática contra halos claros e sombra de contato suave em canal alfa puro):

| ID estável | Nome padrão | Papel funcional | PNG completo (`512×512`) | Miniatura (`128×128`) | Camadas animadas (`_base`, `_props`, `_eyes`) | Centro óptico dos olhos |
| --- | --- | --- | --- | --- | --- | --- |
| `MAESTRO` | Maestro | Coordena tarefas e especialistas | `CreativeAIx_Agente_Maestro.png` | `@sm.png` | `_base.png`, `_props.png`, `_eyes.png` | `55.5%`, `45.5%` |
| `FILE` | Arquivos | Lê e organiza documentos | `CreativeAIx_Agente_Arquivos.png` | `@sm.png` | `_base.png`, `_props.png`, `_eyes.png` | `57.1%`, `39.2%` |
| `CODE` | Código | Desenvolve e revisa código | `CreativeAIx_Agente_Codigo.png` | `@sm.png` | `_base.png`, `_props.png`, `_eyes.png` | `53.5%`, `43.0%` |
| `DATA` | Dados | Analisa e interpreta dados | `CreativeAIx_Agente_Dados.png` | `@sm.png` | `_base.png`, `_props.png`, `_eyes.png` | `44.0%`, `39.8%` |
| `DESKTOP` | Desktop | Atua nos aplicativos do computador | `CreativeAIx_Agente_Desktop.png` | `@sm.png` | `_base.png`, `_props.png`, `_eyes.png` | `60.3%`, `41.2%` |
| `WEB` | Web | Pesquisa e atua no navegador | `CreativeAIx_Agente_Web.png` | `@sm.png` | `_base.png`, `_props.png`, `_eyes.png` | `58.9%`, `37.1%` |

## 3. Estúdio de Personalização Estilo Grok Bot (`agentCustomization.ts` + `AgentCustomizerDialog.tsx`)

Cada agente pode ser personalizado pelo usuário com persistência imediata em `localStorage` (`creative-aix.agent-visuals.v1`) e sincronização automática entre a janela principal e o `MiniChat`:
- **10 Cores Seletivas (`AGENT_COLOR_PRESETS`):** `Terra`, `Vermelho`, `Laranja`, `Âmbar`, `Verde`, `Turquesa`, `Azul` (padrão `#2455d6`), `Roxo`, `Rosa` e `Grafite`. A matriz SVG `<feColorMatrix>` recolore apenas `_base.png` (preservando volume 3D, reflexos especulares e sombra preta), enquanto `_props.png` e `_eyes.png` mantêm olhos, livros, órbitas, barras, símbolos `</>` e cursores verde-lima intactos.
- **8 Estilos e Formas (`AGENT_FORM_PRESETS`):** `3D Original` (escultura em PNG transparente) + 7 silhuetas geométricas expressivas inspiradas no Grok Bot (`Esfera`, `Orgânico`, `Cubo`, `Cápsula`, `Prisma`, `Hexa`, `Gota`) com olhos móveis em pílula.
- **5 Modos de Movimento (`AGENT_MOTION_PRESETS`):** `Imersivo` (olhos seguem o cursor e piscam + corpo flutua e inclina em 3D), `Só olhos`, `Flutuante`, `Brincalhão` (reação elástica e salto ao clicar) e `Estático`.
- **Nome de Exibição / Apelido:** permite batizar visualmente cada agente sem alterar seus IDs de roteamento ou políticas de execução, com restauração de 1 clique (`Restaurar padrão`).

## 4. Motor de Olhar, Piscada e Acessibilidade (`agentGaze.ts` + `agentExecution.ts`)

- **Zero re-renders por quadro:** um único controlador `requestAnimationFrame` compartilhado (`registerLiveAvatar`) calcula o vetor suave em direção ao cursor (ou micro-olhares curiosos quando o mouse repousa), piscadas naturais (`155 ms`) e inclinação 3D (`rotateX`/`rotateY`), gravando diretamente variáveis CSS (`--cx-eye-x`, `--cx-eye-y`, `--cx-eye-blink`, `--cx-tilt-x`, `--cx-tilt-y`) nos avatares `>= 36 px`.
- **Estados reais de execução (`deriveAgentExecution`):** `awaiting_approval` e estados terminais interrompem imediatamente qualquer pulso de atividade, e eventos atrasados de outro `run_id` são descartados.
- **Economia e acessibilidade:** `wirePageVisibility()` (`data-page-hidden="true"`), `[data-motion="off"]`, `prefers-reduced-motion: reduce` e o modo `Estático` pausam integralmente o loop `rAF` e as animações CSS (`0% CPU`), mantendo contraste WCAG AA (`>= 4.5:1`) nos temas escuro e claro.
