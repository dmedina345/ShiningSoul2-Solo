"""Read or write the running game's memory through mGBA's GDB server (start mGBA with -g).

mGBA closes its GDB server when a debugger detaches, so one bridge process holds the connection
for the whole session and the other commands talk to the bridge.

Usage:
  python tools/gdb.py serve                      run the bridge (keep it running in the background)
  python tools/gdb.py read <addr> <len>          hex dump
  python tools/gdb.py u16 <addr> [count]         16-bit values
  python tools/gdb.py u32 <addr> [count]         32-bit values
  python tools/gdb.py write <addr> <hexbytes>
  python tools/gdb.py char                       current character record summary
  python tools/gdb.py quit                       stop the bridge (the game keeps running)
"""
import json
import socket
import struct
import sys

HOST, GDB_PORT, BRIDGE_PORT = "127.0.0.1", 2345, 2346


class Gdb:
    def __init__(self):
        self.s = socket.create_connection((HOST, GDB_PORT), timeout=5)
        self.buf = b""
        self.running = False
        self.cmd("?")          # a fresh "-g" emulator is halted and answers this

    def _send(self, payload: str):
        data = payload.encode()
        self.s.sendall(b"$" + data + b"#" + f"{sum(data) & 0xFF:02x}".encode())

    def _recv_packet(self) -> str:
        while True:
            start = self.buf.find(b"$")
            end = self.buf.find(b"#", start + 1) if start >= 0 else -1
            if start >= 0 and end >= 0 and len(self.buf) >= end + 3:
                pkt = self.buf[start + 1:end]
                self.buf = self.buf[end + 3:]
                self.s.sendall(b"+")
                return pkt.decode("latin1")
            chunk = self.s.recv(65536)
            if not chunk:
                raise ConnectionError("gdb server closed the connection")
            self.buf += chunk

    def cmd(self, payload: str) -> str:
        self._send(payload)
        return self._recv_packet()

    def resume(self):
        if not self.running:
            self._send("c")
            self.running = True

    def halt(self):
        if self.running:
            self.s.sendall(b"\x03")
            self._recv_packet()      # stop reply
            self.running = False

    def read(self, addr: int, length: int) -> bytes:
        out = b""
        while length > 0:
            n = min(length, 0x100)
            r = self.cmd(f"m{addr:x},{n:x}")
            if r.startswith("E") and len(r) == 3:
                raise RuntimeError(f"read {addr:#x} failed: {r}")
            out += bytes.fromhex(r)
            addr += n
            length -= n
        return out

    def write(self, addr: int, data: bytes):
        r = self.cmd(f"M{addr:x},{len(data):x}:{data.hex()}")
        if r != "OK":
            raise RuntimeError(f"write {addr:#x} failed: {r}")


def serve():
    g = Gdb()
    g.resume()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, BRIDGE_PORT))
    srv.listen(4)
    print("bridge ready", flush=True)
    while True:
        conn, _ = srv.accept()
        with conn:
            req = json.loads(conn.makefile("r").readline())
            try:
                if req["op"] == "quit":
                    conn.sendall(b'{"ok": true}\n')
                    return
                g.halt()
                if req["op"] == "read":
                    res = {"ok": True, "hex": g.read(req["addr"], req["len"]).hex()}
                elif req["op"] == "write":
                    g.write(req["addr"], bytes.fromhex(req["hex"]))
                    res = {"ok": True}
                else:
                    res = {"ok": False, "error": "unknown op"}
            except Exception as e:  # report to the client, keep serving
                res = {"ok": False, "error": repr(e)}
            finally:
                try:
                    g.resume()
                except OSError:
                    pass
            conn.sendall((json.dumps(res) + "\n").encode())


def call(req: dict) -> dict:
    with socket.create_connection((HOST, BRIDGE_PORT), timeout=10) as s:
        s.sendall((json.dumps(req) + "\n").encode())
        res = json.loads(s.makefile("r").readline())
    if not res.get("ok"):
        raise SystemExit(f"bridge error: {res.get('error')}")
    return res


def read(addr: int, length: int) -> bytes:
    out = b""
    while length > 0:           # mGBA rejects big reads, so ask in small pieces
        n = min(length, 0x100)
        out += bytes.fromhex(call({"op": "read", "addr": addr, "len": n})["hex"])
        addr += n
        length -= n
    return out


def main() -> None:
    cmd = sys.argv[1]
    if cmd == "serve":
        serve()
    elif cmd == "quit":
        call({"op": "quit"})
    elif cmd == "read":
        addr, ln = int(sys.argv[2], 0), int(sys.argv[3], 0)
        data = read(addr, ln)
        for o in range(0, ln, 16):
            print(f"{addr + o:08x}  {data[o:o + 16].hex(' ')}")
    elif cmd in ("u16", "u32"):
        addr = int(sys.argv[2], 0)
        n = int(sys.argv[3], 0) if len(sys.argv) > 3 else 1
        size, fmt = (2, "H") if cmd == "u16" else (4, "I")
        print(" ".join(str(v) for v in struct.unpack(f"<{n}{fmt}", read(addr, n * size))))
    elif cmd == "write":
        call({"op": "write", "addr": int(sys.argv[2], 0), "hex": sys.argv[3]})
        print("ok")
    elif cmd == "char":
        ptr = struct.unpack("<I", read(0x03003600, 4))[0]
        print(f"character record at {ptr:#010x}")
        rec = read(ptr, 0x15C + 25 * 16)
        u16 = lambda o: struct.unpack_from("<H", rec, o)[0]
        u32 = lambda o: struct.unpack_from("<I", rec, o)[0]
        print(f"class {u16(0x14)}  STR {u16(0x1C)} DEX {u16(0x1E)} INT {u16(0x20)} VIT {u16(0x22)} "
              f"walk speed {u16(0x24)}  EXP {u32(0x28)}  level {u32(0x2C)}")
        print("inventory slots (type, id, raw):")
        for i in range(25):
            slot = rec[0x15C + i * 16:0x15C + (i + 1) * 16]
            if any(slot):
                t, item = struct.unpack_from("<HH", slot)
                print(f"  {i:2d}: type {t} id {item}  {slot.hex(' ')}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
