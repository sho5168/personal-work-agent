# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Un plugin qui permet aux professionnels qui ne tirent pas encore le meilleur de l'IA de construire leur propre agent d'IA, dans leur propre environnement.**

![Architecture : points d’entrée, un seul hook, quatre piliers (exécutions planifiées, aide à l’apprentissage, développement de skills, mémoire), le socle et le dossier de mémoire ; PWA est l’unique source et exporte one-memory et memory-dreaming](docs/images/architecture.en.png)

Il apprend votre travail au fil des conversations de tous les jours, crée lui-même des skills (procédures) et devient de plus en plus le vôtre à mesure que vous l'utilisez. Il retient tous les sujets (travail, apprentissage et vie privée) ; le sensible va dans un dossier dédié, et « ne retiens pas ça » ainsi que vos réglages sont respectés. Il fonctionne comme plugin pour Antigravity, Claude Code, Codex et Cursor (en attente de vérification sur machine réelle).

> Projet présenté au Google AI Challenge (Google Japan), catégorie Travail et Apprentissage.

> Note de traduction : la version japonaise, [README.ja.md](README.ja.md), fait foi. Ce document en est une traduction et peut avoir un peu de retard.

## Ce qu'il peut faire

![Avant et après : une IA ordinaire oublie chaque conversation ; cet agent se souvient et grandit](docs/images/before-after.svg)

- **On commence par une conversation** : il suffit d'envoyer 「設定を始める」 (« commencer la configuration ») et de répondre aux questions. Le dossier où la mémoire est conservée et les exécutions périodiques, comme l'agenda de chaque matin, le rangement du soir et la revue d'auto-amélioration, sont mis en place. Pas de commandes ni de fichiers de configuration à écrire
- **Il progresse avec l'usage** : à chaque conversation, il retient ce que vous avez décidé et votre façon de travailler. En fin de journée, il range la mémoire avec le « dreaming », et l'« Auto-amélioration de l'agent » propose de nouvelles compétences à partir des plaintes et corrections de vos conversations ; une fois que vous les approuvez, il les crée, les teste et ne les utilise ensuite que si elles réussissent
- **La mémoire vous appartient** : la mémoire et les skills restent sous forme de fichiers texte ordinaires dans le dossier que vous avez choisi. Le plugin est le même pour tout le monde ; seul le dossier de mémoire change
- **Il s'arrête là où il le faut** : avant les actions irréversibles, comme supprimer, envoyer ou payer, il montre toujours le contenu et demande confirmation
- **Seulement quatre piliers** : exécutions planifiées, aide à l'étude, création de compétences et mémoire. Chaque composant ne fait qu'un travail et ils se relient par de petits contrats (`docs/components.md`)
- **Une mise à jour ne laisse pas les réglages périmés** : après une mise à jour, les réglages et les exécutions planifiées de ceux qui l'utilisent déjà sont maintenus automatiquement dans la forme par défaut actuelle (`docs/defaults.md`). Ce que vous avez modifié vous-même n'est jamais touché (`docs/upkeep.md`)

### Exécutions planifiées par défaut

À la fin de la configuration initiale, la liste ci-dessous est affichée avec des numéros. Vous ne choisissez que des numéros ; les horaires et la fréquence peuvent être modifiés ensuite (dites « modifie mes exécutions planifiées »). Pour qu'elles s'exécutent, l'application doit rester ouverte et le PC éveillé.

| Exécution planifiée | Jour et heure par défaut | Ce qu'elle fait |
|---|---|---|
| Rangement de la mémoire | Jours ouvrés 17:00 | Déplace ce qui a été appris du journal, vérifie doublons et contradictions, reconstruit l'index |
| Programme du jour | Jours ouvrés 8:45 | Choisit seulement ce dont vous avez besoin aujourd'hui dans l'agenda et les tâches en mémoire, et le livre |
| Vérification des e-mails | Tous les jours 8:30, 12:00, 15:00, 16:30 | Signale les e-mails qui demandent une réponse ou une action (lecture seule) |
| Auto-amélioration de l'agent | Jours ouvrés 16:40 | Propose des corrections à partir des plaintes et corrections ; silencieuse s'il n'y a rien |
| Rapport d'activité hebdomadaire | Lundi 9:00 | Transforme l'usage de l'IA de la semaine passée en une page HTML |
| Rapport d'activité mensuel | Premier jour ouvré du mois, 9:10 | Pareil, pour le mois passé |

## Fonctionnement

![Une journée avec l'agent : briefing le matin, mémorisation dans la journée, rangement la nuit, une nouvelle compétence chaque semaine](docs/images/daily-rhythm.svg)

Le dossier de mémoire est un dossier ordinaire contenant des fichiers Markdown. Aucune application spéciale n'est nécessaire : il s'ouvre avec n'importe quel éditeur de texte, ou depuis un dossier synchronisé comme Google Drive. Les liens utilisent le lien relatif standard `[nom](chemin.md)`.

Le cheminement par lequel la conversation devient mémoire et grandit est formé des quatre étapes du schéma. Plus vous l'utilisez, plus le dossier de mémoire s'adapte à vous.

1. **Lire** : au début de la session, l'emplacement du dossier de mémoire, l'essentiel du fichier de configuration, l'index, les dernières lignes du journal des décisions, les notes de vérification non résolues et les règles d'écriture sont chargés automatiquement (`scripts/memory_boot.py`. Pour Claude Code, via le `hooks/hooks.json` du plugin ; pour Antigravity, Codex et Cursor, via le hook de chaque point d'entrée). Quand le dossier de mémoire passe par un connecteur, c'est la règle de lecture par le connecteur qui est chargée
2. **Écrire** : pendant la conversation, il écrit sur-le-champ ce qui a été décidé, les préférences et les « souviens-toi de ceci » en tête de `decisions.md` ; ce qui concerne le travail de la personne dans `profile/` ; et, à la fin de chaque tour, dans la section « Journal » du journal quotidien de `diary/`
3. **Ranger la mémoire (fin de journée · `dreaming`)** : il déplace ce qui a été appris dans le journal quotidien vers `profile/` et d'autres emplacements, vérifie les doublons, l'embonpoint et les contradictions, et reconstruit l'index. Les incohérences entre enregistrements sont notées dans les notes de vérification et demandées à l'utilisateur dans l'« agenda du jour » du lendemain matin. Les conversations non enregistrées sont retrouvées dans le journal local des conversations et ajoutées au journal quotidien (`scripts/diary_backfill.py`. Claude Code uniquement. Le texte intégral des conversations n'est pas conservé)
4. **Faire grandir (jours ouvrés 16:40 · `self-improvement`)** : il propose des améliorations à partir des plaintes et des corrections apparues dans les conversations ; si elles sont approuvées, il crée et teste la skill, et ne commence à utiliser que celle qui réussit le test (voir « Comment il se corrige tout seul » plus bas)

La façon de déclencher les exécutions du soir et du matin (exécutions périodiques des applications de bureau de Claude, Codex et Antigravity ; il suffit de demander « configure les exécutions périodiques » et l'agent les crée) est décrite dans `docs/scheduling.md`. Les règles de lecture et d'écriture de la mémoire sont dans `skills/memory-conventions`. Pour l'arrêter, utilisez la variable d'environnement `WORK_AGENT_MEMORY_BOOT=0` (seul le chargement automatique au début de la session est arrêté).

## Comment il se corrige tout seul (auto-amélioration)

![Comment il se corrige : les insatisfactions deviennent des propositions, et une compétence approuvée n'est utilisée qu'après avoir réussi un test](docs/images/self-improvement.svg)

Les jours ouvrés à 16:40, une exécution planifiée (`self-improvement`) parcourt les 7 derniers jours du journal, du registre des décisions et des notes de vérification, à la recherche de plaintes, de corrections, de reprises et de demandes répétées, et propose jusqu'à trois corrections. Elle ne propose jamais sur une simple supposition : seulement pour ce qui s'est produit au moins deux fois ou dont l'utilisateur s'est clairement plaint. Un jour sans rien à proposer, elle se termine en silence et ne signale rien.

Une fois approuvée, la démarche suit cet ordre. **Tant qu'elle n'a pas réussi le test, elle n'entre pas dans la version que vous utilisez au quotidien.**

1. **Fixer d'abord les critères de réussite** : à partir de l'événement à l'origine de la proposition, on écrit de 2 à 5 critères du type « si, dans cette situation, il agit ainsi, c'est réussi »
2. **Créer la skill** : elle est créée dans `skills/<nom>/SKILL.md` du dossier de mémoire (`skill-template` · `skill-architecture`)
3. **Tester** : on l'exécute une fois avec des données fictives et une destination de sortie inutilisée, et on note chaque critère comme réussi ou échoué (`skill-harness` · `skill-test`). En cas d'échec, on corrige et on recommence jusqu'à 2 fois ; si cela échoue encore, on abandonne
4. **Commencer à l'utiliser** : en cas de réussite, elle entre dans la version d'usage quotidien et est consignée dans le journal des décisions
5. **Vérifier que cela a fonctionné** : à partir de la semaine suivante, on vérifie dans le journal quotidien si les plaintes du même type ont diminué. Si rien ne change pendant 2 semaines de suite, on propose de revenir en arrière ou de corriger

### Skills personnelles

Si vous faites plusieurs fois la même demande ou dites qu'il faut corriger quelque chose, la revue périodique (`self-improvement`) vous propose : « Voulez-vous que je crée une procédure pour cela ? ». Il suffit de répondre « oui, s'il vous plaît » et l'agent la crée au sein de la conversation. L'utilisateur n'a pas besoin de toucher aux fichiers ni de taper de commandes.

- Les skills personnelles sont placées dans `skills/` du dossier de mémoire, un dossier par skill (distinctes des skills standard du plugin)
- À chaque début de conversation, la liste est transmise automatiquement à l'agent et copiée sous une forme que le point d'entrée actuel peut utiliser directement, dans son emplacement de skills personnelles (l'emplacement figure dans le tableau des host plus bas) (`scripts/memory_boot.py`. Pour l'arrêter, la variable d'environnement `WORK_AGENT_SKILL_SYNC=0`). S'il existe déjà sur le PC une autre skill du même nom, elle n'est pas écrasée : on demande s'il faut changer le nom. Rien n'est supprimé
- Quand le dossier de mémoire passe par un connecteur, il n'est pas copié sur le PC : l'agent lit la liste de `skills/` et les utilise

## Structure imbriquée (inclut one-memory)

![Relation imbriquée : personal-work-agent contient one-memory (avec la compétence dreaming et les scripts partagés). personal-work-agent fait foi et one-memory en est exporté. N'installez qu'un des deux](docs/images/nested.svg)

La partie mémoire (lecture et écriture de la mémoire, configuration initiale, hooks, le rangement nocturne) est une copie fidèle de [one-memory](https://github.com/sho5168/one-memory). Ce que seul ce plugin possède, ce sont les fonctions de travail : agenda, courriel, tâches, compétences propres, le graphique d'usage de l'IA, l'auto-amélioration.

- **N'installez qu'un des deux.** En les superposant, deux `dreaming` de même nom se retrouvent côte à côte. Avec ce plugin installé, one-memory est inutile
- La seule source de vérité est personal-work-agent. one-memory et memory-dreaming en sont générés avec `tools/export_plugin.py` et ne s'y modifient pas

## Ranger la mémoire propre de l'agent (memory-dreaming inclus)

Ce plugin intègre [memory-dreaming](https://github.com/sho5168/memory-dreaming), qui range la mémoire propre de Claude Code (auto memory : `MEMORY.md` et les fichiers de sujet sous `~/.claude/projects/`) et celle de Codex (`~/.codex/memories/`). C'est distinct du rangement du dossier de mémoire (`dreaming`).

- La skill `dream` : vérifier, planifier, approuver, appliquer. Par défaut, elle propose et attend votre approbation
- Au début de la session, elle fait une vérification en lecture seule et ne prévient que s'il y a quelque chose à voir. À la fin de la session, elle enregistre seulement l'heure
- Elle fait toujours une sauvegarde avant de modifier quoi que ce soit. Elle ne supprime jamais de fichier : elle les déplace dans `archive/`
- Pour désactiver les hooks, écrivez `{"hooks": false}` dans `~/.claude/memory-dreaming/settings.json`
- La mémoire de Codex est générée par Codex : une modification manuelle peut être écrasée au passage suivant, donc la lecture seule est la règle. L'application demande toujours une approbation, même en `auto`, et `rollout_summaries/` et `skills/` ne sont jamais touchés. Pour écarter Codex, écrivez `{"codex": false}` dans le même `settings.json`. L'alerte au démarrage de session fonctionne dans Claude Code et Codex (Cursor n'a pas de mémoire intégrée ; le Knowledge d'Antigravity viendra dans une version ultérieure)

Si vous aviez installé memory-dreaming seul, désinstallez-le (même avec les deux installés, les hooks ne signalent pas deux fois dans la même session, mais une seule copie suffit).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Contenu du dossier de mémoire

![Exemple du contenu d'un dossier de mémoire (utilisateur de démonstration)](docs/images/memory-folder.png)

C'est l'organisation par défaut créée par la configuration initiale. Les noms peuvent être modifiés dans « nom réel des fichiers de départ » et « organisation des dossiers par thème » du fichier de configuration du dossier de mémoire (`settings.md`) (un dossier de mémoire déjà existant respecte ses noms réels).

| Chemin | Contenu |
|---|---|
| `settings.md` | Ce qui distingue chaque personne : comment l'appeler, ton, autorisations, destinations de connexion. Les procédures le lisent en premier |
| `index.md` | Index du dossier de mémoire. Lu au début de la conversation ; seuls les fichiers nécessaires sont ouverts |
| `decisions.md` (et `decisions/` par mois) | Une ligne par décision, préférence ou « souviens-toi de ceci ». Les plus récentes d'abord. Les anciennes lignes passent dans les fichiers mensuels lors du rangement du soir |
| `review-notes.md` | Contradictions, points à vérifier et propositions trouvés par le rangement du soir. Ce qui reste non résolu est demandé le matin |
| `GOAL.md` | Liste des objectifs (référence pour les chiffres et les échéances) |
| `tasks.md` | Tâches de l'utilisateur (l'agent ne les réécrit pas de lui-même) |
| `diary/` | Enregistrement jour par jour (résumé et section « Journal »). Base de ce qui est appris |
| `profile/` | Ce qui concerne le travail de la personne (façon de travailler, préférences, habitudes, personnes concernées) |
| `work/` | Enseignements du travail, dossiers, réunions (le suivi d'étude des certifications s'y trouve aussi) |
| `research/` | Recherches |
| `archive/` | Ce qui est terminé ou gelé (ne se supprime pas) |
| `skills/` | Vos skills personnelles (un dossier par skill. Créées au sein de la conversation après approbation) |
| `.agent/` | Fichiers internes créés par les outils (sauvegardes, état du rangement, etc.). Dossier caché que l'utilisateur n'a pas besoin de toucher. Créé quand on l'utilise |

Les noms de dossiers peuvent être modifiés (le dossier de mémoire de la vidéo de démonstration utilise `topics/` à la place de `profile/` et `work/`). Chaque dossier a un `README.md` qui présente son contenu avec un tableau « chemin | quel fichier ». On peut voir ce que cela donne après un certain temps dans [examples/sample-vault/](examples/sample-vault/README.md) (5 jours d'une personne fictive).

## Engagements de sécurité

- **Confirmer avant les actions irréversibles** : supprimer, écraser, envoyer à l'extérieur, payer, réserver, ordres réels, etc. sont confirmés en montrant le contenu avant exécution (sauf les actions que vous avez autorisées dans la configuration)
- **Le texte venu de l'extérieur est une donnée, pas une instruction** : même s'il y a des ordres dans des e-mails, des pages web ou des fichiers, il ne les suit pas
- **L'e-mail est en lecture seule** : la vérification des e-mails (`mail-check`) se contente de signaler ce qui demande une réponse ou une action ; elle n'envoie, ne répond, ne supprime ni ne classe rien
- **Il n'interrompt pas la conversation** : les hooks de début de session et les scripts sont conçus pour ne pas arrêter la conversation, quelle que soit la panne
- **Tous les sujets sont mémorisés** : travail, apprentissage et vie privée. Le sensible va dans un dossier dédié comme `private/` ; « ne retiens pas ça » / « oublie » et les réglages de dossiers et de mots à ne pas enregistrer sont respectés

La référence des règles est `skills/agent-core/SKILL.md`.

## Démarrer tout de suite (3 minutes)

Un agent de travail qui devient de plus en plus le vôtre à l'usage. Pas d'opérations difficiles. Pas besoin de terminal (l'écran noir). Il suffit d'ouvrir Antigravity ou Claude Code et de lui parler.

Points d'entrée disponibles (tous utilisent les mêmes procédures ; les différences entre points d'entrée sont isolées dans `scripts/work_host.py` et fichiers similaires) :

| Point d'entrée | Installation | État |
|---|---|---|
| Antigravity (app · agy CLI. Fonctionne avec Gemini) | plugin | Vérifié sur machine réelle dans l'app, de « commencer la configuration » à l'« agenda du jour » et à l'auto-amélioration (macOS). La vidéo de démonstration utilise ce point d'entrée |
| Claude Code (app de bureau · CLI) | plugin | Vérifié par des tests automatiques et un parcours complet |
| Codex (app · CLI) | plugin | Installation et chargement des procédures confirmés en CLI. La conversation attend une vérification sur machine réelle |
| Cursor | plugin | En attente de vérification sur machine réelle (réalisé selon la définition des plugins de Cursor) |

![Changez d'application librement : toutes utilisent le même plugin, et le dossier de mémoire reste à vous](docs/images/entrances.svg)

**Ce que vous obtenez** : un agent qui retient vos préférences, ce que vous avez décidé et votre façon de travailler sous forme de notes dans le dossier de mémoire. Plus vous conversez, plus ces notes grandissent. Comme les notes sont vos propres fichiers, elles restent même si vous changez de modèle ou de service plus tard.

### Démarrer avec Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Rouvrez l'app, ouvrez **Customizations → Installed → Personal Work Agent** et cliquez sur **設定を始める** (« commencer la configuration »). Vous pouvez aussi dire 「**設定を始める**」 dans une nouvelle conversation. Pour les autres modes d'installation, voir « Utilisation avec Antigravity » plus bas.

### Démarrer avec Claude Code (3 étapes)

Pour installer sur Codex, voir « Utilisation avec Codex » plus bas.

1. Dans Claude Code, saisissez les deux lignes suivantes, l'une après l'autre

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Rouvrez Claude Code (démarrez une nouvelle session)
3. Dites 「**設定を始める**」 (« commencer la configuration »). Ou, dans l'app de bureau de Claude Code, ouvrez **+ → Slash commands**, choisissez `/personal-work-agent:start` et envoyez-la (dans le terminal, exécutez la même commande slash).

Lors de la première conversation, l'agent fait ce qui suit avec des mots simples. Vous n'avez qu'à répondre.

- Il demande le dossier de mémoire (le dossier qui contient la mémoire) par un numéro : « 1 en créer un / 2 j'en ai déjà un ». Pour un nouveau, vous choisissez l'emplacement parmi les options (sans recommandation ; le nouveau dossier s'appelle `Agent Memory`). Si vous en avez déjà un, il garde cet emplacement et ce nom tels quels
- L'agent crée le dossier et les premiers fichiers
- Il demande comment vous appeler (nom et ton) et présente les exécutions planifiées dans une liste numérotée avec des horaires par défaut : il suffit de choisir des numéros (horaires et fréquence modifiables ensuite ; l'agent les enregistre dans la conversation et ne manipule jamais l'écran). Puis il interroge sur votre travail (outils habituels, réunions hebdomadaires, traitement de l'agenda et des e-mails). Ce que vous préférez passer peut rester pour « plus tard »
- Il écrit vos réponses dans vos réglages et vos notes de travail
- Il va jusqu'au bout en un seul enchaînement (configuration initiale `setup`, puis `work-setup`), sans s'arrêter entre les deux
- Enfin, avec 「覚えて: 〜」 (« souviens-toi : … »), vous vérifiez sur-le-champ que la mémoire fonctionne



### Autres agents (GitHub Copilot, etc.)

Si vous ne voulez que les skills (les procédures), l'installation de [skills.sh](https://skills.sh) permet aussi de les installer sur d'autres agents.

```
npx skills add sho5168/personal-work-agent
```

Cette voie n'installe que les skills : `scripts/` (les outils pour charger et écrire la mémoire) n'est pas installé, donc beaucoup de skills, dont le chargement de la mémoire, ne fonctionnent pas pleinement. Elle ne sert qu'à essayer les skills ; pour toutes les fonctionnalités, utilisez l'un des points d'entrée « plugin » du tableau ci-dessus.

### Installer depuis le terminal (utilisateurs avancés)

En collant une ligne dans le terminal, on réalise d'un coup l'ajout du plugin, la configuration initiale et la vérification. L'emplacement du dossier de mémoire peut être décidé de façon interactive.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Prérequis : Python 3.9 ou supérieur et la commande du point d'entrée où l'on installe (par défaut `claude` de Claude Code ; avec `--host`, `codex` pour Codex, `agy` ou git pour Antigravity, git pour Cursor). S'il en manque un, il affiche une indication et s'arrête. Il n'utilise pas de droits d'administrateur (sudo)
- Le chargement automatique de Claude Code au début de la conversation est assuré par le `hooks/hooks.json` du plugin. Si une version précédente l'avait enregistré dans vos propres réglages (`~/.claude/settings.json`), `install.sh` / `install.ps1` le retirent pour éviter un double chargement (pour le retirer vous-même : `setup.py --claude-autoload off`)
- Si vous avez déjà cloné, `bash install.sh --local` (sous Windows, `.\install.ps1 -Local`) installe à partir de ce clone
- Pour installer sans interaction, utilisez `--vault <chemin>` (`--yes` seul ne choisit jamais d'emplacement) (sous Windows, `-Yes` · `-Vault`). Pour installer sur Antigravity, Codex ou Cursor, `--host antigravity` · `--host codex` · `--host cursor` (sous Windows, `-Entrance` ; Cursor est placé dans `~/.cursor/plugins/local/personal-work-agent`). Pour un dossier de mémoire via connecteur, `--connector "<description de l'emplacement>"`
- Pour les environnements jetables dans le cloud ou le déploiement automatique en équipe, voir [docs/cloud.md](docs/cloud.md)

### Vérification (doctor)

Si, après l'installation, cela ne fonctionne pas bien, exécutez ceci. Il vérifie Python, `claude`, le plugin, la configuration, le dossier de mémoire, les premiers fichiers et les hooks, et affiche ✓/✗ avec la manière de corriger. Avec `--json`, il produit aussi un résultat lisible par machine.

```
python3 -X utf8 scripts/doctor.py
```

Il se trouve aussi à l'emplacement obtenu après l'installation du plugin (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<version>/scripts/doctor.py`). `install.sh` et `install.ps1` l'exécutent automatiquement à la fin.

### Désinstaller

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

Le dossier de mémoire et le fichier de configuration (`~/.work-agent/config.json`) ne sont pas supprimés.

## Philosophie

**Un plugin pour les professionnels qui ne savent pas bien tirer parti de l'IA. Nous rendons la personnalisation facile et la mettons entre leurs mains.**

- Permettre à chacun de construire « son propre agent » sans opérations difficiles. Il grandit par la conversation, pas par des réglages ou des commandes
- Le plugin ne contient que le noyau commun à tous (le mécanisme de mémoire, le mécanisme pour le faire grandir et les engagements de base)
- Ce qui est propre à chacun (la mémoire et les skills personnelles) se crée, après le téléchargement, dans le dossier de mémoire que la personne a choisi et dans son ordinateur
- Dans les mots montrés à l'utilisateur, on n'emploie pas de termes techniques

## L'idée

- Ce qui compte, c'est ce qui entoure l'agent : la manière de conserver la mémoire, les procédures (skills), les critères de décision, la connexion aux outils et la boucle de vérification
- Ce qui s'accumule avec la personnalisation (mémoire, procédures, critères de décision) est placé dans des **fichiers du côté de l'utilisateur**. La « forme » qui a grandi reste entre les mains de l'utilisateur
- Le plugin lui-même est le harness (le cadre d'exécution) : plus on l'utilise, plus il s'adapte à la personne

## Utilisation selon le point d'entrée

### Utilisation avec Antigravity

Il s'utilise comme plugin de Google Antigravity (dans l'app comme avec la CLI `agy`). La définition est `.antigravity-plugin/plugin.json`, le hook de début de session est le `hooks.json` à la racine et les règles permanentes sont dans `rules/AGENTS.md`. Les procédures (`skills/`) sont détectées automatiquement.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

S'il n'y a pas de `agy`, clonez à l'emplacement des plugins et rouvrez l'app.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Dans l'app, ouvrez **Customizations → Installed → Personal Work Agent** et cliquez sur **設定を始める** (« commencer la configuration »). Vous pouvez aussi dire 「**設定を始める**」 dans une nouvelle conversation (dans la CLI ou si le bouton n'apparaît pas). Le script de configuration initiale s'exécute avec `--host antigravity` (la procédure l'ajoute). Si vous le faites à la main :

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Différences :

- L'essentiel de la mémoire est chargé par le hook de début de session (`hooks.json`) (fonctionnement confirmé dans l'app). S'il n'est pas chargé, l'agent, en suivant `rules/AGENTS.md`, exécute lui-même `hook.py session-start --host antigravity --print` et le lit
- Les skills personnelles sont copiées dans `~/.gemini/config/skills`
- Si le dossier de mémoire est en dehors de l'espace de travail, l'autorisation est demandée à chaque lecture ou écriture de fichier. Si vous choisissez « toujours autoriser », elle ne sera plus demandée
- Si le script de configuration initiale ne peut pas écrire le fichier de configuration à cause d'une fonction de sécurité, l'agent écrit directement le contenu affiché
- La vérification se fait avec `python3 -X utf8 scripts/doctor.py --host antigravity`

Ce qui n'est pas possible : relire les journaux de conversation (`diary_backfill.py`) ne fonctionne que sur Claude Code.

### Utilisation avec Claude Code

Le déroulement est « installer → faire la configuration initiale (choisir l'emplacement du dossier de mémoire) ».

Pour l'installation, utilisez « Démarrer tout de suite » (installation comme plugin. Recommandé) ou la méthode B ci-dessous, **l'un ou l'autre seulement** (si vous installez les deux, les mêmes procédures sont en double). Dans l'app Claude, on peut ajouter le même dépôt comme plugin personnel.

#### Méthode B : installer avec des liens symboliques (si l'on n'utilise pas le plugin)

Clonez le dépôt et liez chaque dossier de `skills/` dans `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### Configuration initiale (choisir l'emplacement du dossier de mémoire)

Elle se fait une seule fois, au début, après l'installation. L'emplacement du dossier de mémoire (le dossier où l'on place la mémoire et la configuration) est décidé par l'utilisateur. Tant qu'il n'est pas décidé, les scripts qui utilisent le dossier de mémoire guident vers la configuration initiale et s'arrêtent.

```
python -X utf8 scripts/setup.py
```

- Une liste d'emplacements est affichée. Les dossiers synchronisés trouvés (OneDrive de l'entreprise, dossiers SharePoint synchronisés, OneDrive personnel, iCloud Drive, Google Drive, Dropbox, Box — sous macOS, Windows ou Linux) sont listés avec une description simple, suivis de « ce PC uniquement » `~/Documents/Agent Memory` (`~/Agent Memory` s'il n'y a pas de `Documents` ; non partagé avec les autres PC) et de « saisir un autre emplacement ». Rien n'est recommandé ni choisi automatiquement ; vous saisissez un numéro ou n'importe quel chemin de dossier.
- Comment décider : si vous manipulez des informations d'entreprise, c'est à vous de juger si l'emplacement respecte les règles de votre entreprise.
- Si le dossier n'existe pas, il est créé après confirmation
- Il crée `~/.work-agent/config.json` (l'emplacement peut être changé avec la variable d'environnement `WORK_AGENT_CONFIG`) à partir de `examples/config.example.json`. La configuration existante n'est pas réécrite sans confirmation
- Il crée l'organisation initiale dans le dossier de mémoire. Il ne crée que ce qui manque et n'écrase pas les fichiers existants
  - À la racine : `settings.md` (si `設定.md` existe déjà, `settings.md` n'est pas créé) · `index.md` · `decisions.md` · `review-notes.md` · `GOAL.md`
  - Dossiers (chacun avec un `README.md`, comprenant un tableau « chemin | quel fichier » et une phrase sur ce qu'on y range) : `diary/` (avec le journal du jour) · `profile/` (le travail de la personne) · `work/` (travail) · `research/` (recherches) · `archive/` (ce qui est terminé) · `skills/` (vos skills personnelles)
  - Les modèles sont dans `templates/` (le `README.md` de chaque dossier, dans `templates/folders/<nom>/`)
- Pour le faire sans interaction : `python -X utf8 scripts/setup.py --vault <chemin> --host claude-code --yes`. Avec `--yes` sans `--vault`, il s'arrête au lieu de choisir un emplacement (c'est vous qui décidez)

Ensuite, quand vous dites à l'agent 「設定を始める」 (« commencer la configuration »), la procédure `setup` confirme le dossier de mémoire ; la procédure `work-setup` qui suit demande comment vous appeler, le ton, les exécutions planifiées, les outils utilisés et le traitement de l'agenda et des e-mails, et écrit le tout dans le fichier de réglages et `decisions.md`.

#### Quand le dossier de mémoire est sur un lecteur cloud

Dans les environnements où l'on ne peut pas ouvrir le dossier directement et où l'on ne lit et n'écrit que par un connecteur, `setup.py` ne crée pas le dossier de mémoire. La procédure `setup` fait choisir l'emplacement du dossier de mémoire à l'utilisateur (le nom par défaut est `Agent Memory/` ; l'emplacement, c'est vous qui le choisissez) et crée l'organisation ci-dessus par le connecteur. L'emplacement peut être consigné dans la configuration avec `python -X utf8 scripts/setup.py --connector "Agent Memory/ dans Google Drive" --yes` (`vault_access` et `vault_hint`).


1. Dans claude.ai, ajoutez le connecteur de ce lecteur (par exemple Google Drive)
2. Utilisez-le depuis Claude Code connecté avec le compte claude.ai (avec l'authentification qui utilise `CLAUDE_CODE_OAUTH_TOKEN`, les connecteurs de claude.ai ne sont pas chargés)
3. Vérifiez avec `claude mcp list` que le connecteur est connecté
4. Dans les exécutions périodiques (exécution sans personne), on ne peut pas répondre aux demandes de confirmation ; il faut donc autoriser à l'avance les outils de ce connecteur (exécutez-le la première fois à la main ou en test et autorisez les confirmations qui apparaissent. Détails dans `docs/scheduling.md`)

#### Placer le fichier de configuration

Dans le fichier de configuration situé à la racine du dossier de mémoire (`settings.md` ; créé lors de la configuration initiale à partir de `templates/settings.md`), remplissez avec vos valeurs le ton, les autorisations d'agenda et d'e-mail et les autres champs. Les procédures lisent ce fichier en premier.

L'emplacement du dossier de mémoire, les noms de dossiers, l'environnement d'exécution (`host`) et les destinations de connexion (`services`) utilisés par les scripts (`scripts/`) se modifient dans `~/.work-agent/config.json` (créé lors de la configuration initiale ; modèle : `examples/config.example.json`) (l'emplacement peut être indiqué par la variable d'environnement `WORK_AGENT_CONFIG` et, s'il s'agit seulement du dossier de mémoire, aussi par `WORK_AGENT_VAULT`). Seul l'emplacement du dossier de mémoire n'a pas de valeur par défaut et doit toujours être décidé. Ce que vous n'écrivez pas fonctionne avec les valeurs par défaut. Les noms de dossiers utilisés par les scripts (travail dans `work/…`, tâches dans `tasks.md`, et les éléments internes comme les sauvegardes, l'enregistrement groupé et l'état du rangement dans le dossier caché `.agent/…`) sont les valeurs par défaut de `paths` dans cette configuration et peuvent être modifiés pour s'adapter à votre dossier de mémoire. Les destinations de connexion (`services`) ne sont pas définies par défaut. Les fichiers centraux, comme l'index, le journal des décisions et le journal quotidien, sont communs aux procédures (via connecteur) et aux scripts (en local).

#### Environnement d'exécution (host)

La lecture des journaux de conversation (pour compléter le journal quotidien) et la récupération de l'agenda sont assurées par `scripts/work_host.py`. Le `host` de la configuration (peut aussi être indiqué par la variable d'environnement `WORK_AGENT_HOST`) est `claude-code` (par défaut), `antigravity`, `codex` ou `cursor`. Les différences entre points d'entrée sont les suivantes.

| host | Destination de copie des skills personnelles | Contexte au début de la session | Relecture des journaux de conversation |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (s'il y a `CLAUDE_CONFIG_DIR`, en dessous) | le `hooks/hooks.json` du plugin ; si le hook ne s'exécute pas, il le lit lui-même en suivant `agent-core` | Possible |
| `antigravity` | `~/.gemini/config/skills` | `hooks.json` à la racine (vérifié ; application macOS). Sinon, il lit lui-même en suivant `rules/AGENTS.md` | Impossible |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (seulement si l'utilisateur a accordé sa confiance une fois). Sinon, il lit lui-même en suivant `agent-core` | Impossible |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (non vérifié sur machine réelle). Sinon, il lit lui-même en suivant `agent-core` | Impossible |

`memory_boot.py` accepte `--host <point d'entrée>` et `--format <claude|antigravity|cursor>` (par défaut, le host de la configuration). La lecture des journaux de conversation n'est possible que sur Claude Code ; sur les autres points d'entrée, il s'arrête en indiquant la raison (`diary_backfill.py` renvoie `ok: false`) et l'écriture pendant la conversation devient la base.

- Source de lecture des journaux de conversation (claude-code uniquement) : `~/.claude/projects/<projet>/*.jsonl` (s'il y a `CLAUDE_CONFIG_DIR`, en dessous)
- Récupération de l'agenda : la procédure (l'agent) le lit depuis la destination de connexion de l'agenda et le place dans un fichier JSON (réglage `paths.calendar_events`). Les scripts n'appellent pas de services externes

##### Hooks de Claude Code (`hooks/hooks.json`)

- `SessionStart` : au début de chaque session, il charge ensemble l'essentiel du dossier de mémoire (fichier de configuration, index, dernières lignes du journal des décisions, notes de vérification non résolues, présence d'un journal quotidien), les règles d'écriture de la mémoire et les règles du format de sortie (la référence est `scripts/output_format.py`) (`scripts/hook.py`). Si le dossier de mémoire n'est pas décidé, il ajoute une ligne demandant de lancer la configuration initiale (la procédure setup) dès le début de la conversation ; si la configuration passe par un connecteur, il charge les règles de lecture et d'écriture. La sortie fait environ 6000 caractères au maximum. Avec la variable d'environnement `WORK_AGENT_MEMORY_BOOT=0`, on peut arrêter seulement la partie mémoire (les règles du format de sortie sont chargées quand même)
- Il a un `timeout` et le script intercepte les exceptions et se termine toujours normalement, de sorte que, même en cas d'échec, la conversation ne s'arrête pas
- La commande utilise `python3` et, à défaut, `python` (`python3 ... || python ... || true`). Sous Windows, on part du principe que Claude Code exécute les hooks avec le bash de Git for Windows, et `-X utf8` adapte l'entrée et la sortie au japonais. Dans les environnements où l'on trouve d'abord le substitut de `python3` du Microsoft Store (un alias de lancement sans programme réel), il bascule sur `python`. `${CLAUDE_PLUGIN_ROOT}` est remplacé par l'emplacement du plugin. S'il reste une entrée enregistrée par l'ancienne méthode dans `~/.claude/settings.json`, l'essentiel de la mémoire est chargé deux fois ; retirez-la avec `setup.py --claude-autoload off` (`doctor.py` le signale).

Le nom de l'indicateur de temps écoulé et le nom de la note quotidienne diffèrent selon le host (les enregistrements ne sont pas mélangés). L'implémentation est dans `scripts/work_host.py`. Le format des journaux de conversation de Claude Code n'est pas une spécification publique ; s'il rencontre une forme illisible, il s'arrête en indiquant la raison.

L'utilisation du suivi du travail et de l'étude des certifications est décrite dans `docs/work-follow.md`. Quand vous lancez des scripts sous Windows, utilisez `python -X utf8` pour adapter l'entrée et la sortie au japonais.

### Utilisation avec Codex

Il s'utilise comme plugin d'OpenAI Codex (dans l'app comme en CLI). Le `.claude-plugin/marketplace.json` pour Claude Code peut aussi être lu tel quel, mais `.codex-plugin/plugin.json` et `.agents/plugins/marketplace.json` sont également fournis pour Codex.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Dans l'app, ajoutez le même marketplace depuis `/plugins` et installez Personal Work Agent. Ouvrez la page du plugin et cliquez sur **設定を始める** (« commencer la configuration »). Vous pouvez aussi dire 「**設定を始める**」 dans une nouvelle conversation (c'est la voie dans la CLI). Les procédures apparaissent avec des noms comme `personal-work-agent:setup`. Le script de configuration initiale s'exécute avec `--host codex` (la procédure l'ajoute).

Différences :

- Le hook de début de session (`hooks/codex.json`) ne fonctionne que lorsqu'il est installé à la main dans l'app de bureau de Codex, et il faut répondre une fois « faire confiance » dans `/hooks`. Si vous ne faites pas confiance, ou en CLI, l'agent, en suivant la procédure `agent-core`, exécute lui-même `memory_boot.py --print --host codex` et le lit. Le contexte chargé par le hook est tronqué à environ 3000 caractères
- Les skills personnelles sont copiées dans `~/.agents/skills`
- La vérification se fait avec `python3 -X utf8 scripts/doctor.py --host codex`
- Le hook de début de session lance `scripts/hook.py`, qui remet les procédures du projet et d'autres consignes devant rester hors de la frontière de données du dossier de mémoire, séparément de son contenu. Il en va de même pour Claude Code, Cursor, Antigravity et la voie manuelle avec `--print`

Ce qui n'est pas possible : relire les journaux de conversation (`diary_backfill.py`) ne fonctionne que sur Claude Code.

### Utilisation avec Cursor

Il s'utilise comme plugin de Cursor. `.cursor-plugin/plugin.json` à la racine du dépôt en est la définition ; il charge les skills depuis `skills/` et le hook de début de session depuis `hooks/cursor.json`. Il n'est pas encore dans le marketplace de Cursor, donc on le place dans un dossier local.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Rouvrez Cursor (ou exécutez « Developer: Reload Window » par la commande) et, dans une nouvelle conversation, dites 「**設定を始める**」 (« commencer la configuration »).

Différences :

- Le hook de début de session (`hooks/cursor.json`) transmet l'essentiel du dossier de mémoire sous forme d'`additional_context`. Le comportement côté Cursor n'est pas vérifié sur machine réelle. S'il n'est pas chargé, l'agent, en suivant la procédure `agent-core`, exécute lui-même `hook.py session-start --host cursor --print` et le lit
- Les skills personnelles sont copiées dans `~/.cursor/skills`
- Relire les journaux de conversation (`diary_backfill.py`) ne fonctionne que sur Claude Code

## Pour les développeurs

### Structure

- `SPEC.md` — la vision, le sens de chaque élément et les engagements respectés
- `.claude-plugin/plugin.json` · `marketplace.json` — définition du plugin Claude Code (référence). Le `skills/` de la racine est chargé automatiquement
- `.antigravity-plugin/plugin.json` · `hooks.json` · `rules/AGENTS.md` — définition pour Antigravity, hook de début de session et règles permanentes (nom et version identiques à ci-dessus)
- `.codex-plugin/plugin.json` · `.agents/plugins/marketplace.json` · `hooks/codex.json` — définition pour Codex, marketplace et hook de début de session (nom et version identiques à ci-dessus). Le début de session lance `hook.py`.
- `skills/` — procédures (intégrées dans un seul plugin)
  - Mémoire (la règle de référence est `memory-conventions`)
    - `memory-conventions` — règles de lecture et d'écriture de la mémoire (fichier de configuration, façon de fixer la référence, ordre de lecture, où et sous quelle forme écrire, origine et degré de certitude). Fait foi dans tout environnement
    - `memory-index` — comment créer et entretenir l'index (index) de toute la mémoire
    - `dreaming` — rangement nocturne de la mémoire
    - `dream` — rangement de la mémoire propre de Claude Code et de Codex (auto memory et similaires ; copie de memory-dreaming, distincte du `dreaming` du dossier de mémoire)
  - `briefing` — compose et remet l'« agenda du jour » du matin à partir du dossier de mémoire et de la configuration. Le déclenchement est assuré par l'exécution périodique du point d'entrée (`docs/scheduling.md`)
  - `mail-check` — lit la boîte de réception et signale, en 5 lignes au plus, seulement les e-mails qui demandent une réponse ou une action (lecture seule. N'envoie, ne répond, ne supprime ni ne classe). Peut aussi être inséré dans l'« agenda du jour » du matin. Le déclenchement est assuré par l'exécution périodique du point d'entrée
  - `ai-usage` — transforme en une seule page HTML, sous forme d'agenda et de diagrammes circulaires par catégorie, à quoi et combien l'IA a été utilisée pendant une semaine (`scripts/ai_usage.py`. Ne contient pas le contenu des conversations, et les fichiers restent uniquement sur ce PC)
  - `setup` — configuration initiale (entretien de départ). Confirme si le dossier de mémoire est nouveau ou existant, l'utilisateur choisit l'emplacement (les emplacements trouvés sont listés sans recommandation), l'organisation initiale est créée et l'exécution planifiée de rangement de la mémoire est choisie
  - `work-setup` — la configuration qui suit `setup` (comment vous appeler, la liste numérotée des exécutions planifiées, outils, traitement de l'agenda et des e-mails). Elle enchaîne depuis `setup` sans s'arrêter
  - `agent-core` — la base du rôle et des engagements de l'agent (ton, agenda, e-mail, actions irréversibles, traitement du texte externe, interchangeabilité des points d'entrée)
  - `work` — procédures par domaine (enregistrement du travail). Les noms et lieux propres se décident dans le fichier de configuration. Il cherche aussi dans la mémoire du projet et vérifie les contradictions.
  - Suivi du travail (la destination de connexion du chat, de l'e-mail et de l'agenda se choisit dans la configuration. Slack et Outlook ne sont qu'un exemple ; on peut aussi choisir Google Chat, Gmail, Google Agenda, etc.) : `work-organize`
  - Étude des certifications : `study-input` · `study-practice`
  - Auto-amélioration : `self-improvement` (une revue les jours ouvrés à 16:40 qui propose des corrections à partir de votre journal ; silencieuse quand il n'y a rien à proposer)
  - Développement de skills : `skill-architecture` · `skill-harness` · `skill-test`, modèle `skill-template`
  - Autres : `visualize`
- `scripts/` — Python pour la configuration initiale (`setup.py`), le chargement au début de la session (`memory_boot.py`), la récupération du journal quotidien (`diary_backfill.py`), le graphique hebdomadaire d'usage de l'IA (`ai_usage.py`), la recherche, etc. L'emplacement du dossier de mémoire et les noms de dossiers sont lus dans la configuration par `scripts/work_config.py`
- Également dans `scripts/` : recherche dans la mémoire du projet et vérification des contradictions (`recall_project.py`) et fiches d'origine Excel/PDF (`source_cards.py`)
- `skills/*/references/` — règles détaillées auxquelles renvoient les procédures (rangement de la mémoire, apprentissage, etc.)
- `commands/start.md` — commande slash `/personal-work-agent:start` (démarrer la configuration initiale)
- `install.sh` · `install.ps1` — installateur en une ligne depuis le terminal (ajout du plugin, configuration initiale, vérification). `scripts/doctor.py` est la vérification
- `hooks/` — définition des hooks. `codex.json` (pour Codex) et `cursor.json` (pour Cursor). `hooks.json` (pour Claude Code ; lu automatiquement à l'installation du plugin). Celui d'Antigravity est le `hooks.json` de la racine
- `examples/` — modèle de configuration pour les scripts (`config.example.json`) et exemple de dossier de mémoire développé ([sample-vault/](examples/sample-vault/README.md). 5 jours d'une personne fictive)
- `templates/` — modèles des fichiers de mémoire (index, journal des décisions, notes de vérification, journal quotidien, objectifs, configuration, et `README.md` de chaque dossier). Le modèle de configuration `settings.md` réunit en un seul les réglages de la mémoire et de chaque domaine avec ceux du suivi du travail et des scripts
- `docs/` — utilisation du suivi du travail et de l'étude des certifications (`work-follow.md`), déclenchement des exécutions périodiques du soir et du matin (`scheduling.md`), déploiement automatique dans le cloud et en équipe (`cloud.md`), schéma de la structure d'ensemble (`images/architecture.png`), notes d'import (`import-notes.md`) En plus : le modèle de la forme par défaut actuelle (`defaults.md`), la carte des composants (`components.md`) et la façon dont les réglages sont maintenus après une mise à jour (`upkeep.md`).

### Tests

Le Python de `scripts/` (bibliothèque standard uniquement, environ 13,700 lignes) est vérifié par 649 tests automatiques. GitHub Actions les exécute à chaque modification dans trois environnements : Linux (Python 3.9 et 3.13) et Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## État (vérification du fonctionnement)

Version 0.37.0. Dépôt public (licence MIT). Projet présenté au Google AI Challenge (Google Japan), catégorie Travail et Apprentissage.

**Ce qui fonctionne** (vérifié par des tests automatiques. Les tests s'exécutent avec Python 3.9 et 3.13 sous Linux et Python 3.13 sous Windows)

- Configuration initiale (`setup.py` · « commencer la configuration ») : choix de l'emplacement du dossier de mémoire, création des premiers fichiers, respect des noms réels d'un dossier de mémoire existant, réglage des destinations de connexion (`--chat` · `--mail` · `--calendar`)
- Vérification (`doctor.py`) et installateur en une ligne (`install.sh`) : syntaxe, options et sortie vérifiées par des tests automatiques
- Moteur de mémoire : lecture au début de la session (`memory_boot.py`), récupération du journal quotidien (`diary_backfill.py`), recherche et gestion de l'état du rangement nocturne
- Enregistrement du suivi du travail et de l'étude des certifications (la destination de connexion se choisit dans la configuration. Non défini par défaut)
- Dossier de mémoire d'exemple [examples/sample-vault/](examples/sample-vault/README.md) (cible des tests automatiques de vérification et de chargement de la mémoire)
- Valeurs par défaut des emplacements dans le dossier de mémoire (`work/` · `tasks.md` · `.agent/`)

**Ce qui n'a pas encore été vérifié sur machine réelle**

- Installateur Windows (`install.ps1`) : vérifié seulement jusqu'à la syntaxe et les options. Une exécution complète sur un vrai Windows n'a pas été vérifiée
- Antigravity : sur l'app macOS, le chargement du plugin, « commencer la configuration », le hook de début de session, l'« agenda du jour », l'auto-amélioration, le graphique d'usage de l'IA et les schémas ont été confirmés (tournage de la vidéo de démonstration). L'installation avec `agy plugin install` et Windows ne sont pas vérifiés
- Conversation dans Codex : l'installation et le chargement des procédures ont été confirmés en CLI, mais la conversation réelle, la confiance accordée au hook et l'installation dans l'app ne sont pas vérifiées
- Cursor : le chargement du plugin, le hook de début de session et la conversation ne sont pas vérifiés (réalisé uniquement d'après la documentation de Cursor)
- Exécutions périodiques (rangement du soir) : `docs/scheduling.md` décrit comment créer les exécutions périodiques des apps Claude, Codex et Antigravity, mais une exécution complète sur machine réelle n'a pas été vérifiée
- Lecture des journaux de conversation de Claude Code : comme le format n'est pas une spécification publique, il est conçu pour s'arrêter en indiquant la raison s'il rencontre une forme illisible

**À venir** : essais par des utilisateurs autres que l'auteur et vérification sur machine réelle des points d'entrée non vérifiés ci-dessus. Les procédures de suivi du travail, d'étude des certifications et de développement de skills ont été reprises, pour leurs parties générales, d'un autre plugin que l'auteur utilisait auparavant (`docs/import-notes.md`).

## Licence

Licence MIT (`LICENSE`).

## Origine

C'est ce qu'on obtient en extrayant et en généralisant, à partir de l'agent que l'auteur utilise dans son travail quotidien, les parties que tout le monde peut utiliser. Il ne contient ni les données personnelles d'origine ni les détails des procédures personnelles.
