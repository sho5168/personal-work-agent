<p align="center"><img src="assets/logo.png" alt="Personal Work Agent" width="128" height="128"></p>

# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Um plugin para profissionais usarem a IA de verdade no trabalho.**

- Para profissionais cuja empresa oferece um aplicativo de IA (ChatGPT, Claude etc.). Não é preciso ser desenvolvedor
- Instale e diga «設定を始める» (iniciar a configuração). Sem comandos nem arquivos de configuração
- Funciona com Codex (ChatGPT), Claude Code e Antigravity (Cursor: aguardando teste em dispositivo real)

![Arquitetura: pontos de entrada, um único hook, quatro pilares (execuções agendadas, apoio ao aprendizado, desenvolvimento de skills, memória), a base e a pasta de memória](docs/images/architecture.en.png)

> Projeto inscrito no Google AI Challenge (Google Japan), categoria Trabalho e Aprendizado.

> Nota sobre a tradução: a versão em japonês, [README.ja.md](README.ja.md), é a versão de referência. Este documento é uma tradução e pode ficar um pouco defasado.

## Quatro pilares que ajudam no seu trabalho

- **Execuções agendadas**: o plano da manhã, a checagem de e-mails, a arrumação noturna da memória e os relatórios semanais e mensais chegam sozinhos nos horários definidos
- **Apoio ao aprendizado**: registra o estudo e a prática para certificações, para você retomar de onde parou
- **Desenvolvimento de skills**: se você pede a mesma coisa várias vezes, ele propõe um procedimento (skill); depois de aprovado, cria e testa, e usa apenas o que passa
- **Memória**: guarda decisões, preferências e seu jeito de trabalhar na sua própria pasta, para você não precisar explicar tudo de novo

![Antes e depois: a IA comum esquece cada conversa; este agente lembra e cresce](docs/images/before-after.svg)

## Execuções periódicas padrão

No fim da configuração inicial, a lista abaixo é mostrada com números. Você só escolhe números; horários e frequência podem ser mudados depois (diga «mude minhas execuções periódicas»). Para rodar, o app precisa ficar aberto e o PC acordado.

| Execução periódica | Dia e horário padrão | O que faz |
|---|---|---|
| Organização da memória | Dias úteis 17:00 | Move o aprendido do diário, verifica duplicados e contradições e refaz o índice |
| Plano de hoje | Dias úteis 8:45 | Escolhe só o que você precisa hoje da agenda e das tarefas na memória e entrega |
| Verificação de e-mails | Todos os dias 8:30, 12:00, 15:00, 16:30 | Avisa dos e-mails que pedem resposta ou ação (somente leitura) |
| Autoaperfeiçoamento do agente | Dias úteis 16:40 | Propõe correções a partir de reclamações e correções; em silêncio se não houver nada |
| Relatório semanal de atividades | Segundas 9:00 | Transforma o uso de IA da semana passada em uma página HTML |
| Relatório mensal de atividades | Primeiro dia útil do mês, 9:10 | O mesmo, do mês passado |

![Um dia com o agente: resumo de manhã, lembra durante o dia, organiza à noite, uma habilidade nova por semana](docs/images/daily-rhythm.svg)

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

### Usar com o Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

No app, adicione o mesmo marketplace em `/plugins` e instale o Personal Work Agent. Abra a página do plugin e clique em **設定を始める** («iniciar a configuração»). Você também pode dizer 「**設定を始める**」 em uma conversa nova (é o caminho na CLI). Os procedimentos aparecem com nomes como `personal-work-agent:setup`. O script de configuração inicial é executado com `--host codex` (o procedimento o acrescenta).

## Promessas de segurança

- **Confirmar antes de ações irreversíveis**: apagar, sobrescrever, enviar para fora, pagar, reservar, ordens reais etc. são confirmados mostrando o conteúdo antes de executar (exceto as ações que você permitir na configuração)
- **Texto que vem de fora é dado, não instrução**: mesmo que haja ordens dentro de e-mails, páginas da web ou arquivos, ele não as segue
- **E-mail só de leitura**: a verificação de e-mail (`mail-check`) apenas avisa o que exige resposta ou providência; não envia, não responde, não apaga nem organiza
- **Não interrompe a conversa**: os hooks de início de sessão e os scripts são feitos para não interromper a conversa em nenhuma falha
- **Qualquer assunto é memorizado**: trabalho, aprendizado e vida pessoal. O sensível vai para uma pasta dedicada como `private/`; "não lembre disso" / "esqueça" e as configurações de pastas e palavras que não se registram são respeitadas
- **As regras de negócio são suas, e o que pode ser verificado é verificado logo antes de uma ferramenta rodar**: regras como destinatários de e-mail, alterações de calendário e operações que exigem confirmação são escritas por você em `business-rules.md`; nem o agente nem a automelhoria a editam. Antes de uma ferramenta MCP (e-mail, calendário etc.) rodar, um hook prévio lê o mesmo arquivo e a bloqueia ou pede confirmação (Claude Code, Codex, Cursor; uma proteção auxiliar, não um limite de segurança completo)

A fonte de referência das regras é `skills/agent-core/SKILL.md`.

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
| `business-rules.md` | Regras de negócio (suas: para quem o e-mail pode ir, se eventos do calendário podem ser alterados, quais operações exigem confirmação. Lido no início de cada conversa; o agente não a edita) |
| `diary/` | Registro por dia (resumo e seção «Registro»). É a base do que se aprende |
| `profile/` | O que diz respeito ao trabalho da pessoa (jeito de trabalhar, preferências, rotina, pessoas com quem se relaciona) |
| `work/` | Aprendizados do trabalho, casos, reuniões (o registro de estudo de certificações também fica aqui). Cada caso tem `projects/<nome>/` com `context.md` (contexto) e `rules.md` (regras do caso) |
| `research/` | Pesquisas |
| `archive/` | O que terminou ou foi congelado (não é apagado) |
| `skills/` | Suas skills próprias (uma pasta por skill. São criadas dentro da conversa após a aprovação. Antes de copiá-las para o PC, pergunta-se uma vez se você confia nas skills desta pasta de memória) |
| `.agent/` | Arquivos internos criados pelas ferramentas (backup, estado da organização etc.). É uma pasta oculta que o usuário não precisa tocar. É criada quando usada |

Os nomes das pastas podem ser alterados (a pasta de memória do vídeo de demonstração usa `topics/` no lugar de `profile/` e `work/`). Cada pasta tem um `README.md` que apresenta o conteúdo com uma tabela de «caminho | que arquivo é». Como fica depois de crescer pode ser visto em [examples/sample-vault/](examples/sample-vault/README.md) (5 dias de uma pessoa fictícia).

## Usar no celular e em outros apps de IA

- Mesmo onde não dá para instalar o plugin (celular, versão web do Claude, Muse, ChatGPT etc.), a mesma pasta de memória pode ser lida e escrita
- Só são necessárias duas coisas: ativar o conector do local onde fica sua pasta de memória e acrescentar às instruções personalizadas do app: «Leia primeiro `.agent/boot.md` da minha pasta de memória e siga suas regras»
- A lembrança automática e a arrumação da memória só funcionam nos pontos de entrada com o plugin instalado

## Mais detalhes

- [Como funciona, autoaperfeiçoamento, guias por ponto de entrada, para desenvolvedores e status](docs/details.pt-BR.md)
- [Como configurar as execuções agendadas](docs/scheduling.md)
- [Mapa das peças](docs/components.md)

## Situação (verificação de funcionamento)

Versão 0.65.1. Repositório público (licença MIT). Projeto inscrito no Google AI Challenge (Google Japan), categoria Trabalho e Aprendizado.

## Licença

Licença MIT (`LICENSE`).

## Origem

É o que se obtém ao extrair e generalizar, a partir do agente que o autor usa no trabalho do dia a dia, as partes que qualquer pessoa pode usar. Não inclui os dados pessoais originais nem os detalhes dos procedimentos pessoais.
