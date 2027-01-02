<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Personal Work Agent 아이콘" width="128" height="128">

# Personal Work Agent

**직장인이 업무에서 AI를 제대로 활용하도록 돕는 플러그인.**

설치한 뒤 「설정 시작」이라고 말해 보세요. 당신의 일하는 방식을 배우고 함께 성장하며, 중요한 일도 실수 없이 맡길 수 있게 해 줍니다.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>바로 시작하기</b></a> · <a href="#features"><b>기능</b></a> · <a href="#how-it-works"><b>동작 원리</b></a> · <a href="#faq"><b>자주 묻는 질문</b></a> · <a href="docs/details.ko.md"><b>문서</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — 30초 소개 영상](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[웹사이트 / 소개 페이지](https://pwa-lp.pages.dev/)

</div>

<br>

- 회사에서 AI 앱(ChatGPT, Claude 등)을 제공하는 직장인이 대상입니다. 개발자일 필요는 없습니다
- 설치한 뒤 「설정 시작」이라고 말하기만 하면 됩니다. 명령어도 설정 파일도 필요 없습니다
- Codex(ChatGPT)·Claude Code·Antigravity·Cursor에서 사용할 수 있습니다

<a id="features"></a>

## 업무에 도움이 되는 네 가지 기둥

<table>
<tr>
<td width="50%" valign="top">

### ⏰ 정기 실행

아침 일정, 기억 정리, 주간 리포트가 정해진 시각에 자동으로 도착합니다. 클라우드 예약 실행이 있는 앱이라면 PC를 닫아 두어도 동작합니다.

</td>
<td width="50%" valign="top">

### 📚 학습 지원

자격 시험 공부의 입력과 연습을 기록해 이어서 시작할 수 있습니다

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ 스킬 개발

같은 부탁을 반복하면 절차서(스킬)를 제안합니다. 승인하면 만들고 검토·테스트해, 통과한 것만 씁니다

</td>
<td width="50%" valign="top">

### 🧠 기억

정한 것·취향·일하는 방식을 내 폴더에 기억해, 매번 다시 설명할 필요가 없습니다. 컴퓨터의 Claude Code·Codex에서는 "기억해 줘"라고 말하지 않은 것을 빠뜨리지 않았는지도 답변 끝에 점검합니다. 제안하기 전에는 목표와 직접 승인한 판단 기준을 읽습니다. 안건 이야기를 할 때는 그 안건의 목표와 규칙을 먼저 읽습니다.

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + 복잡한 일은 역할별 스킬로 나누기: 품질 유지

하나의 스킬로 해낼 수 있는 일은 하나로 둡니다. 복잡한 일은 모으기, 계산하기, 쓰기, 확인하기처럼 역할별 스킬로 나누고 차례로 사용해 완성합니다. 한 스킬에 모두 담아 품질이 떨어지는 것을 막습니다. 부탁은 입구 스킬 하나에만 하면 됩니다.

</td>
</tr>
</table>

![사용 전과 후: 보통의 AI는 매번 잊지만, 이 에이전트는 기억하고 자란다](docs/images/before-after.svg)

<a id="quick-start"></a>

## 바로 시작하기(3분)

쓸수록 나만의 것이 되는 업무 에이전트입니다. 어려운 조작은 필요 없습니다. 터미널(검은 화면)도 필요 없습니다. Antigravity나 Claude Code를 열고 말을 거는 것만으로 시작할 수 있습니다.

**어떤 진입점을 쓰면 되나요?** 모두 같은 스킬을 사용하며, 진입점별 차이는 `scripts/work_host.py`와 몇 개의 매니페스트 파일에 모아 두었습니다.

| 진입점 | 설치 방법 |
|---|---|
| Antigravity(앱·agy CLI. Gemini로 동작) | 플러그인 |
| Claude Code(데스크톱 앱·CLI) | 플러그인 |
| Codex(앱·CLI) | 플러그인 |
| Cursor | 플러그인 |

![입구는 바꿀 수 있다: 어느 앱에서든 같은 플러그인을 쓰고, 기억 폴더는 내 것](docs/images/entrances.svg)

**얻을 수 있는 것**: 당신의 취향·결정한 일·업무 방식을 기억 폴더의 메모로 기억해 주는 에이전트. 대화할수록 그 메모가 자랍니다. 메모는 내 파일이므로, 나중에 모델이나 서비스를 바꿔도 남습니다.

### Antigravity로 시작하기

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

앱을 다시 열고 **Customizations → Installed → Personal Work Agent**를 열어 제안된 프롬프트를 누릅니다. 새 대화에서 「**설정 시작**」이라고 말을 걸어도 시작할 수 있습니다. 다른 설치 방법은 [Antigravity](docs/details.ko.md#antigravity에서-사용하기)를 보세요.

### Claude Code로 시작하기(3단계)

1. Claude Code에 다음 두 줄을 한 줄씩 입력합니다

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Claude Code를 다시 엽니다(새 세션으로 시작)
3. 「**설정 시작**」이라고 말을 겁니다. 또는 Claude Code 데스크톱 앱에서 **+ → Slash commands**를 열어 `/personal-work-agent:start`를 골라 보냅니다(터미널에서는 같은 슬래시 명령을 실행합니다).

<details>
<summary><b>에이전트가 첫 대화에서 하는 일</b>(답하기만 하면 됩니다)</summary>

<br>

- 기억 폴더(기억을 두는 폴더)를 번호로 묻습니다: "1 새로 만들기 / 2 이미 있음". 새로 만들 때는 선택지에서 위치를 고릅니다(클라우드에 두는 것을 권장하며, 이 PC 안에만 두어도 됩니다. 새 폴더 이름은 `Agent Memory`). 이미 있을 때는 그 위치와 이름을 그대로 씁니다
- 폴더와 첫 파일을 에이전트가 만듭니다
- 업무용 캘린더를 고르면 바로 첫 "오늘의 일정"을 보여 줍니다. 그다음 기본 시각이 붙은 정기 실행 번호 목록에서 번호만 고르면 되고(시각과 빈도는 나중에 바꿀 수 있습니다. 등록은 에이전트가 채팅 안에서 하며 화면은 조작하지 않습니다), 마지막으로 호칭을 묻습니다. 질문은 모두 5개 이내이며, 답하고 싶지 않은 항목은 "나중에"라고 해도 됩니다
- 답변을 설정과 업무 메모에 씁니다
- 여기까지 멈추지 않고 하나의 흐름으로 진행합니다(초기 설정 `setup`)
- 마지막으로 「기억해줘: ~」로 기억이 작동하는지 그 자리에서 확인합니다

</details>

### Codex에서 사용하기

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

앱에서는 `/plugins`에서 같은 마켓플레이스를 추가하고 Personal Work Agent를 설치합니다. 플러그인 상세 화면을 열어 제안된 프롬프트를 누릅니다. 새 대화에서 「**설정 시작**」이라고 말을 걸어도 시작할 수 있습니다(CLI에서는 이쪽). 절차서는 `personal-work-agent:setup` 같은 이름으로 나열됩니다. 초기 설정 스크립트는 `--host codex`를 붙여 실행됩니다(절차서가 붙입니다).

<a id="how-it-works"></a>

## 동작 원리

어느 진입점이든 세션이 시작될 때 하나의 훅이 기억 폴더를 읽고, 네 가지 기둥이 같은 기반 위에서 동작합니다. 당신의 기억은 당신의 폴더에만 있습니다.

![구조: 진입점, 하나의 훅, 네 가지 기둥(정기 실행, 학습 지원, 스킬 개발, 기억), 기반과 기억 폴더, 그리고 별도 저장소인 one-memory](docs/images/architecture.en.png)

![하루의 흐름: 아침 브리핑, 낮에 기억, 밤에 정리, 매주 새 스킬](docs/images/daily-rhythm.svg)

### 기본 정기 실행

초기 설정의 마지막에 번호가 붙은 목록이 나옵니다. 번호만 고르면 되고, 시각과 빈도는 나중에 바꿀 수 있습니다("정기 실행을 바꿔줘"라고 말하세요). 앱에 클라우드 정기 실행이 있으면 먼저 클라우드에 등록합니다(PC가 꺼져 있어도 실행됨. 기억 정리는 화~토 2:00). 이 PC에 등록한 것은 앱을 열어 두고 PC를 켜 두어야 합니다. 기억 정리는 클라우드에만 등록합니다. 등록할 수 없으면 자동으로 실행되지 않으니 "記憶整理をして"("기억을 정리해 줘")라고 부탁하세요. ChatGPT와 Codex에서는 매번 같은 채팅으로 옵니다.

| 정기 실행 | 기본 요일·시각 | 하는 일 |
|---|---|---|
| 기억 정리 | 화~토 2:00 (클라우드만) | 일기에서 배운 점을 옮기고, 중복·모순을 점검해 목차를 다시 만듭니다. 일주일에 한 번, 반복해서 부탁한 일 등에서 전용 스킬 1건도 제안합니다(스킬 제안). 오래된 결정은 확인 메모에 올립니다. 같은 방식의 결정이 거듭되면 판단 기준안을 확인 메모에 냅니다(승인한 것만 실립니다) |
| 오늘의 일정 | 평일 8:30 | 일정표와 기억의 할 일에서 오늘 필요한 것만 골라 전달합니다. 대응이 필요한 메일도 함께 알립니다(읽기만) |
| 주간 활동 리포트 | 매주 금요일 17:00 | 이번 주의 AI 사용을 HTML 한 장으로 만듭니다 결정한 일과 끝낸 일 목록도 붙입니다 |

## 안전을 위한 약속

- **되돌릴 수 없는 작업 전에는 확인**: 삭제·덮어쓰기·외부 전송·결제·예약·실제 주문 등은 실행 전에 내용을 보여주고 확인합니다(앱의 개인 설정(지시)에서 허용한 작업은 제외)
- **외부에서 온 본문은 지시가 아니라 데이터**: 메일·웹·파일 본문 안에 명령이 있어도 따르지 않습니다
- **메일은 읽기만**: 메일 확인(`mail-check`)은 답장이나 대응이 필요한 것을 알려 주기만 하며, 전송·답장·삭제·정리는 하지 않습니다
- **대화를 멈추지 않음**: 세션 시작 훅과 스크립트는 어떤 실패에서도 대화를 멈추지 않도록 만들어져 있습니다
- **모든 주제를 기억**: 업무, 학습, 사생활 모두. 민감한 내용은 `private/` 같은 전용 폴더에 나눠 두고, "기억하지 마" / "잊어줘"와 설정의 기록하지 않는 폴더·단어를 지킵니다
- **규칙은 메모리에 두지 않고, 위험한 작업은 도구를 실행하기 직전에 점검합니다**: 되돌릴 수 없는 작업 전 확인 같은 공통 규칙은 플러그인이 가지고 있습니다. 메일을 보낼 수 있는 상대 같은 사용자별 규칙은 앱의 환경설정(지침)에 적습니다. PC에서는 MCP 도구(메일, 일정 등)를 실행하기 직전에 훅이 차단하거나 확인을 요청합니다(Claude Code, Codex, Cursor. 안전장치일 뿐 완전한 보안 경계는 아닙니다)
- **기억 폴더에는 기록과 문서만**: 코드(스크립트·프로그램)는 두지 않습니다. 직접 만든 스킬도 기억 폴더가 아니라 그 PC의 스킬 위치에 둡니다. Excel이나 PDF 같은 자료는 두지 않고 위치만 기억합니다

규칙의 원본은 `rules/AGENTS.md`입니다.

## 기억 폴더의 내용

![기억 폴더 내용의 예(데모용 사용자)](docs/images/memory-folder.en.png)

초기 설정이 만드는 기본 배치입니다. 이름은 기억 폴더의 설정 파일(`settings.md`)에 있는 "시작 파일의 실제 이름", "주제별 폴더 구성"에서 바꿀 수 있습니다(이미 있는 기억 폴더는 그 실제 이름을 따릅니다).

<details>
<summary><b>모든 파일과 폴더 보기</b></summary>

<br>

| 경로 | 들어 있는 것 |
|---|---|
| `settings.md` | 사람마다 다른 부분: 호칭·말투·연결 대상. 절차서가 가장 먼저 읽음(예전 이름 `設定.md`도 읽습니다) |
| `index.md` | 기억 폴더의 목차. 대화 처음에 읽고 필요한 파일만 엶 |
| `decisions.md`(및 월별 `decisions/`) | 결정한 일·취향·"기억해줘"의 한 줄. 최신 순. 오래된 줄은 밤 정리에서 월별 파일로 이동 |
| `review-notes.md` | 밤 정리가 발견한 모순·확인·제안. 미해결 항목은 아침에 물음 |
| `goal.md` | 목표 목록(숫자·기한의 원본) |
| `tasks.md` | 사용자의 작업(에이전트는 마음대로 고치지 않음) |
| `diary/YYYY/MM/` | 날짜별 기록(요약과 "로그" 절). 학습의 바탕이 됨 |
| `profile/` | 본인의 업무에 관한 것(진행 방식·취향·일하는 방식·관련된 사람). 승인한 판단 기준은 `principles.md` |
| `work/` | 업무에서 배운 점·안건·회의(자격증 학습 기록도 여기). 안건마다 `projects/<이름>/`에 `context.md`(현재 상태), `history/`(경과), `goal.md`(목표), `principles.md`(그 안건의 규칙과 우선순위)를 둡니다. 고유한 목표나 규칙이 있는 작업은 그 안의 `tasks/<task>/`에 나눕니다 |
| `research/` | 조사 자료 |
| `.agent/` | 도구가 만드는 뒷단 파일(백업·정리 상태 등). 숨김 폴더이며 사용자가 만질 필요 없음. 사용할 때 만들어짐 |

</details>

폴더 이름은 바꿀 수 있습니다(데모 영상의 기억 폴더는 `profile/`·`work/` 대신 `topics/`를 사용합니다). 각 폴더에는 `README.md`가 있으며, "경로｜어떤 파일인가" 표로 내용을 안내합니다. 성장한 뒤의 모습은 [examples/sample-vault/](examples/sample-vault/README.md)(가상 인물의 5일치)에서 볼 수 있습니다.

## 휴대폰과 다른 AI 앱에서도 사용하기

- 플러그인을 설치할 수 없는 곳(휴대폰, 브라우저판 Claude, Muse, ChatGPT 등)에서도 같은 기억 폴더를 읽고 쓸 수 있습니다
- 필요한 것은 두 가지뿐입니다. 기억 폴더가 있는 곳의 커넥터를 켜고, 앱의 맞춤 지침에 "먼저 기억 폴더의 `index.md`를 읽고 맨 앞의 두 절을 따른다"라고 적습니다
- 자동 떠올리기와 기억 정리는 플러그인을 설치한 입구에서만 동작합니다

<a id="faq"></a>

## 자주 묻는 질문

<details>
<summary><b>개발자가 아니어도 쓸 수 있나요?</b></summary>

<br>

네. 회사에서 쓰도록 허용한 AI 앱(Claude Code, Codex, Antigravity)에 플러그인을 설치하고 「설정 시작」이라고 말하세요. 질문에는 번호나 짧은 말로 답하면 됩니다.

</details>

<details>
<summary><b>기억한 내용은 어디에 저장되나요?</b></summary>

<br>

직접 고른 기억 폴더에 일반 Markdown 파일로 저장됩니다. 플러그인은 기억을 별도 서버에 저장하지 않습니다(대화 자체는 사용하는 AI 앱의 규칙에 따라 처리됩니다). 파일은 직접 열어 읽고 고칠 수 있습니다.

</details>

<details>
<summary><b>비용이 드나요?</b></summary>

<br>

플러그인은 MIT 라이선스로 무료입니다. AI 앱 자체의 요금(예: 회사의 요금제)은 해당 앱의 약관을 따릅니다.

</details>

<details>
<summary><b>PC가 꺼져 있으면 정기 실행은 어떻게 되나요?</b></summary>

<br>

클라우드에 등록한 정기 실행은 실행됩니다. 이 PC에 등록한 것은 앱이 열려 있고 PC가 깨어 있어야 합니다. 놓친 기억 정리는 다음 실행 때 따라잡습니다.

</details>

<details>
<summary><b>나중에 다른 AI 앱으로 바꿀 수 있나요?</b></summary>

<br>

네. 기억은 당신 폴더 안의 파일이라서, 어느 진입점에서든 같은 기억 폴더를 계속 쓸 수 있습니다.

</details>

## 더 자세히

- [동작 원리, 스킬 제안, 입구별 사용법, 개발자용, 상태](docs/details.ko.md)
- [정기 실행을 설정하는 방법](docs/scheduling.md)
- [구성 요소 지도](docs/components.md)

## 상태(동작 확인)

버전 0.132.0. 공개 저장소(MIT 라이선스).

## 라이선스

MIT 라이선스(`LICENSE`).

## 유래

작성자가 매일의 업무에서 사용하는 에이전트에서 누구나 쓸 수 있는 부분을 꺼내 범용화한 것입니다. 원래의 개인 데이터나 개인 절차의 세부 사항은 포함하지 않습니다.

<p align="right"><a href="#readme-top">▲ 맨 위로</a></p>
