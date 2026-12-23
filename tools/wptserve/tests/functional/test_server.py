import os
import socket
import ssl
import time
import unittest
from urllib.error import HTTPError

import h2.connection
import h2.events
import httpx
import pytest

from localpaths import repo_root

wptserve = pytest.importorskip("wptserve")
from .base import TestUsingH2Server, TestUsingServer, doc_root


class TestFileHandler(TestUsingServer):
    def test_not_handled(self):
        with self.assertRaises(HTTPError) as cm:
            self.request("/not_existing")
        with cm.exception as exc:
            self.assertEqual(exc.code, 404)


class TestRewriter(TestUsingServer):
    def test_rewrite(self):
        @wptserve.handlers.handler
        def handler(request, response):
            return request.request_path

        route = ("GET", "/test/rewritten", handler)
        self.server.rewriter.register("GET", "/test/original", route[1])
        self.server.router.register(*route)
        resp = self.request("/test/original")
        self.assertEqual(200, resp.getcode())
        self.assertEqual(b"/test/rewritten", resp.read())


class TestRequestHandler(TestUsingServer):
    def test_exception(self):
        @wptserve.handlers.handler
        def handler(request, response):
            raise Exception

        route = ("GET", "/test/raises", handler)
        self.server.router.register(*route)
        with self.assertRaises(HTTPError) as cm:
            self.request("/test/raises")

        with cm.exception as exc:
            self.assertEqual(exc.code, 500)

    def test_many_headers(self):
        headers = {"X-Val%d" % i: str(i) for i in range(256)}

        @wptserve.handlers.handler
        def handler(request, response):
            # Additional headers are added by urllib.request.
            assert len(request.headers) > len(headers)
            for k, v in headers.items():
                assert request.headers.get(k) == \
                    wptserve.utils.isomorphic_encode(v)
            return "OK"

        route = ("GET", "/test/headers", handler)
        self.server.router.register(*route)
        resp = self.request("/test/headers", headers=headers)
        self.assertEqual(200, resp.getcode())


class TestH1TLSHandshake(TestUsingServer):
    def setUp(self):
        self.server = wptserve.server.WebTestHttpd(
            host="localhost",
            port=0,
            use_ssl=True,
            key_file=os.path.join(repo_root, "tools", "certs", "web-platform.test.key"),
            certificate=os.path.join(
                repo_root, "tools", "certs", "web-platform.test.pem"
            ),
            doc_root=doc_root,
        )
        self.server.start()

    def test_no_handshake(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(
            os.path.join(repo_root, "tools", "certs", "cacert.pem")
        )

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s_no_handshake:
            s_no_handshake.connect(("localhost", self.server.port))
            # Note: this socket is left open, notably not sending the TLS handshake.

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0) as sock:
                sock.settimeout(10)
                with context.wrap_socket(
                    sock,
                    do_handshake_on_connect=False,
                    server_hostname="web-platform.test",
                ) as ssock:
                    ssock.connect(("localhost", self.server.port))
                    ssock.do_handshake()
                    # The pass condition here is essentially "don't raise TimeoutError".


class TestH2TLSHandshake(TestUsingH2Server):
    def test_no_handshake(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(
            os.path.join(repo_root, "tools", "certs", "cacert.pem")
        )

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s_no_handshake:
            s_no_handshake.connect(("localhost", self.server.port))
            # Note: this socket is left open, notably not sending the TLS handshake.

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0) as sock:
                sock.settimeout(10)
                with context.wrap_socket(
                    sock,
                    do_handshake_on_connect=False,
                    server_hostname="web-platform.test",
                ) as ssock:
                    ssock.connect(("localhost", self.server.port))
                    ssock.do_handshake()
                    # The pass condition here is essentially "don't raise TimeoutError".


class TestH2Version(TestUsingH2Server):
    # The purpose of this test is to ensure that all TestUsingH2Server tests
    # actually end up using HTTP/2, in case there's any protocol negotiation.
    def test_http_version(self):
        resp = self.client.get('/')

        assert resp.http_version == 'HTTP/2'


class TestFlowControlH2(TestUsingH2Server):
    # A client can send 65,535 bytes on a stream, and on a connection, until
    # the server sends a WINDOW_UPDATE.
    def upload(self, sizes):
        received = []

        class Handler:
            def frame_handler(self, request):
                return self

            def handle_data(self, frame, request, response):
                received.append(len(frame.data))

            def __call__(self, request, response):
                response.content = str(sum(received))
                received.clear()

        self.server.router.register("POST", "/test/upload", Handler())
        with httpx.Client(base_url=self.client.base_url, http2=True,
                          verify=False, timeout=10) as client:
            for size in sizes:
                resp = client.post("/test/upload", content=b"x" * size)
                assert resp.status_code == 200
                assert resp.text == str(size)

    def test_uploads_share_connection(self):
        self.upload([40000] * 5)

    def test_large_upload(self):
        # Large enough that the server moves the body from memory to disk.
        self.upload([2 * 1024 * 1024])


class TestWebSocketCloseH2:
    def test_close_frame_ends_stream(self, tmp_path):
        # A client can end the stream in the same frame as its Close message.
        # The handler must still get the message, even if it reads it later.
        (tmp_path / "late_wsh.py").write_text(
            "import time\n"
            "def web_socket_do_extra_handshake(request):\n"
            "    pass\n"
            "def web_socket_transfer_data(request):\n"
            "    time.sleep(0.5)\n"
            "    request.ws_stream.receive_message()\n")
        certs = os.path.join(repo_root, "tools", "certs")
        server = wptserve.server.WebTestHttpd(
            host="localhost", port=0, use_ssl=True, doc_root=doc_root, ws_doc_root=str(tmp_path),
            key_file=os.path.join(certs, "web-platform.test.key"),
            certificate=os.path.join(certs, "web-platform.test.pem"),
            handler_cls=wptserve.server.Http2WebTestRequestHandler, http2=True)
        server.start()
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        context.set_alpn_protocols(["h2"])
        try:
            with socket.create_connection((server.host, server.port), timeout=5) as raw, \
                    context.wrap_socket(raw, server_hostname="localhost") as sock:
                client = h2.connection.H2Connection()
                client.initiate_connection()
                sock.sendall(client.data_to_send())
                received = b""
                sent = opened = ended = False
                deadline = time.monotonic() + 10
                while not ended:
                    assert time.monotonic() < deadline
                    for event in client.receive_data(sock.recv(65536)):
                        if isinstance(event, h2.events.RemoteSettingsChanged) and not opened:
                            client.send_headers(1, [
                                (":method", "CONNECT"), (":protocol", "websocket"),
                                (":scheme", "https"), (":path", "/late"),
                                (":authority", "localhost"), ("origin", "https://localhost"),
                                ("sec-websocket-version", "13")])
                            opened = True
                        elif isinstance(event, h2.events.ResponseReceived) and not sent:
                            # A masked Close message with code 1000.
                            client.send_data(1, b"\x88\x82\0\0\0\0\x03\xe8", end_stream=True)
                            sent = True
                        elif isinstance(event, h2.events.DataReceived):
                            received += event.data
                        elif isinstance(event, h2.events.StreamEnded):
                            ended = True
                    sock.sendall(client.data_to_send())
                assert received == b"\x88\x02\x03\xe8"
        finally:
            server.stop()


class TestFileHandlerH2(TestUsingH2Server):
    def test_not_handled(self):
        resp = self.client.get("/not_existing")

        assert resp.status_code == 404


class TestRewriterH2(TestUsingH2Server):
    def test_rewrite(self):
        @wptserve.handlers.handler
        def handler(request, response):
            return request.request_path

        route = ("GET", "/test/rewritten", handler)
        self.server.rewriter.register("GET", "/test/original", route[1])
        self.server.router.register(*route)
        resp = self.client.get("/test/original")
        assert resp.status_code == 200
        assert resp.content == b"/test/rewritten"


class TestRequestHandlerH2(TestUsingH2Server):
    def test_exception(self):
        @wptserve.handlers.handler
        def handler(request, response):
            raise Exception

        route = ("GET", "/test/raises", handler)
        self.server.router.register(*route)
        resp = self.client.get("/test/raises")

        assert resp.status_code == 500

    def test_frame_handler_exception(self):
        class handler_cls:
            def frame_handler(self, request):
                raise Exception

        route = ("GET", "/test/raises", handler_cls())
        self.server.router.register(*route)
        resp = self.client.get("/test/raises")

        assert resp.status_code == 500


if __name__ == "__main__":
    unittest.main()
