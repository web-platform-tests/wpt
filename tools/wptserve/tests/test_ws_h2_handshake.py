from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from wptserve.ws_h2_handshake import WsH2Handshaker


@pytest.mark.parametrize("status", [None, 201, 299])
def test_handshake_status(status):
    request = SimpleNamespace(
        method="CONNECT",
        uri="/echo",
        headers_in={":protocol": "websocket", "authority": "web-platform.test",
                    "sec-websocket-version": "13"},
        headers_out={},
        status=None,
        connection=None,
    )
    dispatcher = Mock()
    if status is not None:
        dispatcher.do_extra_handshake.side_effect = lambda req: setattr(req, "status", status)

    WsH2Handshaker(request, dispatcher).do_handshake()

    assert request.status == (status or 200)
