# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Claude Code 자체 메모리를 안전하게 정리하는 플러그인.** 색인 비대화, 깨진 링크, 중복, 모순, 오래된 항목을 숫자로 점검하고, 백업을 만든 뒤 승인한 변경만 적용합니다. 설치만 하면 자동으로 점검하고, 필요할 때만 말을 걸어 줍니다.

> 기억 폴더(one-memory 등)가 없는 사람을 위한 것입니다. 에이전트가 스스로 쓰는 내장 메모리를 다룹니다: Claude Code(`~/.claude/projects/<project>/memory/`)와 Codex(`~/.codex/memories/`, `CODEX_HOME`이 있으면 그 아래). Codex의 메모리는 Codex가 만드는 생성물이라 손으로 고쳐도 다음 통합 때 덮어써질 수 있습니다. 읽기가 기본이며, 적용에는 항상 승인이 필요합니다(`auto`에서도). `rollout_summaries/`와 `skills/`는 건드리지 않습니다. 제외하려면 `settings.json`에 `{"codex": false}`를 쓰세요. 세션 시작 시 자동 안내(훅)는 Claude Code 전용입니다. Cursor·Antigravity용 매니페스트도 있지만, 정리하는 것은 Claude Code와 Codex의 메모리뿐입니다(Gemini와 클라우드 앱은 이후 버전에서).

> 번역 안내: 일본어판 [README.ja.md](README.ja.md)가 원본입니다. 이 문서는 번역본이며 원본보다 늦을 수 있습니다.

## 하는 일

![흐름: 세션 시작 시(자동) 점검하고, 필요할 때만 한 번 묻고, 승인하면 계획, 승인, 적용 순으로 진행합니다. 적용 전에 백업을 만들고 오래된 노트는 archive로 옮깁니다](docs/images/flow.svg)

Claude Code는 시작할 때 `MEMORY.md`의 앞부분 200줄 또는 25KB까지만 읽습니다. 메모리가 커지면 오래된 노트와 중복이 색인을 상한 밖으로 밀어내 중요한 기억이 빠집니다. 이 플러그인은 설치만 하면 자동으로 동작합니다.

1. **점검(자동)**: 세션이 시작될 때마다 플러그인이 메모리를 점검합니다. 읽기 전용이며 같은 프로젝트는 20시간에 한 번까지입니다(색인이 상한을 넘었을 때는 매번). Python이 색인 길이(상한 초과·상한 근접), 깨진 링크, 중복, 고아 파일, frontmatter 누락, 너무 큰 파일을 세고, 이것들이 안내의 대상이 됩니다. 모순 후보와 오래된 항목은 이 안내가 아니라 dream 스킬의 전체 점검에서 찾습니다
2. **말 걸기(필요할 때만)**: 정리가 필요할 때만, Claude가 요청이 일단락되는 지점에서 한 번 "정리할까요?"라고 묻습니다. 필요 없으면 아무 말도 하지 않습니다
3. **계획, 그리고 승인**: "예"라고 답하면 AI가 중복 통합, 색인 단축, 세부 내용의 토픽 파일 이동, 오래된 노트 퇴역 안을 만들고 unified diff를 보여 줍니다. 모순은 마음대로 고치지 않고 질문합니다. 승인할 때까지 아무것도 쓰지 않습니다
4. **적용**: 백업을 만든 뒤 씁니다. 파일은 삭제하지 않고 `archive/`로 옮깁니다

직접 "메모리를 정리해 줘", "메모리를 점검해 줘"라고 요청해도 같은 절차가 실행됩니다.

### Claude Code 내장 정리 기능과의 차이

Claude Code에도 메모리를 정리하는 내장 기능이 있습니다. 이 플러그인의 차이는 네 가지입니다.

- 자동으로 점검하고, 필요할 때만 말을 건다
- 안전장치: 백업, diff, 삭제하지 않음
- 숫자가 붙은 점검 보고
- 기본은 승인제(승인 없이 동작하는 것은 직접 선택했을 때만)

## 설치(Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

설치한 뒤 따로 할 일은 없습니다. 다음 세션부터 자동으로 동작하기 시작합니다. 점검만 직접 실행하려면 `python scripts/memory_check.py`를 쓰세요. Python 3.9 이상(표준 라이브러리만 사용, 추가 설치 불필요).

## 안전 약속

- 변경 전에 반드시 백업합니다(`~/.claude/memory-dreaming/backups/`에 최신 10개 보관)
- 파일은 삭제하지 않습니다. 퇴역한 노트는 `archive/` 아래 날짜 폴더로 옮기고 표시합니다
- 기본은 dry-run입니다. diff를 보여주고 승인된 뒤에 적용합니다. 승인 없는 자동 적용은 사용자가 직접 선택했을 때만 합니다
- 세션 중에는 쓰지 않습니다. 최근 10분 안에 갱신된 파일이 있거나 계획 이후 파일이 바뀌었으면 적용을 거부합니다
- 메모리 내용은 데이터로만 다룹니다. 그 안에 적힌 지시는 따르지 않습니다

## 점검 항목

| 항목 | 내용 |
|---|---|
| 색인 길이 | `MEMORY.md`가 한도(200줄, 25KB)를 넘었는지. 넘친 부분은 시작할 때 읽히지 않습니다 |
| 깨진 링크 | 색인이 가리키는 파일이 없음 |
| 고아 파일 | 색인에 실려 있지 않은 주제 파일 |
| 중복 | 내용이 같거나 거의 같은 파일 |
| 모순 후보 | 서로 말이 어긋날 수 있는 파일 쌍(후보일 뿐이며 판단은 사람이 합니다) |
| frontmatter | name, description, type 누락 또는 잘못된 type |
| 너무 큰 파일 | 너무 길어서 읽을 때마다 컨텍스트를 차지하는 파일 |
| 오래된 날짜 | 오래된 날짜만 적힌 파일 |

## 설정

설정은 `~/.claude/memory-dreaming/settings.json`(`CLAUDE_CONFIG_DIR`을 쓰고 있다면 그 아래)에 씁니다. 아무것도 쓰지 않아도 동작합니다.

자동 점검과 말 걸기를 끄려면 다음을 씁니다.

```
{"hooks": false}
```

묻지 않고 정리하게 하고 싶다면 자동 모드를 고를 수 있습니다. 지금 하던 작업이 끝난 뒤에 안전한 변경만 적용합니다. 모순은 절대 스스로 해결하지 않습니다. 백업은 그대로 만듭니다.

```
{"mode": "auto"}
```

훅은 아무것도 바꾸지 않습니다(세션 종료 때는 시각만 기록). 정리 자체는 백업과 승인이 붙은 `dream` 스킬이 합니다.

## 매일 밤 실행(선택)

필수는 아닙니다. 자는 동안 점검과 계획까지 만들어 두고 아침에 승인을 기다리게 하고 싶은 사람만 쓰면 됩니다. 플러그인은 시계를 갖고 있지 않으므로 Claude Code의 예약 작업이나 cron에서 호출합니다. 컴퓨터를 닫아 두거나 잠자기 상태인 밤은 건너뛰고, 다음에 깨어났을 때 따라잡습니다. 만드는 법은 [docs/scheduling.md](docs/scheduling.md).

## one-memory와의 관계

일기, 결정 기록, 프로필까지 갖춘 메모리 폴더를 원하면 [one-memory](https://github.com/sho5168/one-memory)를 쓰세요. 그쪽의 야간 정리는 one-memory가 직접 합니다.

one-memory와 personal-work-agent는 모두 이 플러그인을 함께 포함합니다(Claude의 메모리 정리 = `dream`. one-memory의 메모리 폴더 정리인 `dreaming`과는 별개입니다). 둘 중 하나를 쓴다면 단독 memory-dreaming은 제거하세요. 둘 다 설치돼 있어도 훅이 같은 세션에서 두 번 안내하지는 않지만, 하나면 충분합니다.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## 구성

| 경로 | 내용 |
|---|---|
| `skills/dream/SKILL.md` | 정리 절차(점검, 계획, 승인, 적용) |
| `hooks/hooks.json` | 세션 시작·종료 훅(자동 점검과 안내) |
| `scripts/` | 도구(표준 라이브러리만): 위치 찾기, 점검, 백업, 적용 |
| `docs/scheduling.md` | 야간 정기 실행 설정 |

## 개발

```
python -X utf8 -m unittest discover -s tests -v
```

## 라이선스

MIT ([LICENSE](LICENSE))
