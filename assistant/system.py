import json
import os
import shlex
import subprocess
import sys

MAC = sys.platform == "darwin"
CHROME = "/Applications/Google Chrome.app"


def open_target(target):
    if MAC:
        subprocess.Popen(["open", target])
    else:
        os.startfile(target)


# The face gets its own window without browser bars where a browser can do that.
def open_face(url):
    if not MAC:
        subprocess.Popen(["cmd", "/c", "start", "", "msedge", f"--app={url}"])
    elif os.path.exists(CHROME):
        subprocess.Popen(["open", "-na", "Google Chrome", "--args", f"--app={url}"])
    else:
        subprocess.Popen(["open", url])


def open_terminal(title, command, folder):
    if MAC:
        line = f"cd {shlex.quote(str(folder))} && {shlex.join(command)}"
        script = f'tell application "Terminal" to do script {json.dumps(line, ensure_ascii=False)}'
        subprocess.Popen(["osascript", "-e", script, "-e", 'tell application "Terminal" to activate'])
    else:
        subprocess.Popen(["cmd", "/c", "start", title, "cmd", "/k", *command], cwd=folder)
