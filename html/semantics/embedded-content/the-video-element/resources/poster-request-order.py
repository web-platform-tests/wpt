import base64
import json
import threading
import time

TRANSPARENT_PNG = base64.b64decode(
    b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)

_LOCK = threading.Lock()


def main(request, response):
    token = request.GET.first(b"key")
    action = request.GET.first(b"action", b"record")

    if action == b"read":
        with _LOCK:
            events = request.server.stash.take(token) or []
            request.server.stash.put(token, events)
        return [(b"Content-Type", b"application/json")], json.dumps(events)

    event = request.GET.first(b"event").decode("ascii")
    if event == "script":
        # Give any premature poster fetch time to arrive before the parser-blocking script finishes.
        time.sleep(0.1)

    with _LOCK:
        events = request.server.stash.take(token) or []
        events.append(event)
        request.server.stash.put(token, events)

    if event == "script":
        return [(b"Content-Type", b"application/javascript")], b"/* parser-blocking */"
    return [(b"Content-Type", b"image/png")], TRANSPARENT_PNG
