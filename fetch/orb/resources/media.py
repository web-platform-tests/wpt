import os

FILES = {
    "adts": "webcodecs/sfx.adts",
    "flac": "mimesniff/media/resources/flac.flac",
    "mp3": "media/sound_5.mp3",
    "mp4": "mimesniff/media/resources/mp4.mp4",
    "png": "fetch/orb/resources/image.png",
    "webm": "mimesniff/media/resources/webm.webm",
}


def read(request, name):
    with open(os.path.join(request.doc_root, FILES[name]), "rb") as f:
        return f.read()


def matroska(request):
    data = read(request, "webm")
    # Change the EBML DocType from "webm" to "matroska", and grow the EBML
    # header (whose size is a 1-byte vint) accordingly.
    old = b"\x42\x82\x84webm"
    new = b"\x42\x82\x88matroska"
    assert data[4] & 0x80 and old in data
    size = (data[4] & 0x7F) + len(new) - len(old)
    return data[:4] + bytes([0x80 | size]) + data[5:].replace(old, new, 1)


def mp4_with_brand(request, brand):
    data = bytearray(read(request, "mp4"))
    # Replace the major brand and all compatible brands in the ftyp box.
    box_size = int.from_bytes(data[0:4], "big")
    assert data[4:8] == b"ftyp" and len(brand) == 4
    for offset in [8] + list(range(16, box_size, 4)):
        data[offset:offset + 4] = brand
    return bytes(data)


def mp3_320kbps():
    # Silent MPEG-1 Layer III mono frames at 320 kbps and 32 kHz. Each frame
    # is 1440 bytes, so sniffing needs more than 1024 bytes to find the second
    # frame header.
    frame = b"\xFF\xFB\xE8\xC0" + b"\x00" * (1440 - 4)
    return frame * 30


class BitWriter:
    def __init__(self):
        self.bits = []

    def put(self, value, count):
        for i in range(count - 1, -1, -1):
            self.bits.append((value >> i) & 1)

    def to_bytes(self):
        bits = self.bits + [0] * (-len(self.bits) % 8)
        return bytes(int("".join(map(str, bits[i:i + 8])), 2)
                     for i in range(0, len(bits), 8))


def fill_counts(payload_length):
    # A silent SCE (29 bits) and ID_END (3 bits) take 32 bits. Each FIL
    # element adds a 7-bit header and 1-14 bytes, or a 15-bit header and
    # 15-269 bytes.
    for long_fills in range(64):
        for short_fills in range(8):
            header_bits = 32 + 7 * short_fills + 15 * long_fills
            total = payload_length - (header_bits + 7) // 8
            low = short_fills + 15 * long_fills
            high = 14 * short_fills + 269 * long_fills
            if low <= total <= high:
                counts = [1] * short_fills + [15] * long_fills
                rest = total - low
                for i, count in enumerate(counts):
                    add = min(rest, (14 if i < short_fills else 269) - count)
                    counts[i] += add
                    rest -= add
                return counts
    raise ValueError("Can't build an ADTS frame of this length")


def adts_frame(frame_length):
    """A silent mono AAC-LC frame at 44.1 kHz, padded with fill elements to
    exactly frame_length bytes."""
    payload = BitWriter()
    # SCE, tag 0, global_gain 100, ics_info (long window, max_sfb 0, no
    # predictor), and no pulse, TNS, or gain control data.
    for value, count in [(0, 3), (0, 4), (100, 8), (0, 1), (0, 2), (0, 1),
                         (0, 6), (0, 1), (0, 1), (0, 1), (0, 1)]:
        payload.put(value, count)
    for count in fill_counts(frame_length - 7):
        payload.put(6, 3)  # ID_FIL
        if count < 15:
            payload.put(count, 4)
        else:
            payload.put(15, 4)
            payload.put(count - 14, 8)
        payload.put(0, 4)  # EXT_FILL
        payload.put(0, 4)  # fill_nibble
        for _ in range(count - 1):
            payload.put(0xA5, 8)
    payload.put(7, 3)  # ID_END
    header = BitWriter()
    # Sync word, MPEG-4, layer 0, no CRC, AAC LC, 44.1 kHz, mono, the frame
    # length, and a variable bitrate buffer fullness.
    for value, count in [(0xFFF, 12), (0, 1), (0, 2), (1, 1), (1, 2), (4, 4),
                         (0, 1), (1, 3), (0, 4), (frame_length, 13),
                         (0x7FF, 11), (0, 2)]:
        header.put(value, count)
    frame = header.to_bytes() + payload.to_bytes()
    assert len(frame) == frame_length
    return frame


def adts_with_first_frame_length(frame_length):
    # Sniffing needs the whole first frame and the next frame's sync word.
    return adts_frame(frame_length) + adts_frame(11) * 200


def mjpeg(request):
    png = read(request, "png")
    return (b"--frame\r\nContent-Type: image/png\r\n\r\n" + png +
            b"\r\n--frame--\r\n")


def main(request, response):
    src = request.GET.first(b"src").decode()
    if src == "matroska":
        body = matroska(request)
    elif src == "mp4":
        body = mp4_with_brand(request, request.GET.first(b"brand"))
    elif src == "mp3-320kbps":
        body = mp3_320kbps()
    elif src == "adts-frame-length":
        body = adts_with_first_frame_length(int(request.GET.first(b"length")))
    elif src == "mjpeg":
        body = mjpeg(request)
    else:
        body = read(request, src)

    body = body[int(request.GET.first(b"offset", b"0")):]

    response.headers.set(b"Content-Type", request.GET.first(b"type", b""))
    response.content = body
