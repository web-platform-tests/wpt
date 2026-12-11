def main(request, response):
    body = "これは文字実験です。\n".encode("iso2022_jp")
    if b"late" in request.GET:
        body = (b"x" * 63 + b"\n") * 20 + body
    headers = [(b"Content-Type", request.GET.first(b"type", b"text/plain")),
               (b"Cache-Control", b"no-store")]
    return headers, body
