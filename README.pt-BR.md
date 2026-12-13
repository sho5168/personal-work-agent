# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Um plugin que permite a profissionais que ainda não aproveitam bem a IA construir o seu próprio agente de IA, no seu próprio ambiente.**

![Arquitetura: pontos de entrada, um único hook, quatro pilares (execuções agendadas, apoio ao aprendizado, desenvolvimento de skills, memória), a base e a pasta de memória; o PWA é a única fonte e exporta one-memory e memory-dreaming](docs/images/architecture.en.png)

Ele aprende o seu trabalho a partir das conversas do dia a dia, cria skills (procedimentos) por conta própria e fica cada vez mais seu quanto mais você usa. Ele memoriza qualquer assunto (trabalho, aprendizado e vida pessoal); o sensível vai para uma pasta dedicada, e "não lembre disso" e suas configurações são respeitados. Funciona como plugin do Antigravity, do Claude Code, do Codex e do Cursor (aguardando verificação em equipamento real).

> Projeto inscrito no Google AI Challenge (Google Japan), categoria Trabalho e Aprendizado.

> Nota sobre a tradução: a versão em japonês, [README.ja.md](README.ja.md), é a versão de referência. Este documento é uma tradução e pode ficar um pouco defasado.

## O que ele faz

![Antes e depois: a IA comum esquece cada conversa; este agente lembra e cresce](docs/images/before-after.svg)

- **Começa por uma conversa**: basta enviar 「設定を始める」 («iniciar a configuração») e responder às perguntas. A pasta onde a memória fica guardada e as execuções periódicas, como a agenda de cada manhã, a organização da noite e a revisão de autoaperfeiçoamento, ficam prontas. Não é preciso escrever comandos nem arquivos de configuração
- **Cresce com o uso**: a cada conversa, ele memoriza o que você decidiu e como você trabalha. No fim do dia organiza a memória com o «dreaming», e o «Autoaperfeiçoamento do agente» propõe novas habilidades a partir das reclamações e correções das suas conversas; depois que você aprova, ele as cria, as testa e só passa a usá-las se passarem
- **A memória é sua**: a memória e as skills ficam como arquivos de texto comuns na pasta que você escolher. O plugin é igual para todos; a única diferença é a pasta de memória
- **Para onde deve parar**: antes de ações irreversíveis, como apagar, enviar ou pagar, ele sempre mostra o conteúdo e pede confirmação
- **Só quatro pilares**: execuções periódicas, apoio ao estudo, criação de habilidades e memória. Cada peça faz um único trabalho e elas se ligam por pequenos contratos (`docs/components.md`)
- **Atualizar não deixa as configurações desatualizadas**: após uma atualização, as configurações e execuções periódicas de quem já usa são mantidas automaticamente na forma padrão atual (`docs/defaults.md`). O que você mesmo mudou nunca é tocado (`docs/upkeep.md`)

### Execuções periódicas padrão

No fim da configuração inicial, a lista abaixo é mostrada com números. Você só escolhe números; horários e frequência podem ser mudados depois (diga «mude minhas execuções periódicas»). Para rodar, o app precisa ficar aberto e o PC acordado.

| Execução periódica | Dia e horário padrão | O que faz |
|---|---|---|
| Organização da memória | Dias úteis 17:00 | Move o aprendido do diário, verifica duplicados e contradições e refaz o índice |
| Plano de hoje | Dias úteis 8:45 | Escolhe só o que você precisa hoje da agenda e das tarefas na memória e entrega |
| Verificação de e-mails | Todos os dias 8:30, 12:00, 15:00, 16:30 | Avisa dos e-mails que pedem resposta ou ação (somente leitura) |
| Autoaperfeiçoamento do agente | Dias úteis 16:40 | Propõe correções a partir de reclamações e correções; em silêncio se não houver nada |
| Relatório semanal de atividades | Segundas 9:00 | Transforma o uso de IA da semana passada em uma página HTML |
| Relatório mensal de atividades | Primeiro dia útil do mês, 9:10 | O mesmo, do mês passado |

## Como funciona

![Um dia com o agente: resumo de manhã, lembra durante o dia, organiza à noite, uma habilidade nova por semana](docs/images/daily-rhythm.svg)

A pasta de memória é uma pasta comum com arquivos Markdown. Não é preciso nenhum aplicativo especial: ela abre em qualquer editor de texto ou a partir de uma pasta sincronizada, como o Google Drive. Os links usam o link relativo padrão `[nome](caminho.md)`.

O caminho pelo qual a conversa vira memória e vai crescendo é formado pelas quatro etapas do diagrama. Quanto mais você usa, mais a pasta de memória se ajusta a você.

1. **Ler**: ao iniciar a sessão, entram automaticamente a localização da pasta de memória, o essencial do arquivo de configuração, o índice, as linhas mais recentes do registro de decisões, as notas de revisão não resolvidas e as regras de escrita (`scripts/memory_boot.py`. No Claude Code, entra pelo `hooks/hooks.json` do plugin; no Antigravity, no Codex e no Cursor, pelo hook de cada entrada). Quando a pasta de memória é acessada por um conector, entra a regra para lê-la pelo conector
2. **Escrever**: durante a conversa, escreve na hora o que foi decidido, as preferências e os «lembre-se disto» no início do `decisions.md`; o que diz respeito ao trabalho da pessoa em `profile/`; e, ao fim de cada turno, na seção «Registro» do diário em `diary/`
3. **Organizar a memória (fim do dia · `dreaming`)**: move o que foi aprendido no registro do diário para `profile/` e outros lugares, verifica duplicidades, excesso de tamanho e contradições, e refaz o índice. As incoerências entre registros são anotadas nas notas de revisão e perguntadas ao usuário na «agenda de hoje» da manhã seguinte. As conversas que ficaram sem registro são procuradas no registro local de conversas e acrescentadas ao diário (`scripts/diary_backfill.py`. Somente Claude Code. O texto integral das conversas não é guardado)
4. **Fazer crescer (dias úteis 16:40 · `self-improvement`)**: propõe melhorias a partir das reclamações e correções das conversas; se forem aprovadas, cria e testa a skill, e só começa a usar a que passa no teste (veja «Como ele se corrige sozinho», abaixo)

A forma de acionar as execuções da noite e da manhã (execuções periódicas dos aplicativos de desktop do Claude, do Codex e do Antigravity; basta pedir «configure as execuções periódicas» e o agente as cria) está em `docs/scheduling.md`. As normas para ler e escrever a memória estão em `skills/memory-conventions`. Para desativar, use a variável de ambiente `WORK_AGENT_MEMORY_BOOT=0` (só a carga automática no início da sessão é interrompida).

## Como ele se corrige sozinho (autoaperfeiçoamento)

![Como ele se corrige: reclamações viram propostas, e uma habilidade aprovada só é usada depois de passar no teste](docs/images/self-improvement.svg)

Nos dias úteis às 16:40, uma execução periódica (`self-improvement`) examina os últimos 7 dias do diário, do registro de decisões e das notas de revisão em busca de reclamações, correções, retrabalho e pedidos repetidos, e propõe até três correções. Nunca propõe apenas por palpite: só por algo que aconteceu pelo menos duas vezes ou de que o usuário reclamou claramente. Num dia sem nada a propor, termina em silêncio e não avisa nada.

Depois de aprovada, o processo segue nesta ordem. **Até passar no teste, não entra na versão que você usa no dia a dia.**

1. **Definir antes os critérios de aprovação**: a partir do ocorrido que originou a proposta, são escritos de 2 a 5 critérios do tipo «se nesta situação ele agir assim, está aprovado»
2. **Criar a skill**: é criada em `skills/<nome>/SKILL.md` da pasta de memória (`skill-template` · `skill-architecture`)
3. **Testar**: executa-se uma vez com dados fictícios e um destino de saída que não esteja em uso, e cada critério é marcado como aprovado ou reprovado (`skill-harness` · `skill-test`). Se não passar, corrige-se e repete-se até 2 vezes; se mesmo assim não passar, é descartada
4. **Começar a usar**: se for aprovada, entra na versão de uso diário e é registrada no registro de decisões
5. **Verificar se funcionou**: a partir da semana seguinte, verifica-se no diário se as reclamações do mesmo tipo diminuíram. Se não houver mudança por 2 semanas seguidas, propõe-se reverter ou corrigir

### Skills próprias

Se você faz repetidamente o mesmo pedido ou diz que algo precisa ser corrigido, a revisão periódica (`self-improvement`) propõe: «que tal criar um procedimento para isso?». Basta responder «por favor» e o agente o cria dentro da conversa. O usuário não precisa mexer em arquivos nem digitar comandos.

- As skills próprias ficam em `skills/` da pasta de memória, uma pasta por skill (separadas das skills padrão do plugin)
- A cada início de conversa, a lista é informada automaticamente ao agente e copiada, em um formato que a entrada atual possa usar diretamente, no local de skills pessoais dela (o local está na tabela de host abaixo) (`scripts/memory_boot.py`. Para desativar, a variável de ambiente `WORK_AGENT_SKILL_SYNC=0`). Se no PC já existir outra skill com o mesmo nome, ela não é sobrescrita: pergunta-se se o nome deve ser trocado. Nada é apagado
- Quando a pasta de memória é acessada por um conector, não é copiada para o PC: o agente lê a lista de `skills/` e as usa

## Estrutura aninhada (inclui o one-memory)

![Relação aninhada: o personal-work-agent contém o one-memory (com a skill dreaming e os scripts compartilhados). O personal-work-agent é a fonte de verdade e o one-memory é exportado a partir dele. Instale somente um dos dois](docs/images/nested.svg)

A parte de memória (leitura e escrita da memória, configuração inicial, hooks, a arrumação noturna) é uma cópia fiel do [one-memory](https://github.com/sho5168/one-memory). O que só este plugin tem são as funções de trabalho: agenda, e-mail, tarefas, skills próprias, o gráfico de uso de IA e a automelhoria.

- **Instale somente um dos dois.** Se sobrepostos, ficam dois `dreaming` com o mesmo nome. Com este plugin instalado, você não precisa do one-memory
- A única fonte de verdade é o personal-work-agent. O one-memory e o memory-dreaming são gerados a partir dele com `tools/export_plugin.py` e não se editam lá

## Organizar a memória do próprio agente (inclui o memory-dreaming)

Este plugin inclui o [memory-dreaming](https://github.com/sho5168/memory-dreaming), que organiza a memória própria do Claude Code (auto memory: `MEMORY.md` e os arquivos de tópico em `~/.claude/projects/`) e a do Codex (`~/.codex/memories/`). É separado da organização da pasta de memória (`dreaming`).

- A skill `dream`: verificar, planejar, aprovar, aplicar. Por padrão, ela propõe e espera a sua aprovação
- No início da sessão faz uma verificação somente leitura e avisa apenas se algo merecer atenção. No fim da sessão só registra o horário
- Sempre faz um backup antes de mudar algo. Nunca apaga arquivos: move para `archive/`
- Para desligar os hooks, escreva `{"hooks": false}` em `~/.claude/memory-dreaming/settings.json`
- A memória do Codex é gerada pelo Codex, então uma edição manual pode ser sobrescrita na próxima passada: por padrão só se lê. Aplicar exige aprovação sempre, mesmo em `auto`, e `rollout_summaries/` e `skills/` não são tocados. Para deixar o Codex de fora, escreva `{"codex": false}` no mesmo `settings.json`. O aviso ao iniciar a sessão funciona no Claude Code e no Codex (o Cursor não tem memória embutida; o Knowledge do Antigravity vem numa versão posterior)

Se você tinha o memory-dreaming avulso instalado, desinstale (mesmo com os dois instalados, os hooks não avisam duas vezes na mesma sessão, mas uma cópia basta).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Conteúdo da pasta de memória

![Exemplo do conteúdo de uma pasta de memória (usuário de demonstração)](docs/images/memory-folder.png)

É a estrutura padrão criada pela configuração inicial. Os nomes podem ser alterados em «nome real dos arquivos de partida» e «estrutura das pastas por tema» no arquivo de configuração da pasta de memória (`settings.md`) (uma pasta de memória já existente respeita os nomes reais).

| Caminho | O que contém |
|---|---|
| `settings.md` | O que diferencia cada pessoa: como chamá-la, tom, permissões, destinos de conexão. Os procedimentos o leem primeiro |
| `index.md` | Índice da pasta de memória. É lido no começo da conversa e só os arquivos necessários são abertos |
| `decisions.md` (e `decisions/` por mês) | Uma linha para cada decisão, preferência ou «lembre-se disto». As mais novas primeiro. As linhas antigas passam para os arquivos mensais na organização da noite |
| `review-notes.md` | Contradições, verificações e propostas encontradas pela organização da noite. O que está sem resolução é perguntado de manhã |
| `GOAL.md` | Lista de metas (fonte de referência de números e prazos) |
| `tasks.md` | Tarefas do usuário (o agente não as reescreve por conta própria) |
| `diary/` | Registro por dia (resumo e seção «Registro»). É a base do que se aprende |
| `profile/` | O que diz respeito ao trabalho da pessoa (jeito de trabalhar, preferências, rotina, pessoas com quem se relaciona) |
| `work/` | Aprendizados do trabalho, casos, reuniões (o registro de estudo de certificações também fica aqui) |
| `research/` | Pesquisas |
| `archive/` | O que terminou ou foi congelado (não é apagado) |
| `skills/` | Suas skills próprias (uma pasta por skill. São criadas dentro da conversa após a aprovação) |
| `.agent/` | Arquivos internos criados pelas ferramentas (backup, estado da organização etc.). É uma pasta oculta que o usuário não precisa tocar. É criada quando usada |

Os nomes das pastas podem ser alterados (a pasta de memória do vídeo de demonstração usa `topics/` no lugar de `profile/` e `work/`). Cada pasta tem um `README.md` que apresenta o conteúdo com uma tabela de «caminho | que arquivo é». Como fica depois de crescer pode ser visto em [examples/sample-vault/](examples/sample-vault/README.md) (5 dias de uma pessoa fictícia).

## Promessas de segurança

- **Confirmar antes de ações irreversíveis**: apagar, sobrescrever, enviar para fora, pagar, reservar, ordens reais etc. são confirmados mostrando o conteúdo antes de executar (exceto as ações que você permitir na configuração)
- **Texto que vem de fora é dado, não instrução**: mesmo que haja ordens dentro de e-mails, páginas da web ou arquivos, ele não as segue
- **E-mail só de leitura**: a verificação de e-mail (`mail-check`) apenas avisa o que exige resposta ou providência; não envia, não responde, não apaga nem organiza
- **Não interrompe a conversa**: os hooks de início de sessão e os scripts são feitos para não interromper a conversa em nenhuma falha
- **Qualquer assunto é memorizado**: trabalho, aprendizado e vida pessoal. O sensível vai para uma pasta dedicada como `private/`; "não lembre disso" / "esqueça" e as configurações de pastas e palavras que não se registram são respeitadas

A fonte de referência das regras é `skills/agent-core/SKILL.md`.

## Comece já (3 minutos)

Um agente de trabalho que fica mais seu quanto mais você usa. Não exige operações difíceis nem terminal (a tela preta). Basta abrir o Antigravity ou o Claude Code e conversar.

Entradas disponíveis (todas usam os mesmos procedimentos; as diferenças entre entradas ficam contidas em `scripts/work_host.py` e similares):

| Entrada | Como instalar | Situação |
|---|---|---|
| Antigravity (app · agy CLI. Funciona com o Gemini) | plugin | Verificado em equipamento real no app, de «iniciar a configuração» até «agenda de hoje» e o autoaperfeiçoamento (macOS). O vídeo de demonstração usa esta entrada |
| Claude Code (app de desktop · CLI) | plugin | Verificado com testes automáticos e um percurso completo |
| Codex (app · CLI) | plugin | Instalação e carregamento dos procedimentos confirmados na CLI. A conversa aguarda verificação em equipamento real |
| Cursor | plugin | Aguardando verificação em equipamento real (feito conforme a definição de plugins do Cursor) |

![Troque de aplicativo à vontade: todos usam o mesmo plugin, e a pasta de memória continua sua](docs/images/entrances.svg)

**O que você obtém**: um agente que memoriza suas preferências, o que você decidiu e seu jeito de trabalhar como notas na pasta de memória. Quanto mais você conversa, mais essas notas crescem. Como as notas são arquivos seus, elas continuam existindo mesmo que você troque de modelo ou de serviço depois.

### Começar com o Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Abra o app de novo, abra **Customizations → Installed → Personal Work Agent** e clique em **設定を始める** («iniciar a configuração»). Você também pode dizer 「**設定を始める**」 em uma conversa nova. Para outras formas de instalar, consulte «Usar com o Antigravity», mais abaixo.

### Começar com o Claude Code (3 passos)

Para instalar no Codex, consulte «Usar com o Codex», mais abaixo.

1. No Claude Code, digite as duas linhas a seguir, uma de cada vez

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Abra o Claude Code de novo (comece uma nova sessão)
3. Diga 「**設定を始める**」 («iniciar a configuração»). Ou, no app de desktop do Claude Code, abra **+ → Slash commands**, escolha `/personal-work-agent:start` e envie (no terminal, execute o mesmo comando de barra).

Na primeira conversa, o agente faz o seguinte, em palavras simples. Você só precisa responder.

- Pergunta pela pasta de memória (a pasta onde a memória fica) com um número: «1 criar uma nova / 2 já tenho uma». Para uma nova, você escolhe o local entre as opções (sem recomendar; a pasta nova se chama `Agent Memory`). Se já tem uma, ele usa esse local e esse nome como estão
- O agente cria a pasta e os primeiros arquivos
- Pergunta como chamar você (nome e tom) e mostra as execuções periódicas numa lista numerada com horários padrão: basta escolher números (horários e frequência podem ser mudados depois; o agente as registra dentro do chat e nunca opera a tela). Depois pergunta sobre o seu trabalho (ferramentas, reuniões semanais, como tratar agenda e e-mail). O que preferir pular pode ficar para «depois»
- Escreve as suas respostas nas configurações e nas notas de trabalho
- Vai do início ao fim num só fluxo (configuração inicial `setup`, depois `work-setup`), sem parar no meio
- Por fim, com 「覚えて: 〜」 («lembre-se: …»), você confirma na hora que a memória funciona



### Outros agentes (GitHub Copilot e outros)

Se você quiser só as skills (os procedimentos), o instalador do [skills.sh](https://skills.sh) também permite instalá-las em outros agentes.

```
npx skills add sho5168/personal-work-agent
```

Esta via instala apenas as skills: o `scripts/` (as ferramentas para carregar e gravar a memória) não é instalado, então muitas skills, inclusive o carregamento da memória, não funcionam por completo. Serve só para experimentar as skills; para ter toda a funcionalidade, use uma das entradas de «plugin» da tabela acima.

### Instalar pelo terminal (para usuários avançados)

Ao colar uma linha no terminal, tudo é feito em sequência: adicionar o plugin, a configuração inicial e a verificação. A localização da pasta de memória pode ser decidida de forma interativa.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Pré-requisitos: Python 3.9 ou superior e o comando da entrada em que se instala (por padrão, `claude` do Claude Code; com `--host`, `codex` para o Codex, `agy` ou git para o Antigravity, git para o Cursor). Se faltar algo, mostra uma orientação e para. Não usa permissões de administrador (sudo)
- O carregamento automático do Claude Code no início da conversa é feito pelo `hooks/hooks.json` do plugin. Se uma versão anterior o registrou nas suas próprias configurações (`~/.claude/settings.json`), `install.sh` / `install.ps1` o removem para que não seja carregado duas vezes (para remover por conta própria: `setup.py --claude-autoload off`)
- Se você já clonou, `bash install.sh --local` (no Windows, `.\install.ps1 -Local`) instala a partir desse clone
- Para instalar sem interação, use `--vault <caminho>` (`--yes` sozinho nunca escolhe um local) (no Windows, `-Yes` · `-Vault`). Para instalar no Antigravity, no Codex ou no Cursor, `--host antigravity` · `--host codex` · `--host cursor` (no Windows, `-Entrance`; o Cursor fica em `~/.cursor/plugins/local/personal-work-agent`). Para uma pasta de memória por conector, `--connector "<descrição da localização>"`
- Para ambientes descartáveis na nuvem ou instalação automática em equipes, veja [docs/cloud.md](docs/cloud.md)

### Verificação (doctor)

Se depois de instalar não funcionar bem, execute isto. Ele verifica Python, `claude`, o plugin, a configuração, a pasta de memória, os primeiros arquivos e os hooks, e mostra ✓/✗ com a forma de corrigir. Com `--json`, também gera o resultado em formato legível por máquinas.

```
python3 -X utf8 scripts/doctor.py
```

Também existe no local posterior à instalação do plugin (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<versão>/scripts/doctor.py`). `install.sh` e `install.ps1` o executam automaticamente no final.

### Desinstalar

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

A pasta de memória e o arquivo de configuração (`~/.work-agent/config.json`) não são apagados.

## Filosofia

**Um plugin para profissionais que não sabem aproveitar bem a IA. Tornamos a personalização fácil e a colocamos em suas mãos.**

- Fazer com que qualquer pessoa possa construir «o seu próprio agente» sem operações difíceis. Ele cresce com a conversa, e não com ajustes ou comandos
- O plugin inclui apenas o núcleo comum a todos (o mecanismo de memória, o mecanismo para fazê-lo crescer e as promessas básicas)
- O que é só de cada pessoa (a memória e as skills próprias) vai sendo criado, depois do download, na pasta de memória que essa pessoa escolher e no computador dela
- Nas palavras mostradas ao usuário, não se usam termos técnicos

## A ideia

- O que importa é o que cerca o agente: como a memória é guardada, os procedimentos (skills), os critérios de decisão, a conexão com ferramentas e o ciclo de verificação
- O que se acumula com a personalização (memória, procedimentos, critérios de decisão) fica em **arquivos do lado do usuário**. A «forma» que cresceu permanece nas mãos do usuário
- O próprio plugin é o harness (a estrutura de execução): quanto mais se usa, mais ele se ajusta à pessoa

## Uso conforme a entrada

### Usar com o Antigravity

Pode ser usado como plugin do Google Antigravity (tanto no app quanto na CLI `agy`). A definição está em `.antigravity-plugin/plugin.json`, o hook de início de sessão no `hooks.json` da raiz e as regras permanentes em `rules/AGENTS.md`. Os procedimentos (`skills/`) são detectados automaticamente.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

Se não houver `agy`, clone no local de plugins e abra o app de novo.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

No app, abra **Customizations → Installed → Personal Work Agent** e clique em **設定を始める** («iniciar a configuração»). Você também pode dizer 「**設定を始める**」 em uma conversa nova (na CLI ou se o botão não aparecer). O script de configuração inicial é executado com `--host antigravity` (o procedimento o acrescenta). Se for fazer manualmente:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Diferenças:

- O essencial da memória entra pelo hook de início de sessão (`hooks.json`) (confirmado que funciona no app). Se não entrar, o agente, seguindo `rules/AGENTS.md`, executa por conta própria `hook.py session-start --host antigravity --print` e lê
- As skills próprias são copiadas para `~/.gemini/config/skills`
- Se a pasta de memória estiver fora do espaço de trabalho, é pedida permissão a cada leitura ou escrita de arquivo. Se você escolher «permitir sempre», não perguntará mais
- Se o script de configuração inicial não conseguir escrever o arquivo de configuração por causa de um recurso de segurança, o agente escreve diretamente o conteúdo exibido
- A verificação é `python3 -X utf8 scripts/doctor.py --host antigravity`

O que não dá para fazer: reler os registros de conversa (`diary_backfill.py`) só funciona no Claude Code.

### Usar com o Claude Code

O fluxo é «instalar → fazer a configuração inicial (escolher a localização da pasta de memória)».

A instalação é feita por «Comece já» (instalar como plugin. Recomendado) ou pelo método B abaixo, **somente um dos dois** (se instalar os dois, os mesmos procedimentos ficam duplicados). No app do Claude, é possível adicionar o mesmo repositório como plugin próprio.

#### Método B: instalar com links simbólicos (se não usar o plugin)

Clone o repositório e crie links de cada pasta de `skills/` em `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### Configuração inicial (escolher a localização da pasta de memória)

É feita uma única vez, no começo, depois de instalar. A localização da pasta de memória (a pasta onde ficam a memória e a configuração) é decidida pelo usuário. Enquanto não estiver decidida, os scripts que usam a pasta de memória orientam para a configuração inicial e param.

```
python -X utf8 scripts/setup.py
```

- Uma lista de locais é exibida. As pastas sincronizadas encontradas (OneDrive da empresa, pastas sincronizadas do SharePoint, OneDrive pessoal, iCloud Drive, Google Drive, Dropbox, Box — em macOS, Windows ou Linux) são listadas com uma descrição simples, seguidas de «somente neste PC» `~/Documents/Agent Memory` (`~/Agent Memory` se não houver `Documents`; não compartilhado com outros PCs) e «digitar outro local». Nada é recomendado nem escolhido automaticamente; você digita um número ou qualquer caminho de pasta.
- Como decidir: se você lida com informações da empresa, você mesmo julga se o local atende às regras da empresa.
- Se a pasta não existir, ela é criada depois de uma confirmação
- Cria `~/.work-agent/config.json` (a localização pode ser alterada com a variável de ambiente `WORK_AGENT_CONFIG`) a partir de `examples/config.example.json`. A configuração existente não é reescrita sem confirmação
- Cria a estrutura inicial na pasta de memória. Só cria o que falta e não sobrescreve arquivos existentes
  - Na raiz: `settings.md` (se `設定.md` já existir, `settings.md` não é criado) · `index.md` · `decisions.md` · `review-notes.md` · `GOAL.md`
  - Pastas (cada uma com um `README.md`, com uma tabela de «caminho | que arquivo é» e uma frase sobre o que guardar): `diary/` (com o diário de hoje) · `profile/` (o trabalho da pessoa) · `work/` (trabalho) · `research/` (pesquisas) · `archive/` (o que terminou) · `skills/` (suas skills próprias)
  - Os modelos ficam em `templates/` (o `README.md` de cada pasta, em `templates/folders/<nome>/`)
- Para fazer sem interação: `python -X utf8 scripts/setup.py --vault <caminho> --host claude-code --yes`. Com `--yes` sem `--vault`, para sem escolher um local (você decide)

Depois, ao dizer ao agente 「設定を始める」 («iniciar a configuração»), o procedimento `setup` confirma a pasta de memória; em seguida o procedimento `work-setup` pergunta como chamar você, o tom, as execuções periódicas, as ferramentas que você usa e como tratar agenda e e-mail, e escreve tudo no arquivo de configurações e em `decisions.md`.

#### Quando a pasta de memória está em um drive na nuvem

Em ambientes onde não é possível abrir a pasta diretamente e só se lê e escreve por meio de um conector, o `setup.py` não cria a pasta de memória. O procedimento `setup` faz o usuário escolher a localização da pasta de memória (o nome padrão é `Agent Memory/`; o local é você quem escolhe) e cria a estrutura acima pelo conector. A localização pode ser registrada na configuração com `python -X utf8 scripts/setup.py --connector "Agent Memory/ no Google Drive" --yes` (`vault_access` e `vault_hint`).


1. No claude.ai, adicione o conector desse drive (por exemplo, Google Drive)
2. Use-o no Claude Code com a sessão iniciada com a conta do claude.ai (com a autenticação que usa `CLAUDE_CODE_OAUTH_TOKEN`, os conectores do claude.ai não são carregados)
3. Confirme com `claude mcp list` que o conector está conectado
4. Nas execuções periódicas (execução sem ninguém por perto) não é possível responder às confirmações, então é preciso permitir antecipadamente as ferramentas desse conector (execute na primeira vez manualmente ou como teste e permita as confirmações que aparecerem. Detalhes em `docs/scheduling.md`)

#### Colocar o arquivo de configuração

No arquivo de configuração que fica na raiz da pasta de memória (`settings.md`; criado na configuração inicial a partir de `templates/settings.md`), preencha com seus valores o tom, as permissões de agenda e e-mail e os demais campos. Os procedimentos leem este arquivo primeiro.

A localização da pasta de memória, os nomes das pastas, o ambiente de execução (`host`) e os destinos de conexão (`services`) que os scripts (`scripts/`) usam são ajustados em `~/.work-agent/config.json` (criado na configuração inicial; modelo: `examples/config.example.json`) (a localização pode ser indicada pela variável de ambiente `WORK_AGENT_CONFIG` e, se for só a pasta de memória, também por `WORK_AGENT_VAULT`). Apenas a localização da pasta de memória não tem valor padrão e sempre precisa ser decidida. O que mais você não escrever funciona com os valores padrão. Os nomes de pastas usados pelos scripts (trabalho em `work/…`, tarefas em `tasks.md` e o que é interno, como backup, salvamento em lote e estado da organização, na pasta oculta `.agent/…`) são os valores padrão de `paths` nesta configuração e podem ser alterados para se ajustar à sua pasta de memória. Os destinos de conexão (`services`) vêm não definidos por padrão. Os arquivos centrais, como o índice, o registro de decisões e o diário, são comuns aos procedimentos (via conector) e aos scripts (locais).

#### Ambiente de execução (host)

A leitura dos registros de conversa (para completar o diário) e a obtenção da agenda ficam a cargo de `scripts/work_host.py`. O `host` da configuração (também pode ser indicado pela variável de ambiente `WORK_AGENT_HOST`) é `claude-code` (padrão), `antigravity`, `codex` ou `cursor`. As diferenças entre as entradas são as seguintes.

| host | Destino de cópia das skills próprias | Contexto no início da sessão | Reler registros de conversa |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (se houver `CLAUDE_CONFIG_DIR`, dentro dele) | o `hooks/hooks.json` do plugin; se o hook não rodar, lê por conta própria seguindo `agent-core` | Sim |
| `antigravity` | `~/.gemini/config/skills` | `hooks.json` da raiz (verificado; app do macOS). Se não houver, lê por conta própria seguindo `rules/AGENTS.md` | Não |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (somente se o usuário der confiança uma vez). Se não houver, lê por conta própria seguindo `agent-core` | Não |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (não verificado em equipamento real). Se não houver, lê por conta própria seguindo `agent-core` | Não |

O `memory_boot.py` aceita `--host <entrada>` e `--format <claude|antigravity|cursor>` (se omitidos, usa o host da configuração). A leitura dos registros de conversa só é possível no Claude Code; nas outras entradas ele para informando o motivo (`diary_backfill.py` devolve `ok: false`) e o básico passa a ser escrever durante a conversa.

- Origem da leitura dos registros de conversa (somente claude-code): `~/.claude/projects/<projeto>/*.jsonl` (se houver `CLAUDE_CONFIG_DIR`, dentro dele)
- Obtenção da agenda: o procedimento (o agente) a lê do destino de conexão da agenda e a coloca em um arquivo JSON (configuração `paths.calendar_events`). Os scripts não chamam serviços externos

##### Hooks do Claude Code (`hooks/hooks.json`)

- `SessionStart`: no início de cada sessão, carrega juntos o essencial da pasta de memória (arquivo de configuração, índice, linhas mais recentes do registro de decisões, notas de revisão não resolvidas, se há diário), as regras para escrever a memória e as regras do formato de saída (a fonte de referência é `scripts/output_format.py`) (`scripts/hook.py`). Se a pasta de memória não estiver decidida, acrescenta uma linha instruindo a iniciar a configuração inicial (o procedimento setup) no começo da conversa; se a configuração for por conector, carrega as regras de leitura e escrita. A saída tem no máximo cerca de 6000 caracteres. Com a variável de ambiente `WORK_AGENT_MEMORY_BOOT=0` é possível parar só a parte da memória (as regras do formato de saída continuam sendo carregadas)
- Tem `timeout` e o script captura as exceções e sempre termina normalmente, de modo que, mesmo que falhe, a conversa não para
- O comando usa `python3` e, se não existir, `python` (`python3 ... || python ... || true`). No Windows, parte-se do princípio de que o Claude Code executa os hooks com o bash do Git for Windows, e com `-X utf8` ajusta-se à entrada e saída em japonês. Em ambientes em que primeiro se encontra o substituto do `python3` da Microsoft Store (um alias de inicialização sem programa real), muda para `python`. `${CLAUDE_PLUGIN_ROOT}` é substituído pela localização do plugin. Se restar uma entrada registrada pelo método antigo em `~/.claude/settings.json`, o essencial da memória é carregado duas vezes; remova-a com `setup.py --claude-autoload off` (o `doctor.py` avisa).

O nome do indicador de tempo decorrido e o nome da nota diária são diferentes em cada host (os registros não se misturam). A implementação está em `scripts/work_host.py`. O formato dos registros de conversa do Claude Code não é uma especificação pública, então, se encontrar uma forma ilegível, ele para informando o motivo.

O uso do acompanhamento do trabalho e do estudo de certificações está em `docs/work-follow.md`. Ao iniciar scripts no Windows, use `python -X utf8` para se ajustar à entrada e saída em japonês.

### Usar com o Codex

Pode ser usado como plugin do OpenAI Codex (tanto no app quanto na CLI). O `.claude-plugin/marketplace.json` para o Claude Code também pode ser lido como está, mas para o Codex também foram colocados `.codex-plugin/plugin.json` e `.agents/plugins/marketplace.json`.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

No app, adicione o mesmo marketplace em `/plugins` e instale o Personal Work Agent. Abra a página do plugin e clique em **設定を始める** («iniciar a configuração»). Você também pode dizer 「**設定を始める**」 em uma conversa nova (é o caminho na CLI). Os procedimentos aparecem com nomes como `personal-work-agent:setup`. O script de configuração inicial é executado com `--host codex` (o procedimento o acrescenta).

Diferenças:

- O hook de início de sessão (`hooks/codex.json`) só funciona quando instalado manualmente no app de desktop do Codex, e é preciso responder uma vez «confiar» em `/hooks`. Se você não confiar ou usar a CLI, o agente, seguindo o procedimento `agent-core`, executa por conta própria `memory_boot.py --print --host codex` e lê. O contexto que entra pelo hook é cortado em no máximo cerca de 3000 caracteres
- As skills próprias são copiadas para `~/.agents/skills`
- A verificação é `python3 -X utf8 scripts/doctor.py --host codex`
- O hook de início de sessão executa `scripts/hook.py`, que entrega os procedimentos do projeto e outras instruções que devem ficar fora do limite de dados da pasta de memória, separadas do conteúdo da pasta. O mesmo vale para Claude Code, Cursor, Antigravity e o caminho manual com `--print`

O que não dá para fazer: reler os registros de conversa (`diary_backfill.py`) só funciona no Claude Code.

### Usar com o Cursor

Pode ser usado como plugin do Cursor. O `.cursor-plugin/plugin.json` na raiz do repositório é a definição; ele carrega as skills de `skills/` e o hook de início de sessão de `hooks/cursor.json`. Ainda não está no marketplace do Cursor, então é colocado em uma pasta local.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Abra o Cursor de novo (ou execute «Developer: Reload Window» pelo comando) e, em uma conversa nova, diga 「**設定を始める**」 («iniciar a configuração»).

Diferenças:

- O hook de início de sessão (`hooks/cursor.json`) passa o essencial da pasta de memória como `additional_context`. O comportamento do lado do Cursor não foi verificado em equipamento real. Se não entrar, o agente, seguindo o procedimento `agent-core`, executa por conta própria `hook.py session-start --host cursor --print` e lê
- As skills próprias são copiadas para `~/.cursor/skills`
- Reler os registros de conversa (`diary_backfill.py`) só funciona no Claude Code

## Para desenvolvedores

### Estrutura

- `SPEC.md` — a visão, o significado de cada peça e as promessas que são respeitadas
- `.claude-plugin/plugin.json` · `marketplace.json` — definição do plugin do Claude Code (fonte de referência). O `skills/` da raiz é carregado automaticamente
- `.antigravity-plugin/plugin.json` · `hooks.json` · `rules/AGENTS.md` — definição para o Antigravity, hook de início de sessão e regras permanentes (nome e versão, os mesmos de cima)
- `.codex-plugin/plugin.json` · `.agents/plugins/marketplace.json` · `hooks/codex.json` — definição para o Codex, marketplace e hook de início de sessão (nome e versão, os mesmos de cima). O início de sessão executa `hook.py`.
- `skills/` — procedimentos (integrados em um único plugin)
  - Memória (a norma de referência é `memory-conventions`)
    - `memory-conventions` — normas para ler e escrever a memória (arquivo de configuração, como definir a fonte de referência, ordem de leitura, onde e em que formato escrever, origem e grau de certeza). É a referência em qualquer ambiente
    - `memory-index` — como criar e manter o índice (index) de toda a memória
    - `dreaming` — organização noturna da memória
    - `dream` — organização da memória própria do Claude Code e do Codex (auto memory e similares; cópia do memory-dreaming, separada do `dreaming` da pasta de memória)
  - `briefing` — monta e entrega a «agenda de hoje» da manhã a partir da pasta de memória e da configuração. Quem aciona é a execução periódica da entrada (`docs/scheduling.md`)
  - `mail-check` — lê a caixa de entrada e avisa, em no máximo 5 linhas, apenas os e-mails que exigem resposta ou providência (só leitura. Não envia, não responde, não apaga nem organiza). Também pode ser inserido na «agenda de hoje» da manhã. Quem aciona é a execução periódica da entrada
  - `ai-usage` — transforma em uma única página HTML, com formato de agenda e gráficos de pizza por categoria, em que e quanto a IA foi usada durante uma semana (`scripts/ai_usage.py`. Não inclui o conteúdo das conversas e os arquivos ficam apenas neste PC)
  - `setup` — configuração inicial (entrevista inicial). Confirma se a pasta de memória é nova ou já existe, o usuário escolhe o local (os locais encontrados são listados de forma neutra), cria-se a estrutura inicial e escolhe-se a execução periódica de organizar a memória
  - `work-setup` — a configuração que segue o `setup` (como chamar você, a lista numerada de execuções periódicas, ferramentas, tratamento de agenda e e-mail). Continua a partir do `setup` sem parar
  - `agent-core` — a base do papel e das promessas do agente (tom, agenda, e-mail, ações irreversíveis, tratamento do texto externo, possibilidade de trocar de entrada)
  - `work` — procedimentos por área (registro do trabalho). Nomes e lugares próprios são decididos no arquivo de configuração. Também pesquisa a memória do projeto e verifica contradições.
  - Acompanhamento do trabalho (o destino de conexão do chat, do e-mail e da agenda é escolhido na configuração. Slack e Outlook são apenas um exemplo; também é possível escolher Google Chat, Gmail, Google Agenda etc.): `work-organize`
  - Estudo de certificações: `study-input` · `study-practice`
  - Autoaperfeiçoamento: `self-improvement` (uma revisão nos dias úteis às 16:40 que propõe correções a partir do seu diário; em silêncio quando não há nada a propor)
  - Desenvolvimento de skills: `skill-architecture` · `skill-harness` · `skill-test`, modelo `skill-template`
  - Outros: `visualize`
- `scripts/` — Python para a configuração inicial (`setup.py`), a carga no início da sessão (`memory_boot.py`), a recuperação do diário (`diary_backfill.py`), o gráfico semanal de uso de IA (`ai_usage.py`), a busca etc. A localização da pasta de memória e os nomes das pastas são lidos da configuração por `scripts/work_config.py`
- Também em `scripts/`: busca na memória do projeto e verificação de contradições (`recall_project.py`) e fichas de origem de Excel/PDF (`source_cards.py`)
- `skills/*/references/` — normas detalhadas às quais os procedimentos remetem (organização da memória, aprendizado etc.)
- `commands/start.md` — comando de barra `/personal-work-agent:start` (iniciar a configuração inicial)
- `install.sh` · `install.ps1` — instalador de uma linha pelo terminal (adicionar o plugin, configuração inicial, verificação). `scripts/doctor.py` é a verificação
- `hooks/` — definição dos hooks. `codex.json` (para o Codex) e `cursor.json` (para o Cursor). `hooks.json` (para o Claude Code; lido automaticamente ao instalar o plugin). O do Antigravity é o `hooks.json` da raiz
- `examples/` — modelo de configuração para os scripts (`config.example.json`) e um exemplo de pasta de memória já crescida ([sample-vault/](examples/sample-vault/README.md). 5 dias de uma pessoa fictícia)
- `templates/` — modelos dos arquivos de memória (índice, registro de decisões, notas de revisão, diário, metas, configuração e o `README.md` de cada pasta). O modelo de configuração `settings.md` reúne em um só os ajustes de memória e de cada área com os do acompanhamento do trabalho e dos scripts
- `docs/` — uso do acompanhamento do trabalho e do estudo de certificações (`work-follow.md`), como acionar as execuções periódicas da noite e da manhã (`scheduling.md`), instalação automática na nuvem e em equipes (`cloud.md`), diagrama da estrutura geral (`images/architecture.png`), notas de incorporação (`import-notes.md`) Além disso: o modelo da forma padrão atual (`defaults.md`), o mapa das peças (`components.md`) e como as configurações são mantidas após uma atualização (`upkeep.md`).

### Testes

O Python de `scripts/` (só biblioteca padrão, cerca de 13,700 linhas) é verificado por 649 testes automáticos. O GitHub Actions os executa a cada alteração em três ambientes: Linux (Python 3.9 e 3.13) e Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## Situação (verificação de funcionamento)

Versão 0.37.0. Repositório público (licença MIT). Projeto inscrito no Google AI Challenge (Google Japan), categoria Trabalho e Aprendizado.

**O que funciona** (verificado por testes automáticos. Os testes são executados em Python 3.9 e 3.13 no Linux e em Python 3.13 no Windows)

- Configuração inicial (`setup.py` · «iniciar a configuração»): escolha da localização da pasta de memória, criação dos primeiros arquivos, respeito aos nomes reais de uma pasta de memória existente e ajuste dos destinos de conexão (`--chat` · `--mail` · `--calendar`)
- Verificação (`doctor.py`) e instalador de uma linha (`install.sh`): sintaxe, opções e saída verificadas por testes automáticos
- Motor de memória: leitura no início da sessão (`memory_boot.py`), recuperação do diário (`diary_backfill.py`), busca e gerenciamento do estado da organização noturna
- Registro do acompanhamento do trabalho e do estudo de certificações (o destino de conexão é escolhido na configuração. Por padrão, não definido)
- Pasta de memória de exemplo [examples/sample-vault/](examples/sample-vault/README.md) (alvo dos testes automáticos de verificação e de carga de memória)
- Valores padrão da localização dentro da pasta de memória (`work/` · `tasks.md` · `.agent/`)

**O que ainda não foi verificado em equipamento real**

- Instalador do Windows (`install.ps1`): verificado só até a sintaxe e as opções. Não foi verificada uma execução completa em um Windows real
- Antigravity: no app para macOS, foram confirmados o carregamento do plugin, «iniciar a configuração», o hook de início de sessão, a «agenda de hoje», o autoaperfeiçoamento, o gráfico de uso de IA e os diagramas (gravação do vídeo de demonstração). Não foram verificadas a instalação com `agy plugin install` nem o Windows
- Conversa no Codex: na CLI foram confirmados a instalação e o carregamento dos procedimentos, mas não a conversa real, a confiança no hook nem a instalação no app
- Cursor: não foram verificados o carregamento do plugin, o hook de início de sessão nem a conversa (feito apenas conforme a documentação do Cursor)
- Execuções periódicas (organização da noite): em `docs/scheduling.md` está descrito como criar as execuções periódicas dos apps do Claude, do Codex e do Antigravity, mas não foi verificada uma execução completa em equipamento real
- Leitura dos registros de conversa do Claude Code: como o formato não é uma especificação pública, foi feito para parar informando o motivo se encontrar uma forma ilegível

**Daqui para a frente**: testes com usuários que não sejam o autor e verificação em equipamento real das entradas ainda não verificadas acima. Os procedimentos de acompanhamento do trabalho, estudo de certificações e desenvolvimento de skills foram incorporados, nas partes gerais, de outro plugin que o autor já usava (`docs/import-notes.md`).

## Licença

Licença MIT (`LICENSE`).

## Origem

É o que se obtém ao extrair e generalizar, a partir do agente que o autor usa no trabalho do dia a dia, as partes que qualquer pessoa pode usar. Não inclui os dados pessoais originais nem os detalhes dos procedimentos pessoais.
