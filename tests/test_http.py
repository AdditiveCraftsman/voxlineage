"""Exercise real HTTP on an ephemeral loopback port against a fake service."""
import http.client
import threading
import unittest
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from voxlineage import studio


class Loopback(unittest.TestCase):
    def test_multipart_and_redirect(self):
        received = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                payload = self.rfile.read(int(self.headers["Content-Length"]))
                header = "Content-Type: "+self.headers["Content-Type"]+"\r\n\r\n"
                form = BytesParser(policy=policy.default).parsebytes(header.encode()+payload)
                received.append((self.path, {part.get_param("name", header="content-disposition"):
                                             part.get_payload(decode=True) for part in form.iter_parts()}))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"text":"mock"}')

            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", "/other")
                self.end_headers()

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
            thread.start()
            real = http.client.HTTPConnection

            def redirect_port(host, port, timeout):
                self.assertEqual((host, port), ("127.0.0.1", 3900))
                return real(host, server.server_port, timeout=3)

            try:
                with patch("http.client.HTTPConnection", redirect_port):
                    data = b"\x00\xff\r\nmock"
                    reply = studio.transcribe(data, {"model": "faster-whisper"})
                    self.assertEqual(reply, b'{"text":"mock"}')
                    self.assertEqual(received, [(studio.TRANSCRIBE,
                                                 {"file": data, "model": b"faster-whisper"})])
                    with self.assertRaisesRegex(ValueError, "302"):
                        studio.request("/openapi.json")
            finally:
                server.shutdown()
                thread.join()
