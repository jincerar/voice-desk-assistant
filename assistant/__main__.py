import argparse
import asyncio
import os
import queue
import subprocess
import sys
import threading
import time

import psutil

from assistant import keys


def key_command(action):
    if action == "set":
        if keys.set_key():
            print("Key stored in Windows Credential Manager.")
            return 0
        print("That does not look like an API key. Nothing stored.")
        return 1
    value = keys.get_key()
    if value:
        print("Key found, ends in " + value[-4:])
        return 0
    print("No key stored. Run: uv run python -m assistant key set")
    return 1


# A lost key release must not leave the microphone on.
LONGEST_HOLD = 60


def shortcut(keys, action):
    from pynput import keyboard

    # On Windows pynput reports the right Alt key as AltGr and does not count it as Alt.
    class EitherAlt(keyboard.GlobalHotKeys):
        def canonical(self, key):
            key = super().canonical(key)
            return keyboard.Key.alt if key == keyboard.Key.alt_gr else key

    return EitherAlt({keys: action})


def hold_to_talk(key_name, on_down, on_up):
    from pynput import keyboard

    key = getattr(keyboard.Key, key_name)
    presses = queue.Queue()
    hold = {"on": False, "limit": None}

    def work():
        while True:
            step = on_down if presses.get() else on_up
            try:
                step()
            except Exception as error:
                print(f"  (voice problem: {type(error).__name__}: {error})", flush=True)

    def let_go():
        if hold["on"]:
            hold["on"] = False
            hold["limit"].cancel()
            presses.put(False)

    def press(pressed):
        if pressed == key and not hold["on"]:
            hold["on"] = True
            hold["limit"] = threading.Timer(LONGEST_HOLD, let_go)
            hold["limit"].daemon = True
            hold["limit"].start()
            presses.put(True)

    def release(released):
        if released == key:
            let_go()

    threading.Thread(target=work, daemon=True).start()
    keyboard.Listener(on_press=press, on_release=release).start()


def voice_setup():
    from assistant import listen, settings, speak

    config = settings.load()
    speak.VOICES.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, "-m", "piper.download_voices", "--download-dir", str(speak.VOICES), config["voice"]],
        check=True,
    )
    listen.Listener(config["listen_model"])
    print("The voice and the listening model are on this laptop.")


async def chat():
    from assistant import approval, commands, creature, face, jobs, settings, store

    config = settings.load()
    loop = asyncio.get_running_loop()
    mood = {"thinking": 0, "flash": None, "listening": False, "held": False, "stops": 0}
    stopping = set()
    inbox = asyncio.Queue()
    voice = {"listener": None, "speaker": None}

    def refresh():
        if approval.PENDING:
            name = "needs approval"
        elif mood["listening"]:
            name = "listening"
        elif mood["thinking"]:
            name = "thinking"
        elif any(job["status"] in ("running", "waiting") for job in jobs.JOBS.values()):
            name = "working"
        else:
            name = mood["flash"] or "idle"
        screen.send(face.state(name))
        if name == "needs approval":
            request = next(iter(approval.PENDING.values()))
            screen.send(face.ask(request["id"], f"{request['job']} wants to {request['action']}"))

    def flash(name):
        mood["flash"] = name
        refresh()
        loop.call_later(6, end_flash, name)

    def end_flash(name):
        if mood["flash"] == name:
            mood["flash"] = None
            refresh()

    def say_out(reply, aloud=None, released=None, quiet=False):
        print(f"{config['name'].lower()}> {reply}", flush=True)
        screen.send(face.text(reply))
        if voice["speaker"] and not quiet and not mood["listening"]:
            voice["speaker"].say(aloud or reply, first_word(released) if released else None)

    def first_word(released):
        ready = time.time()

        def measure():
            now = time.time()
            seconds = round(now - released["at"], 2)
            voice_part = round(now - ready, 2)
            answer = round(seconds - released["hearing"] - voice_part, 2)
            store.log(
                "delay", seconds=seconds, hearing=released["hearing"], answer=answer, voice=voice_part, text=released["text"]
            )
            print(
                f"  (first word {seconds} s after the key was released: "
                f"hearing {released['hearing']}, answer {answer}, voice {voice_part})",
                flush=True,
            )

        return measure

    def on_approval(kind, request):
        if kind == "ask":
            say_out(
                f"{request['job']} wants to {request['action']}. Click Approve on the face, or say or type no.",
                aloud=f"{request['job'].replace('-', ' ')} needs your approval. Look at the face.",
            )
            screen.send(face.sound("ask"))
        refresh()

    def on_job_event(job, event):
        if event == "done":
            screen.send(face.sound("done"))
            flash("done")
        elif event == "error":
            screen.send(face.sound("error"))
            flash("error")
        else:
            refresh()

    async def stop_everything(released=None):
        mood["stops"] += 1
        if voice["speaker"]:
            voice["speaker"].hush()
        approval.refuse_all()
        stopped = await jobs.stop_all()
        if stopped:
            creature_.news.append(f"{config['owner']} stopped these jobs with the stop command: " + ", ".join(stopped) + ".")
        say_out("Stopped " + ", ".join(stopped) + "." if stopped else "Nothing is running.", released=released)

    def listening(on):
        # From the key release until the main loop takes the spoken line, the face shows thinking.
        mood["listening"] = on
        if not on:
            mood["thinking"] += 1
        refresh()

    def held(on):
        mood["held"] = on
        if not on:
            listening(False)

    def now_listening():
        if mood["held"]:
            listening(True)

    # Called from the audio thread once the microphone delivers sound: the tone says: speak now.
    def ready():
        if voice["speaker"]:
            voice["speaker"].tone()
        loop.call_soon_threadsafe(now_listening)

    def talk_down():
        if voice["speaker"]:
            voice["speaker"].hush()
        loop.call_soon_threadsafe(held, True)
        voice["listener"].start(ready)

    def talk_up():
        at = time.time()
        loop.call_soon_threadsafe(held, False)
        text = ""
        try:
            text = voice["listener"].stop() or ""
        finally:
            released = {"at": at, "hearing": round(time.time() - at, 2), "text": text}
            loop.call_soon_threadsafe(inbox.put_nowait, ("spoken", text, released))

    def read_typed():
        while True:
            try:
                line = input()
            except EOFError:
                line = None
            loop.call_soon_threadsafe(inbox.put_nowait, ("typed", line, None))
            if line is None or commands.route(line, False, False) in ("quit", "kill"):
                return

    async def reply(line, released):
        mood["thinking"] += 1
        refresh()
        stops = mood["stops"]
        try:
            text = await creature_.say(line)
            if voice["speaker"]:
                voice["speaker"].hush()
            # Stay silent if a stop came while this answer was being made.
            say_out(text, released=released, quiet=stops != mood["stops"])
        except Exception as error:
            store.log("reply failed", error=f"{type(error).__name__}: {error}")
            say_out(f"I could not answer that ({type(error).__name__}). Try again.")
        finally:
            mood["thinking"] -= 1
            refresh()

    def background(work):
        task = loop.create_task(work)
        stopping.add(task)
        task.add_done_callback(stopping.discard)

    def on_face(message):
        if message["type"] == "answer":
            store.log("face answer", id=message["id"], approve=message["approve"])
            approval.answer(message["id"], message["approve"])
        else:
            background(stop_everything())

    def kill():
        store.log("kill")
        print(f"Kill: ending every job and {config['name']}.", flush=True)
        # A hard exit after 8 seconds, in case the cleanup below hangs.
        threading.Timer(8, os._exit, [1]).start()
        active = [job for job in jobs.JOBS.values() if job["status"] in ("running", "waiting")]
        for job in active:
            job["stopping"] = True
        # End every child process first, then let each job save its work on its branch.
        with jobs._closing:
            children = psutil.Process().children(recursive=True)
            for child in children:
                try:
                    child.kill()
                except psutil.Error:
                    pass
            psutil.wait_procs(children, timeout=3)
        for job in active:
            jobs.close(job, "stopped", "Killed before finishing.")
        os._exit(0)

    screen = face.Face(config["face_port"], on_face)
    await screen.start()
    approval.LISTENERS.append(on_approval)
    creature_ = creature.Creature(config, approval.ask, on_job_event, say_out)
    await creature_.start()

    try:
        shortcut(config["kill_shortcut"], kill).start()
        kill_keys = config["kill_shortcut"]
    except Exception as error:
        kill_keys = f"not available ({error})"

    try:
        from assistant import listen, speak

        voice["speaker"] = await asyncio.to_thread(speak.Speaker, config["voice"])
        voice["listener"] = await asyncio.to_thread(listen.Listener, config["listen_model"])
        hold_to_talk(config["talk_key"], talk_down, talk_up)
        talk = f"hold {config['talk_key']} and speak"
    except Exception as error:
        talk = f"voice is off ({type(error).__name__}: {error}). Run: uv run python -m assistant voice setup"

    refresh()
    print(f"{config['name']} is awake. Face: http://127.0.0.1:{config['face_port']}", flush=True)
    print(f"Type to talk, or {talk}.", flush=True)
    print(f"stop ends the jobs, quit leaves, kill ends everything. Kill shortcut: {kill_keys}", flush=True)
    if config.get("open_windows"):
        subprocess.Popen(["cmd", "/c", "start", "", "msedge", f"--app=http://127.0.0.1:{config['face_port']}"])
    threading.Thread(target=read_typed, daemon=True).start()

    while True:
        source, line, released = await inbox.get()
        if line is None:
            break
        spoken = source == "spoken"
        if spoken:
            mood["thinking"] -= 1
            refresh()
            print(f"you> {line or '(nothing heard)'}", flush=True)
            store.log("spoken", text=line, hearing=released["hearing"])
        action = commands.route(line, bool(approval.PENDING), spoken)
        if action == "nothing":
            continue
        if action == "quit":
            break
        if action == "kill":
            kill()
        if action == "stop":
            await stop_everything(released)
            continue
        if action == "refuse":
            approval.refuse_all()
            say_out("Refused.", released=released)
            continue
        if action == "click only":
            say_out("I can only take a yes as a click on the face.", released=released)
            continue
        background(reply(line, released))

    approval.refuse_all()
    await jobs.stop_all()
    await creature_.close()
    await screen.stop()


def main():
    parser = argparse.ArgumentParser(prog="assistant")
    sub = parser.add_subparsers(dest="command")
    key = sub.add_parser("key")
    key.add_argument("action", choices=["set", "check"])
    voice = sub.add_parser("voice")
    voice.add_argument("action", choices=["setup"])
    watch = sub.add_parser("watch")
    watch.add_argument("job")
    args = parser.parse_args()

    if args.command == "watch":
        from assistant import watch as watching

        sys.exit(watching.follow(args.job))
    if args.command == "voice":
        sys.exit(voice_setup())
    if args.command == "key":
        sys.exit(key_command(args.action))
    try:
        asyncio.run(chat())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
