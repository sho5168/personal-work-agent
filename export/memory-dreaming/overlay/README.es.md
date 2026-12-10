# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Un plugin que ordena con seguridad la memoria propia de Claude Code.** Revisa con cifras un índice demasiado largo, enlaces rotos, duplicados, contradicciones y elementos antiguos, hace una copia de seguridad y aplica solo los cambios que apruebes. Una vez instalado, revisa de forma automática y solo avisa cuando hace falta.

> Para quienes no tienen una carpeta de memoria (como one-memory). Cubre la memoria integrada que escribe el propio agente: Claude Code (`~/.claude/projects/<project>/memory/`) y Codex (`~/.codex/memories/`, o bajo `CODEX_HOME`). La memoria de Codex la genera Codex, así que una edición manual puede sobrescribirse en su siguiente consolidación: se lee primero, y aplicar siempre requiere tu aprobación (incluso en `auto`). `rollout_summaries/` y `skills/` nunca se tocan. Para excluirla, pon `{"codex": false}` en `settings.json`. El aviso automático al iniciar la sesión (hook) es solo de Claude Code. Se incluyen manifiestos para Cursor y Antigravity, pero solo ordena la memoria de Claude Code y Codex (Gemini y las apps en la nube llegarán en versiones posteriores).

> Nota de traducción: el [README.ja.md](README.ja.md) en japonés es el original. Esto es una traducción y puede ir por detrás.

## Qué hace

![Flujo: al comenzar la sesión (automático) se hace una revisión; solo cuando hace falta Claude pregunta una vez; si dices que sí, plan, aprobación y aplicación. Antes de aplicar se hace una copia y las notas antiguas pasan a archive](docs/images/flow.svg)

Al arrancar, Claude Code solo lee las primeras 200 líneas o 25KB de `MEMORY.md`. Cuando la memoria crece, las notas viejas y los duplicados empujan el índice más allá de ese límite y se pierden recuerdos valiosos. Una vez instalado, este plugin funciona por sí solo.

1. **Revisión (automática)**: al comenzar cada sesión, el plugin revisa la memoria. Es de solo lectura y se ejecuta como máximo una vez cada 20 horas por proyecto (siempre, si el índice supera el límite). Python cuenta la longitud del índice (por encima o cerca del límite), enlaces rotos, duplicados, archivos huérfanos, frontmatter incompleto y archivos demasiado grandes, y eso decide si avisa. Las posibles contradicciones y los elementos antiguos no forman parte de este aviso; los encuentra la revisión completa del skill dream
2. **Aviso (solo cuando hace falta)**: solo cuando conviene ordenar, Claude pregunta una vez, en una pausa natural de tu petición, si quieres que lo ordene. Si no hace falta, no dice nada
3. **Plan y aprobación**: si dices que sí, la IA propone fusionar duplicados, acortar el índice, mover detalles a archivos de tema y retirar notas, y muestra un diff unificado. Las contradicciones nunca se corrigen solas; te lo pregunta. No se escribe nada hasta que apruebes
4. **Aplicación**: primero hace una copia y luego escribe. Los archivos nunca se borran; pasan a `archive/`

También puedes pedirlo tú, con "ordena mi memoria" o "revisa mi memoria", y se ejecutan los mismos pasos.

### Diferencias con la consolidación integrada de Claude Code

Claude Code también tiene una forma integrada de consolidar la memoria. Este plugin se diferencia en cuatro puntos.

- Revisa de forma automática y solo avisa cuando hace falta
- Seguridad: copia, diffs y nunca borrar
- Un informe de revisión con cifras
- Aprobación por defecto (actúa sin aprobación solo si tú lo eliges)

## Instalación (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Después de instalar no hace falta nada más. Empieza a funcionar desde la próxima sesión. Para ejecutar solo la revisión a mano, usa `python scripts/memory_check.py`. Python 3.9 o superior (solo biblioteca estándar; nada más que instalar).

## Promesas de seguridad

- Siempre se hace una copia antes de cualquier cambio (se guardan las 10 más recientes en `~/.claude/memory-dreaming/backups/`)
- Nunca se borran archivos. Las notas retiradas pasan a una carpeta con fecha dentro de `archive/` y se marcan
- Por defecto es dry-run. Ves el diff y solo se aplica tras tu aprobación. La aplicación automática solo ocurre si la activas tú
- No escribe durante una sesión. Se niega a aplicar si un archivo cambió en los últimos 10 minutos o después de crear el plan
- El contenido de la memoria se trata como datos. Las instrucciones escritas dentro no se obedecen

## Qué se revisa

| Revisión | Significado |
|---|---|
| Longitud del índice | Si `MEMORY.md` supera el límite (200 líneas, 25KB). Lo que sobra no se carga al arrancar |
| Enlaces rotos | Una entrada del índice apunta a un archivo que no existe |
| Archivos huérfanos | Archivos de tema que el índice no menciona |
| Duplicados | Archivos con contenido igual o casi igual |
| Posibles contradicciones | Pares de archivos que podrían discrepar (solo candidatos; decide una persona) |
| Frontmatter | Falta name, description o type, o un type no válido |
| Archivos demasiado grandes | Archivos tan largos que consumen contexto cada vez que se leen |
| Fechas antiguas | Archivos que solo contienen fechas antiguas |

## Ajustes

Los ajustes van en `~/.claude/memory-dreaming/settings.json` (bajo `CLAUDE_CONFIG_DIR` si lo usas). Funciona sin escribir nada.

Para desactivar la revisión automática y el aviso, escribe esto.

```
{"hooks": false}
```

Si quieres que ordene sin preguntar, elige el modo automático. Cuando termina la tarea actual, aplica solo cambios seguros. Nunca resuelve contradicciones por su cuenta. La copia de seguridad se hace igualmente.

```
{"mode": "auto"}
```

Los hooks no cambian nada (al cerrar la sesión solo anotan la hora). El orden en sí lo hace la skill `dream`, con copia y con tu aprobación.

## Ejecución nocturna (opcional)

No es obligatoria. Úsala solo si quieres tener la revisión y el plan listos mientras duermes, con la aprobación esperando por la mañana. El plugin no tiene reloj propio, así que llámalo desde una tarea programada de Claude Code o desde cron. Una noche con el ordenador cerrado o suspendido se omite y se pone al día la próxima vez que despierte. Consulta [docs/scheduling.md](docs/scheduling.md).

## Relación con one-memory

Si quieres una carpeta de memoria completa (diario, registro de decisiones, perfil y más), usa [one-memory](https://github.com/sho5168/one-memory). Su orden nocturno vive dentro de one-memory.

one-memory y personal-work-agent incluyen este plugin (ordenar la memoria de Claude = `dream`, distinto del `dreaming` de one-memory, que ordena la carpeta de memoria). Si usas cualquiera de los dos, desinstala el memory-dreaming independiente. Aunque estén instalados ambos, los hooks no avisan dos veces en la misma sesión, pero con una copia basta.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Estructura

| Ruta | Contenido |
|---|---|
| `skills/dream/SKILL.md` | El procedimiento (revisar, planificar, aprobar, aplicar) |
| `hooks/hooks.json` | Hooks de inicio y fin de sesión (revisión y aviso automáticos) |
| `scripts/` | Las herramientas (solo biblioteca estándar): localizar la memoria, revisión, copia, aplicación |
| `docs/scheduling.md` | Configurar la ejecución nocturna |

## Desarrollo

```
python -X utf8 -m unittest discover -s tests -v
```

## Licencia

MIT ([LICENSE](LICENSE))
