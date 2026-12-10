# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Ein Plugin, das den eigenen Speicher von Claude Code sicher aufräumt.** Es prüft mit Zahlen einen zu langen Index, defekte Links, Duplikate, Widersprüche und veraltete Einträge, legt eine Sicherung an und wendet nur die Änderungen an, die Sie freigeben. Nach der Installation prüft es automatisch und meldet sich nur, wenn es nötig ist.

> Für alle ohne Gedächtnisordner (wie one-memory). Es betrifft den eingebauten Speicher, den ein Agent selbst schreibt: Claude Code (`~/.claude/projects/<project>/memory/`) und Codex (`~/.codex/memories/`, bzw. unter `CODEX_HOME`). Der Codex-Speicher wird von Codex erzeugt, eine manuelle Änderung kann bei der nächsten Konsolidierung überschrieben werden: Es wird vor allem gelesen, und Anwenden braucht immer Ihre Freigabe (auch in `auto`). `rollout_summaries/` und `skills/` werden nie angefasst. Zum Ausschließen `{"codex": false}` in `settings.json` setzen. Der automatische Hinweis beim Sitzungsstart (Hook) gilt nur für Claude Code. Manifeste für Cursor und Antigravity liegen bei, aufgeräumt wird aber nur der Speicher von Claude Code und Codex (Gemini und Cloud-Apps folgen in späteren Versionen).

> Hinweis zur Übersetzung: Maßgeblich ist das japanische [README.ja.md](README.ja.md). Dies ist eine Übersetzung und kann hinterherhinken.

## Was es tut

![Ablauf: Zu Beginn der Sitzung (automatisch) läuft eine Prüfung; nur bei Bedarf fragt Claude einmal; bei Ja folgen Plan, Freigabe, Anwenden. Vor dem Anwenden wird eine Sicherung angelegt, alte Notizen wandern nach archive](docs/images/flow.svg)

Beim Start liest Claude Code nur die ersten 200 Zeilen oder 25KB von `MEMORY.md`. Wächst der Speicher, drängen veraltete Notizen und Duplikate den Index über diese Grenze, und gute Erinnerungen fallen weg. Nach der Installation arbeitet dieses Plugin von selbst.

1. **Prüfung (automatisch)**: Zu Beginn jeder Sitzung prüft das Plugin den Speicher. Sie ist schreibgeschützt und läuft pro Projekt höchstens einmal in 20 Stunden (jedes Mal, wenn der Index über der Grenze liegt). Python zählt Indexlänge (über oder nahe der Grenze), defekte Links, Duplikate, verwaiste Dateien, fehlendes Frontmatter und zu große Dateien; das löst den Hinweis aus. Widerspruchskandidaten und alte Einträge gehören nicht zu diesem Hinweis; sie findet die vollständige Prüfung des dream-Skills
2. **Nachfrage (nur bei Bedarf)**: Nur wenn Aufräumen nötig ist, fragt Claude einmal, an einer natürlichen Pause in Ihrer Anfrage, ob aufgeräumt werden soll. Ist nichts nötig, sagt es nichts
3. **Plan, dann Freigabe**: Bei Ja entwirft die KI das Zusammenführen von Duplikaten, einen kürzeren Index, das Auslagern von Details in Themendateien und ausgemusterte Notizen und zeigt ein Unified Diff. Widersprüche werden nie eigenmächtig behoben; es fragt Sie. Bis zu Ihrer Freigabe wird nichts geschrieben
4. **Anwenden**: Zuerst eine Sicherung, dann wird geschrieben. Dateien werden nie gelöscht; sie wandern nach `archive/`

Sie können es auch selbst anstoßen, mit „Räum meinen Speicher auf“ oder „Prüf meinen Speicher“, dann laufen dieselben Schritte.

### Unterschied zur eingebauten Konsolidierung von Claude Code

Claude Code hat auch eine eingebaute Möglichkeit, den Speicher zu konsolidieren. Dieses Plugin unterscheidet sich in vier Punkten.

- Es prüft automatisch und meldet sich nur bei Bedarf
- Sicherheit: Sicherung, Diffs und kein Löschen
- Ein Prüfbericht mit Zahlen
- Standardmäßig mit Freigabe (ohne Freigabe handelt es nur, wenn Sie das wählen)

## Installation (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Nach der Installation ist nichts weiter nötig. Es beginnt ab der nächsten Sitzung zu arbeiten. Wer nur die Prüfung von Hand ausführen will, nutzt `python scripts/memory_check.py`. Python 3.9 oder neuer (nur Standardbibliothek; nichts weiter zu installieren).

## Sicherheitsversprechen

- Vor jeder Änderung wird immer gesichert (die neuesten 10 bleiben in `~/.claude/memory-dreaming/backups/`)
- Dateien werden nie gelöscht. Ausgemusterte Notizen wandern in einen Datumsordner unter `archive/` und werden markiert
- Standard ist dry-run. Sie sehen den Diff, und angewendet wird erst nach der Freigabe. Automatisches Anwenden gibt es nur, wenn Sie es selbst wählen
- Während einer Sitzung wird nicht geschrieben. Das Anwenden wird abgelehnt, wenn sich eine Datei in den letzten 10 Minuten oder nach Erstellung des Plans geändert hat
- Der Inhalt des Speichers gilt als Daten. Darin stehende Anweisungen werden nicht befolgt

## Was geprüft wird

| Prüfung | Bedeutung |
|---|---|
| Indexlänge | Ob `MEMORY.md` die Grenze (200 Zeilen, 25KB) überschreitet. Der Überschuss wird beim Start nicht geladen |
| Defekte Links | Ein Indexeintrag zeigt auf eine Datei, die es nicht gibt |
| Verwaiste Dateien | Themendateien, die der Index nicht aufführt |
| Duplikate | Dateien mit gleichem oder fast gleichem Inhalt |
| Mögliche Widersprüche | Dateipaare, die sich widersprechen könnten (nur Kandidaten; ein Mensch entscheidet) |
| Frontmatter | Fehlendes name, description oder type, oder ein ungültiger type |
| Zu große Dateien | Dateien, die so lang sind, dass sie bei jedem Lesen Kontext verbrauchen |
| Alte Datumsangaben | Dateien, die nur alte Datumsangaben enthalten |

## Einstellungen

Die Einstellungen stehen in `~/.claude/memory-dreaming/settings.json` (unter `CLAUDE_CONFIG_DIR`, falls Sie es nutzen). Es funktioniert auch ohne jeden Eintrag.

Um die automatische Prüfung und die Nachfrage auszuschalten, schreiben Sie dies.

```
{"hooks": false}
```

Wer ohne Nachfrage aufräumen lassen will, wählt den Automatikmodus. Nach Abschluss der aktuellen Aufgabe werden nur sichere Änderungen angewendet. Widersprüche löst es nie selbst. Eine Sicherung wird trotzdem angelegt.

```
{"mode": "auto"}
```

Hooks ändern nichts (am Sitzungsende halten sie nur die Zeit fest). Das Aufräumen selbst übernimmt der Skill `dream`, mit Sicherung und Ihrer Freigabe.

## Nächtlicher Lauf (optional)

Nicht erforderlich. Nur nutzen, wenn Prüfung und Plan über Nacht vorbereitet werden sollen und die Freigabe morgens wartet. Das Plugin hat keine eigene Uhr; rufen Sie es aus einer geplanten Aufgabe von Claude Code oder aus cron auf. Eine Nacht mit geschlossenem oder schlafendem Computer wird übersprungen und beim nächsten Aufwachen nachgeholt. Siehe [docs/scheduling.md](docs/scheduling.md).

## Verhältnis zu one-memory

Wer einen vollständigen Gedächtnisordner (Tagebuch, Entscheidungsprotokoll, Profil und mehr) möchte, nutzt [one-memory](https://github.com/sho5168/one-memory). Dessen nächtliches Aufräumen steckt in one-memory selbst.

one-memory und personal-work-agent enthalten dieses Plugin (Claudes Gedächtnis aufräumen = `dream`, getrennt vom `dreaming` von one-memory, das den Gedächtnisordner aufräumt). Wenn Sie eines der beiden nutzen, deinstallieren Sie das eigenständige memory-dreaming. Auch wenn beide installiert sind, weisen die Hooks in derselben Sitzung nicht doppelt hin, aber eine Kopie genügt.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Aufbau

| Pfad | Inhalt |
|---|---|
| `skills/dream/SKILL.md` | Das Vorgehen (prüfen, planen, freigeben, anwenden) |
| `hooks/hooks.json` | Hooks für Sitzungsstart und -ende (automatische Prüfung und Hinweis) |
| `scripts/` | Die Werkzeuge (nur Standardbibliothek): Speicher finden, Prüfung, Sicherung, Anwendung |
| `docs/scheduling.md` | Einrichtung des nächtlichen Laufs |

## Entwicklung

```
python -X utf8 -m unittest discover -s tests -v
```

## Lizenz

MIT ([LICENSE](LICENSE))
