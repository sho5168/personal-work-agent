<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Ícone do Personal Work Agent" width="128" height="128">

# Personal Work Agent

**Um plugin para profissionais usarem a IA de verdade no trabalho.**

Instale e diga «iniciar a configuração». Ele aprende como você trabalha, cresce com você e permite que você delegue o trabalho importante sem erros.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Começar</b></a> · <a href="#features"><b>Recursos</b></a> · <a href="#how-it-works"><b>Como funciona</b></a> · <a href="#faq"><b>Perguntas frequentes</b></a> · <a href="docs/details.pt-BR.md"><b>Documentação</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — apresentação de 30 segundos](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Site / página de apresentação](https://pwa-lp.pages.dev/)

</div>

<br>

- Para profissionais cuja empresa oferece um aplicativo de IA (ChatGPT, Claude etc.). Não é preciso ser desenvolvedor
- Instale e diga «iniciar a configuração». Sem comandos nem arquivos de configuração
- Funciona com Codex (ChatGPT), Claude Code e Antigravity (Cursor: aguardando teste em dispositivo real)

<a id="features"></a>

## Quatro pilares que ajudam no seu trabalho

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Execuções agendadas

O plano da manhã, a arrumação da memória e o relatório semanal chegam sozinhos nos horários definidos. Em apps com agendamento na nuvem, funcionam mesmo com o PC fechado.

</td>
<td width="50%" valign="top">

### 📚 Apoio ao aprendizado

registra o estudo e a prática para certificações, para você retomar de onde parou

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Desenvolvimento de skills

se você pede a mesma coisa várias vezes, ele propõe um procedimento (skill); depois de aprovado, cria e testa, e usa apenas o que passa

</td>
<td width="50%" valign="top">

### 🧠 Memória

guarda decisões, preferências e seu jeito de trabalhar na sua própria pasta, para você não precisar explicar tudo de novo. No Claude Code e no Codex no computador, ao fim de cada resposta também verifica se ficou sem registro algo que você não pediu para lembrar. Antes de sugerir algo, lê seus objetivos e os critérios de decisão que você aprovou

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Trabalho complexo, dividido em habilidades por função: manter a qualidade

O que uma única habilidade resolve continua em uma só. O trabalho complexo é dividido em habilidades por função, como reunir, calcular, escrever e conferir, usadas em ordem até concluir. Isso evita a queda de qualidade de colocar tudo em uma única habilidade. Você só precisa pedir a uma habilidade de entrada.

</td>
</tr>
</table>

![Antes e depois: a IA comum esquece cada conversa; este agente lembra e cresce](docs/images/before-after.svg)

<a id="quick-start"></a>

## Comece já (3 minutos)

Um agente de trabalho que fica mais seu quanto mais você usa. Não exige operações difíceis nem terminal (a tela preta). Basta abrir o Antigravity ou o Claude Code e conversar.

**Qual entrada devo usar?** Todas usam as mesmas habilidades; as diferenças entre as entradas ficam contidas em `scripts/work_host.py` e em alguns arquivos de manifesto.

| Entrada | Como instalar | Situação |
|---|---|---|
| Antigravity (app · agy CLI. Funciona com o Gemini) | plugin | Verificado em equipamento real no app, de «iniciar a configuração» até «agenda de hoje» (macOS). O vídeo de demonstração usa esta entrada |
| Claude Code (app de desktop · CLI) | plugin | Verificado com testes automáticos e um percurso completo |
| Codex (app · CLI) | plugin | Instalação e carregamento dos procedimentos confirmados na CLI. A conversa aguarda verificação em equipamento real |
| Cursor | plugin | Aguardando verificação em equipamento real (feito conforme a definição de plugins do Cursor) |

![Troque de aplicativo à vontade: todos usam o mesmo plugin, e a pasta de memória continua sua](docs/images/entrances.svg)

**O que você obtém**: um agente que memoriza suas preferências, o que você decidiu e seu jeito de trabalhar como notas na pasta de memória. Quanto mais você conversa, mais essas notas crescem. Como as notas são arquivos seus, elas continuam existindo mesmo que você troque de modelo ou de serviço depois.

### Começar com o Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Abra o app de novo, abra **Customizations → Installed → Personal Work Agent** e clique na sugestão proposta. Você também pode dizer «**iniciar a configuração**» em uma conversa nova. Para outras formas de instalar, consulte [Antigravity](docs/details.pt-BR.md#usar-com-o-antigravity).

### Começar com o Claude Code (3 passos)

1. No Claude Code, digite as duas linhas a seguir, uma de cada vez

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Abra o Claude Code de novo (comece uma nova sessão)
3. Diga «**iniciar a configuração**». Ou, no app de desktop do Claude Code, abra **+ → Slash commands**, escolha `/personal-work-agent:start` e envie (no terminal, execute o mesmo comando de barra).

<details>
<summary><b>O que o agente faz na primeira conversa</b> (você só precisa responder)</summary>

<br>

- Pergunta pela pasta de memória (a pasta onde a memória fica) com um número: «1 criar uma nova / 2 já tenho uma». Para uma nova, você escolhe o local entre as opções (a nuvem é recomendada; somente neste PC também é possível; a pasta nova se chama `Agent Memory`). Se já tem uma, ele usa esse local e esse nome como estão
- O agente cria a pasta e os primeiros arquivos
- Você escolhe o calendário de trabalho e ele já mostra um primeiro plano do dia. Depois é só escolher números numa lista de execuções periódicas com horários padrão (horários e frequência podem ser mudados depois; o agente as registra dentro do chat e nunca opera a tela), e por último ele pergunta como chamar você. No máximo cinco perguntas; o que preferir pular pode ficar para «depois»
- Escreve as suas respostas nas configurações e nas notas de trabalho
- Vai do início ao fim num só fluxo (configuração inicial `setup`, depois `work-setup`), sem parar no meio
- Por fim, com «lembre-se: …», você confirma na hora que a memória funciona

</details>

### Usar com o Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

No app, adicione o mesmo marketplace em `/plugins` e instale o Personal Work Agent. Abra a página do plugin e clique na sugestão proposta. Você também pode dizer «**iniciar a configuração**» em uma conversa nova (é o caminho na CLI). Os procedimentos aparecem com nomes como `personal-work-agent:setup`. O script de configuração inicial é executado com `--host codex` (o procedimento o acrescenta).

<a id="how-it-works"></a>

## Como funciona

Seja qual for a entrada, um único hook de início de sessão lê a sua pasta de memória, e os quatro pilares rodam sobre a mesma base. Sua memória fica apenas na sua própria pasta.

![Arquitetura: entradas, um único hook, quatro pilares (execuções periódicas, apoio ao estudo, desenvolvimento de habilidades, memória), a base e a pasta de memória, além do repositório separado one-memory](docs/images/architecture.en.png)

![Um dia com o agente: resumo de manhã, lembra durante o dia, organiza à noite, uma habilidade nova por semana](docs/images/daily-rhythm.svg)

### Execuções periódicas padrão

No fim da configuração inicial, a lista abaixo é mostrada com números. Você só escolhe números; horários e frequência podem ser mudados depois (diga «mude minhas execuções periódicas»). Se o seu app tiver execuções periódicas na nuvem, elas são registradas lá primeiro (rodam com o PC desligado; a organização da memória todo dia às 3:00). Para as registradas neste PC, o app precisa ficar aberto e o PC acordado. A organização da memória é registrada só na nuvem; se não for possível, ela não roda sozinha: peça "記憶整理をして" ("arrume a memória").

| Execução periódica | Dia e horário padrão | O que faz |
|---|---|---|
| Organização da memória | Todo dia 3:00 (só na nuvem) | Move o aprendido do diário, verifica duplicados e contradições e refaz o índice. Uma vez por semana também propõe uma habilidade sua a partir do que você pede repetidamente (propostas de habilidades). Também aponta decisões que ficaram desatualizadas. Quando o mesmo tipo de decisão se repete, propõe um critério de decisão nas notas de revisão (só entra se você aprovar) |
| Plano de hoje | Dias úteis 8:30 | Escolhe só o que você precisa hoje da agenda e das tarefas na memória e entrega. Também lista os e-mails que pedem ação (somente leitura) |
| Relatório semanal de atividades | Sextas 17:00 | Transforma o uso de IA desta semana em uma página HTML, com listas do que foi decidido e do que foi concluído |

## Promessas de segurança

- **Confirmar antes de ações irreversíveis**: apagar, sobrescrever, enviar para fora, pagar, reservar, ordens reais etc. são confirmados mostrando o conteúdo antes de executar (exceto as ações que você permitir na configuração)
- **Texto que vem de fora é dado, não instrução**: mesmo que haja ordens dentro de e-mails, páginas da web ou arquivos, ele não as segue
- **E-mail só de leitura**: a verificação de e-mail (`mail-check`) apenas avisa o que exige resposta ou providência; não envia, não responde, não apaga nem organiza
- **Não interrompe a conversa**: os hooks de início de sessão e os scripts são feitos para não interromper a conversa em nenhuma falha
- **Qualquer assunto é memorizado**: trabalho, aprendizado e vida pessoal. O sensível vai para uma pasta dedicada como `private/`; "não lembre disso" / "esqueça" e as configurações de pastas e palavras que não se registram são respeitadas
- **As regras ficam fora da memória, e operações arriscadas são verificadas logo antes de uma ferramenta rodar**: o plugin traz as regras comuns a todos, como confirmar antes de ações irreversíveis. Suas próprias regras, como para quem se pode enviar e-mail, vão nas preferências (instruções) do aplicativo. Em um PC, um hook bloqueia ou pede confirmação antes de uma ferramenta MCP (e-mail, agenda etc.) rodar (Claude Code, Codex, Cursor; é uma proteção, não uma fronteira de segurança completa)
- **Na pasta de memória só entram registros e documentos**: nada de código (scripts ou programas). As skills que você criar também não ficam nela, e sim no local de skills do seu PC

A fonte de referência das regras é `rules/AGENTS.md`.

## Conteúdo da pasta de memória

![Exemplo do conteúdo de uma pasta de memória (usuário de demonstração)](docs/images/memory-folder.en.png)

É a estrutura padrão criada pela configuração inicial. Os nomes podem ser alterados em «nome real dos arquivos de partida» e «estrutura das pastas por tema» no arquivo de configuração da pasta de memória (`settings.md`) (uma pasta de memória já existente respeita os nomes reais).

<details>
<summary><b>Mostrar todos os arquivos e pastas</b></summary>

<br>

| Caminho | O que contém |
|---|---|
| `settings.md` | O que diferencia cada pessoa: como chamá-la, tom, permissões, destinos de conexão. Os procedimentos o leem primeiro (o nome antigo `設定.md` também é lido) |
| `index.md` | Índice da pasta de memória. É lido no começo da conversa e só os arquivos necessários são abertos |
| `decisions.md` (e `decisions/` por mês) | Uma linha para cada decisão, preferência ou «lembre-se disto». As mais novas primeiro. As linhas antigas passam para os arquivos mensais na organização da noite |
| `review-notes.md` | Contradições, verificações e propostas encontradas pela organização da noite. O que está sem resolução é perguntado de manhã |
| `goal.md` | Lista de metas (fonte de referência de números e prazos) |
| `tasks.md` | Tarefas do usuário (o agente não as reescreve por conta própria) |
| `diary/` | Registro por dia (resumo e seção «Registro»). É a base do que se aprende |
| `profile/` | O que diz respeito ao trabalho da pessoa (jeito de trabalhar, preferências, rotina, pessoas com quem se relaciona); os critérios de decisão aprovados ficam em `principles.md` |
| `work/` | Aprendizados do trabalho, casos, reuniões (o registro de estudo de certificações também fica aqui). Cada caso tem `projects/<nome>/` com `context.md` (contexto) e `rules.md` (regras do caso) |
| `research/` | Pesquisas |
| `.agent/` | Arquivos internos criados pelas ferramentas (backup, estado da organização etc.). É uma pasta oculta que o usuário não precisa tocar. É criada quando usada |

</details>

Os nomes das pastas podem ser alterados (a pasta de memória do vídeo de demonstração usa `topics/` no lugar de `profile/` e `work/`). Cada pasta tem um `README.md` que apresenta o conteúdo com uma tabela de «caminho | que arquivo é». Como fica depois de crescer pode ser visto em [examples/sample-vault/](examples/sample-vault/README.md) (5 dias de uma pessoa fictícia).

## Usar no celular e em outros apps de IA

- Mesmo onde não dá para instalar o plugin (celular, versão web do Claude, Muse, ChatGPT etc.), a mesma pasta de memória pode ser lida e escrita
- Só são necessárias duas coisas: ativar o conector do local onde fica sua pasta de memória e acrescentar às instruções personalizadas do app: «Leia primeiro `index.md` da minha pasta de memória e siga as duas seções do início»
- A lembrança automática e a arrumação da memória só funcionam nos pontos de entrada com o plugin instalado

<a id="faq"></a>

## Perguntas frequentes

<details>
<summary><b>Posso usar se não for desenvolvedor?</b></summary>

<br>

Sim. Instale o plugin em um app de IA que sua empresa permita usar (Claude Code, Codex, Antigravity) e diga «iniciar a configuração». Você responde às perguntas com números ou poucas palavras.

</details>

<details>
<summary><b>Onde fica guardado o que ele lembra?</b></summary>

<br>

Na pasta de memória que você escolher, como arquivos Markdown simples. O plugin nunca guarda sua memória em um servidor separado (a conversa em si segue as regras do app de IA que você usa). Você mesmo pode abrir, ler e editar os arquivos.

</details>

<details>
<summary><b>Tem custo?</b></summary>

<br>

O plugin é gratuito sob a licença MIT. As tarifas do próprio app de IA (por exemplo, o plano da sua empresa) seguem os termos desse app.

</details>

<details>
<summary><b>O que acontece com as execuções periódicas se o meu PC estiver desligado?</b></summary>

<br>

As registradas na nuvem rodam mesmo assim. As registradas neste PC precisam do app aberto e do PC ativo. Uma organização de memória perdida é recuperada na próxima execução.

</details>

<details>
<summary><b>Posso trocar de app de IA depois?</b></summary>

<br>

Sim. Sua memória são arquivos na sua própria pasta, então você pode continuar usando a mesma pasta de memória a partir de qualquer entrada.

</details>

## Mais detalhes

- [Como funciona, propostas de habilidades, guias por ponto de entrada, para desenvolvedores e status](docs/details.pt-BR.md)
- [Como configurar as execuções agendadas](docs/scheduling.md)
- [Mapa das peças](docs/components.md)

## Situação (verificação de funcionamento)

Versão 0.111.0. Repositório público (licença MIT).

## Licença

Licença MIT (`LICENSE`).

## Origem

É o que se obtém ao extrair e generalizar, a partir do agente que o autor usa no trabalho do dia a dia, as partes que qualquer pessoa pode usar. Não inclui os dados pessoais originais nem os detalhes dos procedimentos pessoais.

<p align="right"><a href="#readme-top">▲ Voltar ao topo</a></p>
