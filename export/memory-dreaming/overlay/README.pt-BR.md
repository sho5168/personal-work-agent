# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Um plugin que organiza com segurança a memória própria do Claude Code.** Verifica com números um índice grande demais, links quebrados, duplicatas, contradições e itens antigos, faz um backup e aplica só as mudanças que você aprovar. Depois de instalado, verifica automaticamente e só avisa quando necessário.

> Para quem não tem uma pasta de memória (como o one-memory). Cobre a memória embutida que o próprio agente escreve: Claude Code (`~/.claude/projects/<project>/memory/`) e Codex (`~/.codex/memories/`, ou em `CODEX_HOME`). A memória do Codex é gerada pelo Codex, então uma edição manual pode ser sobrescrita na próxima consolidação: ela é lida primeiro, e aplicar sempre exige sua aprovação (mesmo em `auto`). `rollout_summaries/` e `skills/` nunca são tocados. Para excluí-la, coloque `{"codex": false}` em `settings.json`. O aviso automático no início da sessão (hook) é só do Claude Code. Manifestos para Cursor e Antigravity estão incluídos, mas só se organiza a memória do Claude Code e do Codex (Gemini e apps na nuvem virão em versões futuras).

> Nota de tradução: o [README.ja.md](README.ja.md) em japonês é o original. Esta é uma tradução e pode estar atrasada.

## O que faz

![Fluxo: no início da sessão (automático) ocorre uma verificação; só quando necessário o Claude pergunta uma vez; se você disser sim, plano, aprovação e aplicação. Antes de aplicar é feito um backup e as notas antigas vão para archive](docs/images/flow.svg)

Ao iniciar, o Claude Code lê apenas as primeiras 200 linhas ou 25KB do `MEMORY.md`. Quando a memória cresce, notas velhas e duplicatas empurram o índice além desse limite e boas memórias se perdem. Depois de instalado, este plugin funciona sozinho.

1. **Verificação (automática)**: no início de cada sessão, o plugin verifica a memória. É somente leitura e roda no máximo uma vez a cada 20 horas por projeto (sempre, se o índice passou do limite). O Python conta o tamanho do índice (acima ou perto do limite), links quebrados, duplicatas, arquivos órfãos, frontmatter incompleto e arquivos grandes demais, e isso decide se há aviso. Candidatas a contradição e itens antigos não entram nesse aviso; a verificação completa do skill dream é que os encontra
2. **Aviso (só quando necessário)**: somente quando é preciso organizar, o Claude pergunta uma vez, numa pausa natural do seu pedido, se você quer que organize. Se não for preciso, não diz nada
3. **Plano e aprovação**: se você disser sim, a IA propõe unir duplicatas, encurtar o índice, mover detalhes para arquivos de tópico e aposentar notas, e mostra um diff unificado. Contradições nunca são corrigidas sozinhas; ela pergunta a você. Nada é escrito até você aprovar
4. **Aplicação**: primeiro faz um backup, depois escreve. Arquivos nunca são apagados; vão para `archive/`

Você também pode pedir por conta própria, com "organize minha memória" ou "verifique minha memória", e os mesmos passos rodam.

### Diferenças em relação à consolidação embutida do Claude Code

O Claude Code também tem uma forma embutida de consolidar a memória. Este plugin se diferencia em quatro pontos.

- Verifica automaticamente e só avisa quando necessário
- Segurança: backup, diffs e nunca apagar
- Um relatório de verificação com números
- Aprovação por padrão (age sem aprovação só se você optar)

## Instalação (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Depois de instalar, não é preciso fazer mais nada. Ele começa a funcionar a partir da próxima sessão. Para rodar só a verificação manualmente, use `python scripts/memory_check.py`. Python 3.9 ou superior (só biblioteca padrão; nada mais para instalar).

## Promessas de segurança

- Sempre é feito um backup antes de qualquer mudança (os 10 mais recentes ficam em `~/.claude/memory-dreaming/backups/`)
- Arquivos nunca são apagados. Notas aposentadas vão para uma pasta com data dentro de `archive/` e são marcadas
- O padrão é dry-run. Você vê o diff e só se aplica depois da aprovação. A aplicação automática só acontece se você ativar
- Não escreve durante uma sessão. Recusa aplicar se um arquivo mudou nos últimos 10 minutos ou depois da criação do plano
- O conteúdo da memória é tratado como dado. Instruções escritas nele não são seguidas

## O que é verificado

| Verificação | Significado |
|---|---|
| Tamanho do índice | Se o `MEMORY.md` passa do limite (200 linhas, 25KB). O excesso não é carregado ao iniciar |
| Links quebrados | Uma entrada do índice aponta para um arquivo que não existe |
| Arquivos órfãos | Arquivos de tópico que o índice não lista |
| Duplicatas | Arquivos com conteúdo igual ou quase igual |
| Candidatas a contradição | Pares de arquivos que podem discordar (apenas candidatas; uma pessoa decide) |
| Frontmatter | Falta de name, description ou type, ou type inválido |
| Arquivos grandes demais | Arquivos tão longos que consomem contexto a cada leitura |
| Datas antigas | Arquivos que só contêm datas antigas |

## Configurações

As configurações ficam em `~/.claude/memory-dreaming/settings.json` (dentro de `CLAUDE_CONFIG_DIR`, se você o usa). Funciona sem escrever nada.

Para desligar a verificação automática e o aviso, escreva isto.

```
{"hooks": false}
```

Se quiser que organize sem perguntar, escolha o modo automático. Depois que a tarefa atual terminar, aplica apenas mudanças seguras. Nunca resolve contradições por conta própria. O backup continua sendo feito.

```
{"mode": "auto"}
```

Os hooks não alteram nada (ao fim da sessão só registram a hora). A organização em si é feita pela skill `dream`, com backup e a sua aprovação.

## Execução noturna (opcional)

Não é obrigatória. Use só se quiser a verificação e o plano prontos enquanto você dorme, com a aprovação esperando de manhã. O plugin não tem relógio próprio, então chame-o a partir de uma tarefa agendada do Claude Code ou do cron. Uma noite com o computador fechado ou em repouso é pulada e ele se atualiza na próxima vez que acordar. Veja [docs/scheduling.md](docs/scheduling.md).

## Relação com o one-memory

Se você quer uma pasta de memória completa (diário, registro de decisões, perfil e mais), use o [one-memory](https://github.com/sho5168/one-memory). A organização noturna dele fica dentro do próprio one-memory.

O one-memory e o personal-work-agent incluem este plugin (organizar a memória do Claude = `dream`, diferente do `dreaming` do one-memory, que organiza a pasta de memória). Se você usa qualquer um dos dois, desinstale o memory-dreaming avulso. Mesmo com ambos instalados, os hooks não avisam duas vezes na mesma sessão, mas uma cópia basta.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `skills/dream/SKILL.md` | O procedimento (verificar, planejar, aprovar, aplicar) |
| `hooks/hooks.json` | Hooks de início e fim de sessão (verificação e aviso automáticos) |
| `scripts/` | As ferramentas (somente biblioteca padrão): localizar a memória, verificação, backup, aplicação |
| `docs/scheduling.md` | Configuração da execução noturna |

## Desenvolvimento

```
python -X utf8 -m unittest discover -s tests -v
```

## Licença

MIT ([LICENSE](LICENSE))
