# Voice desk assistant

A small creature that lives on your desk, listens when you hold a key, answers aloud, and hands coding work to Claude Code while you do something else. Think of a Tamagotchi with a real AI behind it.

![The face on a 5 inch screen, as a mock-up](docs/images/desk-mockup.png)

You say "in my site project, fix the failing test". The assistant starts a **job**: a Claude Code session with no window, working in that folder. Every action the job takes passes a **gate**. Safe actions run, risky ones wait for your click on the face, and the result lands on its own git branch for you to read.

## Why it is called Midna

I am a big fan of The Legend of Zelda, so my own assistant is Midna, the imp from Twilight Princess: the orange eyes, the crown, the cheeky tone. This repo ships with her as the worked example so you can see a finished character, and then replace her with yours. The name, the personality, the voice and the face are all yours to change ([Make it yours](#make-it-yours)).

Midna and The Legend of Zelda belong to Nintendo. This is a fan tribute with no connection to Nintendo. The face is drawn in code for this project and no game art is included.

## What works today, and what is planned

| Part | State |
|---|---|
| Voice in and out, on the laptop | Works. Hold a key, speak, and it answers aloud. Nothing is sent to a speech service. |
| Jobs in your folders, behind the gate | Works. Read-only jobs and jobs that change files on their own branch. |
| The face, with Approve, Refuse and Stop | Works, in a window on the laptop. |
| A body: Raspberry Pi and a touch screen | Planned. The parts are chosen and the pictures here are mock-ups. See [the hardware guide](docs/HARDWARE.md). |

It runs on Windows 10 and 11 and on macOS. I built and use it on Windows. The Mac side is newer: GitHub runs the tests on a real Mac at every change, but nobody has yet tried the voice, the talk key and the windows by hand on one. If you do, tell me how it went in an issue.

## How it works

![One request, from your voice to a git branch](docs/images/how-it-works.png)

Three rules hold everywhere:

- **Only a click approves.** A spoken or typed yes is too easy to give by accident, so it only counts as a click on the face. Voice and typing can refuse and stop.
- **Work lands on a branch.** A job that changes files works on a branch named after the assistant, such as `midna/fix-tests`, and puts your folder back on the branch it started from.
- **The assistant cannot change itself.** Its own folder is closed to every job.

The face shows what is going on:

![The eight states of the face](docs/images/faces.png)

## Set it up

You need Windows or macOS, [git](https://git-scm.com), [uv](https://docs.astral.sh/uv/) (it installs Python and the packages) and an [Anthropic API key](https://console.anthropic.com). The key is paid by use; each job stops at 2 dollars unless you change the limit.

1. Get the code and install it.

   ```powershell
   git clone https://github.com/jincerar/voice-desk-assistant
   cd voice-desk-assistant
   uv sync
   ```

2. Store your API key. It goes into the system's key store (Windows Credential Manager or the macOS Keychain), never into a file.

   ```powershell
   uv run python -m assistant key set
   ```

3. Download the voice and the listening model. Both run on your laptop.

   ```powershell
   uv run python -m assistant voice setup
   ```

4. Make the playground, a throwaway project to try jobs in.

   ```powershell
   uv run python -m scripts.make_playground
   ```

5. Open `config/settings.toml`, put your name in `owner`, and add your own projects under `[folders]`. A job can only work in a folder on that list.

6. Start it by double-clicking `Start.cmd` on Windows or `start.command` on a Mac, or:

   ```powershell
   uv run python -m assistant
   ```

A terminal and the face open. Hold the talk key, wait for the short tone, speak, and let go. The talk key is the **right Ctrl** key on Windows and the **right Option** key on a Mac. You can also type in the terminal.

### On a Mac

macOS asks for permission the first time each of these happens. Without them the assistant still works by typing.

| Permission | For | Where |
|---|---|---|
| Microphone | Hearing you | The system asks by itself |
| Input Monitoring and Accessibility | Noticing the talk key and the kill shortcut | System Settings, Privacy & Security: add your terminal app to both lists, then start again |
| Automation | Opening a Terminal window for each job | The system asks by itself |

The face opens as its own window when Google Chrome is installed, and in your default browser otherwise. A project folder reached through a link (a symlink) asks for approval at every change, so list its real path.

## Things to say

| You say | What happens |
|---|---|
| "Which folders can you work in?" | It names the folders on your list. |
| "In playground, add a function that reverses a text, with a test." | A work job starts. The result is on a branch. |
| "List the folders inside downloads." | A read-only job answers. |
| "How is the job going?" | It says what the job is doing now and what it did so far. |
| "Stop." | Every running job stops. Unfinished work stays on its branch. |
| "Show me that job." | A terminal opens with the job's whole conversation. This one needs [Claude Code](https://claude.com/claude-code) installed. |
| "Start a new project called recipe box, with a script that prints three recipes." | It repeats the plan, waits for your go, then creates the project and starts a job in it. |
| "Remember that the next thing for my site is the contact page." | It keeps the note and knows it next time. |

In the terminal, `stop` stops the jobs, `quit` leaves, and `kill` ends everything at once. Ctrl+Alt+K on Windows, or Ctrl+Cmd+K on a Mac, does the same as `kill` from any window.

## Make it yours

| What | Where |
|---|---|
| The name, and your name | `name` and `owner` in `config/settings.toml` |
| The character | `config/personality.md`, a few sentences in plain words |
| The voice | `voice` in the settings. Any [piper voice](https://github.com/OHF-Voice/piper1-gpl) works; run `voice setup` again after changing it. |
| The face | `assistant/face_page/`. The colours are the first lines of `face.css`, and each mood is one drawing in `index.html`. Open the page with `?state=idle` at the end of the address to see a mood without starting anything. |
| The key you hold, the kill shortcut | `talk_key` and `kill_shortcut` in the settings. The values under `[mac]` are the ones used on a Mac. |
| Where jobs may work | `[folders]` in the settings |
| What it knows about you | Create the folder named by `context_folder` and put `.md` or `.txt` files in it. They are read at every start. |
| The models and the limits | The first lines of the settings |

Jobs follow your own Claude Code setup: your global rules, the `CLAUDE.md` of the project they work in, and your deny rules.

## The body

The plan is a Raspberry Pi 5 behind a 5 inch touch screen, so the face sits on the desk and you approve with a touch. I have not built it yet. [The hardware guide](docs/HARDWARE.md) has the parts, what they cost me, and what is still unknown.

![Approving with a touch, as a mock-up](docs/images/approve-mockup.png)

## Safety, in short

The gate is a set of checks on commands and paths, written for one person's laptop. It is careful, and it is tested (`uv run pytest -q`), but it is not a sandbox: nothing here fences in a terminal command. List only folders you are willing to expose, and read a branch before you merge it.

## Licence

The code in this repo is MIT. See [LICENSE](LICENSE). It uses [piper](https://github.com/OHF-Voice/piper1-gpl) for the voice, which is under the GPL, so if you pass on a version that includes piper, the GPL's terms apply to that version.
