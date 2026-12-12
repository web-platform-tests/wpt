import os


def main(request, response):
    """Serves bytes unique to the caller, for the COS host integration tests.

    Cross-Origin Storage persists across runs and is keyed by hash, so a test
    that needs bytes nothing has stored before mints them here.

    Query parameters:
      kind:    "text" (the default) serves `content` verbatim. "font" serves
               /fonts/Ahem.ttf followed by `token` as trailing padding, which
               leaves the font loadable while giving it a hash of its own.
               "image" does the same with /css/support/60x60-green.png, whose
               decoders ignore bytes after the image data.
      content: the body, for kind=text.
      token:   the unique padding, for kind=font.
      type:    the Content-Type (default text/plain, font/ttf for fonts, or
               image/png for images).
      allow:   if present, sent verbatim as the
               Cross-Origin-Storage-Allow-Origin response header.
      counter: a UUID. If present, the request is counted under it in the
               server stash, and the response carries
               `Cache-Control: no-store`, so that a load that reaches the
               network always reaches this handler.
      cors:    if present, the response carries
               `Access-Control-Allow-Origin` set to the request's `Origin`,
               so that another origin can fetch it in CORS mode.
      count:   a UUID. If present, responds with nothing but the number of
               requests counted under it so far, and counts nothing.
    """
    if b"count" in request.GET:
        key = request.GET.first(b"count").decode("ascii")
        with request.server.stash.lock:
            n = request.server.stash.take(key) or 0
            request.server.stash.put(key, n)
        response.headers.set(b"Content-Type", b"text/plain")
        response.headers.set(b"Cache-Control", b"no-store")
        response.content = str(n).encode("ascii")
        return

    kind = request.GET.first(b"kind", b"text")
    if kind == b"font":
        path = os.path.join(request.doc_root, u"fonts", u"Ahem.ttf")
        with open(path, u"rb") as f:
            body = f.read()
        token = request.GET.first(b"token", b"")
        body += b"\0" * (-len(body) % 4)
        body += token + b"\0" * (-len(token) % 4)
        content_type = request.GET.first(b"type", b"font/ttf")
    elif kind == b"image":
        path = os.path.join(request.doc_root, u"css", u"support",
                            u"60x60-green.png")
        with open(path, u"rb") as f:
            body = f.read()
        body += request.GET.first(b"token", b"")
        content_type = request.GET.first(b"type", b"image/png")
    else:
        body = request.GET.first(b"content", b"")
        content_type = request.GET.first(b"type", b"text/plain")

    if b"counter" in request.GET:
        key = request.GET.first(b"counter").decode("ascii")
        with request.server.stash.lock:
            n = request.server.stash.take(key) or 0
            request.server.stash.put(key, n + 1)
        response.headers.set(b"Cache-Control", b"no-store")

    response.headers.set(b"Content-Type", content_type)
    if b"cors" in request.GET:
        response.headers.set(b"Access-Control-Allow-Origin",
                             request.headers.get(b"Origin", b"*"))
    if b"allow" in request.GET:
        response.headers.set(b"Cross-Origin-Storage-Allow-Origin",
                             request.GET.first(b"allow"))
    response.content = body
