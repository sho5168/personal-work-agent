# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Un plugin qui range en toute sécurité la mémoire propre de Claude Code.** Il contrôle chiffres à l'appui un index trop long, des liens cassés, des doublons, des contradictions et des éléments périmés, fait une sauvegarde, puis n'applique que les changements que vous approuvez. Une fois installé, il contrôle automatiquement et ne vous sollicite qu’en cas de besoin.

> Pour ceux qui n'ont pas de dossier de mémoire (comme one-memory). Il couvre la mémoire intégrée qu'un agent écrit lui-même : Claude Code (`~/.claude/projects/<project>/memory/`) et Codex (`~/.codex/memories/`, ou sous `CODEX_HOME`). La mémoire de Codex est générée par Codex : une modification manuelle peut être écrasée à sa prochaine consolidation. Elle est surtout lue, et l'application demande toujours votre approbation (même en `auto`). `rollout_summaries/` et `skills/` ne sont jamais touchés. Pour l'exclure, mettez `{"codex": false}` dans `settings.json`. L'avis automatique au démarrage de session (hook) ne concerne que Claude Code. Des manifestes pour Cursor et Antigravity sont fournis, mais seules les mémoires de Claude Code et de Codex sont rangées (Gemini et les apps cloud viendront dans des versions ultérieures).

> Note de traduction : le [README.ja.md](README.ja.md) en japonais fait foi. Ceci est une traduction qui peut avoir du retard.

## Ce que ça fait

![Flux : au début de la session (automatique) un contrôle est lancé ; seulement si nécessaire, Claude demande une fois ; si vous dites oui, plan, approbation, application. Une sauvegarde est faite avant l’application et les anciennes notes vont dans archive](docs/images/flow.svg)

Au démarrage, Claude Code ne lit que les 200 premières lignes ou 25KB de `MEMORY.md`. Quand la mémoire grossit, les vieilles notes et les doublons repoussent l’index au-delà de cette limite et de bons souvenirs sont perdus. Une fois installé, ce plugin travaille tout seul.

1. **Contrôle (automatique)** : au début de chaque session, le plugin contrôle la mémoire. Il est en lecture seule et ne s’exécute qu’une fois par 20 heures au plus pour chaque projet (à chaque fois si l’index dépasse la limite). Python compte la longueur de l’index (au-dessus de la limite ou proche), les liens cassés, les doublons, les fichiers orphelins, le frontmatter incomplet et les fichiers trop gros, et cela déclenche l’avertissement. Les contradictions possibles et les éléments anciens n’en font pas partie ; ils sont trouvés par le contrôle complet du skill dream
2. **Sollicitation (seulement si nécessaire)** : seulement quand un rangement est utile, Claude demande une fois, à une pause naturelle de votre demande, si vous voulez qu’il range. Si ce n’est pas utile, il ne dit rien
3. **Plan, puis approbation** : si vous dites oui, l’IA propose de fusionner les doublons, de raccourcir l’index, de déplacer les détails dans des fichiers thématiques et de retirer des notes, et montre un diff unifié. Les contradictions ne sont jamais corrigées d’elle-même ; elle vous pose la question. Rien n’est écrit tant que vous n’avez pas approuvé
4. **Application** : une sauvegarde d’abord, puis l’écriture. Les fichiers ne sont jamais supprimés ; ils vont dans `archive/`

Vous pouvez aussi le demander vous-même, avec « range ma mémoire » ou « contrôle ma mémoire », et les mêmes étapes s’exécutent.

### Différences avec la consolidation intégrée de Claude Code

Claude Code a aussi une façon intégrée de consolider la mémoire. Ce plugin s’en distingue sur quatre points.

- Il contrôle automatiquement et ne vous sollicite qu’en cas de besoin
- Sécurité : sauvegarde, diffs et jamais de suppression
- Un rapport de contrôle chiffré
- Approbation par défaut (il n’agit sans approbation que si vous le choisissez)

## Installation (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Après l’installation, rien d’autre n’est nécessaire. Il commence à travailler dès la prochaine session. Pour lancer seulement le contrôle à la main, utilisez `python scripts/memory_check.py`. Python 3.9 ou plus récent (bibliothèque standard uniquement ; rien d’autre à installer).

## Engagements de sécurité

- Une sauvegarde est toujours faite avant tout changement (les 10 plus récentes sont gardées dans `~/.claude/memory-dreaming/backups/`)
- Les fichiers ne sont jamais supprimés. Les notes retirées vont dans un dossier daté sous `archive/` et sont marquées
- Le mode par défaut est dry-run. Vous voyez le diff et il n'est appliqué qu'après approbation. L'application automatique n'a lieu que si vous l'activez vous-même
- Rien n'est écrit pendant une session. L'application est refusée si un fichier a changé dans les 10 dernières minutes ou après la création du plan
- Le contenu de la mémoire est traité comme des données. Les instructions qui s'y trouvent ne sont pas suivies

## Ce qui est contrôlé

| Contrôle | Signification |
|---|---|
| Longueur de l'index | Si `MEMORY.md` dépasse la limite (200 lignes, 25KB). Le surplus n'est pas chargé au démarrage |
| Liens cassés | Une entrée de l'index pointe vers un fichier qui n'existe pas |
| Fichiers orphelins | Fichiers de sujet que l'index ne mentionne pas |
| Doublons | Fichiers au contenu identique ou presque |
| Contradictions possibles | Paires de fichiers qui pourraient se contredire (candidates seulement ; une personne tranche) |
| Frontmatter | name, description ou type manquant, ou type invalide |
| Fichiers trop gros | Fichiers si longs qu'ils consomment du contexte à chaque lecture |
| Dates anciennes | Fichiers qui ne contiennent que de vieilles dates |

## Réglages

Les réglages vont dans `~/.claude/memory-dreaming/settings.json` (sous `CLAUDE_CONFIG_DIR` si vous l’utilisez). Cela fonctionne sans rien écrire.

Pour désactiver le contrôle automatique et la sollicitation, écrivez ceci.

```
{"hooks": false}
```

Si vous voulez qu’il range sans demander, choisissez le mode automatique. Une fois la tâche en cours terminée, il n’applique que des changements sûrs. Il ne résout jamais seul les contradictions. La sauvegarde est toujours faite.

```
{"mode": "auto"}
```

Les hooks ne modifient rien (à la fin de session, ils notent seulement l’heure). Le rangement lui-même est fait par la skill `dream`, avec sauvegarde et votre approbation.

## Exécution chaque nuit (facultatif)

Ce n’est pas obligatoire. À utiliser seulement si vous voulez que le contrôle et le plan soient prêts pendant votre sommeil, avec l’approbation qui attend le matin. Le plugin n’a pas d’horloge propre : appelez-le depuis une tâche planifiée de Claude Code ou depuis cron. Une nuit où l’ordinateur est fermé ou en veille est sautée et il rattrape au prochain réveil. Voir [docs/scheduling.md](docs/scheduling.md).

## Lien avec one-memory

Si vous voulez un dossier de mémoire complet (journal, registre des décisions, profil, etc.), utilisez [one-memory](https://github.com/sho5168/one-memory). Son rangement nocturne est intégré à one-memory.

one-memory et personal-work-agent incluent ce plugin (ranger la mémoire de Claude = `dream`, distinct du `dreaming` de one-memory, qui range le dossier de mémoire). Si vous utilisez l'un des deux, désinstallez le memory-dreaming autonome. Même si les deux sont installés, les hooks ne signalent pas deux fois dans la même session, mais une seule copie suffit.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Structure

| Chemin | Contenu |
|---|---|
| `skills/dream/SKILL.md` | La procédure (contrôler, planifier, approuver, appliquer) |
| `hooks/hooks.json` | Hooks de début et de fin de session (vérification et note automatiques) |
| `scripts/` | Les outils (bibliothèque standard uniquement) : localisation de la mémoire, contrôle, sauvegarde, application |
| `docs/scheduling.md` | Configuration de l'exécution nocturne |

## Développement

```
python -X utf8 -m unittest discover -s tests -v
```

## Licence

MIT ([LICENSE](LICENSE))
