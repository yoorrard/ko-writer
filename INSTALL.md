# 설치 안내

사람이 읽어도 되고, AI에게 읽혀서 설치를 맡겨도 됩니다. 쓰는 프로그램에 아래 한 줄을 그대로 보내세요.

```
https://github.com/yoorrard/ko-writer 의 INSTALL.md를 읽고 ko-writer 스킬을 설치해 줘.
```

파일을 만들 수 있는 프로그램(Claude Code, Codex, Gemini CLI, Grok Build, Cursor)은 스스로 설치합니다. 채팅 앱은 설정에 파일을 대신 올려 주지 못하니 [채팅 앱](#채팅-앱) 쪽을 따르세요.

## AI가 읽고 따를 것

1. 네가 어느 프로그램인지 확인하고 아래 표에서 그 줄의 명령을 실행한다. 사용자가 이 저장소에서만 쓰겠다고 하지 않으면 사용자 폴더에 설치한다.
2. 명령이 없거나 막히면 [손으로 넣기](#손으로-넣기)를 따른다. `skills/ko-writer` 폴더를 통째로 넣는다. `SKILL.md`만 옮기면 보기와 기준을 읽지 못한다.
3. 설치한 폴더에 `SKILL.md`와 `references/fix.md`가 있는지 확인한다.
4. 설치한 위치를 알려 주고, 새로 열어야 하는 프로그램이면 그렇게 말한다. 그리고 "고칠 글을 붙여 주시거나 무엇을 쓸지 말씀해 주세요"라고 덧붙인다.

이 저장소에서 설치할 때 쓰지 않는 것은 실행하지 않는다. `tools/`와 `evals/`는 만드는 사람이 쓰는 시험 도구라 설치할 필요가 없다.

## 터미널과 편집기

| 프로그램 | 명령 | 확인 |
|---|---|---|
| Claude Code | `claude plugin marketplace add yoorrard/ko-writer` 다음 `claude plugin install ko-writer@ko-writer` | 돌려 봄 |
| Codex | `codex plugin marketplace add yoorrard/ko-writer` 다음 `codex plugin add ko-writer@ko-writer` | 돌려 봄 |
| Gemini CLI | `gemini skills install https://github.com/yoorrard/ko-writer.git --path skills/ko-writer --consent` | 돌려 봄 |
| 여러 프로그램에 한꺼번에 | `npx skills add yoorrard/ko-writer -g -y -a claude-code codex gemini-cli cursor grok antigravity` | 돌려 봄 |

`npx skills`는 `-a` 뒤에 적은 프로그램에만 설치합니다. Cursor, Grok Build, Antigravity, GitHub Copilot(`github-copilot`), Windsurf(`windsurf`)처럼 스킬을 읽는 프로그램 이름을 골라 적으면 됩니다. Node.js가 있어야 합니다. '돌려 봄'은 설치 명령이 끝까지 돌고 파일이 제자리에 들어간 것까지 확인했다는 뜻입니다.

### 손으로 넣기

`skills/ko-writer` 폴더를 통째로 복사합니다.

| 프로그램 | 넣을 곳 |
|---|---|
| Claude Code | `~/.claude/skills/ko-writer` |
| Codex, Gemini CLI, Cursor, Grok Build 등 | `~/.agents/skills/ko-writer` |
| 한 프로젝트에서만 | 그 프로젝트의 `.claude/skills/ko-writer` 또는 `.agents/skills/ko-writer` |

## 채팅 앱

### 설치하지 않고 바로 쓰기

어느 채팅 앱이든 됩니다. [chat.md](chat.md)를 내려받아 대화에 붙이고 부탁하세요. 웹 주소를 열 수 있는 앱이면 아래처럼 보내도 됩니다.

```
https://raw.githubusercontent.com/yoorrard/ko-writer/main/chat.md 를 읽고 그 지침대로 아래 글을 다듬어 줘.

(여기에 글)
```

늘 쓰려면 chat.md의 내용을 ChatGPT 프로젝트의 지침, Gemini의 Gem, Grok의 지침 칸에 붙여 넣으세요. 5천 자쯤 됩니다. 지침 칸이 그보다 짧은 앱이면 파일로 붙이세요.

### 스킬로 설치하기

[download](download) 폴더에서 쓰는 앱의 파일을 내려받아 올립니다. ZIP은 풀지 않습니다.

| 앱 | 올릴 파일 | 올리는 곳 |
|---|---|---|
| Claude | [ko-writer.zip](https://github.com/yoorrard/ko-writer/raw/main/download/ko-writer.zip) | 설정에서 코드 실행을 켜고, 왼쪽 막대의 Plugins(예전 화면은 Customize → Skills)에서 올리기 |
| ChatGPT | [ko-writer-chatgpt.zip](https://github.com/yoorrard/ko-writer/raw/main/download/ko-writer-chatgpt.zip) | Plugins 안의 Skills → Create → Upload from your computer. 지금은 Business, Enterprise, Edu 같은 작업 공간 요금제에만 열려 있다고 합니다. 안 보이면 chat.md를 쓰세요 |
| Gemini | [ko-writer-gemini-grok.zip](https://github.com/yoorrard/ko-writer/raw/main/download/ko-writer-gemini-grok.zip) | 웹의 Skills → Create → Upload |
| Grok | [ko-writer-gemini-grok.zip](https://github.com/yoorrard/ko-writer/raw/main/download/ko-writer-gemini-grok.zip) | 왼쪽 막대의 Skills → New Skill → Upload skill file |

ChatGPT, Gemini, Grok에 올리는 파일에는 chat.md와 같은 내용이 들어 있습니다. 올리는 자리는 2027년 1월에 도움말과 안내 글을 보고 적었고, 네 앱 모두 직접 올려 보지는 못했습니다. 화면이 다르거나 올라가지 않으면 [이슈](https://github.com/yoorrard/ko-writer/issues)로 알려 주세요.

## 새 판으로 바꾸기

| 설치한 방법 | 새로 받기 |
|---|---|
| Claude Code | `claude plugin marketplace update ko-writer` 다음 `claude plugin update ko-writer@ko-writer` |
| Codex | `codex plugin marketplace upgrade ko-writer` |
| `npx skills` | `npx skills update -g` |
| 채팅 앱 | 새 파일을 내려받아 다시 올리기 |

본인 기준을 적어 둔 `ko-writer.local.md`는 스킬 폴더 밖에 있어서 그대로 남습니다.
