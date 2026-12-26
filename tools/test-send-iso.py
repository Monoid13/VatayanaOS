#!/usr/bin/env python3
"""Tries send-iso.sh with a pretend GitHub and a pretend Internet Archive on this computer. Nothing leaves it."""
import base64, hashlib, json, os, subprocess, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).with_name("send-iso.sh")
PARTS = [os.urandom(300_000), os.urandom(300_000), os.urandom(1234)]
WHOLE = b"".join(PARTS)


class Pretend(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args):
        pass

    def answer(self, code, body=b"", **more):
        self.send_response(code)
        for name, value in more.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        s = self.server
        if self.path == "/metadata/vatayanaos/files":
            files = [{"name": n, "sha1": hashlib.sha1(b).hexdigest()} for n, b in s.files.items()]
            return self.answer(200, json.dumps({"result": files} if files else {}).encode())
        body = s.release.get(self.path.removeprefix("/releases/v2.0/"))
        self.answer(200, body) if body is not None else self.answer(404)

    def do_PUT(self):
        s = self.server
        body = self.rfile.read(int(self.headers["Content-Length"]))
        s.seen.append(dict(self.headers))
        if s.trouble == "busy" and len(s.seen) < 3:
            return self.answer(503, b"SlowDown")
        if s.trouble == "elsewhere":
            return self.answer(307, Location="https://archive.org.example.com/x")
        if self.headers["authorization"] != "LOW the-key:the-secret":
            return self.answer(403, b"InvalidAccessKeyId")
        assert base64.b64decode(self.headers["Content-MD5"]) == hashlib.md5(body).digest()
        s.files[self.path.removeprefix("/vatayanaos/")] = body[:-1] if s.trouble == "cut" else body
        self.answer(200)


class SendIso(unittest.TestCase):
    def setUp(self):
        self.server = s = ThreadingHTTPServer(("127.0.0.1", 0), Pretend)
        s.files, s.seen, s.trouble = {}, [], None
        names = [f"vatayana-2.0.iso.part{n}" for n in (1, 2, 3)]
        s.release = dict(zip(names, PARTS))
        sums = [(WHOLE, "vatayana-2.0.iso"), *zip(PARTS, names), (b"x", "vatayana-update-26.04.json")]
        s.release["SHA256SUMS"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for b, n in sums).encode()
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)

    def run_it(self, version="2.0", **more):
        at = f"http://127.0.0.1:{self.server.server_port}"
        env = {"PATH": os.environ["PATH"], "RELEASES": at + "/releases", "STORE": at, "SHELF": at, "PAUSE": "0", "IA_ACCESS_KEY": "the-key", "IA_SECRET_KEY": "the-secret"} | more
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run(["sh", SCRIPT, version, folder], env=env, capture_output=True, text=True, timeout=60)
        self.assertNotIn("the-secret", done.stdout + done.stderr)
        return done

    def test_good(self):
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.server.files["vatayana.iso"], WHOLE)
        self.assertEqual(self.server.files["vatayana.iso.sha256"].decode(), hashlib.sha256(WHOLE).hexdigest() + "  vatayana.iso\n")
        again = self.run_it()
        self.assertEqual((again.returncode, len(self.server.seen)), (0, 2), "a second run sends nothing twice")

    def test_a_newer_version_takes_its_place(self):
        self.server.files["vatayana.iso"] = b"the version before"
        self.assertEqual(self.run_it().returncode, 0)
        self.assertEqual(self.server.files["vatayana.iso"], WHOLE)

    def test_a_busy_archive_is_tried_again(self):
        self.server.trouble = "busy"
        self.assertEqual(self.run_it().returncode, 0)

    def test_nothing_is_sent(self):
        for why, change in (("a damaged part", {"vatayana-2.0.iso.part2": b"wrong"}), ("a missing part", {"vatayana-2.0.iso.part3": None}),
                            ("other sums", {"SHA256SUMS": self.server.release["SHA256SUMS"].replace(hashlib.sha256(WHOLE).hexdigest().encode(), b"0" * 64)})):
            before = dict(self.server.release)
            self.server.release |= change
            with self.subTest(why):
                self.assertNotEqual(self.run_it().returncode, 0)
                self.assertEqual(self.server.seen, [])
            self.server.release = before
        for why, more in (("no keys", {"IA_SECRET_KEY": ""}), ("not a version", {"version": "2.0/../x"})):
            with self.subTest(why):
                self.assertNotEqual(self.run_it(**more).returncode, 0)
                self.assertEqual(self.server.seen, [])

    def test_a_wrong_key_says_so(self):
        done = self.run_it(IA_ACCESS_KEY="another")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("refused", done.stderr)

    def test_the_keys_go_nowhere_else(self):
        self.server.trouble = "elsewhere"
        done = self.run_it()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("strange", done.stderr)

    def test_what_arrives_must_be_the_same(self):
        self.server.trouble = "cut"
        done = self.run_it()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("differs", done.stderr)


if __name__ == "__main__":
    unittest.main()
