# ScamShield

한국어 통화의 보이스피싱 여부를 판단하고 탐지 시 분석과 대응 안내를 제공하는 졸업프로젝트다. 목적과 합의된 MVP 범위는 [프로젝트 컨텍스트](docs/project-context.md)에 있다.

현재 구조는 **Jev Supervisor → 통화 분석 / URL 분석**이다. Supervisor의 Jev는 새 입력을 라우팅한다. 통화 경로에서는 기존 Jev가 F1~F6을 감지하고 Claude Haiku가 맥락을 분석해 통화 상태(위험·주의·정상)와 점수를 만든다. 조회 경로에서는 별도 Haiku 에이전트가 채팅의 URL은 Google Safe Browsing 도구로(offline은 Mock), 계좌·전화번호는 사기 목록 Mock 도구로 조회한다. 두 경로를 함께 실행할 수 있다. [Supervisor·채팅 계약](docs/design/supervisor-and-chat.md), [통화 계약](docs/design/state-and-graph.md), [작업·검증 기록](openspec/changes/jev-supervisor-url/work.md)을 따른다.

![컴파일된 Supervisor LangGraph](docs/architecture/supervisor-langgraph.png)

위 이미지는 실제 컴파일한 상위 그래프와 `call_agent` 내부를 함께 펼친 것이다([Mermaid 원본](docs/architecture/supervisor-langgraph.mmd)). `call_agent` 박스 안의 **`detect_states · Jev` → `judge_states · analysis_agent · Haiku` → `finalize`**가 기존 감지·분석·대응 경로다. 분석이 필요 없는 상태는 `skip`으로 건너뛴다. [통화 그래프만 따로 보기](docs/architecture/scamshield-langgraph.png)도 가능하다.

```mermaid
flowchart TD
    INPUT[새 STT / 새 채팅] --> SUP[Supervisor: Jev 라우팅]
    SUP -->|STT·일반 채팅| CALL[call_agent: 통화 분석]
    SUP -->|새 URL·번호| URL[lookup_agent: URL·번호 조회]
    CALL --> DETECT[Jev: F1~F6 감지]
    DETECT --> ANALYSIS[analysis_agent: Haiku 맥락 분석]
    ANALYSIS --> SCORE[통화 상태·점수]
    URL --> TOOL[check_url: Google Safe Browsing<br/>check_account·check_phone: Mock]
    TOOL --> RESULT[위험 / 확인 불가 / 조회 오류]
```

이 Mermaid는 역할을 풀어 쓴 설명이다. STT와 URL·번호가 함께 오면 실제 상위 그래프는 통화 분석 후 조회를 실행한다. 통화 경로는 상태가 없거나 F3·F5만 보류되면 Haiku를 건너뛴다. 위험 목록에서 조회되지 않은 URL은 안전이 아니라 `unknown`이다.

## 에이전트 파일 안내

| 파일 | 역할 |
|---|---|
| [supervisor.py](scamshield/agents/supervisor.py) | Jev의 call/url 판단을 받아 라우팅하고 채팅 ID별 처리 상태 관리 |
| [call_agent.py](scamshield/agents/call_agent.py) | 기존 통화 그래프·상태 라우팅·점수 계산 |
| [jev_agent.py](scamshield/agents/jev_agent.py) | Supervisor 질문 2개와 기존 F1~F6 감지용 Jev 호출 |
| [analysis_agent.py](scamshield/agents/analysis_agent.py) | Haiku의 상태별 맥락 분석·대응·F1/F3 조회 도구 호출 |
| [url_agent.py](scamshield/agents/url_agent.py) | 채팅 URL·계좌·전화번호 추출과 Haiku 조회 Tool Calling |
| [interfaces.py](scamshield/agents/interfaces.py) | 에이전트 Protocol·통화 offline 대역 |

공통 데이터 구조는 [state.py](scamshield/state.py), 조회 도구는 [tools 패키지](scamshield/tools/__init__.py), Claude 전송은 [llm.py](scamshield/llm.py)에 둔다. 기존 BE의 `scamshield.graph.build_pipeline` import도 유지한다.

## URL 조회 도구

도구 코드는 scamshield/tools/에 둔다. url.py는 실제 조회·캐시·URLLookup 어댑터, mock.py는 Mock, schemas.py는 모델 스키마, registry.py는 실행 레지스트리다. 기존 `from scamshield.tools import check_url`은 유지한다.

실행 환경에 SAFE_BROWSING_API_KEY 또는 GOOGLE_SAFE_BROWSING_API_KEY를 설정한다(앞 이름 우선). .env는 자동 로드하지 않으므로 `uv run --locked --env-file .env python ...`으로 실행한다. offline URL 분석은 키와 무관하게 Mock이다.

`check_url("https://example.com/")`은 Google v5 응답을 status·detail·is_mock·cache_expires_at으로 변환한다. 위험 목록 조회는 flagged, 미조회는 not_found, 입력·키·통신·응답 실패는 error다. 실패에 Mock을 대신하지 않는다. 기존 backend url_analyses 구조를 유지하고 선택적인 tool.cache_expires_at은 Google 캐시의 UNIX 만료 시각이다. [상세 계약](docs/design/supervisor-and-chat.md)을 따른다.

## 작업 시작

[AGENTS.md](AGENTS.md) → [docs/index.md](docs/index.md) → [공통 작업 흐름](docs/harness/workflow.md) 순서로 시작한다. 필요한 주제 문서와 진행 중인 작업은 각 인덱스에서 찾는다.

변경별 요구·설계·작업 진행·검증은 [OpenSpec 인덱스](openspec/index.md)에서 관련 change를 찾아 확인한다.

Codex와 Claude Code는 같은 AGENTS·문서·스킬 원본을 사용한다.

| 도구 | 작업 안내 | 스킬 진입점 | 직접 호출 |
|---|---|---|---|
| Codex | [AGENTS.md](AGENTS.md) | `.agents/skills/` | `$scamshield-work-cycle`, `$scamshield-docs-sync`, `$scamshield-github-templates`, `$scamshield-create-issue` |
| Claude Code | [CLAUDE.md](CLAUDE.md)에서 AGENTS를 import | `.claude/skills/`의 원본 폴더 링크 | `/scamshield-work-cycle`, `/scamshield-docs-sync`, `/scamshield-github-templates`, `/scamshield-create-issue` |

Claude Code의 작업 안내는 `CLAUDE.md`의 `@AGENTS.md` import로 연결하고, 스킬 내용·스크립트의 단일 출처는 `.agents/skills/`에 두며 `.claude/skills/`에는 원본을 읽어 적용하는 Claude Code 래퍼 스킬을 둔다. 사용 방식의 근거는 [공식 import 안내](https://code.claude.com/docs/en/memory#share-one-file-with-other-coding-tools)와 [공식 스킬 안내](https://code.claude.com/docs/en/skills#where-skills-live)에 있다. Claude Code 세션에서 `/context`로 작업 안내의 로드를 확인하고 `/` 메뉴에서 스킬을 확인할 수 있다. 스킬이 목록에 나타나지 않으면 AGENTS 또는 CLAUDE의 링크로 원본 지침을 직접 읽고 적용한다.

## Python 개발 환경

Python 3.12와 uv를 사용한다. 의존성은 pyproject.toml과 uv.lock으로 관리하고 .python-version은 기본 Python 버전을 지정한다.

```sh
uv sync --locked
uv lock --check --offline
```

.venv, IDE 개인 설정(.idea), 실행 캐시와 .env는 Git에서 제외한다.

## CLI 실행

API 없이 연결 흐름을 확인한다. Jev·Haiku 모두 명시적인 대역이며 실제 모델 검증이 아니다.

```sh
uv run --locked python -m scamshield --offline --auto
```

Supervisor를 포함한 STT 실행, URL 전용 채팅, 혼합 입력은 다음과 같다. `--chat`은 Supervisor를 자동으로 사용하며 여러 번 지정할 수 있다.

```sh
uv run --locked python -m scamshield --offline --supervisor --auto
uv run --locked python -m scamshield --offline --chat "https://safe-account-check.example/"
uv run --locked python -m scamshield --offline --text "지금 송금하세요." --chat "https://example.com/"
```

실제 모델을 사용하려면 [.env.example](.env.example)의 이름에 맞춰 로컬 `.env`에 키를 등록한다. Anthropic 키를 `ANTHROPIC_API_KEY=` 뒤에, [TypeSafe 콘솔](https://console.typesafe.ai/keys)에서 발급한 키를 `TYPESAFE_API_KEY=` 뒤에 입력한다. 키 자체만 넣으며 `Bearer `는 붙이지 않는다. `.env`는 Git에서 제외되고 자동으로 읽지 않는다.

```dotenv
ANTHROPIC_API_KEY=
TYPESAFE_API_KEY=
TYPESAFE_BASE_URL=https://api.typesafe.ai
TYPESAFE_DEFAULT_MODEL=jev-latest
```

Jev 설정 이름과 기본값은 [TypeSafe 공식 기준](https://docs.typesafe.ai/sdk/python/api/constants)에 맞췄다. 실제 연결은 표준 HTTP를 사용한다. Haiku는 `anthropic` SDK로 `claude-haiku-5-5`를 부른다. 두 키는 시작할 때 모두 확인하며 하나라도 비면 `config` 오류로 멈춘다. 키·인증 헤더·API 오류 본문을 출력하거나 커밋하지 않는다.

```sh
uv run --locked --env-file .env python -m scamshield --auto
uv run --locked --env-file .env python -m scamshield --text "안전계좌로 지금 송금하세요."
```

`--auto` 없이 실행하면 세 번 입력받으며 Enter는 준비된 문장을 사용한다. 화자 표시가 없는 입력은 `[상대]` 말로 본다. `--text`는 STT 결과에 해당하는 텍스트 한 건을 입력한다. CLI는 대화와 agent 상태를 직접 들고 요청을 이어 보낸다. Graph 입력 인터페이스는 다음과 같다.

```python
import time

from scamshield.graph import build_pipeline
from scamshield.state import NewLine

pipeline = build_pipeline()  # offline=True면 키 없는 대역
outcome = pipeline.analyze([], [NewLine(seq=1, text="[상대] 완성된 STT 텍스트")], None, time.time())
next_state = outcome.state  # 다음 요청의 state로 넘긴다
```

결과 `AnalysisOutcome`은 `analysis_status`(completed/failed), `failures`, 위험도·점수·안내·근거·이번 분석·다음 `state`다. 실패가 남고 기존 risky가 없으면 status·score는 None이다. 정상 0점으로 대체하지 않는다. 직접 근거 `evidence_seqs`와 보조 맥락 `context_seqs`를 구분한다. 호출자는 전체 history와 최신 state를 보관한다.

진행 상태는 선택적 콜백으로 받는다. 아래 예시는 agent 이벤트 확인이며 실제 화면·서버 전송은 별도 연결이 필요하다.

```python
events = []
outcome = pipeline.analyze(
    [], [NewLine(seq=101, text="[p1] 지금 송금하세요.")], None, time.time(),
    on_progress=lambda event: events.append(event.model_dump()),
)
# events: analyzing 시작/시도들 → completed 또는 failed
```

실패한 통화 감지·상태 분석은 최초 시도 후 최대 3회 추가 재시도한다. 성공한 다른 상태는 반복하지 않는다. 원문 번호가 있는 `history: list[NewLine]`를 권장하며 문자열 이력은 state의 번호 대응으로 복원한다. 번호 없는 과거 이력에서 번호를 추측하지 않는다. 전체 대화상 줄 위치를 실제 seq로 검증·변환하고 선택된 근거만 반환한다.

새 Supervisor API는 다음처럼 사용한다. `history`는 대화 원문, `state`는 이전 판단과 처리 기록이며 서버가 각각 보관한다. agent는 요청 사이에 둘을 자체 저장하지 않는다.

```python
import time

from scamshield.graph import build_supervisor_pipeline
from scamshield.state import ChatMessage, NewLine

pipeline = build_supervisor_pipeline(offline=True)
history, state = [], None
chat = [ChatMessage(id="msg-1", seq=1, text="https://example.com/")]
first = pipeline.analyze(history, [], state, time.time(), chat=chat)
state = first.state
history.extend(line.text for line in first.appended_lines)

# 원래 채팅을 다시 보내도 완료한 ID는 재조회하지 않는다. 새 STT는 계속 분석한다.
second = pipeline.analyze(
    history, [NewLine(seq=2, text="[p1] 지금 송금하세요.")], state, time.time(), chat=chat,
)
assert second.routes == ["call"]
```

채팅 원문을 삭제할 필요는 없다. 서버가 안정적인 `id`, STT·채팅 공통 `seq`, 최신 응답 state를 보관한다. state의 `chat_receipts`가 경로별 완료 여부를, `url_cache`가 통화 내 조회 결과를 가진다. 실패 URL은 다음 전달 때 재시도하고 성공한 URL은 재사용한다. 응답은 통화 결과 `call`과 `url_analyses`·`lookup_analyses`를 별도로 제공한다. 서버는 `appended_lines`의 history 추가와 state 갱신을 함께 저장하고 같은 방의 동시 요청을 직렬화해야 한다. 자세한 책임·재시도 한계는 [계약](docs/design/supervisor-and-chat.md)에 있다.

캐시 권한 문제가 있으면 `uv --cache-dir .venv/uv-cache run ...`으로 실행한다. Windows에서 uv가 PATH에 없고 로컬 가상환경에 설치되어 있다면 `.venv\Scripts\python.exe -m uv`를 사용할 수 있다. 한글 출력은 `python -X utf8 -m scamshield ...`로 실행할 수 있다.

## 현재 범위

2AS의 Gemini 경로와 `voice_phishing` 질문을 뺐다. 기존 감지·보류·상태별 동시 판단·보정·점수 규칙을 유지한다. 통화 감지·상태 분석의 일시 오류와 출력/근거 오류는 최대 3회 추가 재시도한다. 인증·설정·요청 거부는 즉시 실패한다. SDK 자동 재시도와 offline 대체는 없다. URL 도구는 Google Safe Browsing을 사용하고 나머지 도구는 Mock이다. 원문에서 확인한 조회 값과 flagged 근거를 보존한다.

CLI는 분석 중·재시도·분석 실패를 표시하며 실패가 있으면 종료 코드 1을 반환한다. 기존 위험 안내는 실패에도 유지한다. 실제 BE·프론트 진행 이벤트 연결은 후속이다. 누적 재시도로 기존 BE HTTP 55초 제한을 넘을 수 있으므로 연결 시 HTTP·작업 임대 시간을 함께 조정해야 한다. 상세 계약과 테스트 근거는 [State·Graph](docs/design/state-and-graph.md)와 [현재 work](openspec/changes/analysis-failure-handling/work.md)를 따른다.

통화 상태 저장과 화자·상대 구분은 BE `agent-bridge`가 맡는다. CLI의 세 입력 제한은 데모 설정이다. URL 이외의 실제 tool API와 KorCCVi 평가는 후속 범위다.

Supervisor와 채팅 ID 중복 제외, URL 전용 Tool Calling을 추가했다. 기존 통화 API와 CLI 기본 동작은 유지하며 Supervisor는 별도 builder 또는 CLI 옵션으로 선택한다. 기존 BE 브리지의 URL 응답 호환은 확인했으며, 배포 환경의 키 주입·채팅 저장·요청 직렬화와 실제 Jev Supervisor·Haiku URL 연결은 별도 검증이다. URL 위험 목록 미조회는 실제 사이트 안전성을 보장하지 않는다. [Google 도구 작업 기록](openspec/changes/google-safe-browsing-url/work.md)을 참고한다.

## 코드 검증과 그래프 출력

```sh
uv run --locked pytest -q
uv run --locked python -m scamshield.export_graph
uv run --locked python -m scamshield.export_graph --supervisor
uv run --locked python -m scamshield.export_graph --supervisor --compact
```

테스트는 API 없이 라우팅·보류·재호출, 절대선·tool 보정, 점수 감소, Haiku 실패 처리, BE 필드, `state` JSON 왕복, Jev·Haiku 요청 변환, CLI를 확인한다. 실제 연결과 테스트 결과는 [work](openspec/changes/jev-state-agents/work.md)에 구분한다. 탐지 성능이나 확률 보정을 검증한 것은 아니다.

그래프 출력은 실제 컴파일된 LangGraph에서 [Mermaid 원본](docs/architecture/scamshield-langgraph.mmd)과 PNG를 생성한다. PNG 렌더링에는 Mermaid.ink 네트워크 접근이 필요하며 그래프 구조만 전송하고 모델은 호출하지 않는다.

`--supervisor`는 기본으로 `call_agent` 내부까지 펼쳐 `supervisor-langgraph.mmd/png`에 저장한다. 상·하위 그래프에서 실제 노드와 조건부 간선을 가져와 시각화만 연결하며 실행 구조는 그대로다. `--compact`를 추가하면 내부를 접은 `supervisor-compact-langgraph.mmd/png`를 별도로 만든다.

## BE 배포 연결

[Deploy backend](.github/workflows/deploy-backend.yml)는 `main` push(PR 머지 포함) 시 BE `deploy.yml`을 `dev`, `all=true`로 호출한다. BE는 자체 CI 후 최신 agent `main`을 받아 API·signal·bridge를 다시 빌드한다. 수동 실행도 `main`에서 가능하다.

최초 설정으로 이 저장소의 Actions Secret에 `BE_DEPLOY_TOKEN`을 등록해야 한다. 대상 `BE_ScamShield` 저장소에 **Actions: Read and write** 권한이 있는 fine-grained PAT를 사용한다. agent Action 성공은 요청 수락이며 실제 배포 결과는 BE Actions에서 확인한다. [상세 설정·재실행 안내](docs/design/deployment.md)를 따른다.

## 문서 검사

Python 3.9 이상에서 추가 패키지 없이 실행한다.

```sh
python3 .agents/skills/scamshield-docs-sync/scripts/check_docs.py
```

검사 대상은 docs·openspec·안내 문서·스킬의 로컬 링크, 문서 인덱스 누락, 하위 인덱스의 상위 연결과 change의 다섯 필수 파일이다. CLAUDE.md가 있으면 그 안의 Markdown 링크도 검사한다. 외부 URL, 제목 앵커, Claude의 import 처리·스킬 자동 인식, 문서 내용과 코드의 의미상 일치는 자동 검사하지 않는다. 내용 정합성은 [문서 동기화 스킬](.agents/skills/scamshield-docs-sync/SKILL.md)로 확인한다.

## 이슈·PR 작성

[버그 폼](.github/ISSUE_TEMPLATE/bug_report.yml)·[변경 제안 폼](.github/ISSUE_TEMPLATE/change_proposal.yml)과 [PR 양식](.github/PULL_REQUEST_TEMPLATE.md)을 사용한다. [협업 스킬](.agents/skills/scamshield-github-templates/SKILL.md)은 템플릿 유지와 PR 초안 작성을, [이슈 생성 스킬](.agents/skills/scamshield-create-issue/SKILL.md)은 작업 메모의 이슈 작성·요청받은 GitHub 등록을 지원한다.

기능 이슈는 `문제와 목표 → 변경 범위와 제약 → 완료 조건 → 관련 스펙과 작업 기록`의 같은 네 구역으로 작성한다. 예: `$scamshield-create-issue로 Verify Agent 이슈 초안 작성해줘`. 실제 등록을 원하면 `이슈 등록해줘`라고 요청한다. [Verify Agent 예시](.agents/skills/scamshield-create-issue/references/verify-agent.md)에 검사·사건번호·전화번호 조회와 시스템 프롬프트 작업을 정리했다.

이슈·PR 제목은 `type: 변경 내용` 형식을 사용한다. 기능은 `feat:`, 버그 수정은 `fix:`, 문서는 `docs:`, 환경/관리 작업은 `chore:`, 동작을 유지한 구조 변경은 `refactor:`로 쓴다. Issue Forms의 기본 제목은 기능 `feat:`, 버그 `fix:`이며 내용에 맞게 바꿀 수 있다. 데모처럼 구현 범위를 설명하는 내용은 본문에 적는다.
