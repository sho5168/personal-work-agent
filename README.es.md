# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Un plugin con el que profesionales que aún no sacan el máximo partido a la IA pueden construir su propio agente de IA, en su propio entorno.**

![Arquitectura: puntos de entrada, un único hook, cuatro pilares (ejecuciones programadas, apoyo al aprendizaje, desarrollo de skills, memoria), la base y la carpeta de memoria; PWA es la única fuente y exporta one-memory y memory-dreaming](docs/images/architecture.en.png)

Aprende tu trabajo a partir de las conversaciones de cada día, crea sus propias skills (procedimientos) y se vuelve más tuyo cuanto más lo usas. Recuerda cualquier tema (trabajo, aprendizaje y vida privada); lo sensible va a una carpeta aparte, y se respetan «no recuerdes esto» y tus ajustes. Funciona como plugin de Antigravity, Claude Code, Codex y Cursor (a la espera de comprobación en equipo real).

> Proyecto presentado al Google AI Challenge (Google Japan), categoría Trabajo y Aprendizaje.

> Nota de traducción: la versión en japonés, [README.ja.md](README.ja.md), es la versión de referencia. Este documento es una traducción y puede ir algo por detrás.

## Qué puede hacer

![Antes y después: la IA común olvida cada chat; este agente recuerda y crece](docs/images/before-after.svg)

- **Empieza con una conversación**: basta con enviar 「設定を始める」 («empezar la configuración») y responder a las preguntas. Se preparan la carpeta donde se guarda la memoria y las tareas periódicas, como la agenda de cada mañana, el orden de la noche y la revisión de automejora. No hay que escribir comandos ni archivos de configuración
- **Mejora con el uso**: en cada conversación recuerda lo que has decidido y cómo trabajas. Por la tarde ordena la memoria con el «dreaming», y la «Automejora del agente» propone habilidades nuevas a partir de las quejas y correcciones de tus conversaciones; una vez que las apruebas, las crea, las prueba y solo las usa a partir de entonces si pasan
- **La memoria es tuya**: la memoria y las skills se guardan como archivos de texto normales en la carpeta que elijas. El plugin es igual para todos; lo único que cambia es la carpeta de memoria
- **Se detiene donde debe**: antes de acciones irreversibles, como borrar, enviar o pagar, siempre muestra el contenido y pide confirmación
- **Solo cuatro pilares**: ejecuciones programadas, apoyo al estudio, creación de habilidades y memoria. Cada pieza hace un solo trabajo y se conectan con pequeños contratos (`docs/components.md`)
- **Las actualizaciones no dejan los ajustes obsoletos**: tras actualizar, los ajustes y las ejecuciones programadas de quien ya lo usa se mantienen automáticamente en la forma por defecto actual (`docs/defaults.md`). Lo que cambiaste tú nunca se toca (`docs/upkeep.md`)

### Ejecuciones programadas por defecto

Al final de la configuración inicial se muestra esta lista con números. Solo eliges números; los horarios y la frecuencia se pueden cambiar después (di «cambia mis ejecuciones programadas»). Para que se ejecuten, la aplicación debe seguir abierta y el PC despierto.

| Ejecución programada | Día y hora por defecto | Qué hace |
|---|---|---|
| Orden de la memoria | Días laborables 17:00 | Traslada lo aprendido del diario, revisa duplicados y contradicciones y reconstruye el índice |
| Plan de hoy | Días laborables 8:45 | Elige solo lo que necesitas hoy del calendario y de las tareas en memoria, y lo entrega |
| Revisión del correo | Todos los días 8:30, 12:00, 15:00, 16:30 | Avisa de los correos que piden respuesta o acción (solo lectura) |
| Automejora del agente | Días laborables 16:40 | Propone arreglos a partir de quejas y correcciones; en silencio si no hay nada |
| Informe semanal de actividad | Lunes 9:00 | Convierte el uso de IA de la semana pasada en una página HTML |
| Informe mensual de actividad | Primer día laborable del mes, 9:10 | Lo mismo, del mes pasado |

## Cómo funciona

![Un día con el agente: resumen por la mañana, recuerda durante el día, ordena por la noche, una habilidad nueva cada semana](docs/images/daily-rhythm.svg)

La carpeta de memoria es una carpeta normal con archivos Markdown. No hace falta ninguna aplicación especial: se abre con cualquier editor de texto o desde una carpeta sincronizada como Google Drive. Los enlaces usan el enlace relativo estándar `[nombre](ruta.md)`.

El camino por el que la conversación se convierte en memoria y va creciendo consta de las cuatro etapas del diagrama. Cuanto más lo usas, más se adapta la carpeta de memoria a ti.

1. **Leer**: al empezar la sesión se carga automáticamente la ubicación de la carpeta de memoria, lo esencial del archivo de configuración, el índice, las últimas líneas del registro de decisiones, las notas de revisión sin resolver y las reglas de escritura (`scripts/memory_boot.py`. En Claude Code entra mediante el `hooks/hooks.json` del plugin; en Antigravity, Codex y Cursor, mediante el hook de cada entrada). Si la carpeta de memoria se usa a través de un conector, se carga la regla para leerla mediante el conector
2. **Escribir**: durante la conversación escribe en el momento lo decidido, las preferencias y los «recuerda esto» al principio de `decisions.md`; lo relativo al trabajo de la persona en `profile/`; y, al final de cada turno, en la sección «Registro» del diario en `diary/`
3. **Ordenar la memoria (tarde · `dreaming`)**: traslada lo aprendido del registro del diario a `profile/` y otros sitios, revisa duplicados, exceso de tamaño y contradicciones, y reconstruye el índice. Las incoherencias entre registros se anotan en las notas de revisión y se le preguntan al usuario en la «agenda de hoy» de la mañana siguiente. Las conversaciones que no se registraron se buscan en el registro local de conversaciones y se añaden al diario (`scripts/diary_backfill.py`. Solo Claude Code. No se guarda el texto completo de las conversaciones)
4. **Hacer crecer (días laborables 16:40 · `self-improvement`)**: propone mejoras a partir de las quejas y correcciones de las conversaciones; si se aprueban, crea y prueba la skill, y solo empieza a usar la que supera la prueba (véase «Cómo se corrige a sí mismo» más abajo)

La forma de activar las tareas de noche y de mañana (tareas periódicas de las aplicaciones de escritorio de Claude, Codex y Antigravity; basta pedir «configura las tareas periódicas» y el agente las crea) está en `docs/scheduling.md`. Las normas para leer y escribir la memoria están en `skills/memory-conventions`. Para desactivarlo, usa la variable de entorno `WORK_AGENT_MEMORY_BOOT=0` (solo se detiene la carga automática al inicio de la sesión).

## Cómo se corrige a sí mismo (autoMejora)

![Cómo se corrige: las quejas se vuelven propuestas, y una habilidad aprobada no se usa hasta que pasa una prueba](docs/images/self-improvement.svg)

En los días laborables a las 16:40, una ejecución programada (`self-improvement`) revisa los últimos 7 días del diario, el registro de decisiones y las notas de revisión en busca de quejas, correcciones, rehacer y peticiones repetidas, y propone hasta tres arreglos. Nunca propone solo por una suposición: únicamente por algo que ocurrió al menos dos veces o de lo que la persona se quejó con claridad. Si no hay nada que proponer, termina en silencio y no avisa de nada.

Una vez aprobada, se avanza en este orden. **Hasta que no supere la prueba, no se incorpora a la versión que usas a diario.**

1. **Fijar primero los criterios de aprobación**: a partir del suceso que originó la propuesta, se escriben de 2 a 5 criterios del tipo «si en esta situación actúa así, aprueba»
2. **Crear la skill**: se crea en `skills/<nombre>/SKILL.md` de la carpeta de memoria (`skill-template` · `skill-architecture`)
3. **Probar**: se ejecuta una vez con datos ficticios y un destino de salida que no se use, y se marca cada criterio como aprobado o suspendido (`skill-harness` · `skill-test`). Si no pasa, se corrige y se repite hasta 2 veces; si aun así no pasa, se descarta
4. **Empezar a usarla**: si aprueba, se incorpora a la versión de uso diario y se anota en el registro de decisiones
5. **Comprobar si ha servido**: a partir de la semana siguiente, se comprueba en el diario si han disminuido las quejas del mismo tipo. Si durante 2 semanas seguidas no cambia nada, se propone revertirla o corregirla

### Skills propias

Si haces repetidamente la misma petición o pides que algo se corrija, la revisión periódica (`self-improvement`) te propone: «¿creamos un procedimiento para esto?». Basta responder «sí, por favor» y el agente lo crea dentro de la conversación. El usuario no necesita tocar archivos ni escribir comandos.

- Las skills propias se guardan en `skills/` de la carpeta de memoria, una carpeta por skill (aparte de las skills estándar del plugin)
- Cada vez que empieza una conversación, la lista se comunica automáticamente al agente y se copia, con un formato que la entrada actual puede usar directamente, en su ubicación de skills personales (la ubicación está en la tabla de host de más abajo) (`scripts/memory_boot.py`. Para desactivarlo, la variable de entorno `WORK_AGENT_SKILL_SYNC=0`). Si en el PC ya existe otra skill con el mismo nombre, no se sobrescribe: se pregunta si se cambia el nombre. Nunca se borra nada
- Si la carpeta de memoria se usa a través de un conector, no se copia al PC: el agente lee la lista de `skills/` y las usa

## Estructura anidada (incluye one-memory)

![Relación anidada: personal-work-agent contiene one-memory (con la habilidad dreaming y los scripts compartidos). personal-work-agent es la fuente de verdad y one-memory se exporta desde él. Instala solo uno de los dos](docs/images/nested.svg)

La parte de memoria (lectura y escritura de la memoria, configuración inicial, hooks, la puesta en orden nocturna) es una copia tal cual de [one-memory](https://github.com/sho5168/one-memory). Lo que solo tiene este plugin son las funciones de trabajo: calendario, correo, tareas, habilidades propias, el gráfico de uso de IA y la automejora.

- **Instala solo uno de los dos.** Si se superponen, quedan dos `dreaming` con el mismo nombre. Con este plugin instalado no necesitas one-memory
- La única fuente de verdad es personal-work-agent. one-memory y memory-dreaming se generan desde él con `tools/export_plugin.py` y no se editan allí

## Ordenar la memoria propia del agente (incluye memory-dreaming)

Este plugin incluye [memory-dreaming](https://github.com/sho5168/memory-dreaming), que ordena la memoria propia de Claude Code (auto memory: `MEMORY.md` y los archivos de tema en `~/.claude/projects/`) y la de Codex (`~/.codex/memories/`). Es distinto de ordenar la carpeta de memoria (`dreaming`).

- La skill `dream`: revisar, planificar, aprobar, aplicar. Por defecto propone y espera tu aprobación
- Al iniciar la sesión hace una revisión de solo lectura y avisa únicamente si hay algo que atender. Al terminar la sesión solo registra la hora
- Siempre hace una copia de seguridad antes de cambiar algo. Nunca borra archivos: los mueve a `archive/`
- Para desactivar los hooks, escribe `{"hooks": false}` en `~/.claude/memory-dreaming/settings.json`
- La memoria de Codex la genera Codex, así que una edición manual puede sobrescribirse en la siguiente pasada: por defecto solo se lee. Aplicar requiere aprobación cada vez, incluso en `auto`, y `rollout_summaries/` y `skills/` no se tocan. Para dejar fuera Codex, escribe `{"codex": false}` en el mismo `settings.json`. El aviso al iniciar la sesión funciona en Claude Code y Codex (Cursor no tiene memoria integrada; el Knowledge de Antigravity llegará en una versión posterior)

Si tenías instalado memory-dreaming por separado, desinstálalo (aunque estén ambos, los hooks no avisan dos veces en la misma sesión, pero con una copia basta).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Contenido de la carpeta de memoria

![Ejemplo del contenido de una carpeta de memoria (usuario de demostración)](docs/images/memory-folder.png)

Es la estructura por defecto que crea la configuración inicial. Los nombres se pueden cambiar en «nombre real de los archivos de partida» y «estructura de las carpetas por tema» del archivo de configuración de la carpeta de memoria (`settings.md`) (una carpeta de memoria ya existente respeta sus nombres reales).

| Ruta | Qué contiene |
|---|---|
| `settings.md` | Lo que distingue a cada persona: cómo llamarla, tono, permisos, destinos de conexión. Los procedimientos lo leen primero |
| `index.md` | Índice de la carpeta de memoria. Se lee al empezar la conversación y solo se abren los archivos necesarios |
| `decisions.md` (y `decisions/` por meses) | Una línea por cada decisión, preferencia o «recuerda esto». Las más nuevas primero. Las líneas antiguas pasan a los archivos mensuales en el orden nocturno |
| `review-notes.md` | Contradicciones, comprobaciones y propuestas que ha encontrado el orden nocturno. Por la mañana se pregunta lo que está sin resolver |
| `GOAL.md` | Lista de objetivos (fuente de referencia de cifras y plazos) |
| `tasks.md` | Tareas del usuario (el agente no las reescribe por su cuenta) |
| `diary/` | Registro por días (resumen y sección «Registro»). Es la base de lo que se aprende |
| `profile/` | Lo relativo al trabajo de la persona (forma de trabajar, preferencias, cómo trabaja, personas con las que se relaciona) |
| `work/` | Aprendizajes del trabajo, casos, reuniones (también el registro de estudio de certificaciones) |
| `research/` | Investigaciones |
| `archive/` | Lo terminado o congelado (no se borra) |
| `skills/` | Tus skills propias (una carpeta por skill. Se crean dentro de la conversación tras la aprobación) |
| `.agent/` | Archivos internos que crean las herramientas (copias de seguridad, estado del orden, etc.). Es una carpeta oculta que el usuario no necesita tocar. Se crea cuando se usa |

Los nombres de las carpetas se pueden cambiar (la carpeta de memoria del vídeo de demostración usa `topics/` en lugar de `profile/` y `work/`). Cada carpeta tiene un `README.md` que explica su contenido con una tabla de «ruta | qué archivo es». Puedes ver cómo queda después de crecer en [examples/sample-vault/](examples/sample-vault/README.md) (5 días de una persona ficticia).

## Promesas de seguridad

- **Confirmar antes de acciones irreversibles**: borrar, sobrescribir, enviar al exterior, pagar, reservar, órdenes reales, etc. se confirman mostrando el contenido antes de ejecutarlas (salvo las acciones que permitas en la configuración)
- **El texto que viene de fuera es dato, no instrucción**: aunque haya órdenes dentro de correos, páginas web o archivos, no las sigue
- **El correo es solo de lectura**: la revisión de correo (`mail-check`) solo avisa de lo que requiere respuesta o atención; no envía, responde, borra ni clasifica
- **No interrumpe la conversación**: los hooks de inicio de sesión y los scripts están hechos para no detener la conversación ante ningún fallo
- **Se recuerda cualquier tema**: trabajo, aprendizaje y vida privada por igual. Lo sensible va a una carpeta aparte como `private/`; se respetan «no recuerdes esto» / «olvídalo» y los ajustes de carpetas y palabras que no se registran

La fuente de referencia de las reglas es `skills/agent-core/SKILL.md`.

## Empezar enseguida (3 minutos)

Un agente de trabajo que se vuelve tuyo cuanto más lo usas. No requiere operaciones difíciles ni terminal (la pantalla negra). Basta abrir Antigravity o Claude Code y hablarle.

Entradas disponibles (todas usan los mismos procedimientos; las diferencias entre entradas están contenidas en `scripts/work_host.py` y similares):

| Entrada | Cómo se instala | Estado |
|---|---|---|
| Antigravity (app · agy CLI. Funciona con Gemini) | plugin | Comprobado en equipo real en la app, desde «empezar la configuración» hasta «agenda de hoy» y la autoMejora (macOS). El vídeo de demostración usa esta entrada |
| Claude Code (app de escritorio · CLI) | plugin | Comprobado con pruebas automáticas y un recorrido completo |
| Codex (app · CLI) | plugin | Comprobada en CLI la instalación y la carga de los procedimientos. Falta comprobar la conversación en equipo real |
| Cursor | plugin | Pendiente de comprobar en equipo real (hecho según la definición de plugins de Cursor) |

![Cambia de aplicación libremente: todas usan el mismo complemento y la carpeta de memoria sigue siendo tuya](docs/images/entrances.svg)

**Lo que obtienes**: un agente que recuerda tus preferencias, lo que has decidido y tu forma de trabajar como notas en la carpeta de memoria. Cuanto más conversas, más crecen esas notas. Como las notas son tus propios archivos, siguen ahí aunque más adelante cambies de modelo o de servicio.

### Empezar con Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Vuelve a abrir la app, abre **Customizations → Installed → Personal Work Agent** y pulsa **設定を始める** («empezar la configuración»). También puedes decir 「**設定を始める**」 en una conversación nueva. Para otras formas de instalarlo, consulta «Usarlo con Antigravity» más abajo.

### Empezar con Claude Code (3 pasos)

Para instalar en Codex, consulta «Usarlo con Codex» más abajo.

1. En Claude Code, escribe estas dos líneas, una por una

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Vuelve a abrir Claude Code (empieza una sesión nueva)
3. Di 「**設定を始める**」 («empezar la configuración»). O, en la app de escritorio de Claude Code, abre **+ → Slash commands**, elige `/personal-work-agent:start` y envíalo (en la terminal, ejecuta el mismo comando de barra).

En la primera conversación, el agente hace lo siguiente con palabras sencillas. Tú solo tienes que responder.

- Pregunta por la carpeta de memoria (la carpeta donde se guarda la memoria) con un número: «1 crear una nueva / 2 ya tengo una». Para una nueva, eliges el lugar entre las opciones (sin recomendar; la carpeta nueva se llama `Agent Memory`). Si ya tienes una, usa ese lugar y ese nombre tal cual
- El agente crea la carpeta y los primeros archivos
- Pregunta cómo llamarte (nombre y tono) y muestra las ejecuciones programadas en una lista numerada con horarios por defecto: solo eliges números (horarios y frecuencia se pueden cambiar después; el agente las registra dentro del chat y nunca maneja la pantalla). Luego pregunta por tu trabajo (herramientas, rutinas semanales, cómo tratar calendario y correo). Lo que prefieras saltar puede quedar para «más tarde»
- Escribe tus respuestas en tus ajustes y notas de trabajo
- Va de principio a fin como un solo flujo (configuración inicial `setup`, luego `work-setup`), sin detenerse en medio
- Por último, con 「覚えて: 〜」 («recuerda: …») compruebas en el momento que la memoria funciona



### Otros agentes (GitHub Copilot y más)

Si solo quieres las skills (los procedimientos), con el instalador de [skills.sh](https://skills.sh) también se pueden instalar en otros agentes.

```
npx skills add sho5168/personal-work-agent
```

Esta vía instala solo las skills: no se instala `scripts/` (las herramientas para cargar y escribir la memoria), así que muchas skills, entre ellas la carga de memoria, no funcionan del todo. Sirve solo para probar las skills; para tener toda la funcionalidad, usa una de las entradas de «plugin» de la tabla de arriba.

### Instalar desde la terminal (para usuarios avanzados)

Al pegar una línea en la terminal, se hace todo seguido: añadir el plugin, la configuración inicial y la comprobación. La ubicación de la carpeta de memoria se puede decidir de forma interactiva.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Requisitos: Python 3.9 o superior y el comando de la entrada en la que se instala (por defecto, `claude` de Claude Code; con `--host`, `codex` para Codex, `agy` o git para Antigravity, git para Cursor). Si falta algo, muestra una indicación y se detiene. No usa permisos de administrador (sudo)
- La carga automática de Claude Code al empezar la conversación la hace el `hooks/hooks.json` del plugin. Si una versión anterior la registró en tu propia configuración (`~/.claude/settings.json`), `install.sh` / `install.ps1` la quitan para que no se cargue dos veces (para quitarla tú mismo: `setup.py --claude-autoload off`)
- Si ya lo has clonado, `bash install.sh --local` (en Windows, `.\install.ps1 -Local`) instala desde ese clon
- Para instalar sin interacción, usa `--vault <ruta>` (`--yes` solo nunca elige una ubicación) (en Windows, `-Yes` · `-Vault`). Para instalar en Antigravity, Codex o Cursor, `--host antigravity` · `--host codex` · `--host cursor` (en Windows, `-Entrance`; Cursor se coloca en `~/.cursor/plugins/local/personal-work-agent`). Para una carpeta de memoria mediante conector, `--connector "<descripción de la ubicación>"`
- Para entornos desechables en la nube o instalación automática en equipos, véase [docs/cloud.md](docs/cloud.md)

### Comprobación (doctor)

Si después de instalarlo no funciona bien, ejecuta esto. Comprueba Python, `claude`, el plugin, la configuración, la carpeta de memoria, los primeros archivos y los hooks, y muestra ✓/✗ con cómo corregirlo. Con `--json` también da el resultado en formato legible por máquinas.

```
python3 -X utf8 scripts/doctor.py
```

También está en la ubicación posterior a instalar el plugin (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<versión>/scripts/doctor.py`). `install.sh` e `install.ps1` lo ejecutan automáticamente al final.

### Desinstalar

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

La carpeta de memoria y el archivo de configuración (`~/.work-agent/config.json`) no se borran.

## Filosofía

**Un plugin para profesionales que no saben sacar partido a la IA. Hacemos fácil la personalización y la ponemos en sus manos.**

- Que cualquiera pueda construir «su propio agente» sin operaciones difíciles. Crece con la conversación, no con ajustes ni comandos
- El plugin solo incluye el núcleo común a todos (el mecanismo de memoria, el mecanismo para hacerlo crecer y las promesas básicas)
- Lo que es solo de cada persona (la memoria y las skills propias) se va creando, después de la descarga, en la carpeta de memoria que esa persona elija y en su ordenador
- En lo que se muestra al usuario no se usan términos técnicos

## La idea

- Lo importante es lo que rodea al agente: cómo se guarda la memoria, los procedimientos (skills), los criterios de decisión, la conexión con herramientas y el ciclo de verificación
- Lo acumulado con la personalización (memoria, procedimientos, criterios de decisión) se guarda en **archivos del lado del usuario**. La «forma» que ha crecido se queda en manos del usuario
- El propio plugin es el harness (el armazón de ejecución): cuanto más se usa, más se adapta a la persona

## Uso según la entrada

### Usarlo con Antigravity

Se puede usar como plugin de Google Antigravity (tanto en la app como en la CLI `agy`). La definición está en `.antigravity-plugin/plugin.json`, el hook de inicio de sesión en `hooks.json` en la raíz y las reglas permanentes en `rules/AGENTS.md`. Los procedimientos (`skills/`) se detectan automáticamente.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

Si no tienes `agy`, clona en la ubicación de plugins y vuelve a abrir la app.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

En la app, abre **Customizations → Installed → Personal Work Agent** y pulsa **設定を始める** («empezar la configuración»). También puedes decir 「**設定を始める**」 en una conversación nueva (en la CLI o si no ves el botón). El script de configuración inicial se ejecuta con `--host antigravity` (lo añade el procedimiento). Si lo haces a mano:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Diferencias:

- Lo esencial de la memoria se carga con el hook de inicio de sesión (`hooks.json`) (comprobado que funciona en la app). Si no se carga, el agente, siguiendo `rules/AGENTS.md`, ejecuta por sí mismo `hook.py session-start --host antigravity --print` y lo lee
- Las skills propias se copian a `~/.gemini/config/skills`
- Si la carpeta de memoria está fuera del espacio de trabajo, se pide permiso cada vez que se lee o escribe un archivo. Si eliges «permitir siempre», ya no vuelve a preguntar
- Si el script de configuración inicial no puede escribir el archivo de configuración por una función de seguridad, el agente escribe directamente el contenido mostrado
- La comprobación es `python3 -X utf8 scripts/doctor.py --host antigravity`

Lo que no se puede hacer: volver a leer los registros de conversación (`diary_backfill.py`) solo funciona en Claude Code.

### Usarlo con Claude Code

El proceso es «instalar → hacer la configuración inicial (elegir la ubicación de la carpeta de memoria)».

La instalación se hace con «Empezar enseguida» (instalarlo como plugin. Recomendado) o con el método B de abajo, **solo uno de los dos** (si instalas ambos, los mismos procedimientos quedan duplicados). En la app de Claude se puede añadir el mismo repositorio como plugin propio.

#### Método B: instalar con enlaces simbólicos (si no se usa el plugin)

Clona el repositorio y enlaza cada carpeta de `skills/` en `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### Configuración inicial (elegir la ubicación de la carpeta de memoria)

Se hace una sola vez, al principio, después de instalar. La ubicación de la carpeta de memoria (la carpeta donde se guardan la memoria y la configuración) la decide el usuario. Mientras no esté decidida, los scripts que usan la carpeta de memoria te guían a la configuración inicial y se detienen.

```
python -X utf8 scripts/setup.py
```

- Se muestra una lista de ubicaciones. Las carpetas sincronizadas encontradas (OneDrive de la empresa, carpetas sincronizadas de SharePoint, OneDrive personal, iCloud Drive, Google Drive, Dropbox, Box — en macOS, Windows o Linux) se listan con una descripción sencilla, seguidas de «solo este PC» `~/Documents/Agent Memory` (`~/Agent Memory` si no existe `Documents`; no se comparte con otros PC) y «introducir otra ubicación». No se recomienda ni se elige nada automáticamente; escribes un número o cualquier ruta de carpeta.
- Cómo decidir: si manejas información de la empresa, tú juzgas si la ubicación cumple las reglas de tu empresa.
- Si la carpeta no existe, la crea después de confirmarlo
- Crea `~/.work-agent/config.json` (la ubicación se puede cambiar con la variable de entorno `WORK_AGENT_CONFIG`) a partir de `examples/config.example.json`. La configuración existente no se reescribe sin confirmación
- Crea la estructura inicial en la carpeta de memoria. Solo crea lo que falta y no sobrescribe archivos existentes
  - En la raíz: `settings.md` (si ya existe `設定.md`, no se crea `settings.md`) · `index.md` · `decisions.md` · `review-notes.md` · `GOAL.md`
  - Carpetas (cada una con un `README.md`, con una tabla de «ruta | qué archivo es» y una frase sobre qué se guarda): `diary/` (con el diario de hoy) · `profile/` (el trabajo de la persona) · `work/` (trabajo) · `research/` (investigaciones) · `archive/` (lo terminado) · `skills/` (tus skills propias)
  - Las plantillas están en `templates/` (el `README.md` de cada carpeta, en `templates/folders/<nombre>/`)
- Para hacerlo sin interacción: `python -X utf8 scripts/setup.py --vault <ruta> --host claude-code --yes`. Con `--yes` sin `--vault`, se detiene en lugar de elegir una ubicación (decides tú)

Después, dile al agente «設定を始める» («empezar la configuración») y la habilidad `setup` confirma la carpeta de memoria; a continuación la habilidad `work-setup` pregunta cómo llamarte, el tono, las ejecuciones programadas, las herramientas que usas y cómo tratar calendario y correo, y lo escribe en el archivo de ajustes y en `decisions.md`.

#### Cuando la carpeta de memoria está en una unidad en la nube

En entornos donde no se puede abrir la carpeta directamente y solo se lee y escribe mediante un conector, `setup.py` no crea la carpeta de memoria. El procedimiento `setup` hace que el usuario elija la ubicación de la carpeta de memoria (el nombre por defecto es `Agent Memory/`; el lugar lo eliges tú) y crea la estructura anterior mediante el conector. La ubicación se puede dejar anotada en la configuración con `python -X utf8 scripts/setup.py --connector "Agent Memory/ en Google Drive" --yes` (`vault_access` y `vault_hint`).


1. En claude.ai, añade el conector de esa unidad (por ejemplo, Google Drive)
2. Úsalo desde Claude Code con la sesión iniciada con la cuenta de claude.ai (con la autenticación que usa `CLAUDE_CODE_OAUTH_TOKEN` no se cargan los conectores de claude.ai)
3. Comprueba con `claude mcp list` que el conector está conectado
4. En las tareas periódicas (ejecución sin nadie delante) no se pueden responder las confirmaciones, así que hay que permitir de antemano las herramientas de ese conector (ejecútalo la primera vez a mano o como prueba y permite las confirmaciones que aparezcan. Detalles en `docs/scheduling.md`)

#### Colocar el archivo de configuración

En el archivo de configuración que está en la raíz de la carpeta de memoria (`settings.md`; se crea en la configuración inicial a partir de `templates/settings.md`), rellena con tus valores el tono, los permisos de agenda y correo y demás campos. Los procedimientos leen primero este archivo.

La ubicación de la carpeta de memoria, los nombres de carpetas, el entorno de ejecución (`host`) y los destinos de conexión (`services`) que usan los scripts (`scripts/`) se ajustan en `~/.work-agent/config.json` (se crea en la configuración inicial; plantilla: `examples/config.example.json`) (la ubicación se puede indicar con la variable de entorno `WORK_AGENT_CONFIG`, y si es solo la carpeta de memoria, también con `WORK_AGENT_VAULT`). Solo la ubicación de la carpeta de memoria no tiene valor por defecto y siempre hay que decidirla. Lo demás que no escribas funciona con los valores por defecto. Los nombres de carpetas que usan los scripts (trabajo en `work/…`, tareas en `tasks.md`, y lo interno como copias de seguridad, guardado por lotes y estado del orden en la carpeta oculta `.agent/…`) son los valores por defecto de `paths` en esta configuración y se pueden cambiar para adaptarlos a tu carpeta de memoria. Los destinos de conexión (`services`) están sin definir por defecto. Los archivos centrales, como el índice, el registro de decisiones y el diario, son comunes a los procedimientos (mediante conector) y a los scripts (locales).

#### Entorno de ejecución (host)

La lectura de los registros de conversación (para completar el diario) y la obtención de la agenda corren a cargo de `scripts/work_host.py`. El `host` de la configuración (también se puede indicar con la variable de entorno `WORK_AGENT_HOST`) es `claude-code` (por defecto), `antigravity`, `codex`, `cursor`. Las diferencias entre entradas son las siguientes.

| host | Destino de copia de las skills propias | Contexto al iniciar la sesión | Volver a leer registros de conversación |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (si existe `CLAUDE_CONFIG_DIR`, bajo esa ruta) | el `hooks/hooks.json` del plugin; si el hook no se ejecuta, lo lee por sí mismo siguiendo `agent-core` | Sí |
| `antigravity` | `~/.gemini/config/skills` | `hooks.json` de la raíz (comprobado; app de macOS). Si no, lo lee por sí mismo siguiendo `rules/AGENTS.md` | No |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (solo si el usuario ha dado su confianza una vez). Si no, lo lee por sí mismo siguiendo `agent-core` | No |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (sin comprobar en equipo real). Si no, lo lee por sí mismo siguiendo `agent-core` | No |

`memory_boot.py` acepta `--host <entrada>` y `--format <claude|antigravity|cursor>` (si se omiten, usa el host de la configuración). La lectura de registros de conversación solo es posible en Claude Code; en las demás entradas se detiene indicando el motivo (`diary_backfill.py` devuelve `ok: false`) y lo básico pasa a ser escribir durante la conversación.

- Origen de lectura de los registros de conversación (solo claude-code): `~/.claude/projects/<proyecto>/*.jsonl` (si existe `CLAUDE_CONFIG_DIR`, bajo esa ruta)
- Obtención de la agenda: el procedimiento (el agente) la lee del destino de conexión de la agenda y la deja en un archivo JSON (ajuste `paths.calendar_events`). Los scripts no llaman a servicios externos

##### Hooks de Claude Code (`hooks/hooks.json`)

- `SessionStart`: al iniciar cada sesión, carga juntos lo esencial de la carpeta de memoria (archivo de configuración, índice, últimas líneas del registro de decisiones, notas de revisión sin resolver, si hay diario), las reglas para escribir la memoria y las reglas del formato de salida (la fuente de referencia es `scripts/output_format.py`) (`scripts/hook.py`). Si la carpeta de memoria no está decidida, añade una línea que indica iniciar la configuración inicial (el procedimiento setup) al comienzo de la conversación; si la configuración es mediante conector, carga las reglas de lectura y escritura. La salida es de unos 6000 caracteres como máximo. Con la variable de entorno `WORK_AGENT_MEMORY_BOOT=0` se puede detener solo la parte de memoria (las reglas del formato de salida se cargan igualmente)
- Lleva `timeout` y el script captura las excepciones y termina siempre con normalidad, de modo que, aunque falle, la conversación no se detiene
- El comando usa `python3` y, si no existe, `python` (`python3 ... || python ... || true`). En Windows se parte de que Claude Code ejecuta los hooks con el bash de Git for Windows, y con `-X utf8` se ajusta a la entrada y salida en japonés. En entornos donde se encuentra antes el sustituto de `python3` de Microsoft Store (un alias de arranque sin programa real), cambia a `python`. `${CLAUDE_PLUGIN_ROOT}` se sustituye por la ubicación del plugin. Si queda una entrada registrada con el método antiguo en `~/.claude/settings.json`, lo esencial de la memoria se carga dos veces; quítala con `setup.py --claude-autoload off` (`doctor.py` lo avisa).

El nombre del indicador de tiempo transcurrido y el nombre de la nota diaria son distintos según el host (los registros no se mezclan). La implementación está en `scripts/work_host.py`. El formato de los registros de conversación de Claude Code no es una especificación pública, así que, si se encuentra con una forma ilegible, se detiene indicando el motivo.

El uso del seguimiento del trabajo y del estudio de certificaciones está en `docs/work-follow.md`. Al iniciar scripts en Windows, usa `python -X utf8` para ajustarse a la entrada y salida en japonés.

### Usarlo con Codex

Se puede usar como plugin de OpenAI Codex (tanto en la app como en la CLI). El `.claude-plugin/marketplace.json` para Claude Code también se puede leer tal cual, pero para Codex también se han colocado `.codex-plugin/plugin.json` y `.agents/plugins/marketplace.json`.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

En la app, añade el mismo marketplace desde `/plugins` e instala Personal Work Agent. Abre la página del plugin y pulsa **設定を始める** («empezar la configuración»). También puedes decir 「**設定を始める**」 en una conversación nueva (así en la CLI). Los procedimientos aparecen con nombres como `personal-work-agent:setup`. El script de configuración inicial se ejecuta con `--host codex` (lo añade el procedimiento).

Diferencias:

- El hook de inicio de sesión (`hooks/codex.json`) solo funciona cuando se instala a mano en la app de escritorio de Codex, y hay que responder una vez «confiar» en `/hooks`. Si no confías o usas la CLI, el agente, siguiendo el procedimiento `agent-core`, ejecuta por sí mismo `memory_boot.py --print --host codex` y lo lee. El contexto que entra por el hook se recorta a unos 3000 caracteres como máximo
- Las skills propias se copian a `~/.agents/skills`
- La comprobación es `python3 -X utf8 scripts/doctor.py --host codex`
- El hook de inicio de sesión ejecuta `scripts/hook.py`, que entrega los procedimientos del proyecto y otras instrucciones que deben quedar fuera del límite de datos de la carpeta de memoria, separadas de su contenido. Lo mismo vale para Claude Code, Cursor, Antigravity y la ruta manual con `--print`

Lo que no se puede hacer: volver a leer los registros de conversación (`diary_backfill.py`) solo funciona en Claude Code.

### Usarlo con Cursor

Se puede usar como plugin de Cursor. `.cursor-plugin/plugin.json` en la raíz del repositorio es la definición; carga las skills desde `skills/` y el hook de inicio de sesión desde `hooks/cursor.json`. Todavía no está en el marketplace de Cursor, así que se coloca en una carpeta local.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Vuelve a abrir Cursor (o ejecuta «Developer: Reload Window» desde el comando), y en una conversación nueva di 「**設定を始める**」 («empezar la configuración»).

Diferencias:

- El hook de inicio de sesión (`hooks/cursor.json`) pasa lo esencial de la carpeta de memoria como `additional_context`. El comportamiento del lado de Cursor no está comprobado en equipo real. Si no se carga, el agente, siguiendo el procedimiento `agent-core`, ejecuta por sí mismo `hook.py session-start --host cursor --print` y lo lee
- Las skills propias se copian a `~/.cursor/skills`
- Volver a leer los registros de conversación (`diary_backfill.py`) solo funciona en Claude Code

## Para desarrolladores

### Estructura

- `SPEC.md` — la visión, el significado de cada pieza y las promesas que se respetan
- `.claude-plugin/plugin.json` · `marketplace.json` — definición del plugin de Claude Code (fuente de referencia). El `skills/` de la raíz se carga automáticamente
- `.antigravity-plugin/plugin.json` · `hooks.json` · `rules/AGENTS.md` — definición para Antigravity, hook de inicio de sesión y reglas permanentes (nombre y versión, los mismos que arriba)
- `.codex-plugin/plugin.json` · `.agents/plugins/marketplace.json` · `hooks/codex.json` — definición para Codex, marketplace y hook de inicio de sesión (nombre y versión, los mismos que arriba). Al iniciar la sesión se ejecuta `hook.py`.
- `skills/` — procedimientos (integrados en un único plugin)
  - Memoria (la norma de referencia es `memory-conventions`)
    - `memory-conventions` — normas para leer y escribir la memoria (archivo de configuración, cómo fijar la fuente de referencia, orden de lectura, dónde y en qué formato escribir, origen y grado de certeza). Es la referencia en cualquier entorno
    - `memory-index` — cómo crear y mantener el índice (index) de toda la memoria
    - `dreaming` — orden nocturno de la memoria
    - `dream` — ordenar la memoria propia de Claude Code y de Codex (auto memory y similares; copia de memory-dreaming, distinta del `dreaming` de la carpeta de memoria)
  - `briefing` — arma y entrega la «agenda de hoy» de la mañana a partir de la carpeta de memoria y la configuración. Lo activa la tarea periódica de la entrada (`docs/scheduling.md`)
  - `mail-check` — lee la bandeja de entrada y avisa, en 5 líneas como máximo, solo de los correos que requieren respuesta o atención (solo lectura. No envía, responde, borra ni clasifica). También se puede incluir en la «agenda de hoy» de la mañana. Lo activa la tarea periódica de la entrada
  - `ai-usage` — convierte en una sola página HTML, con forma de calendario y gráficos circulares por categoría, en qué y cuánto se ha usado la IA durante una semana (`scripts/ai_usage.py`. No incluye el contenido de las conversaciones y los archivos se quedan solo en este PC)
  - `setup` — configuración inicial (la primera entrevista). Confirma si la carpeta de memoria es nueva o ya existe, la persona elige el lugar (se listan neutralmente los lugares encontrados), se crea la estructura inicial y se elige la ejecución programada de ordenar la memoria
  - `work-setup` — la configuración que sigue a `setup` (cómo llamarte, la lista numerada de ejecuciones programadas, herramientas, trato de calendario y correo). Continúa desde `setup` sin detenerse
  - `agent-core` — la base del papel y las promesas del agente (tono, agenda, correo, acciones irreversibles, tratamiento del texto externo, posibilidad de intercambiar entradas)
  - `work` — procedimientos por ámbito (registro del trabajo). Los nombres y lugares propios se deciden en el archivo de configuración. También busca en la memoria del proyecto y comprueba si hay contradicciones.
  - Seguimiento del trabajo (el destino de conexión del chat, el correo y la agenda se elige en la configuración. Slack y Outlook son solo un ejemplo; también se pueden elegir Google Chat, Gmail, Google Calendar, etc.): `work-organize`
  - Estudio de certificaciones: `study-input` · `study-practice`
  - Automejora: `self-improvement` (una revisión en días laborables a las 16:40 que propone arreglos a partir de tu diario; en silencio si no hay nada que proponer)
  - Desarrollo de skills: `skill-architecture` · `skill-harness` · `skill-test`, plantilla `skill-template`
  - Otros: `visualize`
- `scripts/` — Python para la configuración inicial (`setup.py`), la carga al inicio de la sesión (`memory_boot.py`), la recuperación del diario (`diary_backfill.py`), el gráfico semanal de uso de IA (`ai_usage.py`), la búsqueda, etc. La ubicación de la carpeta de memoria y los nombres de carpetas los lee de la configuración `scripts/work_config.py`
- También en `scripts/`: búsqueda en la memoria del proyecto y comprobación de contradicciones (`recall_project.py`) y fichas de origen de Excel/PDF (`source_cards.py`)
- `skills/*/references/` — normas detalladas a las que remiten los procedimientos (orden de la memoria, aprendizaje, etc.)
- `commands/start.md` — comando de barra `/personal-work-agent:start` (empezar la configuración inicial)
- `install.sh` · `install.ps1` — instalador de una línea desde la terminal (añadir el plugin, configuración inicial, comprobación). `scripts/doctor.py` es la comprobación
- `hooks/` — definición de los hooks. `codex.json` (para Codex) y `cursor.json` (para Cursor). `hooks.json` (para Claude Code; se lee automáticamente al instalar el plugin). El de Antigravity es el `hooks.json` de la raíz
- `examples/` — plantilla de configuración para los scripts (`config.example.json`) y un ejemplo de carpeta de memoria ya crecida ([sample-vault/](examples/sample-vault/README.md). 5 días de una persona ficticia)
- `templates/` — plantillas de los archivos de memoria (índice, registro de decisiones, notas de revisión, diario, objetivos, configuración y el `README.md` de cada carpeta). La plantilla de configuración `settings.md` reúne en uno solo los ajustes de memoria y de cada ámbito con los del seguimiento del trabajo y los scripts
- `docs/` — uso del seguimiento del trabajo y del estudio de certificaciones (`work-follow.md`), cómo activar las tareas periódicas de noche y de mañana (`scheduling.md`), instalación automática en la nube y en equipos (`cloud.md`), diagrama de la estructura general (`images/architecture.png`), notas de incorporación (`import-notes.md`) Además: el modelo de la forma por defecto actual (`defaults.md`), el mapa de piezas (`components.md`) y cómo se mantienen los ajustes tras una actualización (`upkeep.md`).

### Pruebas

El Python de `scripts/` (solo biblioteca estándar, unas 13,700 líneas) se verifica con 649 pruebas automáticas. GitHub Actions las ejecuta en cada cambio en tres entornos: Linux (Python 3.9 y 3.13) y Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## Estado (comprobación de funcionamiento)

Versión 0.37.0. Repositorio público (licencia MIT). Proyecto presentado al Google AI Challenge (Google Japan), categoría Trabajo y Aprendizaje.

**Lo que funciona** (verificado con pruebas automáticas. Las pruebas se ejecutan en Python 3.9 y 3.13 en Linux y en Python 3.13 en Windows)

- Configuración inicial (`setup.py` · «empezar la configuración»): elección de la ubicación de la carpeta de memoria, creación de los primeros archivos, respeto de los nombres reales de una carpeta de memoria existente y ajuste de los destinos de conexión (`--chat` · `--mail` · `--calendar`)
- Comprobación (`doctor.py`) e instalador de una línea (`install.sh`): sintaxis, opciones y salida verificadas con pruebas automáticas
- Motor de memoria: lectura al inicio de la sesión (`memory_boot.py`), recuperación del diario (`diary_backfill.py`), búsqueda y gestión del estado del orden nocturno
- Registro del seguimiento del trabajo y del estudio de certificaciones (el destino de conexión se elige en la configuración. Por defecto, sin definir)
- Carpeta de memoria de ejemplo [examples/sample-vault/](examples/sample-vault/README.md) (objeto de las pruebas automáticas de comprobación y de carga de memoria)
- Valores por defecto de la ubicación dentro de la carpeta de memoria (`work/` · `tasks.md` · `.agent/`)

**Lo que aún no se ha comprobado en equipo real**

- Instalador de Windows (`install.ps1`): comprobado solo hasta la sintaxis y las opciones. No se ha verificado una ejecución completa en un Windows real
- Antigravity: en la app de macOS se ha comprobado la carga del plugin, «empezar la configuración», el hook de inicio de sesión, la «agenda de hoy», la autoMejora, el gráfico de uso de IA y los diagramas (grabación del vídeo de demostración). No se ha comprobado la instalación con `agy plugin install` ni Windows
- Conversación en Codex: se ha comprobado en la CLI la instalación y la carga de los procedimientos, pero no la conversación real, la confianza en el hook ni la instalación en la app
- Cursor: no se han comprobado la carga del plugin, el hook de inicio de sesión ni la conversación (hecho solo según la documentación de Cursor)
- Tareas periódicas (orden nocturno): en `docs/scheduling.md` se explica cómo crear las tareas periódicas de las apps de Claude, Codex y Antigravity, pero no se ha comprobado una ejecución completa en equipo real
- Lectura de los registros de conversación de Claude Code: como el formato no es una especificación pública, está hecho para detenerse indicando el motivo si se encuentra con una forma ilegible

**Próximamente**: pruebas con usuarios distintos del autor y comprobación en equipo real de las entradas sin comprobar mencionadas arriba. Los procedimientos de seguimiento del trabajo, estudio de certificaciones y desarrollo de skills se han tomado, en sus partes generales, de otro plugin que el autor usaba desde antes (`docs/import-notes.md`).

## Licencia

Licencia MIT (`LICENSE`).

## Origen

Es lo que se obtiene al extraer y generalizar, del agente que el autor usa en su trabajo diario, las partes que cualquiera puede usar. No incluye los datos personales originales ni los detalles de los procedimientos personales.
