import base64
import hashlib
import json
import struct

# Serves a large dictionary and a dcz response whose zstd window is larger
# than 8 MiB.
#
# RFC 9842 section 5: clients that announce dcz MUST be able to decompress
# resources compressed with a window size of at least 8 MB or 1.25 times the
# size of the dictionary, whichever is greater, up to a maximum of 128 MB.
#
# Query parameters:
#   id         - unique token for the test.
#   dict_size  - dictionary size in bytes.
#   data_size  - decompressed size (and so the zstd window size) in bytes.
#   mode       - "dictionary", "probe" or "data".
#
# mode=dictionary returns the dictionary with a Use-As-Dictionary header that
# matches the probe and data requests of the same id.
# mode=probe returns JSON that tells if the request offered the dictionary.
# mode=data returns a dcz body if the request offered the dictionary.

RESOURCE_PATH = b"/fetch/compression-dictionary/resources/large-window-dcz.py"
ZSTD_MAX_BLOCK_SIZE = 128 * 1024
DATA_BYTE = b"a"


def dictionary_bytes(size):
    # Deterministic, not very compressible content.
    pattern = bytes((i * 131 + 7) % 251 for i in range(4096))
    repeats = size // len(pattern) + 1
    return (pattern * repeats)[:size]


def sf_hash(content):
    return b":" + base64.b64encode(hashlib.sha256(content).digest()) + b":"


def zstd_rle_frame(size):
    # Single_Segment_flag = 1, Frame_Content_Size_flag = 2 (4 bytes), no
    # checksum, no dictionary ID. With Single_Segment_flag set the window size
    # is equal to Frame_Content_Size.
    out = bytearray(b"\x28\xb5\x2f\xfd")
    out.append(0xA0)
    out += struct.pack("<I", size)
    remaining = size
    while remaining > 0:
        block_size = min(remaining, ZSTD_MAX_BLOCK_SIZE)
        remaining -= block_size
        last = 1 if remaining == 0 else 0
        # Block_Type 1 = RLE_Block.
        header = last | (1 << 1) | (block_size << 3)
        out += struct.pack("<I", header)[:3]
        out += DATA_BYTE
    return bytes(out)


def main(request, response):
    test_id = request.GET.first(b"id")
    dict_size = int(request.GET.first(b"dict_size"))
    data_size = int(request.GET.first(b"data_size"))
    mode = request.GET.first(b"mode")

    dictionary = dictionary_bytes(dict_size)
    expected_hash = sf_hash(dictionary)

    response.headers.set(b"Vary", b"available-dictionary,accept-encoding")

    if mode == b"dictionary":
        match = RESOURCE_PATH + b"?id=" + test_id + b"*"
        response.headers.set(b"Use-As-Dictionary", b'match="' + match + b'"')
        response.headers.set(b"Cache-Control", b"max-age=3600")
        response.headers.set(b"Content-Type", b"application/octet-stream")
        return dictionary

    response.headers.set(b"Cache-Control", b"no-store")
    available = request.headers.get(b"available-dictionary", b"")

    if mode == b"probe":
        response.headers.set(b"Content-Type", b"application/json")
        return json.dumps({
            "available_dictionary": available.decode("utf-8"),
            "expected": expected_hash.decode("utf-8"),
            "accept_encoding":
                request.headers.get(b"accept-encoding", b"").decode("utf-8"),
        })

    # mode == data
    response.headers.set(b"Content-Type", b"application/octet-stream")
    if available != expected_hash:
        response.status = 412
        return b"dictionary not offered"
    response.headers.set(b"Content-Encoding", b"dcz")
    dcz_header = b"\x5e\x2a\x4d\x18\x20\x00\x00\x00"
    return dcz_header + hashlib.sha256(dictionary).digest() + \
        zstd_rle_frame(data_size)
