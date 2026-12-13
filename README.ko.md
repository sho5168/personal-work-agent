# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**아직 AI를 충분히 활용하지 못하는 직장인이, 자신의 환경에 맞는 전용 AI 에이전트를 직접 구축할 수 있는 플러그인.**

![전체 구성: 입구, 단일 훅, 네 개의 기둥(정기 실행·학습 지원·스킬 개발·기억), 토대와 기억 폴더, 그리고 PWA를 유일한 원본으로 one-memory·memory-dreaming을 내보내는 흐름](docs/images/architecture.en.png)

일상 대화에서 업무를 기억하고, 스킬을 자동으로 만들어, 쓸수록 나만의 에이전트로 성장합니다. 업무·학습·사생활 등 모든 주제를 기억하며, 민감한 내용은 전용 폴더에 나눠 두고, "기억하지 마"와 설정을 지킵니다. Antigravity·Claude Code·Codex·Cursor(실기 확인 대기)의 플러그인으로 사용할 수 있습니다.

> Google AI Challenge(Google Japan) 일하기·배우기 부문 응모작.

> 번역 안내: 일본어판 [README.ja.md](README.ja.md)가 원본입니다. 이 문서는 그 번역이며, 갱신이 조금 늦을 수 있습니다.

## 무엇을 할 수 있나

![사용 전과 후: 보통의 AI는 매번 잊지만, 이 에이전트는 기억하고 자란다](docs/images/before-after.svg)

- **대화로 시작**: 「設定を始める」("설정을 시작해줘")라고 보내고 질문에 답하기만 하면, 기억을 저장할 폴더와 매일 아침의 일정·밤의 정리·자기 개선 점검 같은 정기 실행이 갖춰집니다. 명령어도 설정 파일도 쓸 필요가 없습니다
- **쓸수록 성장**: 대화할 때마다 결정한 일과 업무 방식을 기억합니다. 저녁에는 "드리밍"으로 기억을 정리하고, "에이전트 자기 개선"은 대화에서 나온 불만이나 정정 사항을 바탕으로 새 스킬을 제안합니다. 승인하면 스스로 만들어 테스트하고, 문제가 없으면 다음부터 사용합니다
- **기억은 내 것**: 기억과 스킬은 사용자가 고른 폴더에 일반 텍스트 파일로 남습니다. 플러그인은 누구에게나 같고, 다른 것은 기억 폴더뿐입니다
- **멈춰야 할 곳에서 멈춤**: 삭제·전송·결제처럼 되돌릴 수 없는 작업 전에는 반드시 내용을 보여주고 확인합니다
- **네 개의 기둥만**: 정기 실행·학습 지원·스킬 개발·기억. 부품은 한 가지 일만 하고 작은 약속으로 이어집니다(`docs/components.md`)
- **업데이트해도 설정이 낡지 않음**: 업데이트 뒤, 이미 쓰고 있는 사람의 설정과 정기 실행이 현재의 기본 형태(`docs/defaults.md`)로 자동 유지됩니다. 사용자가 직접 바꾼 것은 건드리지 않습니다(`docs/upkeep.md`)

### 기본 정기 실행

초기 설정의 마지막에 번호가 붙은 목록이 나옵니다. 번호만 고르면 되고, 시각과 빈도는 나중에 바꿀 수 있습니다("정기 실행을 바꿔줘"라고 말하세요). 실행하려면 앱을 열어 두고 PC를 켜 두어야 합니다.

| 정기 실행 | 기본 요일·시각 | 하는 일 |
|---|---|---|
| 기억 정리 | 평일 17:00 | 일기에서 배운 점을 옮기고, 중복·모순을 점검해 목차를 다시 만듭니다 |
| 오늘의 일정 | 평일 8:45 | 일정표와 기억의 할 일에서 오늘 필요한 것만 골라 전달합니다 |
| 메일 확인 | 매일 8:30·12:00·15:00·16:30 | 답장이나 대응이 필요한 메일을 알립니다(읽기만) |
| 에이전트 자기 개선 | 평일 16:40 | 불만과 정정에서 개선안을 제안합니다. 제안이 없는 날은 알리지 않습니다 |
| 주간 활동 리포트 | 매주 월요일 9:00 | 지난주의 AI 사용을 HTML 한 장으로 만듭니다 |
| 월간 활동 리포트 | 매월 첫 평일 9:10 | 같은 내용을 지난달 분으로 |

## 동작 방식

![하루의 흐름: 아침 브리핑, 낮에 기억, 밤에 정리, 매주 새 스킬](docs/images/daily-rhythm.svg)

기억 폴더는 Markdown 파일을 넣어 둔 평범한 폴더입니다. 특별한 앱은 필요 없으며, 어떤 텍스트 편집기로도, Google Drive 같은 동기화 폴더에서도 열 수 있습니다. 링크는 표준 상대 링크 `[이름](경로.md)`로 씁니다.

대화가 기억이 되고 성장해 가는 흐름은 그림의 네 단계로 이루어져 있습니다. 쓸수록 기억 폴더가 사용자에게 맞춰집니다.

1. **읽기**: 세션을 시작하면 기억 폴더의 위치·설정 파일의 요점·목차·결정 로그의 최근 줄·확인 메모의 미해결 항목·쓰기 규칙이 자동으로 들어갑니다(`scripts/memory_boot.py`. Claude Code는 플러그인의 `hooks/hooks.json`으로, Antigravity·Codex·Cursor는 각 진입점의 훅으로 들어갑니다). 기억 폴더가 커넥터를 통하는 경우에는 커넥터로 읽는 규칙이 들어갑니다
2. **쓰기**: 대화 중에 결정된 일·취향·"기억해줘"는 `decisions.md`의 맨 앞에, 본인의 업무 관련 내용은 `profile/`에, 턴이 끝날 때 `diary/` 일기의 "로그" 절에 그 자리에서 씁니다
3. **기억 정리(저녁·`dreaming`)**: 일기 로그에서 배운 점을 `profile/` 등으로 옮기고, 중복·비대화·모순을 점검하여 목차를 다시 만듭니다. 기록의 불일치는 확인 메모에 적어 두고, 다음 날 아침 "오늘의 일정"에서 사용자에게 묻습니다. 기록하지 못한 대화는 로컬 대화 로그에서 찾아 일기에 보충합니다(`scripts/diary_backfill.py`. Claude Code 전용. 대화 전문은 저장하지 않음)
4. **키우기(평일 16:40·`self-improvement`)**: 대화에서 나온 불만이나 정정 사항을 바탕으로 개선안을 제안하고, 승인되면 스킬을 만들어 테스트하여 통과한 것만 사용하기 시작합니다(아래 "스스로 고치는 구조")

밤·아침에 실행시키는 방법(Claude·Codex·Antigravity 데스크톱 앱의 정기 실행. "정기 실행을 설정해줘"라고 부탁하면 에이전트가 만듭니다)은 `docs/scheduling.md`를 보세요. 기억을 읽고 쓰는 규범은 `skills/memory-conventions`에 있습니다. 멈추고 싶을 때는 환경 변수 `WORK_AGENT_MEMORY_BOOT=0`을 설정합니다(세션 시작 시 자동 읽기만 멈춥니다).

## 스스로 고치는 구조(자기 개선)

![스스로 고치는 구조: 불만에서 제안하고, 승인 후 만든 스킬은 테스트를 통과할 때까지 쓰지 않는다](docs/images/self-improvement.svg)

평일 16:40의 정기 실행(`self-improvement`)이 최근 7일의 일기·결정 로그·확인 메모에서 불만·정정·다시 하기·반복되는 요청을 찾아 개선안을 최대 3건 제안합니다. 추측만으로는 제안하지 않고, 2번 이상 있었던 일이거나 사용자가 분명히 불만을 말했을 때만 냅니다. 제안할 것이 없는 날은 아무 알림 없이 조용히 끝납니다.

승인되면 다음 순서로 진행됩니다. **테스트에 통과하기 전에는 평소 쓰는 버전에 넣지 않습니다.**

1. **합격 조건을 먼저 정하기**: 제안의 계기가 된 사건에서 "이런 상황에서 이렇게 동작하면 합격"이라는 조건을 2~5개 작성합니다
2. **스킬 만들기**: 기억 폴더의 `skills/<이름>/SKILL.md`에 만듭니다(`skill-template`·`skill-architecture`)
3. **테스트하기**: 가상의 데이터와 사용하지 않는 출력 위치에서 1회 실행하여 조건별로 합격·불합격을 매깁니다(`skill-harness`·`skill-test`). 통과하지 못하면 고쳐서 최대 2회까지 다시 하고, 그래도 안 되면 보류합니다
4. **사용 시작**: 합격하면 평소 쓰는 버전에 넣고 결정 로그에 기록합니다
5. **효과 확인하기**: 다음 주부터 같은 종류의 불만이 줄었는지 일기로 확인합니다. 2주 연속 변화가 없으면 되돌릴지 고칠지 제안합니다

### 나만의 스킬

같은 부탁을 여러 번 하거나 고쳐 달라고 전하면, 정기 점검(`self-improvement`)이 "이런 절차서를 만들까요?"라고 제안합니다. "부탁해요"라고 답하기만 하면 에이전트가 대화 속에서 만듭니다. 사용자가 파일을 만지거나 명령어를 입력할 필요는 없습니다.

- 전용 스킬은 기억 폴더의 `skills/`에 스킬 하나당 폴더 하나로 놓입니다(플러그인의 표준 스킬과는 별도)
- 대화를 시작할 때마다 목록이 에이전트에게 자동으로 전달되고, 현재 진입점의 개인 스킬 위치(위치는 아래 host 표)에도 바로 쓸 수 있는 형태로 복사됩니다(`scripts/memory_boot.py`. 멈추고 싶을 때는 환경 변수 `WORK_AGENT_SKILL_SYNC=0`). PC에 같은 이름의 다른 스킬이 있으면 덮어쓰지 않고 이름을 바꿀지 확인합니다. 삭제는 하지 않습니다
- 기억 폴더가 커넥터를 통하는 경우에는 PC에 복사하지 않고, 에이전트가 `skills/` 목록을 읽어서 사용합니다

## 중첩 구성(one-memory 포함)

![중첩 관계: personal-work-agent가 one-memory(dreaming 스킬과 공용 스크립트 포함)를 포함. 원본은 personal-work-agent이며 one-memory는 여기서 내보냄. 둘 중 하나만 설치](docs/images/nested.svg)

기억 부분(기억 읽기·쓰기, 첫 설정, 훅, 밤 정리)은 [one-memory](https://github.com/sho5168/one-memory)를 그대로 복사해 포함합니다. 이 플러그인만 가진 것은 일정·메일·작업·전용 스킬·AI 사용 도표·자기 개선 같은 업무 기능입니다.

- **둘 중 하나만 설치합니다**. 겹치면 같은 이름의 `dreaming`이 둘 나란히 놓입니다. 이 플러그인을 설치했다면 one-memory는 필요 없습니다
- 유일한 원본은 personal-work-agent입니다. one-memory와 memory-dreaming은 여기서 `tools/export_plugin.py`로 만들어 내보낸 결과물이며, 그쪽에서는 고치지 않습니다

## 에이전트 자신의 메모리 정리(memory-dreaming 포함)

이 플러그인에는 [memory-dreaming](https://github.com/sho5168/memory-dreaming)이 들어 있어, Claude Code 자체의 메모리(auto memory: `~/.claude/projects/` 아래의 `MEMORY.md`와 주제 파일)와 Codex의 메모리(`~/.codex/memories/`)를 정리합니다. 기억 폴더를 정리하는 `dreaming`과는 별개입니다.

- 스킬 `dream`: 점검 → 계획 → 승인 → 적용. 기본값은 제안하고 승인을 기다리는 것입니다
- 세션 시작 때 읽기 전용 점검을 하고, 신경 쓸 점이 있을 때만 알립니다. 세션 종료 때는 시각만 기록합니다
- 변경 전에 반드시 백업합니다. 파일은 지우지 않고 `archive/`로 옮깁니다
- 훅을 끄려면 `~/.claude/memory-dreaming/settings.json`에 `{"hooks": false}`를 쓰세요
- Codex의 메모리는 Codex가 만드는 생성물이라 손으로 고쳐도 다음 정리에서 덮어써질 수 있으므로, 읽기만 하는 것이 기본입니다. 적용은 `auto`에서도 매번 승인이 필요하고, `rollout_summaries/`와 `skills/`는 건드리지 않습니다. 제외하려면 같은 `settings.json`에 `{"codex": false}`를 씁니다. 세션 시작 안내는 Claude Code와 Codex에서 동작합니다(Cursor는 내장 메모리가 없고, Antigravity의 Knowledge는 이후 버전)

예전에 단독 memory-dreaming을 설치했다면 제거하세요(둘 다 설치돼 있어도 훅이 같은 세션에서 두 번 안내하지는 않지만, 하나면 충분합니다).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 기억 폴더의 내용

![기억 폴더 내용의 예(데모용 사용자)](docs/images/memory-folder.png)

초기 설정이 만드는 기본 배치입니다. 이름은 기억 폴더의 설정 파일(`settings.md`)에 있는 "시작 파일의 실제 이름", "주제별 폴더 구성"에서 바꿀 수 있습니다(이미 있는 기억 폴더는 그 실제 이름을 따릅니다).

| 경로 | 들어 있는 것 |
|---|---|
| `settings.md` | 사람마다 다른 부분: 호칭·말투·권한·연결 대상. 절차서가 가장 먼저 읽음 |
| `index.md` | 기억 폴더의 목차. 대화 처음에 읽고 필요한 파일만 엶 |
| `decisions.md`(및 월별 `decisions/`) | 결정한 일·취향·"기억해줘"의 한 줄. 최신 순. 오래된 줄은 밤 정리에서 월별 파일로 이동 |
| `review-notes.md` | 밤 정리가 발견한 모순·확인·제안. 미해결 항목은 아침에 물음 |
| `GOAL.md` | 목표 목록(숫자·기한의 원본) |
| `tasks.md` | 사용자의 작업(에이전트는 마음대로 고치지 않음) |
| `diary/` | 날짜별 기록(요약과 "로그" 절). 학습의 바탕이 됨 |
| `profile/` | 본인의 업무에 관한 것(진행 방식·취향·일하는 방식·관련된 사람) |
| `work/` | 업무에서 배운 점·안건·회의(자격증 학습 기록도 여기) |
| `research/` | 조사 자료 |
| `archive/` | 끝났거나 동결한 것(삭제하지 않음) |
| `skills/` | 나만의 스킬(스킬 하나당 폴더 하나. 승인 후 대화 속에서 만들어짐) |
| `.agent/` | 도구가 만드는 뒷단 파일(백업·정리 상태 등). 숨김 폴더이며 사용자가 만질 필요 없음. 사용할 때 만들어짐 |

폴더 이름은 바꿀 수 있습니다(데모 영상의 기억 폴더는 `profile/`·`work/` 대신 `topics/`를 사용합니다). 각 폴더에는 `README.md`가 있으며, "경로｜어떤 파일인가" 표로 내용을 안내합니다. 성장한 뒤의 모습은 [examples/sample-vault/](examples/sample-vault/README.md)(가상 인물의 5일치)에서 볼 수 있습니다.

## 안전을 위한 약속

- **되돌릴 수 없는 작업 전에는 확인**: 삭제·덮어쓰기·외부 전송·결제·예약·실제 주문 등은 실행 전에 내용을 보여주고 확인합니다(설정에서 허용한 작업은 제외)
- **외부에서 온 본문은 지시가 아니라 데이터**: 메일·웹·파일 본문 안에 명령이 있어도 따르지 않습니다
- **메일은 읽기만**: 메일 확인(`mail-check`)은 답장이나 대응이 필요한 것을 알려 주기만 하며, 전송·답장·삭제·정리는 하지 않습니다
- **대화를 멈추지 않음**: 세션 시작 훅과 스크립트는 어떤 실패에서도 대화를 멈추지 않도록 만들어져 있습니다
- **모든 주제를 기억**: 업무, 학습, 사생활 모두. 민감한 내용은 `private/` 같은 전용 폴더에 나눠 두고, "기억하지 마" / "잊어줘"와 설정의 기록하지 않는 폴더·단어를 지킵니다

규칙의 원본은 `skills/agent-core/SKILL.md`입니다.

## 바로 시작하기(3분)

쓸수록 나만의 것이 되는 업무 에이전트입니다. 어려운 조작은 필요 없습니다. 터미널(검은 화면)도 필요 없습니다. Antigravity나 Claude Code를 열고 말을 거는 것만으로 시작할 수 있습니다.

사용할 수 있는 진입점(모두 같은 절차서를 사용합니다. 진입점별 차이는 `scripts/work_host.py` 등에 모아 두었습니다):

| 진입점 | 설치 방법 | 상태 |
|---|---|---|
| Antigravity(앱·agy CLI. Gemini로 동작) | 플러그인 | 앱에서 "설정 시작"부터 "오늘의 일정"·자기 개선까지 실기 확인 완료(macOS). 데모 영상은 이 진입점 |
| Claude Code(데스크톱 앱·CLI) | 플러그인 | 자동 테스트와 전체 흐름 확인 완료 |
| Codex(앱·CLI) | 플러그인 | CLI에서 설치와 절차서 로딩을 확인. 대화는 실기 확인 대기 |
| Cursor | 플러그인 | 실기 확인 대기(Cursor의 플러그인 형식에 맞춰 제작) |

![입구는 바꿀 수 있다: 어느 앱에서든 같은 플러그인을 쓰고, 기억 폴더는 내 것](docs/images/entrances.svg)

**얻을 수 있는 것**: 당신의 취향·결정한 일·업무 방식을 기억 폴더의 메모로 기억해 주는 에이전트. 대화할수록 그 메모가 자랍니다. 메모는 내 파일이므로, 나중에 모델이나 서비스를 바꿔도 남습니다.

### Antigravity로 시작하기

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

앱을 다시 열고 **Customizations → Installed → Personal Work Agent**를 열어 **設定を始める**("설정을 시작해줘")를 누릅니다. 새 대화에서 「**設定を始める**」라고 말을 걸어도 시작할 수 있습니다. 다른 설치 방법은 아래 "Antigravity에서 사용하기"를 보세요.

### Claude Code로 시작하기(3단계)

Codex 설치 방법은 아래 "Codex에서 사용하기"를 보세요.

1. Claude Code에 다음 두 줄을 한 줄씩 입력합니다

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Claude Code를 다시 엽니다(새 세션으로 시작)
3. 「**設定を始める**」("설정을 시작해줘")라고 말을 겁니다. 또는 Claude Code 데스크톱 앱에서 **+ → Slash commands**를 열어 `/personal-work-agent:start`를 골라 보냅니다(터미널에서는 같은 슬래시 명령을 실행합니다).

첫 대화에서 에이전트가 쉬운 말로 다음과 같은 일을 합니다. 사용자는 대답만 하면 됩니다.

- 기억 폴더(기억을 두는 폴더)를 번호로 묻습니다: "1 새로 만들기 / 2 이미 있음". 새로 만들 때는 선택지에서 위치를 고릅니다(추천하지 않습니다. 새 폴더 이름은 `Agent Memory`). 이미 있을 때는 그 위치와 이름을 그대로 씁니다
- 폴더와 첫 파일을 에이전트가 만듭니다
- 호칭(부르는 이름·말투)을 묻고, 정기 실행은 기본 시각이 붙은 번호 목록에서 번호만 고르면 됩니다(시각과 빈도는 나중에 바꿀 수 있습니다. 등록은 에이전트가 채팅 안에서 하며 화면은 조작하지 않습니다). 그다음 업무에 대해 묻습니다(자주 쓰는 도구·주간 정례 업무·일정과 메일 처리 방식). 답하고 싶지 않은 항목은 "나중에"라고 해도 됩니다
- 답변을 설정과 업무 메모에 씁니다
- 여기까지 멈추지 않고 하나의 흐름으로 진행합니다(초기 설정 `setup` → 이어지는 `work-setup`)
- 마지막으로 「覚えて: 〜」("기억해줘: ~")로 기억이 작동하는지 그 자리에서 확인합니다



### 다른 에이전트(GitHub Copilot 등)

스킬(절차서)만 필요하다면 [skills.sh](https://skills.sh) 방식으로 다른 에이전트에도 설치할 수 있습니다.

```
npx skills add sho5168/personal-work-agent
```

다만 이 방법으로는 스킬만 설치되고 `scripts/`(기억을 읽고 쓰는 도구)는 설치되지 않으므로, 기억 읽기를 비롯한 많은 스킬이 제대로 동작하지 않습니다. 스킬을 시험해 보는 용도로만 쓰고, 모든 기능을 쓰려면 위 표의 '플러그인' 진입점을 이용하세요.

### 터미널에서 설치하기(고급 사용자용)

터미널에 한 줄을 붙여 넣으면 플러그인 추가·초기 설정·점검까지 한꺼번에 진행합니다. 기억 폴더의 위치를 대화형으로 정할 수 있습니다.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- 전제 조건은 Python 3.9 이상과, 설치할 진입점의 명령입니다(기본은 Claude Code의 `claude`. `--host`로 고르면 Codex는 `codex`, Antigravity는 `agy` 또는 git, Cursor는 git). 없으면 안내를 표시하고 멈춥니다. 관리자 권한(sudo)은 사용하지 않습니다
- Claude Code의 대화 시작 때 자동 읽기는 플러그인의 `hooks/hooks.json`이 합니다. 이전 버전에서 본인의 설정(`~/.claude/settings.json`)에 등록해 두었다면, 중복해서 불러오지 않도록 `install.sh` / `install.ps1`이 제거합니다(직접 제거하려면 `setup.py --claude-autoload off`)
- 이미 클론했다면 `bash install.sh --local`(Windows는 `.\install.ps1 -Local`)로 그 클론에서 설치합니다
- 대화 없이 설치할 때는 `--vault <경로>`(`--yes`만으로는 위치를 고르지 않음)(Windows는 `-Yes`·`-Vault`)를 씁니다. Antigravity·Codex·Cursor에 설치할 때는 `--host antigravity`·`--host codex`·`--host cursor`(Windows는 `-Entrance`. Cursor는 `~/.cursor/plugins/local/personal-work-agent`에 둡니다). 커넥터를 통하는 기억 폴더는 `--connector "<위치 설명>"`
- 클라우드의 일회용 환경이나 팀에서의 자동 도입은 [docs/cloud.md](docs/cloud.md)

### 점검(doctor)

설치한 뒤 잘 동작하지 않을 때 실행합니다. Python·`claude`·플러그인·설정·기억 폴더·첫 파일·훅을 확인하여 ✓/✗와 해결 방법을 표시합니다. `--json`을 붙이면 기계가 읽을 수 있는 결과도 출력합니다.

```
python3 -X utf8 scripts/doctor.py
```

플러그인을 설치한 뒤의 위치(`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<버전>/scripts/doctor.py`)에도 있습니다. `install.sh`와 `install.ps1`은 마지막에 자동으로 실행합니다.

### 삭제할 때

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

기억 폴더와 설정 파일(`~/.work-agent/config.json`)은 삭제되지 않습니다.

## 이념

**AI를 잘 활용하지 못하는 직장인을 위한 플러그인. 개인화를 쉽게 만들어 제공합니다.**

- 누구나 어려운 조작 없이 "나만의 에이전트"를 구축할 수 있게 합니다. 설정이나 명령어가 아니라 대화로 성장합니다
- 플러그인에는 누구에게나 공통되는 핵심(기억 구조·키우는 구조·기본 약속)만 넣습니다
- 그 사람만의 것(기억·나만의 스킬)은 다운로드한 뒤에, 그 사람이 고른 기억 폴더와 PC 안에 만들어집니다
- 사용자에게 보이는 말에는 전문 용어를 쓰지 않습니다

## 기본 생각

- 중요한 것은 에이전트 주변의 구조: 기억을 보관하는 방식, 절차(스킬), 판단 기준, 도구와의 연결, 검증 루프
- 개인화의 축적(기억·절차·판단 기준)은 **사용자 쪽 파일**에 둡니다. 성장한 "틀"은 사용자의 손에 남습니다
- 플러그인 자체가 하네스(harness)가 됩니다: 쓸수록 그 사람에게 맞춰집니다

## 진입점별 사용법

### Antigravity에서 사용하기

Google Antigravity(앱이든 `agy` CLI든)의 플러그인으로 사용할 수 있습니다. 정의는 `.antigravity-plugin/plugin.json`, 세션 시작 훅은 최상위의 `hooks.json`, 상시 규칙은 `rules/AGENTS.md`입니다. 절차서(`skills/`)는 자동으로 인식됩니다.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

`agy`가 없으면 플러그인 설치 위치로 클론한 뒤 앱을 다시 엽니다.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

앱에서는 **Customizations → Installed → Personal Work Agent**를 열어 **設定を始める**("설정을 시작해줘")를 누릅니다. 새 대화에서 「**設定を始める**」라고 말을 걸어도 시작할 수 있습니다(CLI이거나 버튼이 보이지 않을 때). 초기 설정 스크립트는 `--host antigravity`를 붙여 실행됩니다(절차서가 붙입니다). 직접 실행한다면:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

다른 점:

- 세션 시작 훅(`hooks.json`)으로 기억의 요점을 넣습니다(앱에서 동작함을 확인). 들어가지 않았을 때는 `rules/AGENTS.md`에 따라 에이전트가 `hook.py session-start --host antigravity --print`를 스스로 실행하여 읽습니다
- 나만의 스킬의 복사 위치는 `~/.gemini/config/skills`
- 기억 폴더가 워크스페이스 밖에 있으면 파일을 읽고 쓸 때마다 허가를 묻습니다. "항상 허용"을 고르면 다음부터는 묻지 않습니다
- 초기 설정 스크립트가 보안 기능 때문에 설정 파일을 쓰지 못할 때는, 표시된 내용을 에이전트가 직접 씁니다
- 점검은 `python3 -X utf8 scripts/doctor.py --host antigravity`

할 수 없는 것: 대화 로그 보충(`diary_backfill.py`)은 Claude Code 전용입니다.

### Claude Code에서 사용하기

흐름은 "설치 → 초기 설정(기억 폴더의 위치 선택)"입니다.

설치 방법은 위의 "바로 시작하기"(플러그인으로 설치. 추천)와 아래 방법 B 중 **어느 한쪽만** 고릅니다(둘 다 설치하면 같은 절차서가 이중이 됩니다). Claude 앱에서는 직접 만든 플러그인으로 같은 저장소를 추가할 수 있습니다.

#### 방법 B: 심볼릭 링크로 설치(플러그인을 쓰지 않는 경우)

저장소를 클론하고 `skills/`의 각 폴더를 `~/.claude/skills/`에 링크합니다.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### 초기 설정(기억 폴더의 위치 선택)

설치한 뒤 처음에 한 번만 합니다. 기억 폴더(기억과 설정을 두는 폴더)의 위치는 사용자가 정합니다. 정해지지 않은 동안에는 기억 폴더를 사용하는 스크립트가 초기 설정을 안내하고 멈춥니다.

```
python -X utf8 scripts/setup.py
```

- 위치 후보가 목록으로 표시됩니다. 찾은 동기화 폴더(회사 OneDrive, SharePoint 동기화 폴더, 개인 OneDrive, iCloud Drive, Google Drive, Dropbox, Box — macOS·Windows·Linux 모두)를 각각 무엇인지 적어 나열하고, 마지막에 '이 PC 안에만'인 `~/Documents/Agent Memory`(`Documents`가 없으면 `~/Agent Memory`, 다른 PC와는 공유되지 않음)와 '다른 위치 입력'이 붙습니다. 추천도 자동 선택도 하지 않으며, 번호나 원하는 폴더 경로를 입력합니다.
- 정하는 방법: 회사 정보를 다룬다면 그 위치가 회사 규칙에 맞는지는 사용자가 판단합니다.
- 폴더가 없으면 확인한 뒤에 만듭니다
- `~/.work-agent/config.json`(환경 변수 `WORK_AGENT_CONFIG`로 위치를 바꿀 수 있음)을 `examples/config.example.json`을 바탕으로 만듭니다. 기존 설정은 확인 없이 고쳐 쓰지 않습니다
- 기억 폴더에 첫 구성을 만듭니다. 없는 것만 만들고, 기존 파일은 덮어쓰지 않습니다
  - 최상위: `settings.md`(`設定.md`가 이미 있으면 `settings.md`는 만들지 않음)·`index.md`·`decisions.md`·`review-notes.md`·`GOAL.md`
  - 폴더(각각 `README.md`가 있고, "경로｜어떤 파일인가" 표와 무엇을 두는지 한 문장이 붙음): `diary/`(오늘 일기 포함)·`profile/`(본인의 업무)·`work/`(업무)·`research/`(조사)·`archive/`(끝난 것)·`skills/`(나만의 스킬)
  - 틀은 `templates/`(폴더의 `README.md`는 `templates/folders/<이름>/`)
- 대화 없이 할 때는 `python -X utf8 scripts/setup.py --vault <경로> --host claude-code --yes`. `--vault` 없이 `--yes`만 쓰면 위치를 고르지 않고 멈춥니다(위치는 사용자가 정합니다)

그 후 에이전트에게 「設定を始める」("설정 시작")라고 말하면 `setup` 지침서가 기억 폴더를 확인하고, 이어서 `work-setup` 지침서가 호칭·말투, 정기 실행, 쓰는 도구, 일정과 메일 처리 방식을 물어 설정 파일과 `decisions.md`에 씁니다.

#### 기억 폴더가 클라우드 드라이브에 있을 때

폴더를 직접 열 수 없고 커넥터로만 읽고 쓰는 환경에서는 `setup.py`로 기억 폴더를 만들지 않습니다. `setup` 절차서가 기억 폴더의 위치를 사용자에게 고르게 하고(이름의 기본값은 `Agent Memory/`. 위치는 사용자가 고릅니다), 커넥터를 통해 위의 구성을 만듭니다. 위치는 `python -X utf8 scripts/setup.py --connector "Google Drive의 Agent Memory/" --yes`로 설정에 적어 둘 수 있습니다(`vault_access`와 `vault_hint`).


1. claude.ai에서 해당 드라이브의 커넥터(예: Google Drive)를 추가합니다
2. claude.ai 계정으로 로그인한 Claude Code에서 사용합니다(`CLAUDE_CODE_OAUTH_TOKEN`을 쓰는 인증에서는 claude.ai의 커넥터가 로드되지 않습니다)
3. `claude mcp list`로 커넥터가 연결되었는지 확인합니다
4. 정기 실행(사람이 없는 실행)에서는 확인 요청에 답할 수 없으므로, 그 커넥터의 도구를 미리 허용해 둡니다(처음 한 번을 수동이나 테스트 실행으로 돌려 나온 확인을 허용합니다. 자세한 내용은 `docs/scheduling.md`)

#### 설정 파일 두기

기억 폴더 최상위의 설정 파일(`settings.md`. 초기 설정에서 `templates/settings.md`로부터 만들어짐)에 말투, 일정과 메일의 권한 등의 항목을 자신의 값으로 채웁니다. 절차서는 이 파일을 가장 먼저 읽습니다.

스크립트(`scripts/`)가 사용하는 기억 폴더의 위치·폴더 이름·실행 환경(`host`)·연결 대상(`services`)은 `~/.work-agent/config.json`(초기 설정에서 만들어짐. 틀은 `examples/config.example.json`)에서 고칩니다(위치는 환경 변수 `WORK_AGENT_CONFIG`, 기억 폴더만이라면 `WORK_AGENT_VAULT`로도 지정할 수 있음). 기억 폴더의 위치만은 기본값이 없어 반드시 정해야 합니다. 그 외에 쓰지 않은 항목은 기본값으로 동작합니다. 스크립트가 사용하는 폴더 이름(업무는 `work/…`, 작업은 `tasks.md`, 백업·일괄 저장·정리 상태 등의 뒷단은 숨김 폴더 `.agent/…`)은 이 설정의 `paths` 기본값이며, 기억 폴더에 맞춰 바꿀 수 있습니다. 연결 대상(`services`)은 기본적으로 미설정입니다. 목차·결정 로그·일기 같은 핵심 파일은 절차서(커넥터 경유)와 스크립트(로컬)에서 공통입니다.

#### 실행 환경(host)

대화 로그 읽기(일기 보충용)와 일정 가져오기는 `scripts/work_host.py`가 담당합니다. 설정의 `host`(환경 변수 `WORK_AGENT_HOST`로도 지정 가능)는 `claude-code`(기본)·`antigravity`·`codex`·`cursor`입니다. 진입점별 차이는 다음과 같습니다.

| host | 전용 스킬의 복사 위치 | 세션 시작 시의 컨텍스트 | 대화 로그 보충 |
|---|---|---|---|
| `claude-code` | `~/.claude/skills`(`CLAUDE_CONFIG_DIR`가 있으면 그 아래) | 플러그인의 `hooks/hooks.json`. 훅이 동작하지 않으면 `agent-core`에 따라 직접 읽음 | 가능 |
| `antigravity` | `~/.gemini/config/skills` | 최상위의 `hooks.json`(확인됨. macOS 앱). 없으면 `rules/AGENTS.md`에 따라 스스로 읽음 | 불가 |
| `codex` | `~/.agents/skills` | `hooks/codex.json`(사용자가 한 번 신뢰했을 때만). 없으면 `agent-core`에 따라 스스로 읽음 | 불가 |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json`(실기 미확인). 없으면 `agent-core`에 따라 직접 읽음 | 불가 |

`memory_boot.py`는 `--host <진입점>`과 `--format <claude|antigravity|cursor>`를 받습니다(생략하면 설정의 host). 대화 로그 읽기는 Claude Code만 가능하며, 다른 진입점에서는 이유를 붙여 멈추고(`diary_backfill.py`는 `ok: false`) 대화 중의 기록이 기본이 됩니다.

- 대화 기록의 읽기 위치(claude-code만): `~/.claude/projects/<프로젝트>/*.jsonl`(`CLAUDE_CONFIG_DIR`가 있으면 그 아래)
- 일정 가져오기: 절차서(에이전트)가 일정 연결 대상에서 읽어 JSON 파일(설정 `paths.calendar_events`)에 둡니다. 스크립트는 외부 서비스를 호출하지 않습니다

##### Claude Code의 hooks(`hooks/hooks.json`)

- `SessionStart`: 매번 세션을 시작할 때 기억 폴더의 요점(설정 파일·목차·결정 로그의 최근 줄·확인 메모의 미해결 항목·일기 유무)과 기억을 쓰는 규칙, 출력 형식 규칙(원본은 `scripts/output_format.py`)을 하나로 묶어 넣습니다(`scripts/hook.py`). 기억 폴더가 정해지지 않았다면 대화 시작에 초기 설정(setup 절차서)을 시작하라는 지시를 한 줄, 커넥터를 통하는 설정이라면 읽기·쓰기 규칙을 넣습니다. 출력은 약 6000자까지입니다. 환경 변수 `WORK_AGENT_MEMORY_BOOT=0`으로 기억 부분만 멈출 수 있습니다(출력 형식 규칙은 들어갑니다)
- `timeout`을 걸고, 스크립트 쪽에서 예외를 잡아 항상 정상 종료하므로 실패해도 대화는 멈추지 않습니다
- 명령은 `python3`를, 없으면 `python`을 쓰는 방식입니다(`python3 ... || python ... || true`). Windows에서는 Claude Code가 hooks를 Git for Windows의 bash로 실행한다는 전제이며, `-X utf8`로 일본어 입출력에 맞춥니다. Microsoft Store의 `python3` 대용(실체가 없는 실행용 별칭)이 먼저 발견되는 환경에서는 `python`으로 전환됩니다. `${CLAUDE_PLUGIN_ROOT}`는 플러그인의 위치로 바뀝니다. 이전 방식으로 `~/.claude/settings.json`에 등록한 항목이 남아 있으면 기억의 요점이 두 번 들어가므로 `setup.py --claude-autoload off`로 제거하세요(`doctor.py`가 알려 줍니다).

경과 시간의 지표 이름과 일일 노트의 이름은 host별로 다릅니다(기록은 섞지 않음). 구현은 `scripts/work_host.py`. Claude Code의 대화 로그 형식은 공개 사양이 아니므로, 읽을 수 없는 형식을 만나면 이유를 붙여 멈춥니다.

업무 후속 관리·자격증 학습의 사용법은 `docs/work-follow.md`. Windows에서 스크립트를 실행할 때는 일본어 입출력에 맞추기 위해 `python -X utf8`을 사용합니다.

### Codex에서 사용하기

OpenAI Codex(앱이든 CLI든)의 플러그인으로 사용할 수 있습니다. Claude Code용 `.claude-plugin/marketplace.json`도 그대로 읽을 수 있지만, Codex용으로 `.codex-plugin/plugin.json`과 `.agents/plugins/marketplace.json`도 두었습니다.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

앱에서는 `/plugins`에서 같은 마켓플레이스를 추가하고 Personal Work Agent를 설치합니다. 플러그인 상세 화면을 열어 **設定を始める**("설정을 시작해줘")를 누릅니다. 새 대화에서 「**設定を始める**」라고 말을 걸어도 시작할 수 있습니다(CLI에서는 이쪽). 절차서는 `personal-work-agent:setup` 같은 이름으로 나열됩니다. 초기 설정 스크립트는 `--host codex`를 붙여 실행됩니다(절차서가 붙입니다).

다른 점:

- 세션 시작 훅(`hooks/codex.json`)은 Codex 데스크톱 앱에서 수동으로 넣었을 때만 작동하며, `/hooks`에서 한 번 "신뢰한다"고 답해야 합니다. 신뢰하지 않거나 CLI일 때는 `agent-core` 절차서에 따라 에이전트가 `memory_boot.py --print --host codex`를 스스로 실행하여 읽습니다. 훅으로 들어가는 컨텍스트는 약 3000자까지로 잘립니다
- 나만의 스킬의 복사 위치는 `~/.agents/skills`
- 점검은 `python3 -X utf8 scripts/doctor.py --host codex`
- 세션 시작 훅은 `scripts/hook.py`를 호출합니다. 기억 폴더의 데이터 경계 밖에 두어야 하는 프로젝트 절차 등의 지시를, 폴더의 내용과 따로 전달합니다. Claude Code, Cursor, Antigravity, 수동 `--print` 경로에서도 같다

할 수 없는 것: 대화 로그 보충(`diary_backfill.py`)은 Claude Code 전용입니다.

### Cursor에서 사용하기

Cursor 플러그인으로 사용할 수 있습니다. 저장소 최상위의 `.cursor-plugin/plugin.json`이 정의 파일이며, 스킬은 `skills/`, 세션 시작 훅은 `hooks/cursor.json`을 읽습니다. 아직 Cursor 마켓플레이스에는 올라 있지 않으므로 로컬 폴더에 두고 사용합니다.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Cursor를 다시 열고(또는 "Developer: Reload Window" 실행), 새 대화에서 "**설정 시작**"이라고 말을 겁니다.

다른 점:

- 세션 시작 훅(`hooks/cursor.json`)은 기억 폴더의 요점을 `additional_context`로 전달합니다. Cursor 쪽 동작은 실기에서 확인하지 못했습니다. 들어오지 않으면 에이전트가 `agent-core` 절차서에 따라 `hook.py session-start --host cursor --print`를 직접 실행해 읽습니다
- 나만의 스킬의 복사 위치는 `~/.cursor/skills`입니다
- 대화 로그 다시 읽기(`diary_backfill.py`)는 Claude Code에서만 가능합니다

## 개발자용

### 구성

- `SPEC.md` — 구상·각 부분의 의미·지켜야 할 약속
- `.claude-plugin/plugin.json`·`marketplace.json` — Claude Code의 플러그인 정의(원본). 최상위의 `skills/`가 자동으로 로드됩니다
- `.antigravity-plugin/plugin.json`·`hooks.json`·`rules/AGENTS.md` — Antigravity용 정의·세션 시작 훅·상시 규칙(이름·버전은 위와 동일)
- `.codex-plugin/plugin.json`·`.agents/plugins/marketplace.json`·`hooks/codex.json` — Codex용 정의·마켓플레이스·세션 시작 훅(이름·버전은 위와 동일). 세션 시작은 `hook.py`을 실행합니다.
- `skills/` — 절차서(하나의 플러그인으로 통합됨)
  - 기억(규범은 `memory-conventions`가 원본)
    - `memory-conventions` — 기억을 읽고 쓰는 규범(설정 파일, 원본을 정하는 방법, 읽는 순서, 쓰는 위치와 형식, 출처와 확실성). 어떤 환경에서도 원본
    - `memory-index` — 기억 전체의 목차(index)를 만들고 유지하는 방법
    - `dreaming` — 밤 기억 정리
    - `dream` — Claude Code·Codex 자체 메모리(auto memory 등)의 정리(memory-dreaming의 사본. 기억 폴더의 `dreaming`과는 별개)
  - `briefing` — 아침의 "오늘의 일정"을 기억 폴더와 설정으로 구성하여 전달합니다. 실행시키는 것은 진입점의 정기 실행(`docs/scheduling.md`)
  - `mail-check` — 받은편지함을 읽고 답장이나 대응이 필요한 메일만 최대 5줄로 알려 줍니다(읽기만. 전송·답장·삭제·정리는 하지 않음). 아침의 "오늘의 일정"에도 끼워 넣을 수 있습니다. 실행시키는 것은 진입점의 정기 실행
  - `ai-usage` — 1주일 동안 AI를 무엇에 얼마나 썼는지를 일정표 형태와 분류별 원그래프의 HTML 한 장으로 만듭니다(`scripts/ai_usage.py`. 대화 내용은 넣지 않으며, 파일은 이 PC 안에만 있음)
  - `setup` — 초기 설정(첫 인터뷰). 기억 폴더를 "새로 만들기"인지 "이미 있음"인지 확인하고, 위치를 사용자가 고르고(찾은 위치를 중립적으로 나열), 첫 구성을 만들고, 기억 정리의 정기 실행을 고릅니다
  - `work-setup` — `setup`에 이어지는 설정(호칭·정기 실행 목록·도구·일정과 메일 처리). `setup`에서 멈추지 않고 이어집니다
  - `agent-core` — 에이전트의 역할과 약속의 토대(말투·일정·메일·되돌릴 수 없는 작업·외부 본문의 취급·진입점의 교체 가능성)
  - `work` — 분야별 절차(업무 기록). 고유한 이름이나 위치는 설정 파일에서 정합니다. 프로젝트의 기억도 검색하고 모순이 없는지 확인합니다.
  - 업무 후속 관리(채팅·메일·일정의 연결 대상은 설정에서 고릅니다. Slack·Outlook은 예시 중 하나이며 Google Chat·Gmail·Google 캘린더 등도 고를 수 있음): `work-organize`
  - 자격증 학습: `study-input`·`study-practice`
  - 에이전트 자기 개선: `self-improvement`(평일 16:40에 일기에서 고칠 점을 제안. 제안이 없는 날은 조용함)
  - 스킬 개발: `skill-architecture`·`skill-harness`·`skill-test`, 틀 `skill-template`
  - 기타: `visualize`
- `scripts/` — 초기 설정(`setup.py`)·세션 시작 시 읽기(`memory_boot.py`)·일기 보충(`diary_backfill.py`)·주간 AI 사용 그림(`ai_usage.py`)·검색 등의 Python. 기억 폴더의 위치와 폴더 이름은 `scripts/work_config.py`가 설정에서 읽습니다
- `scripts/`에는 프로젝트 기억 검색·모순 확인(`recall_project.py`), Excel·PDF 원본 카드(`source_cards.py`)도 있습니다
- `skills/*/references/` — 절차서가 참조하는 세부 규칙(기억 정리·학습 등)
- `commands/start.md` — 슬래시 명령 `/personal-work-agent:start`(초기 설정 시작)
- `install.sh`·`install.ps1` — 터미널에서 설치하는 한 줄 설치 프로그램(플러그인 추가·초기 설정·점검). `scripts/doctor.py`는 점검
- `hooks/` — 훅의 정의. `codex.json`(Codex용)과 `cursor.json`(Cursor용). `hooks.json`(Claude Code용. 플러그인을 설치하면 자동으로 읽힘). Antigravity용은 최상위의 `hooks.json`
- `examples/` — 스크립트용 설정의 틀(`config.example.json`), 성장한 기억 폴더의 견본([sample-vault/](examples/sample-vault/README.md). 가상 인물의 5일치)
- `templates/` — 기억 파일의 틀(목차·결정 로그·확인 메모·일기·목표·설정, 폴더별 `README.md`). 설정의 틀 `settings.md`는 기억·분야별 설정과 업무 후속 관리·스크립트의 설정을 한 파일로 합쳐 두었습니다
- `docs/` — 업무 후속 관리·자격증 학습의 사용법(`work-follow.md`), 밤·아침 정기 실행의 실행 방법(`scheduling.md`), 클라우드·팀에서의 자동 도입(`cloud.md`), 전체 구성도(`images/architecture.png`), 도입 메모(`import-notes.md`) 그 밖에: 현재 기본 형태의 본보기(`defaults.md`), 부품 지도(`components.md`), 업데이트 뒤 설정을 유지하는 방식(`upkeep.md`).

### 테스트

`scripts/`의 Python(표준 라이브러리만 사용, 약 13,700줄)을 자동 테스트 649건으로 확인하고 있습니다. GitHub Actions에서 Linux(Python 3.9·3.13)와 Windows(Python 3.13)의 3개 환경에서 매번 실행합니다.

```
python3 -X utf8 -m unittest discover -s tests
```

## 상태(동작 확인)

버전 0.37.0. 공개 저장소(MIT 라이선스). Google AI Challenge(Google Japan) 일하기·배우기 부문 응모작.

**동작하는 것**(자동 테스트로 확인. 테스트는 Linux의 Python 3.9·3.13과 Windows의 Python 3.13에서 실행됨)

- 초기 설정(`setup.py`·"설정 시작"): 기억 폴더의 위치 선택, 첫 파일 생성, 기존 기억 폴더의 실제 이름 따르기, 연결 대상(`--chat`·`--mail`·`--calendar`) 설정
- 점검(`doctor.py`)과 한 줄 설치 프로그램(`install.sh`): 구문·선택지·출력을 자동 테스트로 확인
- 기억 엔진: 세션 시작 시 읽기(`memory_boot.py`), 일기 보충(`diary_backfill.py`), 검색·밤 정리의 상태 관리
- 업무 후속 관리·자격증 학습 기록(연결 대상은 설정에서 고름. 기본은 미설정)
- 견본 기억 폴더 [examples/sample-vault/](examples/sample-vault/README.md)(점검·기억 읽기 자동 테스트의 대상)
- 기억 폴더 안 위치의 기본값(`work/`·`tasks.md`·`.agent/`)

**아직 실기에서 확인하지 못한 것**

- Windows 설치 프로그램(`install.ps1`): 구문과 선택지 점검까지. 실제 Windows에서의 전체 실행은 미확인
- Antigravity: macOS 앱에서 플러그인 로딩·"설정 시작"·세션 시작 훅·"오늘의 일정"·자기 개선·AI 사용 그림·도해까지는 확인 완료(데모 영상 촬영). `agy plugin install`로의 설치와 Windows는 미확인
- Codex에서의 대화: CLI에서 설치와 절차서 로딩까지는 확인했으나, 실제 대화·훅의 신뢰·앱에서의 설치는 미확인
- Cursor: 플러그인 로딩·세션 시작 훅·대화는 확인하지 못했습니다(Cursor 문서에 맞춰 만들기만 했습니다)
- 정기 실행(밤 정리): `docs/scheduling.md`에 Claude·Codex·Antigravity 앱의 정기 실행 만드는 법을 적어 두었지만, 실기에서의 전체 실행은 미확인
- Claude Code 대화 로그 읽기: 형식이 공개 사양이 아니므로, 읽을 수 없는 형식을 만나면 이유를 붙여 멈추도록 만들어 두었습니다

**앞으로**: 작성자 이외의 사용자에 의한 시험 사용과, 위의 미확인 진입점의 실기 확인. 업무 후속 관리·자격증 학습·스킬 개발의 절차서는 작성자가 예전부터 사용하던 다른 플러그인에서 범용 부분을 가져온 것입니다(`docs/import-notes.md`).

## 라이선스

MIT 라이선스(`LICENSE`).

## 유래

작성자가 매일의 업무에서 사용하는 에이전트에서 누구나 쓸 수 있는 부분을 꺼내 범용화한 것입니다. 원래의 개인 데이터나 개인 절차의 세부 사항은 포함하지 않습니다.
