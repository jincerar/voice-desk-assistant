import json
import time
from datetime import datetime

from assistant.jobs import describe
from assistant.store import DATA


def line(row):
    clock = row["time"][11:]
    event = row["event"]
    if event == "job started":
        return f"{clock}  started a {row['kind']} job in {row['folder']}: {row['task']}"
    if event == "action":
        note = {
            "free": "",
            "ask": f"   <- waiting for your click on the face ({row['why']})",
            "never": f"   <- refused ({row['why']})",
        }[row["tier"]]
        return f"{clock}  {describe(row['tool'], row['input'])}{note}"
    if event == "approval":
        return f"{clock}  your answer: {row['answer']}"
    if event == "stop asked":
        return f"{clock}  you asked it to stop"
    if event == "job ended":
        branch = f", work is on the branch {row['branch']}" if row.get("branch") else ""
        return f"{clock}  ended: {row['status']}{branch}\n\n{row['summary']}"
    return None


def since_start(rows, job_id):
    mine = [row for row in rows if row.get("job") == job_id]
    starts = [index for index, row in enumerate(mine) if row["event"] == "job started"]
    return mine[starts[-1] :] if starts else mine


# Shows one job's steps from today's log and keeps reading until the job ends.
def follow(job_id):
    path = DATA / "log" / f"{datetime.now():%Y-%m-%d}.jsonl"
    print(f"Job {job_id}. This window only shows what the job does; close it whenever you like.\n", flush=True)
    while not path.exists():
        time.sleep(0.3)
    with open(path, encoding="utf-8") as log:
        whole, _, waiting = log.read().rpartition("\n")
        rows = since_start([json.loads(raw) for raw in whole.split("\n") if raw], job_id)
        while True:
            for row in rows:
                shown = line(row)
                if shown:
                    print(shown, flush=True)
                if row["event"] == "job ended":
                    return
            waiting += log.readline()
            if waiting.endswith("\n"):
                row, waiting = json.loads(waiting), ""
                rows = [row] if row.get("job") == job_id else []
            else:
                rows = []
                time.sleep(0.3)
