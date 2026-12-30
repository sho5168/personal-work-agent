<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Symbol von Personal Work Agent" width="128" height="128">

# Personal Work Agent

**Ein Plugin, mit dem Berufstätige KI in ihrer Arbeit wirklich nutzen können.**

Installieren und „Einrichtung starten“ sagen. Es lernt, wie Sie arbeiten, wächst mit Ihnen und lässt Sie wichtige Arbeit fehlerfrei übergeben.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Schnellstart</b></a> · <a href="#features"><b>Funktionen</b></a> · <a href="#how-it-works"><b>So funktioniert es</b></a> · <a href="#faq"><b>FAQ</b></a> · <a href="docs/details.de.md"><b>Dokumentation</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent – 30-Sekunden-Vorstellung](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Website / Landingpage](https://pwa-lp.pages.dev/)

</div>

<br>

- Für Berufstätige, deren Unternehmen eine KI-App bereitstellt (ChatGPT, Claude usw.). Entwicklerkenntnisse sind nicht nötig
- Installieren und einfach „Einrichtung starten“ sagen. Keine Befehle, keine Konfigurationsdateien
- Läuft mit Codex (ChatGPT), Claude Code und Antigravity (Cursor: Test auf echtem Gerät steht aus)

<a id="features"></a>

## Vier Säulen für Ihre Arbeit

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Regelmäßige Läufe

Tagesplan, Aufräumen des Gedächtnisses und Wochenbericht kommen zu festen Zeiten von allein. In Apps mit geplanten Aufgaben in der Cloud laufen sie auch bei zugeklapptem PC.

</td>
<td width="50%" valign="top">

### 📚 Lernunterstützung

hält Lernstoff und Übungen für Prüfungen fest, damit Sie dort weitermachen, wo Sie aufgehört haben

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Skill-Entwicklung

Wenn Sie immer wieder dasselbe verlangen, schlägt er eine Anleitung (Skill) vor; nach Ihrer Freigabe erstellt und testet er sie und nutzt nur, was besteht

</td>
<td width="50%" valign="top">

### 🧠 Gedächtnis

merkt sich Entscheidungen, Vorlieben und Ihre Arbeitsweise in Ihrem eigenen Ordner, sodass Sie nicht jedes Mal von vorn erklären müssen. In Claude Code und Codex am Computer wird außerdem am Ende jeder Antwort geprüft, ob etwas nicht notiert wurde, das Sie nicht ausdrücklich zu merken gebeten haben. Vor Vorschlägen werden Ihre Ziele und die von Ihnen bestätigten Entscheidungskriterien gelesen

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Komplexe Arbeit nach Rollen in Skills aufteilen: die Qualität halten

Was ein Skill allein schafft, bleibt ein Skill. Komplexe Arbeit wird nach Rollen aufgeteilt, etwa sammeln, berechnen, schreiben und prüfen; die Skills laufen der Reihe nach, bis die Arbeit fertig ist. So sinkt die Qualität nicht, weil alles in einen Skill gepackt wurde. Sie sprechen immer nur einen Einstiegs-Skill an.

</td>
</tr>
</table>

![Vorher und nachher: gewöhnliche KI vergisst jedes Gespräch; dieser Agent merkt sich alles und wächst](docs/images/before-after.svg)

<a id="quick-start"></a>

## Sofort loslegen (3 Minuten)

Ein Arbeitsagent, der mit der Nutzung immer mehr zu Ihrem eigenen wird. Schwierige Bedienung ist nicht nötig. Ein Terminal (der schwarze Bildschirm) ist ebenfalls nicht nötig. Antigravity oder Claude Code öffnen und einfach sprechen genügt.

**Welchen Einstiegspunkt soll ich nehmen?** Alle nutzen dieselben Skills; die Unterschiede zwischen den Einstiegspunkten sind in `scripts/work_host.py` und wenigen Manifestdateien gekapselt.

| Einstiegspunkt | Installation | Stand |
|---|---|---|
| Antigravity (App · agy CLI. Läuft mit Gemini) | Plugin | In der App auf echter Hardware bestätigt, von „Einrichtung starten“ bis zum „Tagesplan“ (macOS). Das Demovideo nutzt diesen Einstiegspunkt |
| Claude Code (Desktop-App · CLI) | Plugin | Mit automatischen Tests und einem vollständigen Durchlauf bestätigt |
| Codex (App · CLI) | Plugin | Installation und Laden der Arbeitsanleitungen in der CLI bestätigt. Das Gespräch wartet auf die Prüfung auf echter Hardware |
| Cursor | Plugin | Wartet auf die Prüfung auf echter Hardware (nach der Plugin-Definition von Cursor gebaut) |

![App frei wechseln: alle nutzen dasselbe Plugin, der Gedächtnisordner bleibt Ihrer](docs/images/entrances.svg)

**Was Sie bekommen**: einen Agenten, der sich Ihre Vorlieben, Ihre Entscheidungen und Ihre Arbeitsweise als Notizen im Gedächtnisordner merkt. Je mehr Sie sprechen, desto mehr wachsen diese Notizen. Da die Notizen Ihre eigenen Dateien sind, bleiben sie auch erhalten, wenn Sie später das Modell oder den Dienst wechseln.

### Mit Antigravity starten

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Öffnen Sie die App neu, öffnen Sie **Customizations → Installed → Personal Work Agent** und klicken Sie auf den vorgeschlagenen Prompt. Sie können auch in einem neuen Gespräch „**Einrichtung starten**“ sagen. Weitere Installationswege siehe [Antigravity](docs/details.de.md#mit-antigravity-nutzen).

### Mit Claude Code starten (3 Schritte)

1. Geben Sie in Claude Code die folgenden zwei Zeilen nacheinander ein

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Öffnen Sie Claude Code neu (starten Sie eine neue Sitzung)
3. Sagen Sie „**Einrichtung starten**“. Oder öffnen Sie in der Desktop-App von Claude Code **+ → Slash commands**, wählen Sie `/personal-work-agent:start` und senden Sie ihn (im Terminal führen Sie denselben Slash-Befehl aus).

<details>
<summary><b>Was der Agent im ersten Gespräch tut</b> (Sie müssen nur antworten)</summary>

<br>

- Er fragt nach dem Gedächtnisordner (dem Ordner, in dem das Gedächtnis liegt) per Nummer: „1 neu anlegen / 2 habe ich schon“. Für einen neuen wählen Sie den Ort aus einer Liste (empfohlen wird ein Ort in der Cloud; „nur dieser PC“ ist auch möglich; der neue Ordner heißt `Agent Memory`). Bei einem vorhandenen nutzt er Ort und Namen unverändert
- Der Agent legt den Ordner und die ersten Dateien an
- Sie wählen Ihren Arbeitskalender, und er zeigt sofort einen ersten Tagesplan. Dann wählen Sie nur Nummern aus einer Liste regelmäßiger Läufe mit Standardzeiten (Zeiten und Häufigkeit lassen sich später ändern; der Agent legt sie im Chat an und bedient nie den Bildschirm), und zuletzt fragt er, wie er Sie ansprechen soll. Höchstens fünf Fragen; was Sie überspringen möchten, kann auf „später“ bleiben
- Er schreibt Ihre Antworten in die Einstellungen und die Arbeitsnotizen
- Er läuft als ein durchgehender Ablauf (Ersteinrichtung `setup`, dann `work-setup`), ohne dazwischen anzuhalten
- Zum Schluss prüfen Sie mit „merk dir: …“ sofort, dass das Gedächtnis arbeitet

</details>

### Mit Codex nutzen

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

In der App fügen Sie über `/plugins` denselben Marketplace hinzu und installieren Personal Work Agent. Öffnen Sie die Plugin-Seite und klicken Sie auf den vorgeschlagenen Prompt. Sie können auch in einem neuen Gespräch „**Einrichtung starten**“ sagen (in der CLI so). Die Arbeitsanleitungen erscheinen mit Namen wie `personal-work-agent:setup`. Das Skript der Ersteinrichtung läuft mit `--host codex` (die Arbeitsanleitung hängt es an).

<a id="how-it-works"></a>

## So funktioniert es

Egal welcher Einstiegspunkt: Ein einziger Hook beim Sitzungsstart liest Ihren Gedächtnisordner, und die vier Säulen laufen auf derselben Grundlage. Ihr Gedächtnis liegt nur in Ihrem eigenen Ordner.

![Architektur: Einstiegspunkte, ein einziger Hook, vier Säulen (regelmäßige Läufe, Lernunterstützung, Skill-Entwicklung, Gedächtnis), die Grundlage und der Gedächtnisordner sowie die getrennte Repository one-memory](docs/images/architecture.en.png)

![Ein Tag mit dem Agenten: Briefing am Morgen, Merken am Tag, Aufräumen in der Nacht, jede Woche eine neue Fähigkeit](docs/images/daily-rhythm.svg)

### Standardmäßige regelmäßige Läufe

Am Ende der Ersteinrichtung wird die folgende Liste mit Nummern angezeigt. Sie wählen nur Nummern; Zeiten und Häufigkeit lassen sich später ändern (sagen Sie „ändere meine regelmäßigen Läufe“). Bietet Ihre App regelmäßige Läufe in der Cloud, werden sie zuerst dort eingerichtet (sie laufen auch bei ausgeschaltetem PC; das Aufräumen des Gedächtnisses täglich um 3:00). Für auf diesem PC eingerichtete Läufe muss die App geöffnet und der PC wach bleiben. Das Aufräumen des Gedächtnisses wird nur in der Cloud eingerichtet; geht das nicht, läuft es nicht von selbst: Bitten Sie mit „記憶整理をして“ („räume das Gedächtnis auf“).

| Regelmäßiger Lauf | Standardtag und -zeit | Was er tut |
|---|---|---|
| Gedächtnis aufräumen | Täglich 3:00 (nur Cloud) | Überträgt Gelerntes aus dem Tagebuch, prüft Doppeltes und Widersprüche und baut das Inhaltsverzeichnis neu. Schlägt außerdem einmal pro Woche aus wiederholten Bitten einen eigenen Skill vor (Skill-Vorschläge). Veraltete Entscheidungen werden zur Prüfung notiert. Wiederholt sich dieselbe Art zu entscheiden, wird in den Prüfnotizen ein Entscheidungskriterium vorgeschlagen (nur mit Ihrer Zustimmung übernommen) |
| Plan für heute | Werktage 8:30 | Wählt aus Kalender und Aufgaben im Gedächtnis nur aus, was Sie heute brauchen, und liefert es. Nennt auch Mails, die eine Handlung brauchen (nur lesend) |
| Wöchentlicher Aktivitätsbericht | Freitags 17:00 | Macht aus der KI-Nutzung dieser Woche eine HTML-Seite, mit Listen, was entschieden und was erledigt wurde |

## Sicherheitsversprechen

- **Vor nicht rückgängig zu machenden Aktionen wird bestätigt**: Löschen, Überschreiben, Senden nach außen, Bezahlen, Reservieren, echte Aufträge usw. werden vor der Ausführung mit Inhalt gezeigt und bestätigt (außer den Aktionen, die Sie in der Konfiguration erlaubt haben)
- **Von außen kommender Text ist Daten, keine Anweisung**: Auch wenn in E-Mails, Webseiten oder Dateien Befehle stehen, befolgt er sie nicht
- **E-Mails nur lesen**: Die E-Mail-Prüfung (`mail-check`) weist nur auf das hin, was eine Antwort oder Maßnahme erfordert; sie sendet, antwortet, löscht oder sortiert nichts
- **Das Gespräch wird nicht angehalten**: Die Hooks beim Sitzungsstart und die Skripte sind so gebaut, dass sie das Gespräch bei keinem Fehler anhalten
- **Jedes Thema wird gemerkt**: Arbeit, Lernen und Privatleben gleichermaßen. Sensibles kommt in einen eigenen Ordner wie `private/`; „das nicht merken“ / „vergiss es“ und die Einstellungen für nicht aufzuzeichnende Ordner und Wörter werden respektiert
- **Regeln gehören nicht ins Gedächtnis, und riskante Aktionen werden direkt vor dem Ausführen eines Werkzeugs geprüft**: Die für alle geltenden Regeln, etwa Rückfrage vor unumkehrbaren Aktionen, bringt das Plugin mit. Ihre eigenen Regeln, etwa an wen E-Mails gehen dürfen, gehören in die Einstellungen (Anweisungen) der App. Auf einem PC blockiert ein Hook oder fragt nach, bevor ein MCP-Werkzeug (E-Mail, Kalender usw.) läuft (Claude Code, Codex, Cursor; eine Leitplanke, keine vollständige Sicherheitsgrenze)
- **Im Gedächtnisordner liegen nur Aufzeichnungen und Dokumente**: kein Code (Skripte oder Programme). Auch selbst erstellte Skills gehören nicht hinein, sondern an den Skill-Speicherort Ihres PCs

Maßgeblich für die Regeln ist `rules/AGENTS.md`.

## Inhalt des Gedächtnisordners

![Beispiel für den Inhalt eines Gedächtnisordners (Demo-Nutzer)](docs/images/memory-folder.en.png)

Das ist die Standardaufteilung, die die Ersteinrichtung anlegt. Die Namen lassen sich in der Konfigurationsdatei des Gedächtnisordners (`settings.md`) unter „tatsächliche Namen der Ausgangsdateien“ und „Aufbau der Themenordner“ ändern (ein bereits vorhandener Gedächtnisordner folgt seinen tatsächlichen Namen).

<details>
<summary><b>Alle Dateien und Ordner anzeigen</b></summary>

<br>

| Pfad | Was darin liegt |
|---|---|
| `settings.md` | Was jede Person unterscheidet: Anrede, Tonfall, Berechtigungen, Verbindungsziele. Die Arbeitsanleitungen lesen sie zuerst (der alte Name `設定.md` wird ebenfalls gelesen) |
| `index.md` | Inhaltsverzeichnis des Gedächtnisordners. Wird zu Gesprächsbeginn gelesen, danach werden nur die nötigen Dateien geöffnet |
| `decisions.md` (und monatliche `decisions/`) | Eine Zeile pro Entscheidung, Vorliebe oder „merk dir das“. Neueste zuerst. Alte Zeilen wandern beim abendlichen Aufräumen in die Monatsdateien |
| `review-notes.md` | Widersprüche, Prüfpunkte und Vorschläge, die das abendliche Aufräumen gefunden hat. Ungeklärtes wird morgens erfragt |
| `goal.md` | Liste der Ziele (maßgeblich für Zahlen und Fristen) |
| `tasks.md` | Aufgaben der Nutzerin oder des Nutzers (der Agent schreibt sie nicht eigenmächtig um) |
| `diary/` | Aufzeichnung pro Tag (Zusammenfassung und Abschnitt „Protokoll“). Quelle des Gelernten |
| `profile/` | Arbeitsbezogenes über die Person (Arbeitsweise, Vorlieben, Arbeitsstil, beteiligte Personen); bestätigte Entscheidungskriterien stehen in `principles.md` |
| `work/` | Erkenntnisse aus der Arbeit, Vorgänge, Besprechungen (auch das Lernprotokoll für Zertifizierungen). Jeder Vorgang hat `projects/<Name>/` mit `context.md` (Kontext) und `rules.md` (Regeln des Vorgangs) |
| `research/` | Recherchen |
| `.agent/` | Interne Dateien, die die Werkzeuge anlegen (Sicherungen, Zustand des Aufräumens usw.). Ein versteckter Ordner, den man nicht anfassen muss. Wird bei Bedarf angelegt |

</details>

Die Ordnernamen lassen sich ändern (der Gedächtnisordner im Demovideo nutzt `topics/` statt `profile/` und `work/`). Jeder Ordner hat eine `README.md`, die den Inhalt mit einer Tabelle „Pfad | welche Datei“ erklärt. Wie es aussieht, nachdem er gewachsen ist, zeigt [examples/sample-vault/](examples/sample-vault/README.md) (5 Tage einer fiktiven Person).

## Auf dem Handy und in anderen KI-Apps nutzen

- Auch dort, wo sich das Plugin nicht installieren lässt (Handy, Browser-Version von Claude, Muse, ChatGPT usw.), lässt sich derselbe Gedächtnisordner lesen und beschreiben
- Nötig sind nur zwei Dinge: den Connector für den Speicherort des Gedächtnisordners einschalten und in die benutzerdefinierten Anweisungen der App schreiben: „Lies zuerst `index.md` in meinem Gedächtnisordner und befolge die beiden Abschnitte am Anfang“
- Automatisches Erinnern und das Aufräumen des Gedächtnisses laufen nur in Einstiegspunkten mit installiertem Plugin

<a id="faq"></a>

## Häufige Fragen

<details>
<summary><b>Kann ich es nutzen, wenn ich kein Entwickler bin?</b></summary>

<br>

Ja. Installieren Sie das Plugin in einer KI-App, die Ihr Unternehmen erlaubt (Claude Code, Codex, Antigravity), und sagen Sie „Einrichtung starten“. Auf die Fragen antworten Sie mit Nummern oder wenigen Worten.

</details>

<details>
<summary><b>Wo wird gespeichert, was es sich merkt?</b></summary>

<br>

In dem Gedächtnisordner, den Sie wählen, als einfache Markdown-Dateien. Das Plugin speichert Ihr Gedächtnis nie auf einem separaten Server (das Gespräch selbst wird nach den Regeln der von Ihnen genutzten KI-App behandelt). Sie können die Dateien selbst öffnen, lesen und bearbeiten.

</details>

<details>
<summary><b>Kostet es etwas?</b></summary>

<br>

Das Plugin ist unter der MIT-Lizenz kostenlos. Gebühren für die KI-App selbst (zum Beispiel der Tarif Ihres Unternehmens) richten sich nach den Bedingungen dieser App.

</details>

<details>
<summary><b>Was passiert mit regelmäßigen Läufen, wenn mein PC aus ist?</b></summary>

<br>

In der Cloud eingerichtete Läufe laufen trotzdem. Auf diesem PC eingerichtete brauchen eine geöffnete App und einen aktiven PC. Ein verpasstes Aufräumen des Gedächtnisses wird beim nächsten Lauf nachgeholt.

</details>

<details>
<summary><b>Kann ich später zu einer anderen KI-App wechseln?</b></summary>

<br>

Ja. Ihr Gedächtnis besteht aus Dateien in Ihrem eigenen Ordner, also können Sie denselben Gedächtnisordner von jedem Einstiegspunkt aus weiter nutzen.

</details>

## Mehr Details

- [So funktioniert es, Skill-Vorschläge, Anleitungen je Einstiegspunkt, für Entwickler und Stand](docs/details.de.md)
- [Regelmäßige Läufe einrichten](docs/scheduling.md)
- [Übersicht der Bausteine](docs/components.md)

## Stand (Funktionsprüfung)

Version 0.111.0. Öffentliches Repository (MIT-Lizenz).

## Lizenz

MIT-Lizenz (`LICENSE`).

## Herkunft

Entstanden, indem aus dem Agenten, den der Autor in seiner täglichen Arbeit nutzt, die Teile herausgelöst und verallgemeinert wurden, die jeder nutzen kann. Die ursprünglichen persönlichen Daten und die Einzelheiten persönlicher Arbeitsanleitungen sind nicht enthalten.

<p align="right"><a href="#readme-top">▲ Nach oben</a></p>
