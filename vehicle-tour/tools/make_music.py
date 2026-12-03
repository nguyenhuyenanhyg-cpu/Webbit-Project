"""產生四段原創循環背景音樂 -> ../music/*.wav（只用 Python 標準函式庫）"""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parent.parent / "music"


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def osc(kind, p):
    p %= 1
    if kind == "sine":
        return math.sin(2 * math.pi * p)
    if kind == "tri":
        return 4 * abs(p - 0.5) - 1
    if kind == "square":
        return 0.5 if p < 0.5 else -0.5
    if kind == "wood":  # 木琴：基音加高泛音
        return math.sin(2 * math.pi * p) + 0.35 * math.sin(8 * math.pi * p)
    return 2 * p - 1  # saw


class Loop:
    def __init__(self, bpm, beats):
        self.spb = 60 / bpm
        self.buf = [0.0] * int(beats * self.spb * RATE)

    def add(self, start, data):
        # 尾音繞回開頭，循環時不會有斷點
        i0 = int(start * self.spb * RATE)
        n = len(self.buf)
        for i, v in enumerate(data):
            self.buf[(i0 + i) % n] += v

    def note(self, start, length, midi, kind="sine", vol=0.2, attack=0.01, decay=3.0):
        dur = length * self.spb + 0.12
        f = hz(midi)
        data = []
        for i in range(int(dur * RATE)):
            t = i / RATE
            env = min(1, t / attack) * math.exp(-decay * t) * min(1, (dur - t) / 0.08)
            data.append(osc(kind, f * t) * env * vol)
        self.add(start, data)

    def kick(self, start, vol=0.45):
        self.add(start, [math.sin(2 * math.pi * (110 - 180 * min(i / RATE, 0.3)) * i / RATE)
                         * math.exp(-18 * i / RATE) * vol for i in range(int(0.25 * RATE))])

    def hat(self, start, vol=0.08, decay=60):
        rnd = random.Random(int(start * 100))
        data, prev = [], 0.0
        for i in range(int(0.12 * RATE)):
            x = rnd.uniform(-1, 1)
            data.append((x - prev) * 0.5 * math.exp(-decay * i / RATE) * vol)
            prev = x
        self.add(start, data)

    def save(self, name):
        peak = max(abs(v) for v in self.buf)
        k = 0.8 / peak * 32767
        OUT.mkdir(exist_ok=True)
        with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(b"".join(struct.pack("<h", int(v * k)) for v in self.buf))
        print(name, round(len(self.buf) / RATE, 1), "s")


def melody(loop, notes, **kw):
    beat = 0
    for midi, length in notes:
        if midi:
            loop.note(beat, length, midi, **kw)
        beat += length


def ox():  # 鄉間：悠閒的五聲音階笛聲
    s = Loop(84, 16)
    melody(s, [(76, 1), (79, 1), (81, 1.5), (79, .5), (76, 1), (74, 1), (72, 2),
               (74, 1), (76, 1), (79, 1), (76, 1), (74, 1.5), (69, .5), (72, 2)],
           kind="sine", vol=.26, attack=.05, decay=1.2)
    for bar, root in enumerate([48, 45, 53, 48]):
        for i, step in enumerate([0, 7, 12, 7]):
            s.note(bar * 4 + i, .9, root + step, "tri", .16, .01, 3.5)
        s.hat(bar * 4 + 1.5, .05)
        s.hat(bar * 4 + 3.5, .05)
    s.save("ox")


def moto():  # 市區車陣：輕快跳躍
    s = Loop(138, 16)
    melody(s, [(72, .5), (76, .5), (79, .5), (0, .5), (81, .5), (79, .5), (76, 1),
               (74, .5), (77, .5), (81, .5), (0, .5), (79, .5), (77, .5), (74, 1),
               (76, .5), (79, .5), (84, .5), (0, .5), (83, .5), (79, .5), (76, 1),
               (77, .5), (76, .5), (74, .5), (71, .5), (72, 1), (0, 1)],
           kind="square", vol=.16, decay=4)
    for bar, root in enumerate([48, 50, 52, 55]):
        for i in range(8):
            s.note(bar * 4 + i * .5, .4, root - 12 + (12 if i % 2 else 0), "tri", .22, .005, 6)
        for b in range(4):
            s.kick(bar * 4 + b, .35)
            s.hat(bar * 4 + b + .5, .12)
    s.save("moto")


def safari():  # 草原：木琴與鼓
    s = Loop(108, 16)
    pattern = [0, 7, 12, 7, 4, 12, 7, 4]
    for bar, root in enumerate([62, 67, 60, 62]):
        for i, step in enumerate(pattern):
            s.note(bar * 4 + i * .5, .45, root + step, "wood", .17, .003, 7)
        s.note(bar * 4, 1.8, root - 24, "sine", .3, .01, 1.8)
        s.note(bar * 4 + 2.5, 1.2, root - 17, "sine", .25, .01, 2.5)
        for b in [0, 1.5, 2, 3]:
            s.kick(bar * 4 + b, .4)
        for b in [.75, 1, 2.75, 3.5, 3.75]:
            s.hat(bar * 4 + b, .14, 35)
    melody(s, [(0, 4), (86, 1), (83, 1), (79, 2), (0, 4), (81, 1), (78, 1), (74, 2)],
           kind="sine", vol=.14, attack=.06, decay=1.4)
    s.save("safari")


def tesla():  # 城市夜景：電子琶音
    s = Loop(112, 16)
    for bar, chord in enumerate([[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]):
        for i in range(16):
            s.note(bar * 4 + i * .25, .22, chord[[0, 1, 2, 3, 2, 1][i % 6]] + 12, "saw", .06, .004, 9)
        for midi in chord[:3]:
            s.note(bar * 4, 3.8, midi, "sine", .09, .25, .5)
        for b in range(4):
            s.kick(bar * 4 + b, .38)
            s.note(bar * 4 + b + .5, .4, chord[0] - 24, "tri", .25, .005, 5)
            s.hat(bar * 4 + b + .5, .1)
    s.save("tesla")


if __name__ == "__main__":
    for track in (ox, moto, safari, tesla):
        track()
