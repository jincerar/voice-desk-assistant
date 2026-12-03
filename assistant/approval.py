import asyncio
import itertools

PENDING = {}
LISTENERS = []
_numbers = itertools.count(1)


def _notify(kind, request):
    for listener in LISTENERS:
        listener(kind, request)


async def ask(job, action, why):
    request = {
        "id": str(next(_numbers)),
        "job": job["id"],
        "action": action,
        "why": why,
        "future": asyncio.get_running_loop().create_future(),
    }
    PENDING[request["id"]] = request
    _notify("ask", request)
    try:
        return await request["future"]
    finally:
        PENDING.pop(request["id"], None)
        _notify("closed", request)


def answer(request_id, yes):
    request = PENDING.get(str(request_id))
    if not request or request["future"].done():
        return False
    request["future"].set_result(bool(yes))
    return True


def refuse_all():
    return [request_id for request_id in list(PENDING) if answer(request_id, False)]


def refuse_job(job_id):
    for request_id, request in list(PENDING.items()):
        if request["job"] == job_id:
            answer(request_id, False)
