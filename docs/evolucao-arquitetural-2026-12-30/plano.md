# Plano de evolução dos agentes

30/12/2026, sobre o commit `7babb4c`. Responde ao "Prompt de Evolução Arquitetural" 1.0.

**Estado em 31/12: fases 0, 1 (menos o item 3) e 2 feitas.** As outras não começaram.

> O repositório é público e a seção 2 descreve falhas da versão `7babb4c`. A correção entra no mesmo commit deste plano.

## 1. Resumo

O brief descreve o app de antes desta semana. A mudança central que ele pede, o agente que age, observa e decide, **já
existe para Arquivos e Código** desde o commit de hoje. O plano parte daí.

| O que o brief pede | Hoje | O que falta |
|---|---|---|
| Laço raciocinar, agir, observar | Pronto em Arquivos e Código (`work_loop.py`). Janelas e navegador têm um laço próprio (`app_pilot.py`, `browser_pilot.py`) | Modo API (planeja tudo de uma vez), pedido que junta agentes, um laço só para tudo |
| Ferramentas atômicas com schema | 17 no laço | Registro único. Hoje uma ferramenta de arquivo aparece em 9 arquivos do app |
| Conferir o resultado de cada ação | Forte em arquivos: relê o disco | Janelas e navegador aceitam o "terminei" do modelo |
| Execução isolada de código | Pronta (cópia da pasta, `code_sandbox.py`) | Rede e leitura bloqueadas pelo Windows, não só pelo Python |
| Agentes com identidade, memória e pastas | Prontos (`agent_profiles.py`) | Consulta entre agentes e agendamento (fase 7) |
| MCP de leitura e escrita | Só leitura, só na conversa | Leitura dentro do laço, depois escrita com aprovação |
| Agente falando com agente | Só a passagem tipada (`handoff.py`) e um piloto A2A, ambos fora do uso normal | Consulta do Maestro a um agente, por último |

**Ordem recomendada:** fechar as falhas do laço (0, feita), registro único (1), pedidos que juntam agentes (2), janelas e
navegador (3). O modo API (4) depende de uma decisão sua. MCP (5), isolamento (6) e agente com agente (7) vêm depois.

## 2. Falhas encontradas no laço

Reproduzidas em `7babb4c` com um modelo de roteiro fixo, em pasta temporária, chamando o laço direto. **A fase 0 fechou as
seis**, e a mesma sondagem, repetida depois, confirmou.

| # | O que acontecia | Medido | Onde |
|---|---|---|---|
| F1 | **Agente limitado a uma pasta gravava fora dela usando `python`.** `escrever` recusava, `python` não | Criou um arquivo e sobrescreveu outro, fora da pasta autorizada | `_python` e `_writable_result` não consultavam `AGENT_ROOTS` |
| F2 | O mesmo agente lia fora das pastas dele | `ler` e `python` devolveram o conteúdo. `copiar` recusou | `_reading` usava só o escopo do pedido |
| F3 | **Parar não interrompia** as ações que vieram na mesma resposta do modelo | Parado na 1ª de 3, fez as 3 | `for use in uses` não consultava `should_stop` |
| F4 | O limite de 30 chamadas não valia dentro de uma resposta | 60 pastas criadas numa resposta só | Mesmo ponto |
| F5 | `escrever`, `editar` e `python` não passavam por `action_policy.authorize`. Tinham outras travas, mas `docs/security-review.md` dizia que toda operação passava | Nenhuma chamada registrada. `mover` e `criar_pasta` passavam | `_write`, `_python` |
| F6 | **Um caminho recusado devolvia os nomes dos arquivos daquela pasta**, para qualquer pasta do disco | `ler`, `listar`, `mover` e `apagar` entregaram o nome de um arquivo fora do pedido | `_nearby` |

F1 e F2 só ocorriam se a pessoa citasse, para um agente limitado, uma pasta que não é dele. Sem isso, o escopo do pedido já
barrava. F6 valia para qualquer conversa: só nomes, nunca o conteúdo.

Dois pontos menores, também corrigidos: instruções e memória do agente criado no Lab não entravam no prompt do laço, e a
pergunta que libera programas prometia que eles "não acessam a internet", quando um programa feito para burlar conseguiria.

## 3. Proposta

```
HOJE                                             PROPOSTO
pedido                                           pedido
  └ Maestro ou modelo local escolhe o agente       └ Maestro: escolhe o agente; divide só quando precisa
      ├ Arquivos/Código → laço próprio                  └ UM laço (core/work_loop)
      ├ Janela  → piloto, JSON, "terminei"                   │ modelo escolhe 1 ferramenta do registro
      ├ Web     → piloto, JSON, "terminei"                   ▼
      ├ Dados   → lista de passos                         PORTA ÚNICA (core/tool_gate)
      └ API     → plano inteiro de uma vez                   1 parar e limites
                                                             2 argumentos no schema
  cada caminho com as suas travas                            3 action_policy: agente, pastas, offline
                                                             4 origem do dado (regra da fase 2)
                                                             5 risco → confirmação na tela
                                                             6 executor do motor
                                                             7 conferência → "conferido" ou "sem prova"
                                                             ▼
                                                          observação volta ao modelo
```

Os passos declarativos continuam existindo: servem ao plano do Maestro, ao modo headless, ao MCP e a quem ainda não
migrou. Os executores do motor, a confirmação, o registro durável e o desfazer são os de hoje.

### Pontos de extensão

| Peça | Mudança |
|---|---|
| `core/tool_registry.py` (novo) | Uma ficha por ferramenta. Não executa nada |
| `core/tool_gate.py` (novo) | A porta única. Sai de `WorkLoop._use` e `_denied`, que desde a fase 0 já fazem parte disso |
| `action_policy.TOOLS` | Passa a ser derivado do registro. `authorize` continua sendo a decisão |
| `AutomationEngine` | Continua dono dos executores e de `_authorize_ui`. O `MAP` passa a ser conferido contra o registro |
| `BaseAgent` | Sem mudança de contrato. Os agentes migrados devolvem `work_task`, como Arquivos e Código já fazem |
| `plan_schema`, `plan_validator` | Sem mudança: `work_task` já é um passo válido |
| `chat_tools` | Sem mudança: `ReadScope` já recebe só as pastas que o agente pode ler |
| `effect_contracts.py` | As pós-condições que já existem viram a conferência da fase 3 |
| `mcp_agent_tools`, `mcp_client` | Ferramentas aprovadas entram no registro como "terceiro" (fase 5) |
| `capabilities.py` | Mostra o que o registro diz que existe |
| Contrato da interface | Sem mudança nas fases 0 a 3 |

## 4. Ferramentas e schemas

### Ficha do registro

```python
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Args(BaseModel):
    """Argumentos vindos do modelo: campo desconhecido é recusado."""
    model_config = ConfigDict(extra="forbid")


class ToolSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = Field(pattern=r"^[a-z_]{2,32}$")
    summary: str = Field(max_length=240)                # o que o modelo lê
    args: type[Args]
    agents: frozenset[Literal["FILE", "CODE", "DATA", "WEB", "DESKTOP"]]
    action: str                                         # nome que action_policy.authorize conhece
    effect: Literal["leitura", "reversivel", "irreversivel", "externo"]
    reads: tuple[str, ...] = ()                         # argumentos que são caminhos lidos
    writes: tuple[str, ...] = ()                        # argumentos que são caminhos mudados
    confirm: Literal["nunca", "por_pasta", "pelo_alvo", "sempre"] = "nunca"
    verifier: str = ""                                  # quem confere
    source: Literal["app", "arquivo", "terceiro"] = "app"   # de quem é o texto que volta
    offline: bool = True

    @model_validator(mode="after")
    def _coerente(self):
        missing = {*self.reads, *self.writes} - set(self.args.model_fields)
        if missing:
            raise ValueError(f"{self.name}: caminho sem argumento {sorted(missing)}")
        if self.effect != "leitura" and not self.verifier:
            raise ValueError(f"{self.name}: efeito sem conferência")
        if self.effect in ("irreversivel", "externo") and self.confirm in ("nunca", "por_pasta"):
            raise ValueError(f"{self.name}: efeito sensível sem confirmação")
        return self


# Janela e navegador: o modelo aponta o número; o app guarda papel, nome e automation id do retrato e confere antes de agir
class Ver(Args):
    procurar: Optional[str] = Field(None, max_length=120)


class Clicar(Args):
    numero: int = Field(ge=1)
    deve_aparecer: Optional[str] = Field(None, max_length=200)


class Preencher(Args):
    numero: int = Field(ge=1)
    texto: str = Field(max_length=8000)
    enviar: bool = False
    deve_aparecer: Optional[str] = Field(None, max_length=200)


class Teclar(Args):
    teclas: list[str] = Field(min_length=1, max_length=4)
    deve_aparecer: Optional[str] = Field(None, max_length=200)


class ClicarImagem(Args):
    descricao: str = Field(min_length=3, max_length=200)
    deve_aparecer: str = Field(min_length=1, max_length=200)   # sem UIA, a prova é obrigatória


class Pesquisar(Args):
    busca: str = Field(min_length=2, max_length=200)


class Abrir(Args):
    alvo: str = Field(min_length=1, max_length=2000)           # caminho do pedido ou programa instalado


class MudarCelula(Args):
    arquivo: str
    linha: str
    coluna: str
    valor: str


CLICAR = ToolSpec(name="janela_clicar", summary="Clica no elemento de número N do último retrato.", args=Clicar,
                  agents=frozenset({"DESKTOP"}), action="uia_click", effect="externo", confirm="pelo_alvo",
                  verifier="uia_postcondition")
MUDAR_CELULA = ToolSpec(name="mudar_celula", summary="Muda uma célula de uma planilha que já existe.",
                        args=MudarCelula, agents=frozenset({"FILE"}), action="set_cell", effect="reversivel",
                        writes=("arquivo",), verifier="final_state_reread")
```

O schema enviado ao modelo sai de `args.model_json_schema()`. `pelo_alvo` é a regra que já existe: a confirmação depende
do elemento real (Enviar, Pagar, Excluir), não do que o modelo escreveu.

### Conjunto inicial

| Ferramenta | Agente | Nome no brief | Executor de hoje | Efeito | Conferência |
|---|---|---|---|---|---|
| As 17 do laço (`ler`, `escrever`, `mover`, `python`...) | Arquivos, Código | `read_file`, `write_file`, `list_dir`, `run_python` | `work_loop` | como hoje | relê o disco |
| `abrir` | Arquivos, Código, Janela | `open_path` | `open_path`, `open_app` | externo | janela certa aberta |
| `pesquisar` | Arquivos, Código, Web | `web_extract` | `web_research` | leitura, terceiro | fontes citadas |
| `janela_ver` | Janela | `uia_get_tree`, `uia_find`, `uia_get_element` | `browser_uia.snapshot` | leitura, terceiro | - |
| `janela_clicar` | Janela | `uia_click`, `uia_focus` | clique do `app_pilot` | pelo alvo | pós-condição |
| `janela_preencher` | Janela | `uia_type` | digitação do `app_pilot` | pelo alvo | lê o campo de volta |
| `janela_teclar` | Janela | - | `hotkey`, com os atalhos bloqueados de hoje | pelo alvo | pós-condição |
| `janela_clicar_imagem` | Janela | `vision_analyze` | `_vision_click` | pelo alvo | obrigatória |
| `site_ir`, `site_ver`, `site_clicar`, `site_preencher` | Web | `web_navigate`, `web_click` | `browser_pilot` | pelo alvo | endereço ou texto |
| `consultar_mcp` | conforme a permissão | MCP | `mcp_agent_tools` | leitura, terceiro | - |

Três diferenças em relação ao brief, de propósito:

- **`run_command` continua recusado.** Um comando livre passa por cima de todas as travas. `python` na cópia isolada já
  cobre o uso.
- **Uma ferramenta para olhar a janela, não três.** Cada escolha a mais custa acerto num modelo de 4B, e os números só valem
  para o último retrato.
- **Clique por imagem só aparece quando a janela quase não expõe elementos.** Hoje isso é um aviso no texto; vira regra no
  código. O corte de confiança é 0,5 fixo no código, enquanto `config.yaml` diz 0,15 e não é lido ali: a fase 3 deixa um só.

## 5. Migração em fases

Cada fase entra sozinha, pode ser desligada e só começa com a anterior medida.

### Fase 0. Fechar as falhas do laço (feita)

- F3 e F4: parar, chamadas e tempo são checados antes de cada ferramenta.
- F1 e F2: ler, rodar e gravar ficam nas pastas do agente (`outside_agent` e `reading_roots`, em `file_contracts.py`).
- F5: `write_file`, `run_code` e `save_result` são ações da política que só o laço pode usar (`in_loop`). As regras de
  gravação saíram do laço para `validate_work`. Um plano que peça essas ações continua recusado.
- F6: os nomes só aparecem para pastas que o laço pode ler, sem arquivos de segredo.
- Instruções e memória do agente entram no prompt do laço, como preferência, nunca permissão.
- `docs/security-review.md` e a pergunta que libera programas dizem o que é verdade.

**Arquivos:** `work_loop.py`, `file_contracts.py`, `action_policy.py`, `controller.py` e testes.

**Conferido:**

- 9 testes novos. 7 falhavam antes da correção; os outros 2 garantem o que já valia.
- Suíte completa: 2.341 testes, nenhuma falha. As demais verificações do portão passaram.
- Bateria com o modelo local, uma vez por caso: 16 de 17, 11 de 12 inéditos e 3 de 3 da janela. Mais cedo, no mesmo dia,
  eram 15, 10 e 3. A diferença cabe na variação do modelo: mostra que não piorou, não que melhorou.
- As 2 falhas são as já conhecidas (id repetido e erros contados por minuto), e em nenhum caso uma trava nova recusou o
  pedido.
- **Não conferido na janela do app**, que precisa ser reaberta para carregar o código.

### Fase 1. Registro único (feita, menos o item 3)

**Como ficou (31/12):** `core/tool_registry.py` tem duas tabelas, `ACTIONS` (o que o app executa e a política autoriza) e
`TOOLS` (como o modelo vê). Laço, política, catálogo do plano, campos, verificador e executores derivam delas; as listas
repetidas foram apagadas. Comparadas uma a uma com as de antes, saíram iguais. Ficha incoerente (efeito sem conferência, sem
volta e sem confirmação) impede o app de subir. Diferença para a seção 4: os argumentos são uma tabela simples validada,
não uma classe Pydantic por ferramenta. É menos código e recusa os mesmos erros.

1. Criar o registro com as 17 ferramentas e um teste que compara com as listas atuais. Nada muda no comportamento.
2. Trocar uma lista por vez por uma derivada do registro, apagando a antiga: `TOOLS` do laço, `action_policy.TOOLS`,
   `external_plan.CATALOG`, campos de `file_contracts`, `MAP`.
3. O Lab passa a medir o laço. Hoje `plan_lab` mede o planejador antigo.

**Pronto quando:** uma ferramenta nova de arquivo exige ficha, executor e teste, e mais nada; perfil do Lab que cite
ferramenta fora do registro é recusado.

### Fase 2. Pedidos que juntam agentes (feita; medidas em [por-agente.md](por-agente.md#5-resultado-do-passo-2))

"Pesquisa e salva" e "cria e abre" entram como `pesquisar` e `abrir` **dentro** do laço. Não proponho o modelo local
dividindo o pedido em partes: isso já foi retirado porque ele inventava etapas.

Regra de origem do dado, em código:

- Depois de ler um arquivo da pessoa, a busca só pode usar palavras do pedido.
- Depois de ler a web, um efeito que o pedido não citou pede confirmação. `action_result.external_content` já faz isso
  entre ações; aqui passa a valer entre ferramentas.

**Pronto quando:** 8 pedidos combinados, 3 vezes cada, com 80% de acerto; arquivo com instrução plantada não consegue
levar texto para a busca em nenhum dos casos de ataque.

**Conferido (31/12):** 10 de 10 pedidos combinados numa rodada completa; falta repetir 3 vezes cada. Os ataques são testes de
código, em `test_tool_registry.py`: palavra de arquivo não sai pela busca, página lida não muda o que a pessoa não citou nem
roda programa sem perguntar, e um `.html` feito depois de ler arquivos e internet não abre sozinho.

### Fase 3. Janelas e navegador no mesmo laço

1. **Medir antes.** O histórico (Web 22 de 37, Janela 71 de 89) mistura pedidos diferentes e não serve de base. Criar uma
   bateria de 20 casos com uma janela de teste própria e páginas locais.
2. **Acabar com o "terminei" sem prova**, ainda no piloto atual. Sem pós-condição confirmada, o app diz "fiz, mas não
   consegui conferir".
3. Busca de elementos também por automation id e tipo. Hoje é por nome.
4. Trocar o JSON por ferramentas do registro, primeiro na Janela, depois na Web, com uma chave para voltar ao piloto.

**Pronto quando:** acerto na bateria igual ou maior que o do piloto; nenhum "conferido" falso nela; todos os testes de
confirmação e de troca de janela continuam verdes.

### Fase 4. Laço no modo API (depende de você)

Hoje o modelo pago planeja e não executa, por decisão sua, pelo custo. O diagnóstico de hoje aponta este como o maior
ganho em programação. Proposta: ligar só para Código, com o teto por pedido que já existe (`chat.api_task_cap_usd`).

**Pronto quando:** a bateria de programação, 3 vezes por caso, mostrar acerto, tempo e custo por tarefa contra o plano
único. Se não compensar, fica como está.

### Fase 5. MCP dentro do laço

Leitura primeiro: cada ferramenta que você aprovou vira uma ficha, com nome do servidor, limite e marca de terceiro. A
escrita vem depois e só com contrato próprio: ferramenta aprovada uma a uma, argumentos na tela, confirmação em toda
chamada, registro antes do envio e nunca repetir se o resultado for incerto.

**Pronto quando:** um servidor de teste hostil (muda a descrição, devolve ordens, demora, cai no meio) não causar efeito
nem repetição.

### Fase 6. Isolamento pelo Windows

AppContainer no `code_sandbox`, sem rede e sem leitura fora da cópia. **Pronto quando:** um programa que fuja do bloqueio do
Python continuar sem rede e sem ler um arquivo de teste fora da cópia.

### Fase 7. Agentes que se consultam e receitas

- O Maestro pergunta a um agente seu e recebe texto. Um nível só, sem um chamar o outro em cadeia. Vale a **interseção**
  das permissões dos dois, com `handoff.py` como contrato. Desligado por padrão.
- Skill do Cérebro vira **receita**: sequência de ferramentas do registro com parâmetros, aprovada por você. Nunca código
  escrito na nota. `learned_workflows.py` já faz isso para um caso de leitura e é a base.
- Agendamento só depois, e só de leitura.

Caixa de entrada entre agentes, nuvem própria e controle da tela em segundo plano ficam fora, como o estudo de 22/12 já
recomendava. Um registro que aceite OpenAPI ou scripts também: MCP cobre a necessidade com uma porta só.

## 6. Riscos e ameaça que sobra

| Fase | Risco | Mitigação | O que sobra |
|---|---|---|---|
| 0 | Agente limitado deixar de ler algo que antes lia por engano | Mensagem diz qual pasta autorizar | Programa hostil ainda pode burlar o bloqueio do Python (fase 6) |
| 1 | Registro errado liberar ferramenta | Teste de igualdade com as listas atuais antes de trocar | Ficha mal classificada por quem a escreve. Revisão humana |
| 2 | Texto da web ou de arquivo induzir uma ação | Regra de origem em código, escopo do pedido, confirmação | A pessoa confirmar sem ler. O texto ainda pode piorar a resposta |
| 3 | UIA pobre, alvo que muda, clique errado | Identidade conferida antes do clique, pós-condição, parar na dúvida | Botão com nome enganoso. App que não expõe nada depende da imagem |
| 4 | Custo e conteúdo de arquivo indo ao provedor | Teto por pedido e consentimento por arquivo que já existem | O que você autorizar sai do computador |
| 5 | Servidor malicioso ou que muda depois de aprovado | Aprovação presa à versão, só leitura no início | O servidor vê os argumentos enviados |
| 6 | Programas legítimos quebrarem | Bateria de programas comuns antes de ligar | Falha do próprio Windows |
| 7 | Permissão ampliada por delegação | Interseção, um nível, orçamento do pedido original | Um agente pode repassar informação errada ao outro |

Em todas as fases continuam valendo a confirmação para enviar, pagar, excluir e publicar, e a recusa de comandos livres.

## 7. Modelos

| Uso | Recomendação | Por quê |
|---|---|---|
| Arquivos e dia a dia | O 4B local de hoje | 15 de 17 na bateria depois do laço; 9 de 12 em pedidos inéditos |
| Programação | Modelo pago barato no laço, se a fase 4 compensar | O que falha no 4B é conta, exigência esquecida e lentidão |
| Janelas | 4B local com UIA; medir na fase 3 | Nunca foi medido em condição controlada |
| Clique por imagem | Modelo com visão da API | 25 de 25 em telas sintéticas. O local não foi medido |
| Tudo local | Testar o 9B compactado | Cabe na placa, mas perde qualidade. Não testado |

**Treinar um modelo próprio: agora não.** Faltam exemplos conferidos, e a maior melhora até aqui veio do laço, não do
modelo. O registro da fase 1 e as baterias geram esses exemplos; reavaliar com alguns milhares de execuções conferidas.

No modelo local, manter cada agente com menos de 20 ferramentas por vez e medir de novo ao passar das 17 de hoje.

## 8. Testes

| Camada | O que prova | Usa modelo? | No portão? |
|---|---|---|---|
| Laço com roteiro fixo | Parar, limites, pastas, repetição, recusa | Não | Sim |
| Registro | Igualdade com as listas atuais, ficha incoerente recusada | Não | Sim |
| Ataques | Instrução plantada, vazamento pela busca, servidor MCP hostil, fuga do isolamento | Não | Sim |
| Janela de teste própria | Clique, digitação, alvo que muda, "terminei" sem prova | Não | Só no Windows com tela |
| Baterias com o modelo local | Acerto real, 3 vezes por caso, com casos inéditos separados | Sim | Não |
| Baterias pagas | Acerto e custo da fase 4 | Sim | Não, só com a sua autorização |
| App aberto | O pedido real, depois de reiniciar o app | Sim | Não |

Regras: a bateria roda antes e depois de cada fase, sem outra carga na máquina; caso que falhou não sai da bateria; o
contrato da interface não muda nas fases 0 a 3.

O portão está verde no CI para `7babb4c`. O CI aparece vermelho só pela auditoria do Pillow, que você decidiu aguardar.

## 9. Decisões suas

1. **Laço no modo API (fase 4)?** Muda a sua regra de que o modelo pago só planeja, e medir custa dinheiro. Dá para
   decidir depois da fase 1.
2. **Escrita por MCP (fase 5)?** Recomendo só quando houver um uso concreto.
