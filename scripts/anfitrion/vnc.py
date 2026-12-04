"""Minimal RFB (VNC) client for VMware's built-in VNC server.

Usage: python vnc.py PORT action [action ...]
Actions:
  shot:FILE.png        capture full screen
  type:TEXT            type literal text (\\n -> Return)
  key:NAME[+NAME..]    press a key combo (e.g. key:Return, key:ctrl+alt+t, key:F2)
  click:X,Y            left click at (X,Y)   (dclick:X,Y double, rclick:X,Y right)
  move:X,Y
  wait:SECONDS
"""
import socket, struct, sys, time
from PIL import Image

KEYS = {
    'return': 0xff0d, 'enter': 0xff0d, 'tab': 0xff09, 'esc': 0xff1b, 'escape': 0xff1b,
    'backspace': 0xff08, 'delete': 0xffff, 'del': 0xffff, 'space': 0x20,
    'up': 0xff52, 'down': 0xff54, 'left': 0xff51, 'right': 0xff53,
    'home': 0xff50, 'end': 0xff57, 'pgup': 0xff55, 'pgdn': 0xff56,
    'shift': 0xffe1, 'ctrl': 0xffe3, 'alt': 0xffe9, 'super': 0xffeb,
}
for i in range(1, 13):
    KEYS['f%d' % i] = 0xffbe + i - 1


class VNC:
    def __init__(self, port, host='127.0.0.1'):
        self.s = socket.create_connection((host, port), timeout=30)
        ver = self.recv(12)
        self.s.sendall(b'RFB 003.008\n')
        n = self.recv(1)[0]
        if n == 0:
            raise RuntimeError('server refused: ' + self.recv(struct.unpack('>I', self.recv(4))[0]).decode())
        types = self.recv(n)
        if 1 not in types:
            raise RuntimeError('no None-auth, types=%r' % list(types))
        self.s.sendall(b'\x01')
        if struct.unpack('>I', self.recv(4))[0] != 0:
            raise RuntimeError('auth failed')
        self.s.sendall(b'\x01')  # shared
        self.w, self.h = struct.unpack('>HH', self.recv(4))
        self.recv(16)
        self.recv(struct.unpack('>I', self.recv(4))[0])
        # 32bpp, depth 24, little endian, true colour, r<<16 g<<8 b
        self.s.sendall(struct.pack('>BxxxBBBBHHHBBBxxx', 0, 32, 24, 0, 1, 255, 255, 255, 16, 8, 0))
        self.s.sendall(struct.pack('>BxHii', 2, 2, 0, -223))
        self.fb = Image.new('RGB', (self.w, self.h))

    def recv(self, n):
        buf = b''
        while len(buf) < n:
            c = self.s.recv(n - len(buf))
            if not c:
                raise EOFError
            buf += c
        return buf

    def update(self, incremental=0):
        self.s.sendall(struct.pack('>BBHHHH', 3, incremental, 0, 0, self.w, self.h))
        while True:
            t = self.recv(1)[0]
            if t == 0:
                break
            elif t == 2:
                continue
            elif t == 3:
                self.recv(3)
                self.recv(struct.unpack('>I', self.recv(4))[0])
            elif t == 1:
                _, _, nc = struct.unpack('>xHH', self.recv(5))
                self.recv(nc * 6)
            else:
                raise RuntimeError('unknown msg %d' % t)
        self.recv(1)
        nr = struct.unpack('>H', self.recv(2))[0]
        for _ in range(nr):
            x, y, w, h, enc = struct.unpack('>HHHHi', self.recv(12))
            if enc == 0:
                data = self.recv(w * h * 4)
                img = Image.frombuffer('RGB', (w, h), data, 'raw', 'BGRX', 0, 1)
                self.fb.paste(img, (x, y))
            elif enc == -223:
                self.w, self.h = w, h
                self.fb = Image.new('RGB', (w, h))
                return self.update(0)
            else:
                raise RuntimeError('unexpected encoding %d' % enc)

    def shot(self, path):
        self.update(0)
        self.fb.save(path)
        print('shot %s %dx%d' % (path, self.w, self.h))

    def keyev(self, ks, down):
        self.s.sendall(struct.pack('>BBxxI', 4, 1 if down else 0, ks))

    def tap(self, ks, delay=0.03):
        self.keyev(ks, 1); time.sleep(delay); self.keyev(ks, 0); time.sleep(delay)

    def combo(self, spec):
        parts = [p.strip().lower() if len(p.strip()) > 1 else p.strip() for p in spec.split('+')]
        syms = [KEYS[p] if p in KEYS else ord(p) for p in parts]
        for s in syms:
            self.keyev(s, 1); time.sleep(0.03)
        for s in reversed(syms):
            self.keyev(s, 0); time.sleep(0.03)
        time.sleep(0.05)

    SHIFTED = {'~': '`', '!': '1', '@': '2', '#': '3', '$': '4', '%': '5', '^': '6', '&': '7',
               '*': '8', '(': '9', ')': '0', '_': '-', '+': '=', '{': '[', '}': ']', '|': '\\',
               ':': ';', '"': "'", '<': ',', '>': '.', '?': '/'}

    def type(self, text):
        # VMware's VNC server maps keysyms to US scancodes without adding Shift,
        # so shifted characters are sent as Shift + base key.
        for ch in text:
            if ch == '\n':
                self.tap(0xff0d)
            elif ch == '\t':
                self.tap(0xff09)
            elif ch in self.SHIFTED or ch.isupper() and ch.isascii():
                base = self.SHIFTED.get(ch, ch.lower())
                self.keyev(0xffe1, 1); time.sleep(0.02)
                self.tap(ord(base))
                self.keyev(0xffe1, 0); time.sleep(0.02)
            else:
                o = ord(ch)
                self.tap(o if o < 0x100 else 0x01000000 | o)

    def pointer(self, x, y, mask):
        self.s.sendall(struct.pack('>BBHH', 5, mask, x, y))

    def click(self, x, y, button=1, count=1):
        self.pointer(x, y, 0); time.sleep(0.1)
        for _ in range(count):
            self.pointer(x, y, button); time.sleep(0.08)
            self.pointer(x, y, 0); time.sleep(0.08)


def main():
    port = int(sys.argv[1])
    v = VNC(port)
    for a in sys.argv[2:]:
        cmd, _, arg = a.partition(':')
        if cmd == 'shot':
            v.shot(arg)
        elif cmd == 'type':
            v.type(arg.replace('\\n', '\n'))
        elif cmd == 'key':
            v.combo(arg)
        elif cmd in ('click', 'dclick', 'rclick', 'move'):
            x, y = map(int, arg.split(','))
            if cmd == 'move':
                v.pointer(x, y, 0)
            else:
                v.click(x, y, 4 if cmd == 'rclick' else 1, 2 if cmd == 'dclick' else 1)
        elif cmd == 'wait':
            time.sleep(float(arg))
        else:
            raise SystemExit('unknown action ' + a)
    v.s.close()


if __name__ == '__main__':
    main()
