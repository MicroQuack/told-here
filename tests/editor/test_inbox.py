"""Share a memory -> inbox -> the editor's approval -> the person's yes -> the map -> take down, on throwaway folders.
Meta's models are not called here (tests/day4 has the live run); the card the models would suggest is written in.

Run: .venv/bin/python -m unittest tests/editor/test_inbox.py -v
"""
import json, shutil, sys, tempfile, threading, unittest, urllib.request, uuid
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "editor"))
import server  # noqa: E402
import inbox  # noqa: E402

SAID = "I worked at trickers on Saint Michael's Road from 1962. I was a clicker, cutting the uppers from the hides."


def multipart(fields, audio=None):
    b = uuid.uuid4().hex
    out = b""
    for k, v in fields.items():
        out += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    if audio:
        out += f'--{b}\r\nContent-Disposition: form-data; name="audio"; filename="memory.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + audio + b"\r\n"
    return out + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


class Inbox(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        inbox.INBOX = self.tmp / "inbox"
        inbox.PUBLISHED = self.tmp / "published.json"
        inbox.ALLOW_TEST_PUBLISH = False
        self.started = []
        inbox.start_processing = self.started.append  # no Meta calls in these tests
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_port}"

    def tearDown(self):
        self.httpd.shutdown()
        shutil.rmtree(self.tmp)

    def send(self, fields, audio=None, origin="http://127.0.0.1:8790"):
        body, ctype = multipart(fields, audio)
        req = urllib.request.Request(self.base + "/api/memory", body, {"Content-Type": ctype, "Origin": origin})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read()), r.headers.get("Access-Control-Allow-Origin")

    def post(self, path, body):
        req = urllib.request.Request(self.base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return json.loads(r.read())

    def act(self, mid, **body):
        return self.post(f"/api/inbox/{mid}/act", {"by": "Tester", **body})

    def arrive(self, name="Jean Smith", **extra):
        r, _ = self.send({"name": name, "naming": "first", "consent": "yes", "typed": SAID, "place_id": "works-trickers", **extra})
        self.assertTrue(r["ok"], r)
        mid = r["id"]
        # What engine/memory_intake.py writes once Meta's models have passed the checks.
        d = inbox.INBOX / mid
        item = json.loads((d / "item.json").read_text())
        item.update({"state": "waiting", "words_in": SAID, "card": {"title": "I was a clicker", "place_id": "works-trickers",
                     "lines": [{"said": SAID, "tidy": "I worked at Tricker's on Saint Michael's Road from 1962. I was a clicker."}]}})
        (d / "item.json").write_text(json.dumps(item))
        return mid

    def token(self, mid):
        return json.loads((inbox.INBOX / mid / "item.json").read_text())["releases"][-1]["token"]

    def test_form_needs_consent_name_and_words(self):
        self.assertFalse(self.send({"name": "A", "typed": "x"})[0]["ok"])
        self.assertFalse(self.send({"consent": "yes", "typed": "x"})[0]["ok"])
        self.assertFalse(self.send({"consent": "yes", "name": "A"})[0]["ok"])
        r, cors = self.send({"consent": "yes", "name": "A", "typed": "x"})
        self.assertTrue(r["ok"])
        self.assertEqual(cors, "http://127.0.0.1:8790")
        self.assertEqual(self.started, [r["id"]])  # Meta's models are started on arrival

    def test_other_sites_get_no_cors(self):
        _, cors = self.send({"consent": "yes", "name": "A", "typed": "x"}, origin="https://evil.example")
        self.assertIsNone(cors)

    def test_recording_is_kept_as_sent(self):
        r, _ = self.send({"consent": "yes", "name": "A", "naming": "full"}, audio=b"RIFF fake wav")
        sub = json.loads((inbox.INBOX / r["id"] / "submission.json").read_text())
        self.assertEqual((inbox.INBOX / r["id"] / sub["audio"]["file"]).read_bytes(), b"RIFF fake wav")

    def test_edit_is_checked_and_voids_approval(self):
        mid = self.arrive()
        r = self.act(mid, action="edit", lines=["I worked at Barratt's from 1962."])
        self.assertFalse(r["ok"])
        self.assertIn("Barratt", r["error"])
        self.assertTrue(self.act(mid, action="approve")["ok"])
        self.assertTrue(self.get(f"/api/inbox/{mid}")["approval_valid"])
        self.assertTrue(self.act(mid, action="edit", lines=["I worked at Tricker's from 1962. I was a clicker."])["ok"])
        self.assertFalse(self.get(f"/api/inbox/{mid}")["approval_valid"])

    def test_full_loop_and_take_down(self):
        mid = self.arrive()
        self.assertFalse(self.act(mid, action="share")["ok"])  # not approved yet
        self.act(mid, action="approve")
        self.assertTrue(self.act(mid, action="share")["ok"])
        self.assertFalse(self.act(mid, action="publish")["ok"])  # no yes yet
        t = self.token(mid)
        page = self.get(f"/api/preview/{t}")
        self.assertEqual(page["kind"], "memory")
        self.assertEqual(page["who"], "Jean")
        self.assertEqual(page["sent"], SAID)
        self.assertTrue(self.post(f"/api/preview/{t}", {"answer": "yes"})["ok"])
        self.assertTrue(self.act(mid, action="publish")["ok"], self.get(f"/api/inbox/{mid}")["checks"])
        pub = json.loads(inbox.PUBLISHED.read_text())
        self.assertEqual([e["memory_id"] for e in pub["memories"]], [mid])
        self.assertEqual(pub["memories"][0]["place_ids"], ["works-trickers"])
        r = self.post(f"/api/preview/{t}", {"answer": "remove"})
        self.assertTrue(r["removed"])
        self.assertEqual(json.loads(inbox.PUBLISHED.read_text())["memories"], [])

    def test_a_name_the_person_wrote_in_their_change_note_counts(self):
        mid = self.arrive()
        fix = ["I worked at Tricker's on Saint Michael's Road from 1962, next to the Lamplighter. I was a clicker."]
        self.assertIn("Lamplighter", self.act(mid, action="edit", lines=fix)["error"])  # speech-to-text never heard it
        self.act(mid, action="approve")
        self.act(mid, action="share")
        t = self.token(mid)
        self.assertTrue(self.post(f"/api/preview/{t}", {"answer": "change", "note": "Please add that it was next to the Lamplighter"})["ok"])
        self.assertTrue(self.act(mid, action="edit", lines=fix)["ok"])  # now it is in their own words
        self.assertIn("Bradlaugh", self.act(mid, action="edit", lines=[fix[0][:-1] + ", near the Bradlaugh."])["error"])  # nobody wrote that

    def test_yes_to_an_older_card_does_not_count(self):
        mid = self.arrive()
        self.act(mid, action="approve")
        self.act(mid, action="share")
        t = self.token(mid)
        self.act(mid, action="edit", title="I was a clicker at Tricker's")
        r = self.post(f"/api/preview/{t}", {"answer": "yes"})
        self.assertFalse(r["ok"])
        self.act(mid, action="approve")
        self.assertFalse(self.act(mid, action="publish")["ok"])

    def test_test_memories_never_reach_the_real_map(self):
        mid = self.arrive(name="TEST Person")
        self.act(mid, action="approve")
        self.act(mid, action="share")
        self.post(f"/api/preview/{self.token(mid)}", {"answer": "yes"})
        r = self.act(mid, action="publish")
        self.assertFalse(r["ok"])
        self.assertIn("TEST", r["error"])

    def test_delete_removes_everything(self):
        mid = self.arrive()
        self.act(mid, action="approve")
        self.act(mid, action="share")
        self.post(f"/api/preview/{self.token(mid)}", {"answer": "yes"})
        self.act(mid, action="publish")
        self.assertFalse(self.act(mid, action="delete", confirm="no")["ok"])
        self.assertTrue(self.act(mid, action="delete", confirm="DELETE")["ok"])
        self.assertFalse((inbox.INBOX / mid).exists())
        self.assertEqual(json.loads(inbox.PUBLISHED.read_text())["memories"], [])

    def test_whatsapp_voice_note_joins_the_same_inbox(self):
        f = self.tmp / "pull" / "stories_wa-1_m1_json"
        f.mkdir(parents=True)
        (f / "media.bin").write_bytes(b"OggS fake")
        (f / "pulled.json").write_text(json.dumps({"key": "stories/wa-1/m1.json", "kind": "whatsapp", "media_mime": "audio/ogg",
            "record": {"contributor": "Jean", "type": "audio", "received_at": "2026-10-29T20:00:00Z",
                       "consent": {"how": "YES on WhatsApp", "at": "2026-10-29T19:59:00Z", "version": "2026-10-27"}}}))
        mid = inbox.receive_pulled(f)
        self.assertEqual(self.started, [mid])
        sub = json.loads((inbox.INBOX / mid / "submission.json").read_text())
        self.assertEqual(sub["naming"], "former")  # not asked yet: never their name by default
        self.assertEqual((inbox.INBOX / mid / "recording.ogg").read_bytes(), b"OggS fake")
        self.assertFalse(f.exists())
        self.assertTrue(any(i["id"] == mid for i in self.get("/api/inbox")))


if __name__ == "__main__":
    unittest.main()
