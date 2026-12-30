<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Icône de Personal Work Agent" width="128" height="128">

# Personal Work Agent

**Un plugin pour aider les professionnels à bien utiliser l'IA dans leur travail.**

Installez-le, puis dites « commencer la configuration ». Il apprend votre façon de travailler, évolue avec vous et vous permet de déléguer le travail important sans erreur.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Démarrage rapide</b></a> · <a href="#features"><b>Fonctionnalités</b></a> · <a href="#how-it-works"><b>Fonctionnement</b></a> · <a href="#faq"><b>FAQ</b></a> · <a href="docs/details.fr.md"><b>Documentation</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent : présentation en 30 secondes](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Site web / page de présentation](https://pwa-lp.pages.dev/)

</div>

<br>

- Pour les professionnels dont l'entreprise fournit une application d'IA (ChatGPT, Claude, etc.). Pas besoin d'être développeur
- Installez-le, puis dites simplement « commencer la configuration ». Ni commande ni fichier de configuration
- Fonctionne avec Codex (ChatGPT), Claude Code et Antigravity (Cursor : en attente d'essai sur appareil réel)

<a id="features"></a>

## Quatre piliers au service de votre travail

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Exécutions planifiées

Le programme du matin, le rangement de la mémoire et le rapport hebdomadaire arrivent seuls aux heures choisies. Dans les applications dotées de tâches planifiées dans le cloud, ils fonctionnent même PC fermé.

</td>
<td width="50%" valign="top">

### 📚 Aide à l'apprentissage

enregistre l'étude et les exercices pour une certification, pour reprendre là où vous vous étiez arrêté

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Développement de skills

si vous demandez souvent la même chose, il propose une procédure (skill) ; une fois approuvée, il la crée et la teste, et n'utilise que ce qui réussit

</td>
<td width="50%" valign="top">

### 🧠 Mémoire

retient décisions, préférences et façon de travailler dans votre propre dossier, pour ne plus tout réexpliquer. Dans Claude Code et Codex sur ordinateur, il vérifie aussi à la fin de chaque réponse qu'on n'a pas oublié de noter ce que vous n'avez pas demandé de retenir. Avant de proposer quoi que ce soit, il lit vos objectifs et les critères de décision que vous avez approuvés

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Travail complexe, réparti en compétences par rôle : garder la qualité

Ce qu'une seule compétence peut traiter reste dans une seule compétence. Le travail complexe est réparti en compétences par rôle, comme rassembler, calculer, rédiger et vérifier, utilisées dans l'ordre jusqu'au résultat. On évite ainsi la baisse de qualité due à une compétence trop chargée. Vous ne vous adressez qu'à une seule compétence d'entrée.

</td>
</tr>
</table>

![Avant et après : une IA ordinaire oublie chaque conversation ; cet agent se souvient et grandit](docs/images/before-after.svg)

<a id="quick-start"></a>

## Démarrer tout de suite (3 minutes)

Un agent de travail qui devient de plus en plus le vôtre à l'usage. Pas d'opérations difficiles. Pas besoin de terminal (l'écran noir). Il suffit d'ouvrir Antigravity ou Claude Code et de lui parler.

**Quel point d'entrée choisir ?** Tous utilisent les mêmes compétences ; les différences entre points d'entrée sont isolées dans `scripts/work_host.py` et quelques fichiers de manifeste.

| Point d'entrée | Installation | État |
|---|---|---|
| Antigravity (app · agy CLI. Fonctionne avec Gemini) | plugin | Vérifié sur machine réelle dans l'app, de « commencer la configuration » à l'« agenda du jour » (macOS). La vidéo de démonstration utilise ce point d'entrée |
| Claude Code (app de bureau · CLI) | plugin | Vérifié par des tests automatiques et un parcours complet |
| Codex (app · CLI) | plugin | Installation et chargement des procédures confirmés en CLI. La conversation attend une vérification sur machine réelle |
| Cursor | plugin | En attente de vérification sur machine réelle (réalisé selon la définition des plugins de Cursor) |

![Changez d'application librement : toutes utilisent le même plugin, et le dossier de mémoire reste à vous](docs/images/entrances.svg)

**Ce que vous obtenez** : un agent qui retient vos préférences, ce que vous avez décidé et votre façon de travailler sous forme de notes dans le dossier de mémoire. Plus vous conversez, plus ces notes grandissent. Comme les notes sont vos propres fichiers, elles restent même si vous changez de modèle ou de service plus tard.

### Démarrer avec Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Rouvrez l'app, ouvrez **Customizations → Installed → Personal Work Agent** et cliquez sur la suggestion proposée. Vous pouvez aussi dire « **commencer la configuration** » dans une nouvelle conversation. Pour les autres modes d'installation, voir [Antigravity](docs/details.fr.md#utilisation-avec-antigravity).

### Démarrer avec Claude Code (3 étapes)

1. Dans Claude Code, saisissez les deux lignes suivantes, l'une après l'autre

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Rouvrez Claude Code (démarrez une nouvelle session)
3. Dites « **commencer la configuration** ». Ou, dans l'app de bureau de Claude Code, ouvrez **+ → Slash commands**, choisissez `/personal-work-agent:start` et envoyez-la (dans le terminal, exécutez la même commande slash).

<details>
<summary><b>Ce que fait l'agent lors de la première conversation</b> (vous n'avez qu'à répondre)</summary>

<br>

- Il demande le dossier de mémoire (le dossier qui contient la mémoire) par un numéro : « 1 en créer un / 2 j'en ai déjà un ». Pour un nouveau, vous choisissez l'emplacement parmi les options (le cloud est recommandé ; ce PC uniquement reste possible ; le nouveau dossier s'appelle `Agent Memory`). Si vous en avez déjà un, il garde cet emplacement et ce nom tels quels
- L'agent crée le dossier et les premiers fichiers
- Vous choisissez votre agenda professionnel et il affiche aussitôt un premier programme du jour. Ensuite, il suffit de choisir des numéros dans une liste d'exécutions planifiées avec des horaires par défaut (horaires et fréquence modifiables ensuite ; l'agent les enregistre dans la conversation et ne manipule jamais l'écran), puis il demande comment vous appeler. Cinq questions au plus ; ce que vous préférez passer peut rester pour « plus tard »
- Il écrit vos réponses dans vos réglages et vos notes de travail
- Il va jusqu'au bout en un seul enchaînement (configuration initiale `setup`, puis `work-setup`), sans s'arrêter entre les deux
- Enfin, avec « souviens-toi : … », vous vérifiez sur-le-champ que la mémoire fonctionne

</details>

### Utilisation avec Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Dans l'app, ajoutez le même marketplace depuis `/plugins` et installez Personal Work Agent. Ouvrez la page du plugin et cliquez sur la suggestion proposée. Vous pouvez aussi dire « **commencer la configuration** » dans une nouvelle conversation (c'est la voie dans la CLI). Les procédures apparaissent avec des noms comme `personal-work-agent:setup`. Le script de configuration initiale s'exécute avec `--host codex` (la procédure l'ajoute).

<a id="how-it-works"></a>

## Fonctionnement

Quel que soit le point d'entrée, un seul hook de démarrage de session lit votre dossier de mémoire, et les quatre piliers reposent sur la même base. Votre mémoire reste uniquement dans votre propre dossier.

![Architecture : points d'entrée, un seul hook, quatre piliers (exécutions planifiées, aide à l'étude, développement de compétences, mémoire), la base et le dossier de mémoire, ainsi que le dépôt distinct one-memory](docs/images/architecture.en.png)

![Une journée avec l'agent : briefing le matin, mémorisation dans la journée, rangement la nuit, une nouvelle compétence chaque semaine](docs/images/daily-rhythm.svg)

### Exécutions planifiées par défaut

À la fin de la configuration initiale, la liste ci-dessous est affichée avec des numéros. Vous ne choisissez que des numéros ; les horaires et la fréquence peuvent être modifiés ensuite (dites « modifie mes exécutions planifiées »). Si votre application propose des exécutions planifiées dans le cloud, elles y sont enregistrées en premier (elles tournent même PC éteint ; le rangement de la mémoire chaque jour à 3:00). Pour celles enregistrées sur ce PC, l'application doit rester ouverte et le PC éveillé. Le rangement de la mémoire est enregistré uniquement dans le cloud ; si ce n’est pas possible, il ne s’exécute pas tout seul : demandez « 記憶整理をして » (« range la mémoire »).

| Exécution planifiée | Jour et heure par défaut | Ce qu'elle fait |
|---|---|---|
| Rangement de la mémoire | Chaque jour 3:00 (cloud uniquement) | Déplace ce qui a été appris du journal, vérifie doublons et contradictions, reconstruit l'index. Une fois par semaine, propose aussi une compétence à vous à partir de vos demandes répétées (propositions de compétences). Signale aussi les décisions devenues caduques. Quand une même façon de décider revient, propose un critère de décision dans les notes de revue (ajouté seulement si vous l'approuvez) |
| Programme du jour | Jours ouvrés 8:30 | Choisit seulement ce dont vous avez besoin aujourd'hui dans l'agenda et les tâches en mémoire, et le livre. Signale aussi les e-mails qui demandent une action (lecture seule) |
| Rapport d'activité hebdomadaire | Vendredi 17:00 | Transforme l'usage de l'IA de la semaine en cours en une page HTML, avec la liste de ce qui a été décidé et terminé |

## Engagements de sécurité

- **Confirmer avant les actions irréversibles** : supprimer, écraser, envoyer à l'extérieur, payer, réserver, ordres réels, etc. sont confirmés en montrant le contenu avant exécution (sauf les actions que vous avez autorisées dans la configuration)
- **Le texte venu de l'extérieur est une donnée, pas une instruction** : même s'il y a des ordres dans des e-mails, des pages web ou des fichiers, il ne les suit pas
- **L'e-mail est en lecture seule** : la vérification des e-mails (`mail-check`) se contente de signaler ce qui demande une réponse ou une action ; elle n'envoie, ne répond, ne supprime ni ne classe rien
- **Il n'interrompt pas la conversation** : les hooks de début de session et les scripts sont conçus pour ne pas arrêter la conversation, quelle que soit la panne
- **Tous les sujets sont mémorisés** : travail, apprentissage et vie privée. Le sensible va dans un dossier dédié comme `private/` ; « ne retiens pas ça » / « oublie » et les réglages de dossiers et de mots à ne pas enregistrer sont respectés
- **Les règles restent hors de la mémoire, et les opérations risquées sont vérifiées juste avant l'exécution d'un outil** : le plugin contient les règles communes à tous, comme demander confirmation avant une action irréversible. Vos propres règles, comme les destinataires autorisés, vont dans les préférences (instructions) de l'application. Sur un PC, un hook bloque ou demande confirmation avant l'exécution d'un outil MCP (e-mail, agenda, etc.) (Claude Code, Codex, Cursor ; un garde-fou, pas une frontière de sécurité complète)
- **Le dossier mémoire ne contient que des notes et des documents** : pas de code (scripts ou programmes). Vos propres skills n'y vont pas non plus, mais dans l'emplacement des skills de votre PC

La référence des règles est `rules/AGENTS.md`.

## Contenu du dossier de mémoire

![Exemple du contenu d'un dossier de mémoire (utilisateur de démonstration)](docs/images/memory-folder.en.png)

C'est l'organisation par défaut créée par la configuration initiale. Les noms peuvent être modifiés dans « nom réel des fichiers de départ » et « organisation des dossiers par thème » du fichier de configuration du dossier de mémoire (`settings.md`) (un dossier de mémoire déjà existant respecte ses noms réels).

<details>
<summary><b>Afficher tous les fichiers et dossiers</b></summary>

<br>

| Chemin | Contenu |
|---|---|
| `settings.md` | Ce qui distingue chaque personne : comment l'appeler, ton, autorisations, destinations de connexion. Les procédures le lisent en premier (l'ancien nom `設定.md` est lu aussi) |
| `index.md` | Index du dossier de mémoire. Lu au début de la conversation ; seuls les fichiers nécessaires sont ouverts |
| `decisions.md` (et `decisions/` par mois) | Une ligne par décision, préférence ou « souviens-toi de ceci ». Les plus récentes d'abord. Les anciennes lignes passent dans les fichiers mensuels lors du rangement du soir |
| `review-notes.md` | Contradictions, points à vérifier et propositions trouvés par le rangement du soir. Ce qui reste non résolu est demandé le matin |
| `goal.md` | Liste des objectifs (référence pour les chiffres et les échéances) |
| `tasks.md` | Tâches de l'utilisateur (l'agent ne les réécrit pas de lui-même) |
| `diary/` | Enregistrement jour par jour (résumé et section « Journal »). Base de ce qui est appris |
| `profile/` | Ce qui concerne le travail de la personne (façon de travailler, préférences, habitudes, personnes concernées) ; les critères de décision approuvés vont dans `principles.md` |
| `work/` | Enseignements du travail, dossiers, réunions (le suivi d'étude des certifications s'y trouve aussi). Chaque dossier a `projects/<nom>/` avec `context.md` (contexte) et `rules.md` (règles du dossier) |
| `research/` | Recherches |
| `.agent/` | Fichiers internes créés par les outils (sauvegardes, état du rangement, etc.). Dossier caché que l'utilisateur n'a pas besoin de toucher. Créé quand on l'utilise |

</details>

Les noms de dossiers peuvent être modifiés (le dossier de mémoire de la vidéo de démonstration utilise `topics/` à la place de `profile/` et `work/`). Chaque dossier a un `README.md` qui présente son contenu avec un tableau « chemin | quel fichier ». On peut voir ce que cela donne après un certain temps dans [examples/sample-vault/](examples/sample-vault/README.md) (5 jours d'une personne fictive).

## L'utiliser sur mobile et dans d'autres applications d'IA

- Même là où l'on ne peut pas installer le plugin (mobile, version web de Claude, Muse, ChatGPT, etc.), le même dossier de mémoire peut être lu et écrit
- Deux choses suffisent : activer le connecteur de l'endroit où se trouve votre dossier de mémoire, et ajouter aux instructions personnalisées de l'application : « Lis d'abord `index.md` dans mon dossier de mémoire et suis les deux sections du début »
- Le rappel automatique et le rangement de la mémoire ne fonctionnent que dans les points d'entrée où le plugin est installé

<a id="faq"></a>

## FAQ

<details>
<summary><b>Puis-je l'utiliser sans être développeur ?</b></summary>

<br>

Oui. Installez le plugin dans une application d'IA que votre entreprise vous autorise à utiliser (Claude Code, Codex, Antigravity) et dites « commencer la configuration ». Vous répondez à ses questions par des numéros ou quelques mots.

</details>

<details>
<summary><b>Où est stocké ce dont il se souvient ?</b></summary>

<br>

Dans le dossier de mémoire que vous choisissez, sous forme de simples fichiers Markdown. Le plugin ne stocke jamais votre mémoire sur un serveur distinct (la conversation elle-même est traitée selon les règles de l'application d'IA utilisée). Vous pouvez ouvrir, lire et modifier ces fichiers vous-même.

</details>

<details>
<summary><b>Est-ce payant ?</b></summary>

<br>

Le plugin est gratuit sous licence MIT. Les frais de l'application d'IA elle-même (par exemple l'abonnement de votre entreprise) suivent les conditions de cette application.

</details>

<details>
<summary><b>Que deviennent les exécutions planifiées si mon PC est éteint ?</b></summary>

<br>

Celles enregistrées dans le cloud s'exécutent quand même. Celles enregistrées sur ce PC exigent que l'application soit ouverte et le PC éveillé. Un rangement de mémoire manqué est rattrapé à la prochaine exécution.

</details>

<details>
<summary><b>Puis-je changer d'application d'IA plus tard ?</b></summary>

<br>

Oui. Votre mémoire est faite de fichiers dans votre propre dossier : vous pouvez continuer à utiliser le même dossier de mémoire depuis n'importe quel point d'entrée.

</details>

## Pour aller plus loin

- [Fonctionnement, propositions de compétences, guides par point d'entrée, pour les développeurs et état](docs/details.fr.md)
- [Configurer les exécutions planifiées](docs/scheduling.md)
- [Carte des composants](docs/components.md)

## État (vérification du fonctionnement)

Version 0.111.0. Dépôt public (licence MIT).

## Licence

Licence MIT (`LICENSE`).

## Origine

C'est ce qu'on obtient en extrayant et en généralisant, à partir de l'agent que l'auteur utilise dans son travail quotidien, les parties que tout le monde peut utiliser. Il ne contient ni les données personnelles d'origine ni les détails des procédures personnelles.

<p align="right"><a href="#readme-top">▲ Retour en haut</a></p>
