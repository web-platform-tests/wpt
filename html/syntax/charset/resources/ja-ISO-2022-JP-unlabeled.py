def main(request, response):
    response.writer.write_status(200)
    response.writer.write_header(b"Cache-Control", b"no-store")
    response.writer.end_headers()
    response.writer.write("これは文字実験です。\n".encode("iso2022_jp"))
    return True
