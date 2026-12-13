# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Ein Plugin, mit dem Berufstätige, die KI noch nicht gut nutzen können, in ihrer eigenen Umgebung einen eigenen KI-Agenten aufbauen können.**

![Architektur: Einstiegspunkte, ein einziger Hook, vier Säulen (geplante Läufe, Lernunterstützung, Skill-Entwicklung, Gedächtnis), Fundament und Gedächtnisordner; PWA ist die einzige Quelle und exportiert one-memory und memory-dreaming](docs/images/architecture.en.png)

Er lernt Ihre Arbeit aus den alltäglichen Gesprächen, erstellt selbst Skills (Arbeitsanleitungen) und wird mit jeder Nutzung mehr zu Ihrem eigenen. Er merkt sich jedes Thema (Arbeit, Lernen und Privatleben); Sensibles kommt in einen eigenen Ordner, und „das nicht merken“ sowie Ihre Einstellungen werden respektiert. Er funktioniert als Plugin für Antigravity, Claude Code, Codex und Cursor (Prüfung auf echter Hardware steht aus).

> Beitrag zum Google AI Challenge (Google Japan), Kategorie Arbeiten und Lernen.

> Hinweis zur Übersetzung: Maßgeblich ist die japanische Fassung [README.ja.md](README.ja.md). Dieses Dokument ist eine Übersetzung und kann etwas hinterherhinken.

## Was er kann

![Vorher und nachher: gewöhnliche KI vergisst jedes Gespräch; dieser Agent merkt sich alles und wächst](docs/images/before-after.svg)

- **Beginnt mit einem Gespräch**: Es genügt, 「設定を始める」 („Einrichtung starten“) zu senden und die Fragen zu beantworten. Der Ordner für das Gedächtnis und die regelmäßigen Läufe, etwa der Tagesplan am Morgen, das Aufräumen am Abend und die Wochenrückschau, stehen dann bereit. Sie müssen weder Befehle noch Konfigurationsdateien schreiben
- **Wächst mit der Nutzung**: Bei jedem Gespräch merkt er sich, was Sie entschieden haben und wie Sie arbeiten. Abends räumt er das Gedächtnis mit dem „Dreaming“ auf, und die „Selbstverbesserung des Agenten“ schlägt aus Beschwerden und Korrekturen in Ihren Gesprächen neue Fähigkeiten vor; nach Ihrer Zustimmung baut und testet er sie und nutzt sie danach nur, wenn sie bestehen
- **Das Gedächtnis gehört Ihnen**: Gedächtnis und Skills bleiben als gewöhnliche Textdateien in dem Ordner, den Sie gewählt haben. Das Plugin ist für alle gleich; nur der Gedächtnisordner unterscheidet sich
- **Hält an, wo er anhalten muss**: Vor nicht rückgängig zu machenden Aktionen wie Löschen, Senden oder Bezahlen zeigt er immer den Inhalt und lässt ihn bestätigen
- **Nur vier Säulen**: regelmäßige Läufe, Lernunterstützung, Fähigkeitenentwicklung und Gedächtnis. Jeder Teil erledigt genau eine Aufgabe, und die Teile hängen über kleine Verträge zusammen (`docs/components.md`)
- **Updates lassen Einstellungen nicht veralten**: Nach einem Update werden Einstellungen und regelmäßige Läufe bestehender Nutzer automatisch in der aktuellen Standardform gehalten (`docs/defaults.md`). Was Sie selbst geändert haben, wird nie angefasst (`docs/upkeep.md`)

### Standardmäßige regelmäßige Läufe

Am Ende der Ersteinrichtung wird die folgende Liste mit Nummern angezeigt. Sie wählen nur Nummern; Zeiten und Häufigkeit lassen sich später ändern (sagen Sie „ändere meine regelmäßigen Läufe“). Damit sie laufen, muss die App geöffnet und der PC wach bleiben.

| Regelmäßiger Lauf | Standardtag und -zeit | Was er tut |
|---|---|---|
| Gedächtnis aufräumen | Werktage 17:00 | Überträgt Gelerntes aus dem Tagebuch, prüft Doppeltes und Widersprüche und baut das Inhaltsverzeichnis neu |
| Plan für heute | Werktage 8:45 | Wählt aus Kalender und Aufgaben im Gedächtnis nur aus, was Sie heute brauchen, und liefert es |
| Mail-Check | Täglich 8:30, 12:00, 15:00, 16:30 | Meldet Mails, die eine Antwort oder Handlung brauchen (nur lesend) |
| Selbstverbesserung des Agenten | Werktage 16:40 | Schlägt aus Beschwerden und Korrekturen Verbesserungen vor; still, wenn nichts anliegt |
| Wöchentlicher Aktivitätsbericht | Montags 9:00 | Macht aus der KI-Nutzung der letzten Woche eine HTML-Seite |
| Monatlicher Aktivitätsbericht | Erster Werktag des Monats, 9:10 | Dasselbe für den letzten Monat |

## So funktioniert es

![Ein Tag mit dem Agenten: Briefing am Morgen, Merken am Tag, Aufräumen in der Nacht, jede Woche eine neue Fähigkeit](docs/images/daily-rhythm.svg)

Der Gedächtnisordner ist ein ganz normaler Ordner mit Markdown-Dateien. Es ist keine besondere App nötig: Er lässt sich mit jedem Texteditor öffnen, auch aus einem synchronisierten Ordner wie Google Drive. Links werden als standardmäßige relative Links `[Name](Pfad.md)` geschrieben.

Der Weg, auf dem aus Gesprächen Gedächtnis wird und wächst, besteht aus den vier Stufen der Abbildung. Je mehr Sie ihn nutzen, desto besser passt sich der Gedächtnisordner an Sie an.

1. **Lesen**: Beim Start der Sitzung werden der Ort des Gedächtnisordners, das Wichtigste aus der Konfigurationsdatei, das Inhaltsverzeichnis, die neuesten Zeilen des Entscheidungsprotokolls, ungeklärte Prüfnotizen und die Schreibregeln automatisch geladen (`scripts/memory_boot.py`. Bei Claude Code über die `hooks/hooks.json` des Plugins; bei Antigravity, Codex und Cursor über den Hook des jeweiligen Einstiegspunkts). Wird der Gedächtnisordner über einen Konnektor genutzt, wird die Regel zum Lesen über den Konnektor geladen
2. **Schreiben**: Während des Gesprächs schreibt er Entschiedenes, Vorlieben und „merk dir das“ sofort an den Anfang von `decisions.md`, Arbeitsbezogenes über die Person nach `profile/` und am Ende jedes Durchgangs in den Abschnitt „Protokoll“ des Tagebuchs in `diary/`
3. **Gedächtnis aufräumen (Abend · `dreaming`)**: Er verschiebt Gelerntes aus dem Tagebuchprotokoll nach `profile/` und anderswohin, prüft auf Doppeltes, Aufblähung und Widersprüche und baut das Inhaltsverzeichnis neu auf. Unstimmigkeiten zwischen Aufzeichnungen schreibt er in die Prüfnotizen und fragt die Nutzerin oder den Nutzer am nächsten Morgen im „Tagesplan“. Nicht festgehaltene Gespräche werden im lokalen Gesprächsprotokoll gesucht und ins Tagebuch ergänzt (`scripts/diary_backfill.py`. Nur Claude Code. Der vollständige Gesprächstext wird nicht gespeichert)
4. **Wachsenlassen (Werktage 16:40 · `self-improvement`)**: Er schlägt aus den im Gespräch geäußerten Beschwerden und Korrekturen Verbesserungen vor; bei Genehmigung erstellt und testet er den Skill und nimmt nur den in Gebrauch, der den Test besteht (siehe „So korrigiert er sich selbst“ weiter unten)

Wie die Läufe am Abend und am Morgen angestoßen werden (regelmäßige Ausführungen der Desktop-Apps von Claude, Codex und Antigravity; es genügt, „richte die regelmäßigen Läufe ein“ zu sagen, dann erstellt der Agent sie), steht in `docs/scheduling.md`. Die Regeln zum Lesen und Schreiben des Gedächtnisses stehen in `skills/memory-conventions`. Zum Abschalten dient die Umgebungsvariable `WORK_AGENT_MEMORY_BOOT=0` (es wird nur das automatische Laden beim Sitzungsstart gestoppt).

## So korrigiert er sich selbst (Selbstverbesserung)

![Wie er sich selbst korrigiert: aus Unzufriedenheit werden Vorschläge, und eine genehmigte Fähigkeit wird erst nach bestandenem Test genutzt](docs/images/self-improvement.svg)

An Werktagen um 16:40 durchsucht ein regelmäßiger Lauf (`self-improvement`) die letzten 7 Tage von Tagebuch, Entscheidungsprotokoll und Prüfnotizen nach Beschwerden, Korrekturen, Wiederholungen und wiederholten Bitten und schlägt bis zu drei Verbesserungen vor. Er schlägt nie nur auf Verdacht etwas vor: nur bei etwas, das mindestens zweimal vorkam oder worüber sich der Nutzer deutlich beschwert hat. An Tagen ohne Vorschlag endet er still und meldet nichts.

Nach der Genehmigung geht es in dieser Reihenfolge weiter. **Bis der Test bestanden ist, kommt nichts in die Version, die Sie täglich nutzen.**

1. **Zuerst die Bestehensbedingungen festlegen**: Aus dem Vorfall, der den Vorschlag ausgelöst hat, werden 2 bis 5 Bedingungen der Art „wenn er in dieser Lage so handelt, ist es bestanden“ geschrieben
2. **Skill erstellen**: Er wird in `skills/<Name>/SKILL.md` des Gedächtnisordners erstellt (`skill-template` · `skill-architecture`)
3. **Testen**: Er wird einmal mit fiktiven Daten und einem unbenutzten Ausgabeziel ausgeführt, und jede Bedingung wird als bestanden oder nicht bestanden bewertet (`skill-harness` · `skill-test`). Besteht er nicht, wird nachgebessert und bis zu 2-mal wiederholt; klappt es dann immer noch nicht, wird er verworfen
4. **In Gebrauch nehmen**: Bei Bestehen kommt er in die tägliche Version und wird im Entscheidungsprotokoll festgehalten
5. **Wirkung prüfen**: Ab der folgenden Woche wird im Tagebuch geprüft, ob Beschwerden derselben Art weniger geworden sind. Ändert sich 2 Wochen in Folge nichts, wird vorgeschlagen, ihn zurückzunehmen oder nachzubessern

### Eigene Skills

Wenn Sie dieselbe Bitte mehrfach äußern oder sagen, dass etwas verbessert werden soll, schlägt die regelmäßige Prüfung (`self-improvement`) vor: „Soll ich dafür eine Arbeitsanleitung erstellen?“ Es genügt, mit „Bitte“ zu antworten, dann erstellt der Agent sie im Gespräch. Die Nutzerin oder der Nutzer muss weder Dateien anfassen noch Befehle eingeben.

- Eigene Skills liegen in `skills/` des Gedächtnisordners, ein Ordner pro Skill (getrennt von den Standard-Skills des Plugins)
- Bei jedem Gesprächsbeginn wird die Liste automatisch dem Agenten mitgeteilt und in eine Form kopiert, die der aktuelle Einstiegspunkt direkt nutzen kann, an dessen Ort für persönliche Skills (der Ort steht in der Host-Tabelle unten) (`scripts/memory_boot.py`. Zum Abschalten die Umgebungsvariable `WORK_AGENT_SKILL_SYNC=0`). Gibt es auf dem PC schon einen anderen Skill mit demselben Namen, wird er nicht überschrieben, sondern gefragt, ob der Name geändert werden soll. Gelöscht wird nichts
- Wird der Gedächtnisordner über einen Konnektor genutzt, wird nicht auf den PC kopiert, sondern der Agent liest die Liste in `skills/` und nutzt die Skills

## Verschachtelter Aufbau (bringt one-memory mit)

![Verschachtelte Beziehung: personal-work-agent enthält one-memory (mit dem Dreaming-Skill und den gemeinsamen Skripten). Maßgebliche Quelle ist personal-work-agent; one-memory wird daraus exportiert. Nur eines der beiden installieren](docs/images/nested.svg)

Der Gedächtnisteil (Gedächtnis lesen und schreiben, Ersteinrichtung, Hooks, die nächtliche Aufräumarbeit) ist eine unveränderte Kopie von [one-memory](https://github.com/sho5168/one-memory). Nur dieses Plugin hat die Arbeitsfunktionen: Kalender, Mail, Aufgaben, eigene Skills, das KI-Nutzungsdiagramm, Selbstverbesserung.

- **Installieren Sie nur eines der beiden.** Übereinander installiert, stünden zwei gleichnamige `dreaming` nebeneinander. Mit diesem Plugin brauchen Sie one-memory nicht
- Die einzige maßgebliche Quelle ist personal-work-agent. one-memory und memory-dreaming werden daraus mit `tools/export_plugin.py` erzeugt und dort nicht bearbeitet

## Das eigene Gedächtnis des Agenten aufräumen (memory-dreaming enthalten)

Dieses Plugin enthält [memory-dreaming](https://github.com/sho5168/memory-dreaming), das das eigene Gedächtnis von Claude Code (Auto Memory: `MEMORY.md` und Themendateien unter `~/.claude/projects/`) und das von Codex (`~/.codex/memories/`) aufräumt. Es ist etwas anderes als das Aufräumen des Gedächtnisordners (`dreaming`).

- Der Skill `dream`: prüfen, planen, genehmigen, anwenden. Standardmäßig schlägt er vor und wartet auf Ihre Genehmigung
- Beim Sitzungsstart macht er eine schreibgeschützte Prüfung und meldet sich nur, wenn etwas auffällt. Beim Sitzungsende speichert er nur die Uhrzeit
- Vor jeder Änderung legt er immer eine Sicherung an. Er löscht keine Dateien, sondern verschiebt sie nach `archive/`
- Zum Abschalten der Hooks schreiben Sie `{"hooks": false}` in `~/.claude/memory-dreaming/settings.json`
- Das Gedächtnis von Codex wird von Codex erzeugt, eine manuelle Änderung kann beim nächsten Durchlauf überschrieben werden: Standard ist daher nur Lesen. Das Anwenden braucht immer eine Freigabe, auch in `auto`, und `rollout_summaries/` und `skills/` werden nie angefasst. Um Codex auszunehmen, schreiben Sie `{"codex": false}` in dieselbe `settings.json`. Der Hinweis beim Sitzungsstart läuft in Claude Code und Codex (Cursor hat kein eingebautes Gedächtnis; das Knowledge von Antigravity folgt in einer späteren Version)

Falls Sie das eigenständige memory-dreaming installiert hatten, deinstallieren Sie es (auch mit beiden installiert weisen die Hooks in derselben Sitzung nicht doppelt hin, aber eine Kopie genügt).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Inhalt des Gedächtnisordners

![Beispiel für den Inhalt eines Gedächtnisordners (Demo-Nutzer)](docs/images/memory-folder.png)

Das ist die Standardaufteilung, die die Ersteinrichtung anlegt. Die Namen lassen sich in der Konfigurationsdatei des Gedächtnisordners (`settings.md`) unter „tatsächliche Namen der Ausgangsdateien“ und „Aufbau der Themenordner“ ändern (ein bereits vorhandener Gedächtnisordner folgt seinen tatsächlichen Namen).

| Pfad | Was darin liegt |
|---|---|
| `settings.md` | Was jede Person unterscheidet: Anrede, Tonfall, Berechtigungen, Verbindungsziele. Die Arbeitsanleitungen lesen sie zuerst |
| `index.md` | Inhaltsverzeichnis des Gedächtnisordners. Wird zu Gesprächsbeginn gelesen, danach werden nur die nötigen Dateien geöffnet |
| `decisions.md` (und monatliche `decisions/`) | Eine Zeile pro Entscheidung, Vorliebe oder „merk dir das“. Neueste zuerst. Alte Zeilen wandern beim abendlichen Aufräumen in die Monatsdateien |
| `review-notes.md` | Widersprüche, Prüfpunkte und Vorschläge, die das abendliche Aufräumen gefunden hat. Ungeklärtes wird morgens erfragt |
| `GOAL.md` | Liste der Ziele (maßgeblich für Zahlen und Fristen) |
| `tasks.md` | Aufgaben der Nutzerin oder des Nutzers (der Agent schreibt sie nicht eigenmächtig um) |
| `diary/` | Aufzeichnung pro Tag (Zusammenfassung und Abschnitt „Protokoll“). Quelle des Gelernten |
| `profile/` | Arbeitsbezogenes über die Person (Arbeitsweise, Vorlieben, Arbeitsstil, beteiligte Personen) |
| `work/` | Erkenntnisse aus der Arbeit, Vorgänge, Besprechungen (auch das Lernprotokoll für Zertifizierungen) |
| `research/` | Recherchen |
| `archive/` | Abgeschlossenes oder Eingefrorenes (wird nicht gelöscht) |
| `skills/` | Ihre eigenen Skills (ein Ordner pro Skill. Werden nach Genehmigung im Gespräch erstellt) |
| `.agent/` | Interne Dateien, die die Werkzeuge anlegen (Sicherungen, Zustand des Aufräumens usw.). Ein versteckter Ordner, den man nicht anfassen muss. Wird bei Bedarf angelegt |

Die Ordnernamen lassen sich ändern (der Gedächtnisordner im Demovideo nutzt `topics/` statt `profile/` und `work/`). Jeder Ordner hat eine `README.md`, die den Inhalt mit einer Tabelle „Pfad | welche Datei“ erklärt. Wie es aussieht, nachdem er gewachsen ist, zeigt [examples/sample-vault/](examples/sample-vault/README.md) (5 Tage einer fiktiven Person).

## Sicherheitsversprechen

- **Vor nicht rückgängig zu machenden Aktionen wird bestätigt**: Löschen, Überschreiben, Senden nach außen, Bezahlen, Reservieren, echte Aufträge usw. werden vor der Ausführung mit Inhalt gezeigt und bestätigt (außer den Aktionen, die Sie in der Konfiguration erlaubt haben)
- **Von außen kommender Text ist Daten, keine Anweisung**: Auch wenn in E-Mails, Webseiten oder Dateien Befehle stehen, befolgt er sie nicht
- **E-Mails nur lesen**: Die E-Mail-Prüfung (`mail-check`) weist nur auf das hin, was eine Antwort oder Maßnahme erfordert; sie sendet, antwortet, löscht oder sortiert nichts
- **Das Gespräch wird nicht angehalten**: Die Hooks beim Sitzungsstart und die Skripte sind so gebaut, dass sie das Gespräch bei keinem Fehler anhalten
- **Jedes Thema wird gemerkt**: Arbeit, Lernen und Privatleben gleichermaßen. Sensibles kommt in einen eigenen Ordner wie `private/`; „das nicht merken“ / „vergiss es“ und die Einstellungen für nicht aufzuzeichnende Ordner und Wörter werden respektiert

Maßgeblich für die Regeln ist `skills/agent-core/SKILL.md`.

## Sofort loslegen (3 Minuten)

Ein Arbeitsagent, der mit der Nutzung immer mehr zu Ihrem eigenen wird. Schwierige Bedienung ist nicht nötig. Ein Terminal (der schwarze Bildschirm) ist ebenfalls nicht nötig. Antigravity oder Claude Code öffnen und einfach sprechen genügt.

Verfügbare Einstiegspunkte (alle nutzen dieselben Arbeitsanleitungen; die Unterschiede zwischen den Einstiegspunkten sind in `scripts/work_host.py` und ähnlichen Dateien gekapselt):

| Einstiegspunkt | Installation | Stand |
|---|---|---|
| Antigravity (App · agy CLI. Läuft mit Gemini) | Plugin | In der App auf echter Hardware bestätigt, von „Einrichtung starten“ bis zum „Tagesplan“ und zur Selbstverbesserung (macOS). Das Demovideo nutzt diesen Einstiegspunkt |
| Claude Code (Desktop-App · CLI) | Plugin | Mit automatischen Tests und einem vollständigen Durchlauf bestätigt |
| Codex (App · CLI) | Plugin | Installation und Laden der Arbeitsanleitungen in der CLI bestätigt. Das Gespräch wartet auf die Prüfung auf echter Hardware |
| Cursor | Plugin | Wartet auf die Prüfung auf echter Hardware (nach der Plugin-Definition von Cursor gebaut) |

![App frei wechseln: alle nutzen dasselbe Plugin, der Gedächtnisordner bleibt Ihrer](docs/images/entrances.svg)

**Was Sie bekommen**: einen Agenten, der sich Ihre Vorlieben, Ihre Entscheidungen und Ihre Arbeitsweise als Notizen im Gedächtnisordner merkt. Je mehr Sie sprechen, desto mehr wachsen diese Notizen. Da die Notizen Ihre eigenen Dateien sind, bleiben sie auch erhalten, wenn Sie später das Modell oder den Dienst wechseln.

### Mit Antigravity starten

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Öffnen Sie die App neu, öffnen Sie **Customizations → Installed → Personal Work Agent** und klicken Sie auf **設定を始める** („Einrichtung starten“). Sie können auch in einem neuen Gespräch 「**設定を始める**」 sagen. Weitere Installationswege siehe weiter unten „Mit Antigravity nutzen“.

### Mit Claude Code starten (3 Schritte)

Zur Installation für Codex siehe weiter unten „Mit Codex nutzen“.

1. Geben Sie in Claude Code die folgenden zwei Zeilen nacheinander ein

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Öffnen Sie Claude Code neu (starten Sie eine neue Sitzung)
3. Sagen Sie 「**設定を始める**」 („Einrichtung starten“). Oder öffnen Sie in der Desktop-App von Claude Code **+ → Slash commands**, wählen Sie `/personal-work-agent:start` und senden Sie ihn (im Terminal führen Sie denselben Slash-Befehl aus).

Im ersten Gespräch tut der Agent in einfachen Worten Folgendes. Sie müssen nur antworten.

- Er fragt nach dem Gedächtnisordner (dem Ordner, in dem das Gedächtnis liegt) per Nummer: „1 neu anlegen / 2 habe ich schon“. Für einen neuen wählen Sie den Ort aus einer Liste (ohne Empfehlung; der neue Ordner heißt `Agent Memory`). Bei einem vorhandenen nutzt er Ort und Namen unverändert
- Der Agent legt den Ordner und die ersten Dateien an
- Er fragt, wie er Sie ansprechen soll (Anrede und Tonfall), und zeigt die regelmäßigen Läufe als nummerierte Liste mit Standardzeiten: Sie wählen nur Nummern (Zeiten und Häufigkeit lassen sich später ändern; der Agent legt sie im Chat an und bedient nie den Bildschirm). Danach fragt er nach Ihrer Arbeit (genutzte Werkzeuge, wöchentliche Termine, Umgang mit Kalender und E-Mail). Was Sie überspringen möchten, kann auf „später“ bleiben
- Er schreibt Ihre Antworten in die Einstellungen und die Arbeitsnotizen
- Er läuft als ein durchgehender Ablauf (Ersteinrichtung `setup`, dann `work-setup`), ohne dazwischen anzuhalten
- Zum Schluss prüfen Sie mit 「覚えて: 〜」 („merk dir: …“) sofort, dass das Gedächtnis arbeitet



### Andere Agenten (GitHub Copilot und mehr)

Wenn Sie nur die Skills (Arbeitsanleitungen) möchten, lassen sie sich mit dem Installationsweg von [skills.sh](https://skills.sh) auch in andere Agenten installieren.

```
npx skills add sho5168/personal-work-agent
```

Dieser Weg installiert nur die Skills: `scripts/` (die Werkzeuge zum Laden und Schreiben des Gedächtnisses) wird nicht installiert, daher funktionieren viele Skills, darunter das Laden des Gedächtnisses, nicht vollständig. Er dient nur zum Ausprobieren der Skills; für den vollen Funktionsumfang nutzen Sie einen der „Plugin“-Einstiegspunkte in der Tabelle oben.

### Vom Terminal installieren (für Fortgeschrittene)

Fügen Sie eine Zeile ins Terminal ein, dann werden Hinzufügen des Plugins, Ersteinrichtung und Prüfung in einem Zug erledigt. Der Ort des Gedächtnisordners lässt sich im Dialog festlegen.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Voraussetzung sind Python 3.9 oder neuer und der Befehl des Einstiegspunkts, in den installiert wird (standardmäßig `claude` von Claude Code; mit `--host` `codex` für Codex, `agy` oder git für Antigravity, git für Cursor). Fehlt etwas, zeigt er einen Hinweis und hält an. Administratorrechte (sudo) werden nicht verwendet
- Das automatische Laden von Claude Code zu Gesprächsbeginn übernimmt die `hooks/hooks.json` des Plugins. Hat eine frühere Version es in Ihren eigenen Einstellungen (`~/.claude/settings.json`) eingetragen, entfernen `install.sh` / `install.ps1` den Eintrag, damit nicht doppelt geladen wird (zum selbst Entfernen: `setup.py --claude-autoload off`)
- Wenn Sie schon geklont haben, installiert `bash install.sh --local` (unter Windows `.\install.ps1 -Local`) aus diesem Klon
- Für eine Installation ohne Dialog nutzen Sie `--vault <Pfad>` (`--yes` allein wählt nie einen Ort) (unter Windows `-Yes` · `-Vault`). Für die Installation in Antigravity, Codex oder Cursor `--host antigravity` · `--host codex` · `--host cursor` (unter Windows `-Entrance`; Cursor liegt in `~/.cursor/plugins/local/personal-work-agent`). Für einen Gedächtnisordner über einen Konnektor `--connector "<Beschreibung des Orts>"`
- Für Wegwerf-Umgebungen in der Cloud oder die automatische Einführung im Team siehe [docs/cloud.md](docs/cloud.md)

### Prüfung (doctor)

Wenn es nach der Installation nicht richtig läuft, führen Sie dies aus. Es prüft Python, `claude`, das Plugin, die Konfiguration, den Gedächtnisordner, die ersten Dateien und die Hooks und zeigt ✓/✗ mit der Abhilfe. Mit `--json` gibt es auch ein maschinenlesbares Ergebnis aus.

```
python3 -X utf8 scripts/doctor.py
```

Es liegt auch an dem Ort nach der Plugin-Installation (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<Version>/scripts/doctor.py`). `install.sh` und `install.ps1` führen es am Ende automatisch aus.

### Deinstallieren

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

Der Gedächtnisordner und die Konfigurationsdatei (`~/.work-agent/config.json`) werden nicht gelöscht.

## Leitidee

**Ein Plugin für Berufstätige, die KI nicht gut zu nutzen wissen. Wir machen die Personalisierung einfach und legen sie in Ihre Hände.**

- Jede und jeder soll ohne schwierige Bedienung „den eigenen Agenten“ aufbauen können. Er wächst durch Gespräche, nicht durch Einstellungen oder Befehle
- Im Plugin steckt nur der Kern, der für alle gleich ist (der Gedächtnismechanismus, der Mechanismus zum Wachsenlassen und die grundlegenden Versprechen)
- Das, was nur zu einer Person gehört (Gedächtnis und eigene Skills), entsteht nach dem Herunterladen im Gedächtnisordner, den die Person gewählt hat, und auf ihrem Computer
- In den Worten, die der Nutzerin oder dem Nutzer gezeigt werden, werden keine Fachbegriffe verwendet

## Grundgedanke

- Wichtig ist das, was den Agenten umgibt: wie das Gedächtnis gehalten wird, die Arbeitsanleitungen (Skills), die Entscheidungskriterien, die Anbindung an Werkzeuge und die Prüfschleife
- Was sich durch die Personalisierung ansammelt (Gedächtnis, Arbeitsanleitungen, Entscheidungskriterien), liegt in **Dateien auf der Seite der Nutzerin oder des Nutzers**. Die gewachsene „Form“ bleibt in ihren Händen
- Das Plugin selbst ist das Harness (der Ausführungsrahmen): Je mehr man es nutzt, desto besser passt es zur Person

## Nutzung je nach Einstiegspunkt

### Mit Antigravity nutzen

Es lässt sich als Plugin für Google Antigravity nutzen (sowohl in der App als auch mit der `agy`-CLI). Die Definition ist `.antigravity-plugin/plugin.json`, der Hook beim Sitzungsstart ist die `hooks.json` im Hauptverzeichnis, die dauerhaften Regeln stehen in `rules/AGENTS.md`. Die Arbeitsanleitungen (`skills/`) werden automatisch gefunden.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

Wenn es `agy` nicht gibt, klonen Sie in den Plugin-Ordner und öffnen Sie die App neu.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Öffnen Sie in der App **Customizations → Installed → Personal Work Agent** und klicken Sie auf **設定を始める** („Einrichtung starten“). Sie können auch in einem neuen Gespräch 「**設定を始める**」 sagen (in der CLI oder wenn die Schaltfläche fehlt). Das Skript der Ersteinrichtung läuft mit `--host antigravity` (die Arbeitsanleitung hängt es an). Wenn Sie es von Hand ausführen:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Unterschiede:

- Das Wichtigste aus dem Gedächtnis wird über den Hook beim Sitzungsstart (`hooks.json`) geladen (Funktion in der App bestätigt). Wenn es nicht geladen wurde, führt der Agent gemäß `rules/AGENTS.md` selbst `hook.py session-start --host antigravity --print` aus und liest es
- Eigene Skills werden nach `~/.gemini/config/skills` kopiert
- Liegt der Gedächtnisordner außerhalb des Arbeitsbereichs, wird bei jedem Lesen oder Schreiben einer Datei um Erlaubnis gefragt. Wählen Sie „immer erlauben“, wird danach nicht mehr gefragt
- Kann das Skript der Ersteinrichtung die Konfigurationsdatei wegen einer Sicherheitsfunktion nicht schreiben, schreibt der Agent den angezeigten Inhalt direkt
- Die Prüfung ist `python3 -X utf8 scripts/doctor.py --host antigravity`

Was nicht geht: Das erneute Einlesen der Gesprächsprotokolle (`diary_backfill.py`) funktioniert nur mit Claude Code.

### Mit Claude Code nutzen

Der Ablauf ist „installieren → Ersteinrichtung durchführen (Ort des Gedächtnisordners wählen)“.

Installiert wird entweder über „Sofort loslegen“ (als Plugin installieren. Empfohlen) oder über Methode B unten, **nur eines von beiden** (installiert man beides, sind dieselben Arbeitsanleitungen doppelt vorhanden). In der Claude-App lässt sich dasselbe Repository als selbst erstelltes Plugin hinzufügen.

#### Methode B: mit symbolischen Links installieren (wenn das Plugin nicht genutzt wird)

Klonen Sie das Repository und verlinken Sie jeden Ordner aus `skills/` in `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### Ersteinrichtung (Ort des Gedächtnisordners wählen)

Sie wird nach der Installation einmalig am Anfang durchgeführt. Den Ort des Gedächtnisordners (des Ordners, in dem Gedächtnis und Konfiguration liegen) bestimmt die Nutzerin oder der Nutzer. Solange er nicht feststeht, führen die Skripte, die den Gedächtnisordner nutzen, zur Ersteinrichtung und halten an.

```
python -X utf8 scripts/setup.py
```

- Es erscheint eine Liste möglicher Orte. Gefundene Sync-Ordner (OneDrive der Firma, synchronisierte SharePoint-Ordner, privates OneDrive, iCloud Drive, Google Drive, Dropbox, Box — unter macOS, Windows oder Linux) werden mit einer schlichten Beschreibung aufgelistet, danach „nur dieser PC“ `~/Documents/Agent Memory` (`~/Agent Memory`, falls es kein `Documents` gibt; nicht mit anderen PCs geteilt) und „anderen Ort eingeben“. Nichts wird empfohlen oder automatisch gewählt; Sie geben eine Nummer oder einen beliebigen Ordnerpfad ein.
- Entscheidung: Bei Firmeninformationen beurteilen Sie selbst, ob der Ort zu den Regeln Ihrer Firma passt.
- Gibt es den Ordner nicht, wird er nach Rückfrage angelegt
- Er erstellt `~/.work-agent/config.json` (der Ort lässt sich mit der Umgebungsvariable `WORK_AGENT_CONFIG` ändern) auf Grundlage von `examples/config.example.json`. Eine vorhandene Konfiguration wird nicht ohne Rückfrage überschrieben
- Er legt im Gedächtnisordner den Grundaufbau an. Es wird nur angelegt, was fehlt; vorhandene Dateien werden nicht überschrieben
  - Im Hauptverzeichnis: `settings.md` (gibt es `設定.md` schon, wird `settings.md` nicht angelegt) · `index.md` · `decisions.md` · `review-notes.md` · `GOAL.md`
  - Ordner (jeweils mit einer `README.md`, mit einer Tabelle „Pfad | welche Datei“ und einem Satz dazu, was hineingehört): `diary/` (mit dem heutigen Tagebuch) · `profile/` (die Arbeit der Person) · `work/` (Arbeit) · `research/` (Recherchen) · `archive/` (Abgeschlossenes) · `skills/` (Ihre eigenen Skills)
  - Die Vorlagen liegen in `templates/` (die `README.md` der Ordner in `templates/folders/<Name>/`)
- Ohne Dialog: `python -X utf8 scripts/setup.py --vault <Pfad> --host claude-code --yes`. Mit `--yes` ohne `--vault` bricht es ab, statt einen Ort zu wählen (Sie entscheiden)

Wenn Sie danach dem Agenten 「設定を始める」 („Einrichtung starten“) sagen, bestätigt die Arbeitsanleitung `setup` den Gedächtnisordner; die folgende Arbeitsanleitung `work-setup` fragt nach Anrede und Tonfall, den regelmäßigen Läufen, den genutzten Werkzeugen und dem Umgang mit Kalender und E-Mail und schreibt alles in die Einstellungsdatei und `decisions.md`.

#### Wenn der Gedächtnisordner auf einem Cloud-Laufwerk liegt

In Umgebungen, in denen man den Ordner nicht direkt öffnen kann und nur über einen Konnektor liest und schreibt, legt `setup.py` den Gedächtnisordner nicht an. Die Arbeitsanleitung `setup` lässt die Nutzerin oder den Nutzer den Ort des Gedächtnisordners wählen (der Standardname ist `Agent Memory/`; den Ort wählen Sie selbst) und legt den obigen Aufbau über den Konnektor an. Der Ort lässt sich mit `python -X utf8 scripts/setup.py --connector "Agent Memory/ in Google Drive" --yes` in der Konfiguration festhalten (`vault_access` und `vault_hint`).


1. Fügen Sie in claude.ai den Konnektor dieses Laufwerks hinzu (zum Beispiel Google Drive)
2. Nutzen Sie ihn aus Claude Code, das mit dem claude.ai-Konto angemeldet ist (bei der Authentifizierung mit `CLAUDE_CODE_OAUTH_TOKEN` werden die Konnektoren von claude.ai nicht geladen)
3. Prüfen Sie mit `claude mcp list`, ob der Konnektor verbunden ist
4. Bei regelmäßigen Läufen (Ausführung ohne anwesende Person) können Rückfragen nicht beantwortet werden; erlauben Sie daher die Werkzeuge dieses Konnektors vorab (führen Sie es beim ersten Mal von Hand oder als Testlauf aus und erlauben Sie die angezeigten Rückfragen. Einzelheiten in `docs/scheduling.md`)

#### Konfigurationsdatei ablegen

In der Konfigurationsdatei im Hauptverzeichnis des Gedächtnisordners (`settings.md`; bei der Ersteinrichtung aus `templates/settings.md` erstellt) tragen Sie mit Ihren eigenen Werten Tonfall, Berechtigungen für Termine und E-Mails und weitere Felder ein. Die Arbeitsanleitungen lesen diese Datei zuerst.

Ort des Gedächtnisordners, Ordnernamen, Ausführungsumgebung (`host`) und Verbindungsziele (`services`), die die Skripte (`scripts/`) verwenden, werden in `~/.work-agent/config.json` angepasst (bei der Ersteinrichtung erstellt; Vorlage: `examples/config.example.json`) (der Speicherort lässt sich über die Umgebungsvariable `WORK_AGENT_CONFIG` angeben, nur der Gedächtnisordner auch über `WORK_AGENT_VAULT`). Nur für den Ort des Gedächtnisordners gibt es keinen Standardwert; er muss immer festgelegt werden. Alles andere, was Sie nicht eintragen, läuft mit den Standardwerten. Die von den Skripten verwendeten Ordnernamen (Arbeit unter `work/…`, Aufgaben in `tasks.md`, Internes wie Sicherungen, Sammelspeichern und der Zustand des Aufräumens im versteckten Ordner `.agent/…`) sind die Standardwerte von `paths` in dieser Konfiguration und lassen sich an Ihren Gedächtnisordner anpassen. Die Verbindungsziele (`services`) sind standardmäßig nicht gesetzt. Die Kerndateien wie Inhaltsverzeichnis, Entscheidungsprotokoll und Tagebuch sind für die Arbeitsanleitungen (über Konnektor) und die Skripte (lokal) gemeinsam.

#### Ausführungsumgebung (host)

Das Lesen der Gesprächsprotokolle (zum Nachtragen des Tagebuchs) und das Abrufen der Termine übernimmt `scripts/work_host.py`. Der `host` in der Konfiguration (lässt sich auch über die Umgebungsvariable `WORK_AGENT_HOST` angeben) ist `claude-code` (Standard), `antigravity`, `codex` oder `cursor`. Die Unterschiede zwischen den Einstiegspunkten sind wie folgt.

| host | Kopierziel eigener Skills | Kontext beim Sitzungsstart | Erneutes Einlesen der Gesprächsprotokolle |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (bei `CLAUDE_CONFIG_DIR` darunter) | die `hooks/hooks.json` des Plugins; läuft der Hook nicht, liest der Agent selbst gemäß `agent-core` | Möglich |
| `antigravity` | `~/.gemini/config/skills` | `hooks.json` im Hauptverzeichnis (bestätigt; macOS-App). Ohne ihn liest er selbst gemäß `rules/AGENTS.md` | Nicht möglich |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (nur wenn die Nutzerin oder der Nutzer einmal vertraut hat). Ohne ihn liest er selbst gemäß `agent-core` | Nicht möglich |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (auf echter Hardware nicht geprüft). Ohne ihn liest er selbst gemäß `agent-core` | Nicht möglich |

`memory_boot.py` akzeptiert `--host <Einstiegspunkt>` und `--format <claude|antigravity|cursor>` (ohne Angabe der host aus der Konfiguration). Das Lesen von Gesprächsprotokollen ist nur mit Claude Code möglich; bei den anderen Einstiegspunkten hält er mit Begründung an (`diary_backfill.py` liefert `ok: false`), und das Schreiben während des Gesprächs ist die Grundlage.

- Quelle für das Lesen der Gesprächsaufzeichnungen (nur claude-code): `~/.claude/projects/<Projekt>/*.jsonl` (bei `CLAUDE_CONFIG_DIR` darunter)
- Abrufen der Termine: Die Arbeitsanleitung (der Agent) liest sie vom Verbindungsziel für Termine und legt sie in einer JSON-Datei ab (Einstellung `paths.calendar_events`). Die Skripte rufen keine externen Dienste auf

##### Hooks von Claude Code (`hooks/hooks.json`)

- `SessionStart`: Bei jedem Sitzungsstart lädt er das Wichtigste aus dem Gedächtnisordner (Konfigurationsdatei, Inhaltsverzeichnis, neueste Zeilen des Entscheidungsprotokolls, ungeklärte Prüfnotizen, ob es ein Tagebuch gibt), die Schreibregeln für das Gedächtnis und die Regeln zum Ausgabeformat (maßgeblich ist `scripts/output_format.py`) gebündelt (`scripts/hook.py`). Steht der Gedächtnisordner nicht fest, fügt er eine Zeile hinzu, die anweist, zu Gesprächsbeginn die Ersteinrichtung (die setup-Anleitung) zu starten; bei einer Konfiguration über Konnektor lädt er die Lese- und Schreibregeln. Die Ausgabe umfasst höchstens etwa 6000 Zeichen. Mit der Umgebungsvariable `WORK_AGENT_MEMORY_BOOT=0` lässt sich nur der Gedächtnisteil stoppen (die Regeln zum Ausgabeformat werden trotzdem geladen)
- Es gibt ein `timeout`, und das Skript fängt Ausnahmen ab und endet immer normal, sodass das Gespräch auch bei einem Fehler nicht angehalten wird
- Der Befehl nutzt `python3` und, falls es das nicht gibt, `python` (`python3 ... || python ... || true`). Unter Windows wird vorausgesetzt, dass Claude Code die Hooks mit der Bash von Git for Windows ausführt, und mit `-X utf8` wird die Ein- und Ausgabe an Japanisch angepasst. In Umgebungen, in denen zuerst der Ersatz für `python3` aus dem Microsoft Store gefunden wird (ein Startalias ohne eigentliches Programm), wird auf `python` gewechselt. `${CLAUDE_PLUGIN_ROOT}` wird durch den Ort des Plugins ersetzt. Bleibt ein nach der alten Methode in `~/.claude/settings.json` eingetragener Eintrag bestehen, wird das Wichtigste aus dem Gedächtnis doppelt geladen; entfernen Sie ihn mit `setup.py --claude-autoload off` (`doctor.py` weist darauf hin).

Der Name der Kennzahl für die verstrichene Zeit und der Name der Tagesnotiz unterscheiden sich je host (die Aufzeichnungen werden nicht vermischt). Die Umsetzung steht in `scripts/work_host.py`. Das Format der Gesprächsprotokolle von Claude Code ist keine öffentliche Spezifikation; stößt er auf eine nicht lesbare Form, hält er mit Begründung an.

Die Nutzung der Arbeitsnachverfolgung und des Zertifizierungslernens steht in `docs/work-follow.md`. Wenn Sie Skripte unter Windows starten, verwenden Sie `python -X utf8`, um die Ein- und Ausgabe an Japanisch anzupassen.

### Mit Codex nutzen

Es lässt sich als Plugin für OpenAI Codex nutzen (sowohl in der App als auch in der CLI). Die `.claude-plugin/marketplace.json` für Claude Code lässt sich auch unverändert lesen, für Codex liegen aber zusätzlich `.codex-plugin/plugin.json` und `.agents/plugins/marketplace.json` bereit.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

In der App fügen Sie über `/plugins` denselben Marketplace hinzu und installieren Personal Work Agent. Öffnen Sie die Plugin-Seite und klicken Sie auf **設定を始める** („Einrichtung starten“). Sie können auch in einem neuen Gespräch 「**設定を始める**」 sagen (in der CLI so). Die Arbeitsanleitungen erscheinen mit Namen wie `personal-work-agent:setup`. Das Skript der Ersteinrichtung läuft mit `--host codex` (die Arbeitsanleitung hängt es an).

Unterschiede:

- Der Hook beim Sitzungsstart (`hooks/codex.json`) wirkt nur, wenn er in der Desktop-App von Codex von Hand eingerichtet wurde, und man muss in `/hooks` einmal „vertrauen“ antworten. Vertraut man nicht oder nutzt die CLI, führt der Agent gemäß der Arbeitsanleitung `agent-core` selbst `memory_boot.py --print --host codex` aus und liest es. Der über den Hook geladene Kontext wird auf etwa 3000 Zeichen gekürzt
- Eigene Skills werden nach `~/.agents/skills` kopiert
- Die Prüfung ist `python3 -X utf8 scripts/doctor.py --host codex`
- Der Hook beim Sitzungsstart ruft `scripts/hook.py` auf. Es liefert Projektabläufe und andere Anweisungen, die außerhalb der Datengrenze des Gedächtnisordners liegen müssen, getrennt vom Inhalt des Ordners. Dasselbe gilt für Claude Code, Cursor, Antigravity und den manuellen Weg mit `--print`

Was nicht geht: Das erneute Einlesen der Gesprächsprotokolle (`diary_backfill.py`) funktioniert nur mit Claude Code.

### Mit Cursor nutzen

Es lässt sich als Cursor-Plugin nutzen. `.cursor-plugin/plugin.json` im Hauptverzeichnis des Repositorys ist die Definition; es lädt die Skills aus `skills/` und den Hook beim Sitzungsstart aus `hooks/cursor.json`. Es ist noch nicht im Cursor-Marketplace, daher wird es in einen lokalen Ordner gelegt.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Öffnen Sie Cursor neu (oder führen Sie per Befehl „Developer: Reload Window“ aus) und sagen Sie in einem neuen Gespräch 「**設定を始める**」 („Einrichtung starten“).

Unterschiede:

- Der Hook beim Sitzungsstart (`hooks/cursor.json`) übergibt das Wichtigste aus dem Gedächtnisordner als `additional_context`. Das Verhalten auf Cursor-Seite ist auf echter Hardware nicht geprüft. Wird nichts geladen, führt der Agent gemäß der Arbeitsanleitung `agent-core` selbst `hook.py session-start --host cursor --print` aus und liest es
- Eigene Skills werden nach `~/.cursor/skills` kopiert
- Das erneute Einlesen der Gesprächsprotokolle (`diary_backfill.py`) funktioniert nur mit Claude Code

## Für Entwickler

### Aufbau

- `SPEC.md` — die Vision, die Bedeutung der einzelnen Teile und die Versprechen, die eingehalten werden
- `.claude-plugin/plugin.json` · `marketplace.json` — Plugin-Definition für Claude Code (maßgeblich). Das `skills/` im Hauptverzeichnis wird automatisch geladen
- `.antigravity-plugin/plugin.json` · `hooks.json` · `rules/AGENTS.md` — Definition für Antigravity, Hook beim Sitzungsstart und dauerhafte Regeln (Name und Version wie oben)
- `.codex-plugin/plugin.json` · `.agents/plugins/marketplace.json` · `hooks/codex.json` — Definition für Codex, Marketplace und Hook beim Sitzungsstart (Name und Version wie oben). Beim Sitzungsstart läuft `hook.py`.
- `skills/` — Arbeitsanleitungen (in einem einzigen Plugin zusammengeführt)
  - Gedächtnis (maßgebliche Regel ist `memory-conventions`)
    - `memory-conventions` — Regeln zum Lesen und Schreiben des Gedächtnisses (Konfigurationsdatei, wie die maßgebliche Quelle bestimmt wird, Lesereihenfolge, Schreibziel und Format, Herkunft und Gewissheit). In jeder Umgebung maßgeblich
    - `memory-index` — wie das Inhaltsverzeichnis (index) des gesamten Gedächtnisses erstellt und gepflegt wird
    - `dreaming` — nächtliches Aufräumen des Gedächtnisses
    - `dream` — Aufräumen des eigenen Gedächtnisses von Claude Code und Codex (Auto Memory und Ähnliches; eine Kopie von memory-dreaming, getrennt vom `dreaming` des Gedächtnisordners)
  - `briefing` — stellt den „Tagesplan“ am Morgen aus Gedächtnisordner und Konfiguration zusammen und liefert ihn. Angestoßen wird er vom regelmäßigen Lauf des Einstiegspunkts (`docs/scheduling.md`)
  - `mail-check` — liest den Posteingang und meldet in höchstens 5 Zeilen nur die E-Mails, die eine Antwort oder Maßnahme erfordern (nur lesen. Es wird nicht gesendet, geantwortet, gelöscht oder sortiert). Lässt sich auch in den „Tagesplan“ am Morgen einfügen. Angestoßen wird er vom regelmäßigen Lauf des Einstiegspunkts
  - `ai-usage` — macht daraus, wofür und wie viel die KI innerhalb einer Woche genutzt wurde, eine einzige HTML-Seite in Form eines Terminplans mit Kreisdiagrammen je Kategorie (`scripts/ai_usage.py`. Der Inhalt der Gespräche ist nicht enthalten, und die Dateien bleiben nur auf diesem PC)
  - `setup` — Ersteinrichtung (Eingangsinterview). Klärt, ob der Gedächtnisordner neu ist oder schon existiert, die Nutzerin oder der Nutzer wählt den Ort (gefundene Orte werden neutral aufgelistet), der Grundaufbau wird angelegt und der regelmäßige Lauf zum Aufräumen des Gedächtnisses wird gewählt
  - `work-setup` — die Einrichtung im Anschluss an `setup` (Anrede, nummerierte Liste der regelmäßigen Läufe, Werkzeuge, Umgang mit Kalender und E-Mail). Sie schließt ohne Halt an `setup` an
  - `agent-core` — die Grundlage für Rolle und Versprechen des Agenten (Tonfall, Termine, E-Mails, nicht rückgängig zu machende Aktionen, Umgang mit externem Text, Austauschbarkeit der Einstiegspunkte)
  - `work` — Arbeitsanleitungen je Bereich (Arbeitsaufzeichnung). Eigennamen und Orte werden in der Konfigurationsdatei bestimmt. Es durchsucht auch das Projektgedächtnis und prüft auf Widersprüche.
  - Arbeitsnachverfolgung (das Verbindungsziel für Chat, E-Mail und Termine wird in der Konfiguration gewählt. Slack und Outlook sind nur ein Beispiel; auch Google Chat, Gmail, Google Kalender usw. sind wählbar): `work-organize`
  - Zertifizierungslernen: `study-input` · `study-practice`
  - Selbstverbesserung: `self-improvement` (eine Durchsicht an Werktagen um 16:40, die aus Ihrem Tagebuch Verbesserungen vorschlägt; still, wenn nichts vorzuschlagen ist)
  - Skill-Entwicklung: `skill-architecture` · `skill-harness` · `skill-test`, Vorlage `skill-template`
  - Sonstiges: `visualize`
- `scripts/` — Python für die Ersteinrichtung (`setup.py`), das Laden beim Sitzungsstart (`memory_boot.py`), das Nachtragen des Tagebuchs (`diary_backfill.py`), die wöchentliche KI-Nutzungsgrafik (`ai_usage.py`), Suche usw. Ort und Ordnernamen des Gedächtnisordners liest `scripts/work_config.py` aus der Konfiguration
- Ebenfalls in `scripts/`: Suche im Projektgedächtnis und Widerspruchsprüfung (`recall_project.py`) und Originalkarten für Excel/PDF (`source_cards.py`)
- `skills/*/references/` — Detailregeln, auf die die Arbeitsanleitungen verweisen (Aufräumen des Gedächtnisses, Lernen usw.)
- `commands/start.md` — Slash-Befehl `/personal-work-agent:start` (Ersteinrichtung starten)
- `install.sh` · `install.ps1` — Einzeiler-Installer fürs Terminal (Plugin hinzufügen, Ersteinrichtung, Prüfung). `scripts/doctor.py` ist die Prüfung
- `hooks/` — Definition der Hooks. `codex.json` (für Codex) und `cursor.json` (für Cursor). `hooks.json` (für Claude Code; wird bei der Installation des Plugins automatisch gelesen). Der für Antigravity ist die `hooks.json` im Hauptverzeichnis
- `examples/` — Konfigurationsvorlage für die Skripte (`config.example.json`) und ein Muster eines gewachsenen Gedächtnisordners ([sample-vault/](examples/sample-vault/README.md). 5 Tage einer fiktiven Person)
- `templates/` — Vorlagen für die Gedächtnisdateien (Inhaltsverzeichnis, Entscheidungsprotokoll, Prüfnotizen, Tagebuch, Ziele, Konfiguration und die `README.md` je Ordner). Die Konfigurationsvorlage `settings.md` fasst die Einstellungen für Gedächtnis und Bereiche mit denen der Arbeitsnachverfolgung und der Skripte in einer Datei zusammen
- `docs/` — Nutzung der Arbeitsnachverfolgung und des Zertifizierungslernens (`work-follow.md`), Anstoßen der regelmäßigen Läufe am Abend und Morgen (`scheduling.md`), automatische Einführung in der Cloud und im Team (`cloud.md`), Gesamtstrukturdiagramm (`images/architecture.png`), Importnotizen (`import-notes.md`) Außerdem: das Muster der aktuellen Standardform (`defaults.md`), die Karte der Teile (`components.md`) und wie Einstellungen nach einem Update in Form gehalten werden (`upkeep.md`).

### Tests

Das Python in `scripts/` (nur Standardbibliothek, etwa 13,700 Zeilen) wird durch 649 automatische Tests geprüft. GitHub Actions führt sie bei jeder Änderung in drei Umgebungen aus: Linux (Python 3.9 und 3.13) und Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## Stand (Funktionsprüfung)

Version 0.37.0. Öffentliches Repository (MIT-Lizenz). Beitrag zum Google AI Challenge (Google Japan), Kategorie Arbeiten und Lernen.

**Was funktioniert** (durch automatische Tests bestätigt. Die Tests laufen unter Linux mit Python 3.9 und 3.13 und unter Windows mit Python 3.13)

- Ersteinrichtung (`setup.py` · „Einrichtung starten“): Wahl des Ortes des Gedächtnisordners, Anlegen der ersten Dateien, Befolgen der tatsächlichen Namen eines vorhandenen Gedächtnisordners, Einstellen der Verbindungsziele (`--chat` · `--mail` · `--calendar`)
- Prüfung (`doctor.py`) und Einzeiler-Installer (`install.sh`): Syntax, Optionen und Ausgabe durch automatische Tests bestätigt
- Gedächtnis-Engine: Lesen beim Sitzungsstart (`memory_boot.py`), Nachtragen des Tagebuchs (`diary_backfill.py`), Suche und Zustandsverwaltung des nächtlichen Aufräumens
- Aufzeichnung der Arbeitsnachverfolgung und des Zertifizierungslernens (das Verbindungsziel wird in der Konfiguration gewählt. Standardmäßig nicht gesetzt)
- Beispiel-Gedächtnisordner [examples/sample-vault/](examples/sample-vault/README.md) (Gegenstand der automatischen Tests zu Prüfung und Laden des Gedächtnisses)
- Standardwerte für die Ablageorte im Gedächtnisordner (`work/` · `tasks.md` · `.agent/`)

**Was noch nicht auf echter Hardware geprüft wurde**

- Windows-Installer (`install.ps1`): nur bis zur Prüfung von Syntax und Optionen. Ein vollständiger Durchlauf auf einem echten Windows ist nicht bestätigt
- Antigravity: In der macOS-App sind Laden des Plugins, „Einrichtung starten“, Hook beim Sitzungsstart, „Tagesplan“, Selbstverbesserung, KI-Nutzungsgrafik und Diagramme bestätigt (Aufnahme des Demovideos). Die Installation mit `agy plugin install` und Windows sind nicht bestätigt
- Gespräch in Codex: In der CLI sind Installation und Laden der Arbeitsanleitungen bestätigt, aber nicht das tatsächliche Gespräch, das Vertrauen in den Hook und die Installation in der App
- Cursor: Laden des Plugins, Hook beim Sitzungsstart und Gespräch sind nicht bestätigt (nur nach der Dokumentation von Cursor gebaut)
- Regelmäßige Läufe (abendliches Aufräumen): In `docs/scheduling.md` ist beschrieben, wie man die regelmäßigen Läufe der Apps von Claude, Codex und Antigravity erstellt, ein vollständiger Durchlauf auf echter Hardware ist aber nicht bestätigt
- Lesen der Gesprächsprotokolle von Claude Code: Da das Format keine öffentliche Spezifikation ist, ist es so gebaut, dass es bei einer nicht lesbaren Form mit Begründung anhält

**Ausblick**: Erprobung durch andere Nutzerinnen und Nutzer als den Autor sowie die Prüfung der oben genannten noch nicht bestätigten Einstiegspunkte auf echter Hardware. Die Arbeitsanleitungen für Arbeitsnachverfolgung, Zertifizierungslernen und Skill-Entwicklung wurden in ihren allgemeinen Teilen aus einem anderen Plugin übernommen, das der Autor schon länger nutzte (`docs/import-notes.md`).

## Lizenz

MIT-Lizenz (`LICENSE`).

## Herkunft

Entstanden, indem aus dem Agenten, den der Autor in seiner täglichen Arbeit nutzt, die Teile herausgelöst und verallgemeinert wurden, die jeder nutzen kann. Die ursprünglichen persönlichen Daten und die Einzelheiten persönlicher Arbeitsanleitungen sind nicht enthalten.
