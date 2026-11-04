"""Share -> approve this exact film -> map -> take down, run on a throwaway copy of a story (the real story is never
touched). Uses the editor's own HTTP server on a free port.

Run: .venv/bin/python -m unittest tests/editor/test_release.py -v
"""
import hashlib, json, shutil, sys, tempfile, threading, unittest, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "editor"))
import server  # noqa: E402

REAL = ROOT / "private" / "stories" / "example-story"


class Release(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        server.STORIES = self.tmp / "stories"
        server.PUBLISHED = self.tmp / "map" / "data" / "published.json"
        server.FILMS = self.tmp / "map" / "films"
        sdir = server.STORIES / "test-story"
        (sdir / "builds" / "v6-1").mkdir(parents=True)
        for f in ("story.json", "library.json"):
            shutil.copy(REAL / f, sdir / f)
        shutil.copytree(REAL / "plans", sdir / "plans")
        story = json.loads((sdir / "story.json").read_text())
        story["id"] = "test-story"
        (sdir / "story.json").write_text(json.dumps(story))
        self.sdir, self.film = sdir, sdir / "builds" / "v6-1" / "film.mp4"
        self.film.write_bytes(b"fake film for tests")
        build = json.loads((REAL / "builds" / "v6-1" / "build.json").read_text())
        build["sha256"] = hashlib.sha256(self.film.read_bytes()).hexdigest()
        (sdir / "builds" / "v6-1" / "build.json").write_text(json.dumps(build))
        self.build = build
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_port}"

    def tearDown(self):
        self.httpd.shutdown()
        shutil.rmtree(self.tmp)

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return json.loads(r.read()) if "json" in r.headers["Content-Type"] else r.read()

    def post(self, path, body):
        req = urllib.request.Request(self.base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())

    def rel(self, **body):
        return self.post("/api/story/test-story/release", {"by": "Tester", **body})

    def snap(self):
        return self.get("/api/story/test-story")

    def approve_words_at_make(self):
        """Pretend the film was made after every memory's words were approved (what make_film records)."""
        plan = self.sdir / "plans" / "plan-v6-e1.json"
        src = json.loads((self.sdir / "plans" / "plan-v6.json").read_text())
        ids = sorted({b["memory_id"] for b in self.build["beats"]})
        src["editor"] = {"by": "Tester", "approvals": {i: {"status": "approved"} for i in ids}}
        plan.write_text(json.dumps(src))
        self.build["plan"] = str(plan)
        (self.sdir / "builds" / "v6-1" / "build.json").write_text(json.dumps(self.build))

    def test_full_flow(self):
        self.assertFalse(self.post("/api/story/test-story/release", {"action": "share", "build": "v6-1"})["ok"],
                         "sharing needs a name")
        self.assertTrue(self.rel(action="share", build="v6-1")["ok"])
        r = self.snap()["releases"][0]
        names = [p["name"] for p in r["people"]]
        self.assertEqual(sorted(names), ["Steve (grandson)", "her daughter"])
        self.assertFalse(r["ready"])
        self.assertNotIn("barratt-footshape-kingsthorpe-road", r["places"],
                         "a disputed place is never chosen by default")
        tokens = {p["name"]: p["link"].rsplit("/", 1)[1] for p in r["people"]}

        # The person's page shows their own words only, and the film plays.
        pv = self.get(f"/api/preview/{tokens['her daughter']}")
        self.assertEqual(pv["name"], "her daughter")
        self.assertTrue(all("Hutton" in m["film"] for m in pv["mine"]))
        self.assertEqual(self.get(pv["film"]), b"fake film for tests")
        self.assertIn(b"<video", self.get(f"/p/{tokens['her daughter']}"))

        # A change needs a note; a yes from one person is not enough.
        self.assertFalse(self.post(f"/api/preview/{tokens['her daughter']}", {"answer": "change"})["ok"])
        self.assertTrue(self.post(f"/api/preview/{tokens['Steve (grandson)']}", {"answer": "yes"})["ok"])
        self.assertFalse(self.rel(action="publish", release=r["id"])["ok"])
        self.assertTrue(self.post(f"/api/preview/{tokens['her daughter']}", {"answer": "yes"})["ok"])

        # Everyone said yes, but the words were not approved before this film was made: still refused.
        res = self.rel(action="publish", release=r["id"])
        self.assertFalse(res["ok"])
        self.assertIn("approved before the film was made", res["error"])

        self.approve_words_at_make()
        res = self.rel(action="publish", release=r["id"], summary="A skiver")
        self.assertTrue(res["ok"], res)
        pub = json.loads(server.PUBLISHED.read_text())
        self.assertEqual(len(pub["stories"]), 1)
        e = pub["stories"][0]
        self.assertEqual(e["sha256"], self.build["sha256"])
        self.assertEqual((server.FILMS / Path(e["film"]).name).read_bytes(), b"fake film for tests")
        self.assertTrue(self.snap()["releases"][0]["on_map"])

        # Consent recorded from the link, tied to this film.
        story = json.loads((self.sdir / "story.json").read_text())
        self.assertTrue(story["memories"][0]["consent"]["public"].startswith("yes, this film only"))

        # The daughter takes it down from her own link: gone from the map at once, file deleted, logged.
        res = self.post(f"/api/preview/{tokens['her daughter']}", {"answer": "remove"})
        self.assertTrue(res["removed"])
        self.assertEqual(json.loads(server.PUBLISHED.read_text())["stories"], [])
        self.assertFalse(any(server.FILMS.iterdir()))
        story = json.loads((self.sdir / "story.json").read_text())
        self.assertTrue(any("took film v6-1 off the map" in h["what"] for h in story["history"]))
        self.assertFalse(self.rel(action="publish", release=r["id"])["ok"], "her no blocks it again")

    def test_changed_file_voids_yes(self):
        self.rel(action="share", build="v6-1")
        r = self.snap()["releases"][0]
        tokens = [p["link"].rsplit("/", 1)[1] for p in r["people"]]
        for t in tokens:
            self.post(f"/api/preview/{t}", {"answer": "yes"})
        self.approve_words_at_make()
        self.film.write_bytes(b"a different film")
        res = self.rel(action="publish", release=r["id"])
        self.assertFalse(res["ok"])
        self.assertIn("exactly the one that was shared", res["error"])
        self.assertFalse(self.post(f"/api/preview/{tokens[0]}", {"answer": "yes"})["ok"])

    def test_bad_link(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.get("/api/preview/not-a-real-token-at-all")

    def test_baring_road_fix_moves_place(self):
        """The on-camera correction: Barrack Rd -> Baring Rd in her words, then Hutton's moves to Baring Road."""
        act = lambda **b: self.post("/api/story/test-story/act", {"by": "Tester", **b})
        aunty = next(m for m in self.snap()["memories"] if m["id"] == "aunty-msg1")
        k = next(i for i, c in enumerate(aunty["corrections"]) if c["heard"] == "baring Rd")
        self.assertTrue(act(action="fix_correction", memory="aunty-msg1", correction=k, said="Baring Rd", kind="test")["ok"])
        self.assertFalse(act(action="move_place", **{"from": "hutton-barrack-road", "to": "hutton-baring-road"})["ok"],
                         "a move needs a reason")
        self.assertFalse(act(action="move_place", why="x", **{"from": "barratt-footshape-kingsthorpe-road",
                                                               "to": "hutton-baring-road"})["ok"], "disputed stays put")
        self.assertTrue(act(action="move_place", why="she wrote Baring Rd",
                            **{"from": "hutton-barrack-road", "to": "hutton-baring-road"})["ok"])
        s = self.snap()
        self.assertEqual(s["errors"], [], "the plan still passes its checks")
        self.assertIn("hutton-baring-road", [p["place_id"] for p in s["places"]])
        self.assertNotIn("hutton-barrack-road", [p["place_id"] for p in s["places"]])
        beat = next(b for b in s["beats"] if b["memory_id"] == "aunty-msg1")
        self.assertEqual(beat["place_id"], "hutton-baring-road")
        self.assertIn("Baring Rd", beat["words"])
        self.rel(action="share", build="v6-1")
        self.assertIn("hutton-baring-road", self.snap()["releases"][0]["places"], "the share defaults to the new place")
        self.assertEqual(json.loads((REAL / "story.json").read_text())["places"][0]["place_id"], "hutton-barrack-road",
                         "the real story is untouched")

    def test_disputed_place_refused(self):
        self.rel(action="share", build="v6-1")
        r = self.snap()["releases"][0]
        self.rel(action="places", release=r["id"], places=["barratt-footshape-kingsthorpe-road"])
        checks = self.snap()["releases"][0]["checks"]
        self.assertFalse([c for c in checks if "place" in c["text"]][0]["ok"])


if __name__ == "__main__":
    unittest.main()
