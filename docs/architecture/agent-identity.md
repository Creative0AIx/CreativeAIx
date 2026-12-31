# Identidade Visual dos Agentes (mascotes 3D, PNGs de reserva e olhos vivos)

Este documento descreve a arquitetura visual, os PNGs de reserva, a personalização (mascote, cor, movimento e apelido) e o motor de animação de olhos e corpo dos agentes no frontend do Creative AIx (`ui/`).

Os personagens são mascotes 3D desenhados em WebGL2 (`ui/src/lib/m3d/`, `Mascot3D.tsx`), com peças
definidas em `ui/src/lib/mascot.ts`. As imagens PNG descritas abaixo valem onde não há personagem 3D ou WebGL2.

## 1. Entrada do AI Research Lab (`LabHub`)

A tela de entrada do **AI Research Lab** (`ui/src/views/lab/LabHub.tsx`, cartões `Agentes`, `Experimentos` e `Memória`) mostra os mesmos mascotes 3D do resto do app; as ilustrações antigas em meio-tom foram removidas junto com o modo Arte. Os mascotes também aparecem:
- Na subpágina interna **`AI Research Lab → Abrir agentes`** (`AgentList`), nas bancadas individuais (`LabView`) e na criação de novos agentes (`NewAgentDialog`);
- Na tela inicial **`Nova conversa`** (`TaskView`), nos cabeçalhos de autoria e etapas da conversa;
- No modal **`Memória dos agentes`**, em **`Histórico`**, **`Atividade`**, **`MiniChat`** e na **`#galeria`**.

## 2. Correspondência de IDs e PNGs transparentes (`RGBA`)

Os identificadores internos do núcleo (`MAESTRO`, `FILE`, `CODE`, `DATA`, `DESKTOP`, `WEB`) são preservados integralmente em `ui/src/lib/agents.ts`. Todos os arquivos em `ui/public/agents/` são **PNGs RGBA com fundo 100% transparente** (`alpha = 0` nas bordas externas, descontaminação cromática contra halos claros e sombra de contato suave em canal alfa puro):

| ID estável | Nome padrão | Papel funcional | PNG completo (`512×512`) | Miniatura (`128×128`) |
| --- | --- | --- | --- | --- |
| `MAESTRO` | Maestro | Coordena tarefas e especialistas | `CreativeAIx_Agente_Maestro.png` | `@sm.png` |
| `FILE` | Arquivos | Lê e organiza documentos | `CreativeAIx_Agente_Arquivos.png` | `@sm.png` |
| `CODE` | Código | Desenvolve e revisa código | `CreativeAIx_Agente_Codigo.png` | `@sm.png` |
| `DATA` | Dados | Analisa e interpreta dados | `CreativeAIx_Agente_Dados.png` | `@sm.png` |
| `DESKTOP` | Desktop | Atua nos aplicativos do computador | `CreativeAIx_Agente_Desktop.png` | `@sm.png` |
| `WEB` | Web | Pesquisa e atua no navegador | `CreativeAIx_Agente_Web.png` | `@sm.png` |

## 3. Personalização (`agentCustomization.ts`, `AgentCustomizerDialog.tsx`, `MascotPicker.tsx`)

A escolha vale na hora, fica em `localStorage` (`creative-aix.agent-visuals.v3`) e é a mesma na janela principal e no `MiniChat`. A janela de criar agente (`AgentFormDialog`) usa o mesmo `MascotPicker`; ali o mascote vai no campo `icon` do perfil (`art:WEB` ou `mod:...`), validado também em `app/core/agent_profiles.py`.

- **Áreas do `MascotPicker`:** Originais, Montar e, onde houver, Movimento.
  - *Originais* (`ART_AGENTS`): os personagens do app (`CHARACTERS`), na cor atual. Um original novo entra em `CHARACTERS`, `ART_AGENTS`, `NAMES` (`MascotPicker`), `RENDERS` (`mascot.ts`) e `ICONS` (`agent_profiles.py`).
  - *Montar* (`MascotBuilder`): peça por peça, um grupo de cada vez (`GROUPS`), com as listas longas divididas em `SETS` de até sete. Uma opção nova entra em `MASCOT_PARTS` e no `SETS` da peça. O dado sorteia um mascote e a cor dele.
  - A janela tem altura fixa e só a lista rola. Toda opção aparece sempre: a que não tem efeito agora fica apagada (`idle`), porque sumir com ela mexeria no resto da tela.
- **Cor:** 30 cores prontas ou um HEX próprio, só em Montar › Corpo. Vai direto no material do 3D; as imagens de reserva não mudam de cor.
- **Movimento (`AGENT_MOTION_PRESETS`):** Imersivo, Só olhos, Flutuante, Brincalhão, Surfe, Pulinho, Gelatina e Estático.
- **Nome de exibição:** não altera o ID interno. `Restaurar padrão` desfaz tudo.

### Como um mascote é guardado e desenhado

- O texto é `mod:` seguido das peças na ordem de `MASCOT_PARTS`. **A leitura é por posição: peça nova entra sempre no fim.** Textos de 10 a 14 peças continuam valendo. A cabeça redonda dos originais é `shape = classico`; o que saiu da escolha (silhuetas e olhos de traço simples) é trocado pelo mais parecido em `RETIRED`.
- Os olhos são sempre os mesmos, desenhados no shader. `eyes` é a cor da íris e `look` só muda a pálpebra (`LOOKS`, em `scene.ts`); `natural` acompanha a sobrancelha e a boca.
- `m3d/shape.ts` guarda cada silhueta como um contorno 2D inflado. A mesma fórmula dá a malha, a frente do rosto, a volta do pescoço e o assento do chapéu; `drape` veste nela as peças desenhadas para a cabeça redonda.
- `m3d/scene.ts` monta a cena; `m3d/eyewear.ts` tem óculos e sobrancelhas; `m3d/headwear.ts`, fedora, gorro, boina e cabelo; `m3d/surfwear.ts`, os chapéus, colares e objetos de surfe e de rua; `m3d/kit.ts`, o que todos usam.
- As medidas dos originais (cabeça de raio 1) vêm das artes de referência. A cabeça redonda é vista de frente, como nelas; as outras silhuetas, um pouco de cima (`Scene.tilt`).
- `scene.ts` guarda cada peça já modelada (`piece`), com a chave do que muda aquela peça: trocar os óculos refaz só os óculos. Os buffers da placa vivem o mesmo tempo que a peça.
- `MascotThumb` desenha as miniaturas em fatias menores que um quadro e guarda o resultado; olhos, boca e óculos são vistos de perto (`focus`).
- Sem WebGL2, os originais aparecem como imagem parada (`RENDERS`, `ui/public/agents/CreativeAIx_Mascote_*`) e, para os montados, `ModularMascot` desenha um SVG com a mesma silhueta, cor e olhos; parte dos enfeites novos só existe em 3D.

### Esfera e formas antigas

A esfera e as silhuetas anteriores (cubo, cápsula, prisma...) não existem mais. O que estava salvo com elas vira `PLAIN_MASCOT`, o mascote mais simples, com a mesma cor, nome e movimento. A troca acontece na leitura, na interface e no núcleo.

## 4. Motor de Olhar, Piscada e Acessibilidade (`agentGaze.ts` + `agentExecution.ts`)

- **Zero re-renders por quadro:** um único controlador `requestAnimationFrame` compartilhado (`registerLiveAvatar`) calcula o vetor suave em direção ao cursor (ou micro-olhares curiosos quando o mouse repousa), piscadas naturais (`155 ms`) e a virada da cabeça, e entrega a pose ao `Mascot3D`, que redesenha o canvas, nos avatares `>= 36 px`. Atrás de uma janela aberta (`data-aria-hidden`) o mascote para: cada quadro dele refaria o desfoque da tela inteira.
- **Estados reais de execução (`deriveAgentExecution`):** `awaiting_approval` e estados terminais interrompem imediatamente qualquer pulso de atividade, e eventos atrasados de outro `run_id` são descartados.
- **Economia e acessibilidade:** `wirePageVisibility()` (`data-page-hidden="true"`), `[data-motion="off"]`, `prefers-reduced-motion: reduce` e o modo `Estático` pausam integralmente o loop `rAF` e as animações CSS (`0% CPU`), mantendo contraste WCAG AA (`>= 4.5:1`) nos temas escuro e claro.
