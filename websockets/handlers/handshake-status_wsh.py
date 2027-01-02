from urllib.parse import urlsplit

from pywebsocket3 import common
from pywebsocket3.handshake import AbortedByUserException, HandshakeException, hybi


def web_socket_do_extra_handshake(request):
    status = urlsplit(request.uri).query
    request.ws_protocol = 'echo'

    if request.protocol in ('HTTP/2', 'HTTP/3'):
        if status in ('200', '201', '299'):
            request.status = int(status)
            return
        raise HandshakeException('Reject Extended CONNECT', status=403)
    elif status == '101':
        return
    elif status == '200':
        # Keep the Upgrade headers valid so only the status is wrong.
        key = request.headers_in.get(common.SEC_WEBSOCKET_KEY_HEADER)
        request.connection.write(
            b'HTTP/1.1 200 OK\r\n'
            b'Connection: Upgrade\r\n'
            b'Upgrade: websocket\r\n'
            b'Sec-WebSocket-Accept: %s\r\n'
            b'Sec-WebSocket-Protocol: echo\r\n'
            b'Content-Length: 0\r\n\r\n' % hybi.compute_accept_from_unicode(key))
    else:
        request.connection.write(
            b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n')
    raise AbortedByUserException('Reject the handshake')


def web_socket_transfer_data(request):
    if request.ws_stream.receive_message() == 'transport':
        request.ws_stream.send_message(request.protocol)
        request.ws_stream.receive_message()
