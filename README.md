# rex-claude-sessions

Every Claude Code session in one list, for the [Rex](https://rex.superlogical.com) terminal. The list shows each running session and its state. Click a line and Rex takes you to that session, in any tab.

![A click on a line in the sessions list switches Rex to the tab of that session](site/assets/demo.gif)

Website: [rex.iliya.ai](https://rex.iliya.ai)

## Install

Open a pane in Rex and run:

```sh
curl -fsSL https://rex.iliya.ai/install.sh | sh
```

The list opens in every tab. You need macOS, Rex and Claude Code. The Mac also needs Python 3.8 or newer, which comes with the Xcode command line tools.

To let Claude Code install it, paste this into a session that runs in Rex:

```text
Install rex-claude-sessions for me. Run `curl -fsSL https://rex.iliya.ai/install.sh | sh` in this Rex pane, then run `sessions doctor` and tell me what changed on my machine.
```

## What you get

![The Rex window with the sessions list above the top-right pane](site/assets/screenshot.png)

- **The list, in every tab.** A compact pane sits above your top-right pane. It has one line per session, grouped by state, and it updates when a session changes state. A new tab gets its own list.
- **Click to go there.** A click on a line switches Rex to that session's tab and focuses its pane. The arrow keys and Enter do the same, and so do the keys 1 to 9.
- **Cmd+J picker.** Press Cmd+J anywhere in Rex, type a few letters of a session's topic and press Enter.
- **A skill for Claude Code.** Ask any session "what waits for me?" and it reports on the others. It can pass your instruction to another session or close one. Those two actions go through Claude Code's normal permission prompt.
- **A plain command.** `sessions` prints the same list as a table. `sessions --json` gives it to your own scripts.

| Mark | State | Meaning |
| --- | --- | --- |
| ▲ | needs you | The session waits for a permission, an answer or a login. |
| ✔ | done | The session finished a turn and you have not looked at it yet. |
| ● | working | The session runs. |
| ○ | idle | The session rests and you have seen its result. |
| ✖ | failed | The session stopped with an error. |

![After the click, Rex shows the tab of the session that waits for a permission](site/assets/screenshot-jump.png)

## Commands

| Command | What it does |
| --- | --- |
| `sessions` | Print every session: state, age, tab, pane and topic. |
| `sessions --json --detail` | The same as JSON, with the last prompt and the end of the last reply. |
| `sessions dock` | Add the list to every tab that has none. |
| `sessions undock` | Close the list in every tab. |
| `sessions go NAME` | Switch Rex to a session. |
| `sessions show NAME` | Print the end of a session's screen. |
| `sessions tell NAME "text"` | Type text into a session's prompt and press Enter. |
| `sessions close NAME` | Exit a session, close its pane and print the command that resumes it. |
| `sessions label` | Set each Claude pane's label to its topic. |
| `sessions doctor` | Check the installation and say what to fix. |

`NAME` is a session name from the list, or any text that matches exactly one name or topic.

`tell` and `close` refuse when the target waits for an answer, or when its prompt box holds text that was not sent. They also refuse to act on the pane they run in.

## What the installer changes

| Path | Content |
| --- | --- |
| `~/.local/share/rex-claude-sessions` | The files of this repo that the tool needs. |
| `~/.local/bin/sessions` | The command. |
| `~/.config/rex/init.lua` | One line at the end. It loads `rex/claude-sessions.lua`, which defines the picker, the jump and the Cmd+J key. |
| `~/.claude/skills/rex-claude-sessions` | The skill. |
| `~/.cache/rex-claude-sessions` | A small file with the target of the last jump. |

The installer keeps a copy of your `init.lua` next to it before it adds the line. Everything runs on your Mac. Nothing is sent to a server.

## Settings

- **Another key for the picker.** Put `CLAUDE_SESSIONS_KEY = "cmd+shift+j"` in your `init.lua`, above the rex-claude-sessions line. Use `false` for no key.
- **No skill.** Run the installer with `REX_CLAUDE_SESSIONS_SKILL=0`.
- **Other folders.** The tool follows `CLAUDE_CONFIG_DIR` and `REX_CONFIG` when you set them.

## Update and remove

To update, run the install command again.

To remove everything:

```sh
sh ~/.local/share/rex-claude-sessions/uninstall.sh
```

## How it works

- **Sessions.** `sessions` asks Rex for every pane, its foreground process and its title. It matches the processes with the session files that Claude Code keeps in `~/.claude/sessions`.
- **States.** Claude Code reports its state to the terminal with the Program Status Protocol. Rex keeps that state per pane, and the list reads it from Rex.
- **The list.** It is one Python file with no dependencies. It listens to `rex events`, so it redraws when a state changes and stays idle between changes.
- **The jump.** The Rex app does not change its visible tab when the command line moves the focus. So the list writes the target to a file and asks the app to run one of its own actions through AppleScript: `tell application "Rex" to perform "claude_go"`. That action focuses the pane and selects its tab.

## When something does not work

Run `sessions doctor` first. It checks Rex, the line in `init.lua` and the Claude Code folder.

- **A click focuses the pane, but the tab does not change.** Run `rex config reload`. If macOS asks to let Rex control Rex, allow it.
- **The list is gone.** Run `sessions dock`, or open the Rex command palette and choose "Claude: Open Sessions List".
- **A session shows "outside Rex".** It runs in another terminal. The list shows it, but there is no pane to go to.

Tested with Rex 1.0 and Claude Code 2.1 on macOS.

## The demo

The recording and the screenshots show a demo workspace with made-up sessions. `python3 demo/setup.py up` builds that workspace in Rex and `python3 demo/setup.py down` removes it. `demo/video.py` builds the recording from screenshots.

## License

MIT. See [LICENSE](LICENSE).

This project is not affiliated with Anthropic or Superlogical.
