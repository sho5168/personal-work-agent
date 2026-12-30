<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Icono de Personal Work Agent" width="128" height="128">

# Personal Work Agent

**Un plugin para que los profesionales aprovechen la IA en su trabajo.**

Instálalo y di «iniciar la configuración». Aprende cómo trabajas, crece contigo y te permite delegar el trabajo importante sin errores.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Empezar</b></a> · <a href="#features"><b>Funciones</b></a> · <a href="#how-it-works"><b>Cómo funciona</b></a> · <a href="#faq"><b>Preguntas frecuentes</b></a> · <a href="docs/details.es.md"><b>Documentación</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent: presentación en 30 segundos](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Sitio web / página de presentación](https://pwa-lp.pages.dev/)

</div>

<br>

- Pensado para profesionales cuya empresa ofrece una aplicación de IA (ChatGPT, Claude, etc.). No hace falta ser desarrollador
- Instálalo y di «iniciar la configuración». Sin comandos ni archivos de configuración
- Funciona con Codex (ChatGPT), Claude Code y Antigravity (Cursor: pendiente de comprobar en un dispositivo real)

<a id="features"></a>

## Cuatro pilares que ayudan en tu trabajo

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Ejecuciones programadas

El plan de la mañana, el repaso de la memoria y el informe semanal llegan solos a la hora fijada. En las apps con tareas programadas en la nube, funcionan aunque el PC esté cerrado.

</td>
<td width="50%" valign="top">

### 📚 Apoyo al aprendizaje

registra el estudio y la práctica para certificaciones, para retomarlos donde los dejaste

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Desarrollo de skills

si pides lo mismo una y otra vez, propone un procedimiento (skill); una vez aprobado, lo crea y lo prueba, y solo usa los que pasan

</td>
<td width="50%" valign="top">

### 🧠 Memoria

recuerda decisiones, preferencias y tu forma de trabajar en tu propia carpeta, para que no tengas que explicarte cada vez. En Claude Code y Codex en un ordenador, al final de cada respuesta también revisa si quedó sin guardar algo que no pediste recordar. Antes de proponer algo, lee tus objetivos y los criterios de decisión que hayas aprobado

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Trabajo complejo, dividido en habilidades por función: mantener la calidad

Lo que una sola habilidad puede resolver se queda en una. El trabajo complejo se divide en habilidades por función, como reunir, calcular, redactar y comprobar, que se usan en orden hasta terminarlo. Así se evita que la calidad baje por meterlo todo en una sola habilidad. Solo tienes que pedírselo a una habilidad de entrada.

</td>
</tr>
</table>

![Antes y después: la IA común olvida cada chat; este agente recuerda y crece](docs/images/before-after.svg)

<a id="quick-start"></a>

## Empezar enseguida (3 minutos)

Un agente de trabajo que se vuelve tuyo cuanto más lo usas. No requiere operaciones difíciles ni terminal (la pantalla negra). Basta abrir Antigravity o Claude Code y hablarle.

**¿Qué entrada debo usar?** Todas usan las mismas habilidades; las diferencias entre entradas están contenidas en `scripts/work_host.py` y en unos pocos archivos de manifiesto.

| Entrada | Cómo se instala | Estado |
|---|---|---|
| Antigravity (app · agy CLI. Funciona con Gemini) | plugin | Comprobado en equipo real en la app, desde «empezar la configuración» hasta «agenda de hoy» (macOS). El vídeo de demostración usa esta entrada |
| Claude Code (app de escritorio · CLI) | plugin | Comprobado con pruebas automáticas y un recorrido completo |
| Codex (app · CLI) | plugin | Comprobada en CLI la instalación y la carga de los procedimientos. Falta comprobar la conversación en equipo real |
| Cursor | plugin | Pendiente de comprobar en equipo real (hecho según la definición de plugins de Cursor) |

![Cambia de aplicación libremente: todas usan el mismo complemento y la carpeta de memoria sigue siendo tuya](docs/images/entrances.svg)

**Lo que obtienes**: un agente que recuerda tus preferencias, lo que has decidido y tu forma de trabajar como notas en la carpeta de memoria. Cuanto más conversas, más crecen esas notas. Como las notas son tus propios archivos, siguen ahí aunque más adelante cambies de modelo o de servicio.

### Empezar con Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Vuelve a abrir la app, abre **Customizations → Installed → Personal Work Agent** y pulsa la sugerencia propuesta. También puedes decir «**iniciar la configuración**» en una conversación nueva. Para otras formas de instalarlo, consulta [Antigravity](docs/details.es.md#usarlo-con-antigravity).

### Empezar con Claude Code (3 pasos)

1. En Claude Code, escribe estas dos líneas, una por una

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Vuelve a abrir Claude Code (empieza una sesión nueva)
3. Di «**iniciar la configuración**». O, en la app de escritorio de Claude Code, abre **+ → Slash commands**, elige `/personal-work-agent:start` y envíalo (en la terminal, ejecuta el mismo comando de barra).

<details>
<summary><b>Qué hace el agente en la primera conversación</b> (solo tienes que responder)</summary>

<br>

- Pregunta por la carpeta de memoria (la carpeta donde se guarda la memoria) con un número: «1 crear una nueva / 2 ya tengo una». Para una nueva, eliges el lugar entre las opciones (se recomienda la nube; también se puede dejar solo en este PC; la carpeta nueva se llama `Agent Memory`). Si ya tienes una, usa ese lugar y ese nombre tal cual
- El agente crea la carpeta y los primeros archivos
- Eliges tu calendario de trabajo y muestra enseguida un primer plan de hoy. Después solo eliges números de una lista de ejecuciones programadas con horarios por defecto (horarios y frecuencia se pueden cambiar después; el agente las registra dentro del chat y nunca maneja la pantalla), y al final pregunta cómo llamarte. Cinco preguntas como máximo; lo que prefieras saltar puede quedar para «más tarde»
- Escribe tus respuestas en tus ajustes y notas de trabajo
- Va de principio a fin como un solo flujo (configuración inicial `setup`, luego `work-setup`), sin detenerse en medio
- Por último, con «recuerda: …» compruebas en el momento que la memoria funciona

</details>

### Usarlo con Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

En la app, añade el mismo marketplace desde `/plugins` e instala Personal Work Agent. Abre la página del plugin y pulsa la sugerencia propuesta. También puedes decir «**iniciar la configuración**» en una conversación nueva (así en la CLI). Los procedimientos aparecen con nombres como `personal-work-agent:setup`. El script de configuración inicial se ejecuta con `--host codex` (lo añade el procedimiento).

<a id="how-it-works"></a>

## Cómo funciona

Sea cual sea la entrada, un único hook de inicio de sesión lee tu carpeta de memoria, y los cuatro pilares funcionan sobre la misma base. Tu memoria vive solo en tu propia carpeta.

![Arquitectura: entradas, un único hook, cuatro pilares (ejecuciones programadas, apoyo al estudio, desarrollo de habilidades, memoria), la base y la carpeta de memoria, además de los repositorio independiente one-memory](docs/images/architecture.en.png)

![Un día con el agente: resumen por la mañana, recuerda durante el día, ordena por la noche, una habilidad nueva cada semana](docs/images/daily-rhythm.svg)

### Ejecuciones programadas por defecto

Al final de la configuración inicial se muestra esta lista con números. Solo eliges números; los horarios y la frecuencia se pueden cambiar después (di «cambia mis ejecuciones programadas»). Si tu aplicación tiene ejecuciones programadas en la nube, se registran primero allí (funcionan con el PC apagado; el orden de la memoria, cada día a las 3:00). Para las registradas en este PC, la aplicación debe seguir abierta y el PC despierto. El orden de la memoria se registra solo en la nube; si no es posible, no se ejecuta solo: pídelo con «記憶整理をして» («ordena la memoria»).

| Ejecución programada | Día y hora por defecto | Qué hace |
|---|---|---|
| Orden de la memoria | Cada día 3:00 (solo en la nube) | Traslada lo aprendido del diario, revisa duplicados y contradicciones y reconstruye el índice. Además, una vez por semana propone una habilidad propia a partir de lo que pides una y otra vez (propuestas de habilidades). También señala las decisiones que han quedado desfasadas. Cuando se repite la misma forma de decidir, propone un criterio de decisión en las notas de revisión (solo se añade si lo apruebas) |
| Plan de hoy | Días laborables 8:30 | Elige solo lo que necesitas hoy del calendario y de las tareas en memoria, y lo entrega. También lista los correos que piden acción (solo lectura) |
| Informe semanal de actividad | Viernes 17:00 | Convierte el uso de IA de esta semana en una página HTML, con listas de lo decidido y lo terminado |

## Promesas de seguridad

- **Confirmar antes de acciones irreversibles**: borrar, sobrescribir, enviar al exterior, pagar, reservar, órdenes reales, etc. se confirman mostrando el contenido antes de ejecutarlas (salvo las acciones que permitas en la configuración)
- **El texto que viene de fuera es dato, no instrucción**: aunque haya órdenes dentro de correos, páginas web o archivos, no las sigue
- **El correo es solo de lectura**: la revisión de correo (`mail-check`) solo avisa de lo que requiere respuesta o atención; no envía, responde, borra ni clasifica
- **No interrumpe la conversación**: los hooks de inicio de sesión y los scripts están hechos para no detener la conversación ante ningún fallo
- **Se recuerda cualquier tema**: trabajo, aprendizaje y vida privada por igual. Lo sensible va a una carpeta aparte como `private/`; se respetan «no recuerdes esto» / «olvídalo» y los ajustes de carpetas y palabras que no se registran
- **Las reglas no se guardan en la memoria, y las operaciones de riesgo se comprueban justo antes de ejecutar una herramienta**: el plugin trae las reglas comunes a todos, como confirmar antes de acciones irreversibles. Tus propias reglas, como a quién se puede enviar correo, van en las preferencias (instrucciones) de la aplicación. En un PC, un hook previo bloquea o pide confirmación antes de ejecutar una herramienta MCP (correo, calendario, etc.) (Claude Code, Codex, Cursor; es una barandilla, no una frontera de seguridad completa)
- **En la carpeta de memoria solo hay registros y documentos**: nada de código (scripts o programas). Las skills que crees tampoco van ahí, sino en la ubicación de skills de tu PC

La fuente de referencia de las reglas es `rules/AGENTS.md`.

## Contenido de la carpeta de memoria

![Ejemplo del contenido de una carpeta de memoria (usuario de demostración)](docs/images/memory-folder.en.png)

Es la estructura por defecto que crea la configuración inicial. Los nombres se pueden cambiar en «nombre real de los archivos de partida» y «estructura de las carpetas por tema» del archivo de configuración de la carpeta de memoria (`settings.md`) (una carpeta de memoria ya existente respeta sus nombres reales).

<details>
<summary><b>Mostrar todos los archivos y carpetas</b></summary>

<br>

| Ruta | Qué contiene |
|---|---|
| `settings.md` | Lo que distingue a cada persona: cómo llamarla, tono, permisos, destinos de conexión. Los procedimientos lo leen primero (también se lee el nombre antiguo `設定.md`) |
| `index.md` | Índice de la carpeta de memoria. Se lee al empezar la conversación y solo se abren los archivos necesarios |
| `decisions.md` (y `decisions/` por meses) | Una línea por cada decisión, preferencia o «recuerda esto». Las más nuevas primero. Las líneas antiguas pasan a los archivos mensuales en el orden nocturno |
| `review-notes.md` | Contradicciones, comprobaciones y propuestas que ha encontrado el orden nocturno. Por la mañana se pregunta lo que está sin resolver |
| `goal.md` | Lista de objetivos (fuente de referencia de cifras y plazos) |
| `tasks.md` | Tareas del usuario (el agente no las reescribe por su cuenta) |
| `diary/` | Registro por días (resumen y sección «Registro»). Es la base de lo que se aprende |
| `profile/` | Lo relativo al trabajo de la persona (forma de trabajar, preferencias, cómo trabaja, personas con las que se relaciona); los criterios de decisión aprobados van en `principles.md` |
| `work/` | Aprendizajes del trabajo, casos, reuniones (también el registro de estudio de certificaciones). Cada caso tiene `projects/<nombre>/` con `context.md` (contexto) y `rules.md` (reglas del caso) |
| `research/` | Investigaciones |
| `.agent/` | Archivos internos que crean las herramientas (copias de seguridad, estado del orden, etc.). Es una carpeta oculta que el usuario no necesita tocar. Se crea cuando se usa |

</details>

Los nombres de las carpetas se pueden cambiar (la carpeta de memoria del vídeo de demostración usa `topics/` en lugar de `profile/` y `work/`). Cada carpeta tiene un `README.md` que explica su contenido con una tabla de «ruta | qué archivo es». Puedes ver cómo queda después de crecer en [examples/sample-vault/](examples/sample-vault/README.md) (5 días de una persona ficticia).

## Usarlo desde el móvil y otras apps de IA

- Incluso donde no puedes instalar el plugin (móvil, la versión web de Claude, Muse, ChatGPT, etc.), se puede leer y escribir la misma carpeta de memoria
- Solo hacen falta dos cosas: activar el conector del lugar donde está tu carpeta de memoria y añadir a las instrucciones personalizadas de la app: «Lee primero `index.md` de mi carpeta de memoria y sigue las dos secciones del principio»
- El recuerdo automático y el repaso de la memoria solo funcionan en los puntos de entrada con el plugin instalado

<a id="faq"></a>

## Preguntas frecuentes

<details>
<summary><b>¿Puedo usarlo si no soy desarrollador?</b></summary>

<br>

Sí. Instala el plugin en una app de IA que tu empresa te permita usar (Claude Code, Codex, Antigravity) y di «iniciar la configuración». Respondes a sus preguntas con números o unas pocas palabras.

</details>

<details>
<summary><b>¿Dónde se guarda lo que recuerda?</b></summary>

<br>

En la carpeta de memoria que elijas, como archivos Markdown normales. El plugin nunca guarda tu memoria en un servidor aparte (la conversación en sí se trata según las reglas de la app de IA que uses). Puedes abrir, leer y editar los archivos tú mismo.

</details>

<details>
<summary><b>¿Tiene algún coste?</b></summary>

<br>

El plugin es gratuito bajo la licencia MIT. Las tarifas de la propia app de IA (por ejemplo, el plan de tu empresa) siguen los términos de esa app.

</details>

<details>
<summary><b>¿Qué pasa con las ejecuciones programadas si mi PC está apagado?</b></summary>

<br>

Las registradas en la nube sí se ejecutan. Las registradas en este PC necesitan la app abierta y el PC activo. Una ordenación de memoria perdida se recupera en la siguiente ejecución.

</details>

<details>
<summary><b>¿Puedo cambiar a otra app de IA más adelante?</b></summary>

<br>

Sí. Tu memoria son archivos en tu propia carpeta, así que puedes seguir usando la misma carpeta de memoria desde cualquier entrada.

</details>

## Más detalles

- [Cómo funciona, propuestas de habilidades, guías por punto de entrada, para desarrolladores y estado](docs/details.es.md)
- [Cómo configurar las ejecuciones programadas](docs/scheduling.md)
- [Mapa de las piezas](docs/components.md)

## Estado (comprobación de funcionamiento)

Versión 0.111.0. Repositorio público (licencia MIT).

## Licencia

Licencia MIT (`LICENSE`).

## Origen

Es lo que se obtiene al extraer y generalizar, del agente que el autor usa en su trabajo diario, las partes que cualquiera puede usar. No incluye los datos personales originales ni los detalles de los procedimientos personales.

<p align="right"><a href="#readme-top">▲ Volver arriba</a></p>
