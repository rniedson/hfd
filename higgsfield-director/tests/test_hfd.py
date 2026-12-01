"""Tests of hfd.py. Run from the skill root:  python3 -m unittest discover -s tests -v

Each test marked "RC3" reproduces a defect measured in the ChatGPT version (docs/RC3-EVALUATION.md).
"""
import copy
import csv
import datetime
import io
import json
import os
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hfd  # noqa: E402

# The prices in these tests are made up: always 0 or at least 1000 credits, which no 5 s quote costs, so none of them
# can pass for a model's price. A real price comes from the day's table (hfd.py prices), never from a file of this
# repository. ThisFile.test_no_made_up_price_can_pass_for_a_real_one keeps it so.
CATALOG = {
    "generated_at": "2099-01-01",
    "models": {
        "cs4": hfd._normalize_model({
            "id": "cs4", "name": "Cinema Studio 4.0", "output_type": "video",
            "aspect_ratios": ["auto", "16:9", "9:16"],
            "parameters": [
                {"name": "mode", "options": ["t2v", "omni_reference", "video_edit", "video_extension"]},
                {"name": "duration", "min": 4, "max": 30, "default": 5},
                {"name": "resolution", "options": ["480p", "720p", "1080p"]},
                {"name": "generate_audio", "type": "bool", "default": True}],
            "medias": [{"roles": ["start_image", "end_image", "image_references"]}]}),
        "veo": hfd._normalize_model({
            "id": "veo", "name": "Veo", "output_type": "video", "aspect_ratios": ["16:9", "9:16"],
            "parameters": [{"name": "duration", "options": [4, 6, 8]}], "tags": ["audio"],
            "medias": [{"roles": ["start_image"]}]}),
        "silent": hfd._normalize_model({
            "id": "silent", "name": "No sound", "output_type": "video", "aspect_ratios": [],
            "parameters": [{"name": "duration", "min": 3, "max": 10}],
            "medias": [{"roles": ["video_references"]}]}),
        "kling": hfd._normalize_model({
            "id": "kling", "name": "Kling", "output_type": "video", "aspect_ratios": ["16:9", "9:16", "1:1"],
            "parameters": [{"name": "duration", "min": 3, "max": 15},
                           {"name": "sound", "options": ["on", "off"], "default": "on"}],
            "medias": [{"roles": ["start_image", "end_image"]}]}),
        "photo": hfd._normalize_model({
            "id": "photo", "name": "Image", "output_type": "image", "aspect_ratios": ["1:1"],
            "parameters": [], "medias": []}),
    },
}


def project(**kw):
    p = {"model": "cs4", "mode": "t2v", "aspect_ratio": "9:16",
         "shots": [{"id": "T01", "duration": 5, "subject": "A glass bottle", "action": "It rests on a plinth",
                    "camera": "slow orbit"}]}
    p.update(kw)
    return p


def shot(p, **kw):
    p["shots"][0].update(kw)
    return p


class Camera(unittest.TestCase):
    def warnings(self, txt):
        return hfd.check_camera(txt)[0]

    def test_rc3_negation_is_not_a_conflict(self):
        for txt in ("static camera, no orbit", "locked-off shot, no pan or dolly",
                    "Locked-off shot without any zoom", "fixed camera, never pans"):
            self.assertEqual(self.warnings(txt), [], txt)

    def test_rc3_static_subject_is_not_a_static_camera(self):
        self.assertEqual(self.warnings("slow orbit around a static subject"), [])

    def test_phases_are_allowed(self):
        self.assertEqual(self.warnings("static camera, then a slow dolly in"), [])
        self.assertEqual(self.warnings("Locked-off for two seconds; then slow push-in"), [])

    def test_real_conflict_becomes_a_warning(self):
        w = self.warnings("static camera with a slow orbit")
        self.assertTrue(w and "static and moving" in w[0])

    def test_two_simultaneous_movements(self):
        w = self.warnings("dolly in while panning left")
        self.assertTrue(any("more than one movement" in x for x in w))

    def test_rc3_camera_never_blocks_compilation(self):
        p = shot(project(), camera="static camera with a slow orbit")
        r = hfd.compile_project(p, CATALOG)
        self.assertEqual(r["errors"], [])
        self.assertTrue(r["warnings"])


class ModelAndAudio(unittest.TestCase):
    def test_rc3_cinema_studio_audio_stays_in_the_prompt(self):
        p = shot(project(), sound="soft glass chime")
        r = hfd.compile_project(p, CATALOG)
        t = r["shots"][0]
        self.assertIn("Audio: Soft glass chime.", t["prompt"])
        self.assertIs(t["parameters"]["generate_audio"], True)
        self.assertFalse(any("post-production" in w for w in r["warnings"]))

    def test_kling_uses_on_off(self):
        t = hfd.compile_project(shot(project(model="kling"), sound="rain"), CATALOG)["shots"][0]
        self.assertEqual(t["parameters"]["sound"], "on")
        t = hfd.compile_project(project(model="kling"), CATALOG)["shots"][0]
        self.assertEqual(t["parameters"]["sound"], "off")

    def test_model_without_audio_warns(self):
        r = hfd.validate(shot(project(model="silent"), sound="rain"), CATALOG)
        self.assertTrue(any("post-production" in w for w in r["warnings"]))

    def test_rc3_unknown_model_warns(self):
        r = hfd.validate(project(model="kling-3.0"), CATALOG)
        self.assertTrue(any("is not in the snapshot" in w for w in r["warnings"]))

    def test_duration_outside_the_model(self):
        self.assertTrue(hfd.validate(shot(project(), duration=31), CATALOG)["errors"])
        self.assertTrue(hfd.validate(shot(project(model="veo", aspect_ratio="16:9"), duration=5), CATALOG)["errors"])
        self.assertEqual(hfd.validate(shot(project(model="veo", aspect_ratio="16:9"), duration=6),
                                      CATALOG)["errors"], [])

    def test_aspect_ratio_and_resolution(self):
        self.assertTrue(hfd.validate(project(aspect_ratio="4:3"), CATALOG)["errors"])
        self.assertTrue(hfd.validate(project(resolution="4k"), CATALOG)["errors"])

    def test_i2v_picks_the_omni_reference_mode(self):
        p = project(mode="i2v", references=["start_image"], preserve=["face"])
        t = hfd.compile_project(p, CATALOG)["shots"][0]
        self.assertEqual(t["parameters"]["mode"], "omni_reference")
        self.assertTrue(t["prompt"].startswith("The reference image is the opening frame; preserve face."))
        self.assertNotIn("A glass bottle", t["prompt"])  # in i2v the image already brings the subject

    def test_i2v_without_start_image(self):
        p = project(model="silent", mode="i2v", aspect_ratio=None)
        self.assertTrue(any("start image" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_mode_and_model_type(self):
        self.assertTrue(hfd.validate(project(model="photo", aspect_ratio="1:1"), CATALOG)["errors"])

    def test_image_ignores_time_and_sound(self):
        p = project(model="photo", mode="image", aspect_ratio="1:1")
        shot(p, sound="rain", camera="dolly in")
        r = hfd.compile_project(p, CATALOG)
        self.assertEqual(r["errors"], [])
        self.assertNotIn("Audio", r["shots"][0]["prompt"])
        self.assertNotIn("orbit", r["shots"][0]["prompt"].lower())

    def test_image_with_unknown_model_sends_no_duration(self):
        p = shot(project(model="new_model", mode="image"), duration=7)
        r = hfd.compile_project(p, CATALOG)
        self.assertEqual(r["errors"], [])
        self.assertNotIn("duration", r["shots"][0]["parameters"])


class Continuity(unittest.TestCase):
    def base(self):
        p = project(bibles={"P01": {"description": "A black bottle with a gold cap", "fixed": {"color": "black"}}})
        t1 = {"id": "T01", "duration": 5, "entities": ["P01"], "action": "rests", "start": {"P01": {"place": "table"}}}
        t2 = {"id": "T02", "duration": 5, "entities": ["P01"], "action": "rests", "start": {"P01": {"place": "floor"}}}
        p["shots"] = [t1, t2]
        return p

    def test_rc3_shot_without_end_still_checks_the_boundary(self):
        r = hfd.validate(self.base(), CATALOG)
        self.assertTrue(any("T02: P01.place starts" in e for e in r["errors"]), r)
        self.assertTrue(any("T01: no 'end'" in w for w in r["warnings"]))

    def test_approved_change(self):
        p = self.base()
        p["shots"][1]["approved_changes"] = ["P01.place"]
        self.assertEqual(hfd.validate(p, CATALOG)["errors"], [])

    def test_fixed_attribute(self):
        p = self.base()
        p["shots"][0]["end"] = {"P01": {"color": "red", "place": "table"}}
        self.assertTrue(any("the bible fixes" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_entity_without_bible_entry(self):
        p = self.base()
        p["shots"][0]["entities"] = ["X9"]
        self.assertTrue(any("X9" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_bible_description_repeats_in_every_shot(self):
        p = self.base()
        p["shots"][1]["approved_changes"] = ["P01.place"]
        r = hfd.compile_project(p, CATALOG)
        for t in r["shots"]:
            self.assertTrue(t["prompt"].startswith("A black bottle with a gold cap."))

    def test_axis_180(self):
        p = self.base()
        p["shots"][1]["approved_changes"] = ["P01.place"]
        p["axis"] = [[0, 0], [4, 0]]
        p["shots"][0]["camera_xy"] = [1, -2]
        p["shots"][1]["camera_xy"] = [1, 2]
        self.assertTrue(any("180" in w for w in hfd.validate(p, CATALOG)["warnings"]))
        p["shots"][1]["motivated_crossing"] = True
        self.assertFalse(any("180" in w for w in hfd.validate(p, CATALOG)["warnings"]))


class Characters(unittest.TestCase):
    """The identity a bible can hold besides its text (#115): an Element, a Soul character, the approved sheet."""
    UUID = "3f2b7c1e-8d4a-4f6b-9c2e-1a5d7e9f0b3c"

    def base(self, **bible):
        b = {"type": "character", "description": "A woman with short grey hair and a green raincoat",
             "fixed": {"hair": "short grey", "coat": "green raincoat"}}
        b.update(bible)
        p = project(bibles={"C01": b})
        p["shots"][0]["entities"] = ["C01"]
        del p["shots"][0]["subject"]
        return p

    def catalog(self, elements=None, soul=False):
        """The test catalog where cs4 takes Elements (by the dated record) and a Soul (by a soul_id parameter)."""
        c = copy.deepcopy(CATALOG)
        if elements is not None:
            c["capabilities"] = {"elements": {"read_at": "2099-01-01", "source": "test record",
                                              "models": {"cs4": "Cinema Studio 4.0"} if elements else {}}}
        if soul:
            c["models"]["cs4"]["parameters"].append("soul_id")
        return c

    def test_the_three_fields_are_accepted(self):
        r = hfd.validate(self.base(element_id=self.UUID, soul_id="soul_123", sheet="job-42"), self.catalog(soul=True))
        self.assertEqual(r["errors"], [])
        self.assertTrue(any("not verified offline" in w and self.UUID in w for w in r["warnings"]), r)

    def test_a_malformed_id_is_an_error_never_a_traceback(self):
        for field, value in (("element_id", "not-a-uuid"), ("element_id", 42), ("soul_id", "has space"),
                             ("sheet", ""), ("soul_id", "x" * 200)):
            r = hfd.validate(self.base(**{field: value}), CATALOG)
            self.assertTrue(any(f"'{field}' must be" in e for e in r["errors"]), (field, value, r))
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text(json.dumps(self.base(element_id="not-a-uuid")), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = hfd.main(["validate", str(f)])
            self.assertEqual(code, 1, err.getvalue())   # a content error, as every other malformed field of a project
            self.assertNotIn("Traceback", err.getvalue() + out.getvalue())
            self.assertIn("'element_id' must be", out.getvalue())

    def test_an_element_opens_the_prompt_on_a_model_that_takes_elements(self):
        r = hfd.compile_project(self.base(element_id=self.UUID), self.catalog(elements=True))
        prompt = r["shots"][0]["prompt"]
        self.assertTrue(prompt.startswith(f"<<<{self.UUID}>>> (hair: short grey; coat: green raincoat)."), prompt)
        self.assertNotIn("A woman with short grey hair", prompt)
        self.assertNotIn("medias", r["shots"][0]["parameters"])

    def test_the_description_stays_on_a_model_that_does_not(self):
        for catalog in (CATALOG, self.catalog(elements=False)):
            prompt = hfd.compile_project(self.base(element_id=self.UUID), catalog)["shots"][0]["prompt"]
            self.assertTrue(prompt.startswith("A woman with short grey hair and a green raincoat."), prompt)
            self.assertNotIn("<<<", prompt)

    def test_a_soul_goes_to_the_parameters_never_to_the_prompt(self):
        r = hfd.compile_project(self.base(soul_id="soul_123"), self.catalog(soul=True))
        self.assertEqual(r["shots"][0]["parameters"].get("soul_id"), "soul_123")
        self.assertNotIn("soul_123", r["shots"][0]["prompt"])
        r = hfd.compile_project(self.base(soul_id="soul_123"), CATALOG)   # no Soul there: an error of #116
        self.assertNotIn("shots", r)
        self.assertTrue(any("takes no Soul" in e for e in r["errors"]), r)

    def test_the_template_with_an_element_validates_and_says_it_is_unverified(self):
        p = json.loads((ROOT / "templates" / "character.json").read_text(encoding="utf-8"))
        r = hfd.validate(p)
        self.assertEqual(r["errors"], [])
        self.assertTrue(any("element_id" in w and "not verified offline" in w for w in r["warnings"]), r)
        # its model takes Elements in the snapshot's record (#116), so the Element opens every prompt
        for t in hfd.compile_project(p)["shots"]:
            self.assertTrue(t["prompt"].startswith(f"<<<{p['bibles']['C01']['element_id']}>>>"), t["prompt"])


class ModelCapabilities(unittest.TestCase):
    """What the connector would refuse or ignore of an Element or a Soul, found by validate (#116)."""
    UUID = "3f2b7c1e-8d4a-4f6b-9c2e-1a5d7e9f0b3c"
    UUID2 = "9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d"

    def catalog(self, record=True):
        c = copy.deepcopy(CATALOG)
        c["models"]["vector"] = hfd._normalize_model({
            "id": "vector", "name": "Vector", "output_type": "image", "aspect_ratios": ["1:1"],
            "parameters": [{"name": "output_format", "options": ["png", "svg"]}],
            "medias": [{"roles": ["image_references"]}]})
        c["models"]["soulimg"] = hfd._normalize_model({
            "id": "soulimg", "name": "Soul", "output_type": "image", "aspect_ratios": ["1:1"],
            "parameters": [{"name": "soul_id"}], "medias": [{"roles": ["image"]}]})
        if record:
            c["capabilities"] = {"elements": {
                "read_at": "2099-01-01", "source": "test record",
                "models": {"cs4": "Cinema Studio 4.0", "kling": "Kling", "vector": "Vector"},
                "start_image_required": ["kling"], "output_formats_without_references": ["svg"]}}
        return c

    def project(self, model="cs4", mode="t2v", **bibles):
        bibles = bibles or {"C01": {"description": "A woman in a green raincoat", "element_id": self.UUID}}
        t = {"id": "T01", "entities": list(bibles)}
        if mode != "image":
            t.update(duration=5, action="She turns to the window")
        return {"model": model, "mode": mode, "aspect_ratio": "9:16" if mode != "image" else "1:1",
                "bibles": bibles, "shots": [t]}

    def test_a_soul_on_a_model_without_soul_is_an_error_naming_the_models_that_take_one(self):
        p = self.project(C01={"description": "A woman", "soul_id": "soul_123"})
        r = hfd.validate(p, self.catalog())
        self.assertTrue(any("takes no Soul" in e and "soulimg" in e and "element_id" in e for e in r["errors"]), r)
        # the same bible on a model that takes a Soul, or carried by its Element on a model that takes Elements
        self.assertEqual(hfd.validate(self.project("soulimg", "image", C01=p["bibles"]["C01"]), self.catalog())
                         ["errors"], [])
        p["bibles"]["C01"]["element_id"] = self.UUID
        self.assertEqual(hfd.validate(p, self.catalog())["errors"], [])

    def test_two_souls_in_one_shot_is_an_error_that_points_to_elements(self):
        p = self.project("soulimg", "image", A={"description": "A woman", "soul_id": "soul_a"},
                         B={"description": "A man", "soul_id": "soul_b"})
        r = hfd.validate(p, self.catalog())
        self.assertTrue(any("T01" in e and "one Soul" in e and "element_id" in e for e in r["errors"]), r)
        p["shots"][0]["entities"] = ["A"]
        self.assertEqual(hfd.validate(p, self.catalog())["errors"], [])
        self.assertEqual(hfd.compile_project(p, self.catalog())["shots"][0]["parameters"]["soul_id"], "soul_a")

    def test_an_element_on_a_model_without_elements_warns_the_description_is_used(self):
        r = hfd.validate(self.project("silent"), self.catalog())
        self.assertEqual(r["errors"], [])
        self.assertTrue(any("takes no Elements" in w and "2099-01-01" in w and "cs4" in w
                            for w in r["warnings"]), r)
        self.assertTrue(hfd.compile_project(self.project("silent"), self.catalog())["shots"][0]["prompt"]
                        .startswith("A woman in a green raincoat."))
        r = hfd.validate(self.project("silent"), self.catalog(record=False))
        self.assertTrue(any("does not say whether silent takes Elements" in w for w in r["warnings"]), r)
        self.assertFalse(any("takes no Elements" in w for w in hfd.validate(self.project(), self.catalog())
                             ["warnings"]))

    def test_an_element_on_a_model_that_needs_a_start_frame_is_an_error_without_one(self):
        r = hfd.validate(self.project("kling"), self.catalog())
        self.assertTrue(any("start frame" in e and "'i2v'" in e and "cs4" in e for e in r["errors"]), r)
        p = self.project("kling", "i2v")
        p["references"] = ["start_image: the approved frame"]
        r = hfd.validate(p, self.catalog())
        self.assertFalse(any("start frame" in e for e in r["errors"]), r)
        prompt = hfd.compile_project(p, self.catalog())["shots"][0]["prompt"]
        self.assertIn(f"<<<{self.UUID}>>>", prompt)
        self.assertNotIn("green raincoat", prompt)

    def test_an_element_with_svg_output_is_an_error(self):
        p = self.project("vector", "image")
        p["output_format"] = "svg"
        r = hfd.validate(p, self.catalog())
        self.assertTrue(any("takes no references" in e and "png" in e for e in r["errors"]), r)
        p["output_format"] = "png"
        self.assertEqual(hfd.validate(p, self.catalog())["errors"], [])
        self.assertEqual(hfd.compile_project(p, self.catalog())["shots"][0]["parameters"]["output_format"], "png")
        p["model"] = "photo"   # no output_format parameter: not sent, and said so
        r = hfd.compile_project(p, self.catalog())
        self.assertNotIn("output_format", r["shots"][0]["parameters"])
        self.assertTrue(any("output_format png is not sent" in w for w in r["warnings"]), r)

    def test_an_element_without_a_description_warns(self):
        p = self.project(C01={"element_id": self.UUID})
        r = hfd.validate(p, self.catalog())
        self.assertEqual(r["errors"], [])   # cs4 takes Elements: the Element is the subject
        self.assertTrue(any("no 'description'" in w for w in r["warnings"]), r)
        self.assertTrue(any("missing subject" in e for e in hfd.validate(self.project("silent", C01=p["bibles"]["C01"]),
                                                                         self.catalog())["errors"]))

    def test_the_import_keeps_the_record_and_says_what_left_the_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            base, page, out = Path(d) / "base.json", Path(d) / "video.json", Path(d) / "new.json"
            base.write_text(json.dumps(self.catalog()), encoding="utf-8")
            page.write_text(json.dumps({"items": [{"id": "cs4", "name": "Cinema Studio 4.0", "output_type": "video",
                                                   "parameters": []}]}), encoding="utf-8")
            r = hfd.import_models([str(page)], str(out), str(base))
            self.assertIn("kling", r["elements_record"])
            self.assertIn("2099-01-01", r["elements_record"])
            new = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(new["capabilities"], self.catalog()["capabilities"])
            code, text, err = _cli("models", "--snapshot", str(out), "--id", "cs4")
            m = json.loads(text)
            self.assertIs(m["elements"], True)
            self.assertIn("test record, read 2099-01-01", m["capabilities_source"]["elements"])
            self.assertIn("snapshot of", m["capabilities_source"]["soul"])

    def test_the_shipped_record(self):
        cat = hfd.load_models()
        rec = cat["capabilities"]["elements"]
        self.assertTrue(rec["read_at"] and rec["source"])
        self.assertEqual([k for k in rec["models"] if k not in cat["models"]], [])
        caps = {k: hfd.with_capabilities(cat["models"][k], cat) for k in ("seedance_2_0", "seedance_2_5", "kling3_0",
                                                                          "soul_2", "soul_cinematic")}
        self.assertIs(caps["seedance_2_0"]["elements"], True)
        self.assertIs(caps["seedance_2_5"]["elements"], False)   # "not Seedance 2.5" (references/workflow.md)
        self.assertIs(caps["kling3_0"]["elements_need_start_image"], True)
        self.assertTrue(caps["soul_2"]["soul"] and caps["soul_cinematic"]["soul"])


class Rules(unittest.TestCase):
    def test_dialogue_too_long(self):
        p = shot(project(), dialogue=[{"speaker": "A", "text": " ".join(["word"] * 20)}])
        self.assertTrue(any("do not fit" in w for w in hfd.validate(p, CATALOG)["warnings"]))

    def test_dialogue_without_label(self):
        p = shot(project(), dialogue=[{"text": "Hi"}])
        self.assertTrue(hfd.validate(p, CATALOG)["errors"])

    def test_labeled_dialogue_in_the_prompt(self):
        p = shot(project(), dialogue=[{"speaker": "Ana", "language": "Brazilian Portuguese", "text": "Bom dia."}])
        self.assertIn('Ana says in Brazilian Portuguese: "Bom dia."',
                      hfd.compile_project(p, CATALOG)["shots"][0]["prompt"])

    def test_overlapping_timeline(self):
        p = shot(project(), timeline=[{"track": "camera", "from": 0, "to": 3},
                                      {"track": "camera", "from": 2, "to": 5}])
        self.assertTrue(any("overlapping" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_rc3_empty_fields_make_no_empty_line(self):
        prompt = hfd.compile_project(project(), CATALOG)["shots"][0]["prompt"]
        self.assertNotIn("LOCKS", prompt)
        self.assertNotIn("..", prompt)
        self.assertNotIn("  ", prompt)

    def test_rc3_whole_sentences(self):
        prompt = hfd.compile_project(project(), CATALOG)["shots"][0]["prompt"]
        self.assertIn("Slow orbit.", prompt)

    def test_no_shots(self):
        self.assertTrue(hfd.validate({"model": "cs4"}, CATALOG)["errors"])


class Calculations(unittest.TestCase):
    def test_budget(self):
        r = hfd.budget([{"id": "T01", "test_cost": 1000, "final_cost": 3000}], reserve=20)
        self.assertEqual(r["base"], 5000)
        self.assertEqual(r["total"], 6000)

    def test_budget_without_price_refuses(self):
        with self.assertRaises(hfd.Error):
            hfd.budget([{"id": "T01"}])

    def test_optics_exact_formula(self):
        r = hfd.optics(50, 4, 2.8)
        self.assertAlmostEqual(r["horizontal_fov_degrees"], 39.6, places=1)
        self.assertAlmostEqual(r["focus_from_m"], 3.531, places=3)
        self.assertAlmostEqual(r["focus_to_m"], 4.612, places=3)
        with self.assertRaises(hfd.Error):
            hfd.optics(50, 0.01)

    def test_score_requires_evidence(self):
        x = json.loads((ROOT / "templates/evaluation.json").read_text())
        self.assertEqual(hfd.score(x)["verdict"], "approved with adjustments")
        y = copy.deepcopy(x)
        y["criteria"]["camera"]["evidence"] = ""
        with self.assertRaises(hfd.Error):
            hfd.score(y)
        y = copy.deepcopy(x)
        y["critical_failure"] = True
        self.assertTrue(hfd.score(y)["verdict"].startswith("blocked"))
        y = copy.deepcopy(x)
        del y["file"]
        with self.assertRaises(hfd.Error):
            hfd.score(y)


class Files(unittest.TestCase):
    def test_export(self):
        p = shot(project(), subject="=HYPERLINK(1)", dialogue=[{"speaker": "A", "text": "Hi."}])
        with tempfile.TemporaryDirectory() as d:
            r = hfd.export(p, d, CATALOG)
            self.assertEqual(sorted(r["files"]), ["script.md", "shots.csv", "subtitles.srt"])
            with open(Path(d) / "shots.csv", encoding="utf-8") as fh:
                rows = list(csv.reader(fh))
            self.assertFalse(rows[1][4].startswith("="))
            self.assertIn("00:00:00,000 --> 00:00:05,000", (Path(d) / "subtitles.srt").read_text())

    def test_export_removes_old_subtitles_without_dialogue(self):
        p = shot(project(), dialogue=[{"speaker": "A", "text": "Hello."}])
        with tempfile.TemporaryDirectory() as d:
            hfd.export(p, d, CATALOG)
            self.assertTrue((Path(d) / "subtitles.srt").exists())
            del p["shots"][0]["dialogue"]
            r = hfd.export(p, d, CATALOG)
            self.assertNotIn("subtitles.srt", r["files"])
            self.assertFalse((Path(d) / "subtitles.srt").exists())

    def test_models_import_normalizes(self):
        raw = {"items": [{"id": "x1", "name": "X", "output_type": "video", "aspect_ratios": ["16:9"],
                          "parameters": [{"name": "duration", "options": [5, 10]},
                                         {"name": "sound", "options": ["on", "off"]}],
                          "medias": [{"roles": ["start_image"]}]}]}
        n = hfd._normalize_model(raw["items"][0])
        self.assertEqual(n["duration"]["options"], [5, 10])
        self.assertEqual(n["audio"]["parameter"], "sound")
        self.assertEqual(n["media"], ["start_image"])

    def test_models_snapshot_present(self):
        cat = json.loads((ROOT / "data/models.json").read_text())
        self.assertGreaterEqual(len(cat["models"]), 100)
        self.assertRegex(cat["generated_at"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn("cinematic_studio_video_4_0", cat["models"])

    def test_example_templates_validate_on_the_real_snapshot(self):
        for name in ("project.json", "i2v.json"):
            p = json.loads((ROOT / "templates" / name).read_text())
            self.assertEqual(hfd.validate(p)["errors"], [], name)

    def test_duration_range_of_the_real_snapshot(self):
        p = project(model="cinematic_studio_3_0")
        for duration in (3, 16):
            with self.subTest(duration=duration):
                shot(p, duration=duration)
                self.assertTrue(hfd.validate(p)["errors"])
        shot(p, duration=4)
        self.assertEqual(hfd.validate(p)["errors"], [])
        code, out, _ = _cli("models", "--search", "cinematic_studio_3_0")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["models"][0]["duration"], "4-15 s")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "p.json"
            bad.write_text(json.dumps({"shots": []}))
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(hfd.main(["validate", str(bad)]), 1)
                self.assertEqual(hfd.main(["validate", str(bad) + "x"]), 2)
                self.assertEqual(hfd.main(["optics", "50", "4"]), 0)


def _cli(*args):
    """(exit code, stdout, stderr) of hfd.main."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = hfd.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class Robustness(unittest.TestCase):
    """Review of 2026-11-24: input out of format cannot become a traceback with code 1."""

    CASES = {
        "timeline item is not an object": lambda p: shot(p, timeline=["x"]),
        "short camera_xy": lambda p: shot(p, camera_xy=[1]),
        "start as a list": lambda p: shot(p, start=[1]),
        "start attributes are not an object": lambda p: shot(p, start={"P01": "red"}),
        "bibles as a list": lambda p: p.update(bibles=[1]) or p,
        "bible entry is not an object": lambda p: p.update(bibles={"P01": "bottle"}) or p,
        "fixed is not an object": lambda p: p.update(bibles={"P01": {"fixed": ["black"]}}) or p,
        "entity is not a string": lambda p: shot(p, entities=[{"id": "P01"}]),
        "approved change is not a string": lambda p: shot(p, approved_changes=[["P01.color"]]),
        "dialogue line is not an object": lambda p: shot(p, dialogue=["Hi."]),
        "constraints as a string": lambda p: p.update(constraints="keep the label") or p,
        "malformed axis": lambda p: p.update(axis=[[0, 0], ["a", 1]]) or p,
        "shot id is a list": lambda p: shot(p, id=["T01"]),
    }

    def test_wrong_shape_becomes_a_listed_error(self):
        for name, spoil in self.CASES.items():
            with self.subTest(name):
                r = hfd.validate(spoil(project()), CATALOG)
                self.assertTrue(r["errors"], name)

    def test_cli_wrong_shape_exits_1_with_json(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            for name, spoil in self.CASES.items():
                with self.subTest(name):
                    f.write_text(json.dumps(spoil(project())))
                    for cmd in ("validate", "compile"):
                        code, out, err = _cli(cmd, f)
                        self.assertEqual(code, 1)
                        self.assertTrue(json.loads(out)["errors"])
                        self.assertNotIn("Traceback", err)

    def test_score_and_budget_out_of_format_exit_2(self):
        template = json.loads((ROOT / "templates/evaluation.json").read_text())
        bad = {"score": [[1, 2], {**template, "criteria": []},
                         {**template, "criteria": {**template["criteria"], "camera": "good"}}],
               "budget": [[1], {"shots": ["T01"]}, {"shots": {}}]}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.json"
            for cmd, inputs in bad.items():
                for x in inputs:
                    with self.subTest(cmd=cmd, input=x):
                        f.write_text(json.dumps(x))
                        code, _, err = _cli(cmd, f)
                        self.assertEqual(code, 2)
                        self.assertIn("error", json.loads(err))

    def test_unexpected_failure_exits_2_without_traceback(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text(json.dumps(project()))
            with mock.patch.object(hfd, "validate", side_effect=TypeError("boom")):
                code, _, err = _cli("validate", f)
        self.assertEqual(code, 2)
        self.assertIn("TypeError", json.loads(err)["error"])


class Review(unittest.TestCase):
    def test_budget_rounds(self):
        ts = [{"id": f"T0{i}", "test_cost": 1000.2, "final_cost": 1000.2} for i in range(3)]
        r = hfd.budget(ts, reserve=20, attempts=3)  # unrounded: 12002.400000000001 and 14402.880000000001
        self.assertEqual(r["base"], 12002.4)
        self.assertEqual(r["total"], 14402.88)

    def test_attempts_of_the_shot_warn(self):
        ts = [{"id": "T01", "test_cost": 1000, "final_cost": 1000, "attempts": 5},
              {"id": "T02", "test_cost": 1000, "final_cost": 1000}]
        r = hfd.budget(ts, attempts=1)
        self.assertEqual([t["attempts"] for t in r["shots"]], [5, 1])
        self.assertEqual(len(r["warnings"]), 1)
        self.assertIn("T01", r["warnings"][0])
        self.assertEqual(hfd.budget(ts)["warnings"], [])

    def test_subtitles_split_the_shot(self):
        p = shot(project(), dialogue=[{"speaker": "A", "text": "Noir."},
                                      {"speaker": "A", "text": "For the night."}])
        with tempfile.TemporaryDirectory() as d:
            hfd.export(p, d, CATALOG)
            srt = (Path(d) / "subtitles.srt").read_text()
        self.assertIn("00:00:00,000 --> 00:00:01,250", srt)
        self.assertIn("00:00:01,250 --> 00:00:05,000", srt)

    def test_import_requires_out_and_does_not_touch_the_skill(self):
        snapshot = ROOT / "data/models.json"
        before = snapshot.read_bytes()
        base = {"generated_at": "2099-01-01", "models": {
            "old": {"id": "old", "type": "video"}, "img": {"id": "img", "type": "image"}}}
        listing = {"items": [{"id": "new", "name": "New", "output_type": "video",
                              "parameters": [{"name": "duration", "options": [5]}]}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.json").write_text(json.dumps(base))
            (Path(d) / "list.json").write_text(json.dumps(listing))
            code, _, err = _cli("models", "--import", Path(d) / "list.json")
            self.assertEqual(code, 2)
            self.assertIn("--out", json.loads(err)["error"])
            code, out, _ = _cli("models", "--import", Path(d) / "list.json", "--snapshot", Path(d) / "base.json",
                                "--out", Path(d) / "new.json")
            self.assertEqual(code, 0)
            r = json.loads(out)
            self.assertEqual(r["removed"], ["old"])
            new = json.loads((Path(d) / "new.json").read_text())
            self.assertEqual(sorted(new["models"]), ["img", "new"])
            code, out, _ = _cli("models", "--id", "new", "--snapshot", Path(d) / "new.json")
            self.assertEqual(code, 0)
        self.assertEqual(snapshot.read_bytes(), before)

    def test_import_get_of_one_model_does_not_delete_the_others(self):
        base = {"generated_at": "2099-01-01", "models": {
            "other": {"id": "other", "type": "video"}, "cs4": {"id": "cs4", "type": "video", "duration": {"max": 5}}}}
        get = {"id": "cs4", "name": "Cinema Studio 4.0", "output_type": "video", "aspect_ratios": ["9:16"],
               "parameters": [{"name": "duration", "min": 4, "max": 30}],
               "medias": [{"name": "medias", "roles": ["start_image"]}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.json").write_text(json.dumps(base))
            (Path(d) / "get.json").write_text(json.dumps(get))
            code, out, _ = _cli("models", "--import", Path(d) / "get.json", "--snapshot", Path(d) / "base.json",
                                "--out", Path(d) / "r.json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["removed"], [])
            r = json.loads((Path(d) / "r.json").read_text())
            self.assertEqual(sorted(r["models"]), ["cs4", "other"])
            self.assertEqual(r["models"]["cs4"]["duration"]["max"], 30)
            p = shot(project(), duration=12)
            (Path(d) / "p.json").write_text(json.dumps(p))
            code, out, _ = _cli("validate", Path(d) / "p.json", "--snapshot", Path(d) / "r.json")
            self.assertEqual(code, 0, out)

    def test_import_get_keeps_the_age_of_the_other_models(self):
        base = copy.deepcopy(CATALOG)
        base["generated_at"] = "2020-01-01"
        get = {"id": "cs4", "name": "Cinema Studio 4.0", "output_type": "video",
               "parameters": [{"name": "duration", "min": 4, "max": 30}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.json").write_text(json.dumps(base))
            (Path(d) / "get.json").write_text(json.dumps(get))
            hfd.import_models([Path(d) / "get.json"], Path(d) / "new.json", Path(d) / "base.json")
            snapshot = hfd.load_models(Path(d) / "new.json")
            self.assertEqual(snapshot["models"]["silent"]["generated_at"], "2020-01-01")
            self.assertEqual(snapshot["models"]["cs4"]["generated_at"], datetime.date.today().isoformat())
            # one model brought up to date does not make the whole list today's: the header keeps the oldest date
            self.assertEqual(snapshot["generated_at"], "2020-01-01")
            old = hfd.validate(project(model="silent"), snapshot)
            self.assertTrue(any("models snapshot is" in w for w in old["warnings"]))
            self.assertEqual(hfd.compile_project(project(model="silent"), snapshot)["models_snapshot"], "2020-01-01")

    def test_given_snapshot_applies_in_validation(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "r.json").write_text(json.dumps(CATALOG))
            (Path(d) / "p.json").write_text(json.dumps(project()))
            code, out, _ = _cli("validate", Path(d) / "p.json", "--snapshot", Path(d) / "r.json")
            self.assertEqual(code, 0)
            self.assertNotIn("is not in the snapshot", out)
            code, _, err = _cli("validate", Path(d) / "p.json", "--snapshot", Path(d) / "missing.json")
            self.assertEqual(code, 2)


class Skill(unittest.TestCase):
    def setUp(self):
        self.txt = (ROOT / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter(self):
        m = re.match(r"^---\nname: ([a-z0-9-]+)\ndescription: (.+?)\n---\n", self.txt, re.S)
        self.assertTrue(m, "frontmatter with name and description")
        self.assertEqual(m.group(1), "higgsfield-director")
        self.assertLessEqual(len(m.group(2)), 1024)

    def test_rc3_every_cited_path_exists(self):
        texts = [self.txt] + [p.read_text(encoding="utf-8") for p in (ROOT / "references").glob("*.md")]
        cited = set()
        for t in texts:
            cited |= set(re.findall(r"`((?:references|scripts|templates|data)/[\w./-]+)`", t))
        self.assertTrue(cited)
        missing = [c for c in cited if not (ROOT / c).exists()]
        self.assertEqual(missing, [])

    def test_skill_md_size(self):
        self.assertLessEqual(len(self.txt.splitlines()), 200)


def _silent(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = hfd.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


def _evaluation(value):
    return {"type": "result", "file": "x.mp4",
            "criteria": {k: {"score": value, "evidence": "seen"} for k in
                         ("identity", "motion", "camera", "lighting", "materials", "continuity", "briefing",
                          "audio")}}


class ModesAndCalibration(unittest.TestCase):
    def test_preferences_without_file_ask_the_question(self):
        with tempfile.TemporaryDirectory() as d:
            r = hfd.preferences(Path(d) / "p.json")
            self.assertFalse(r["defined"])
            self.assertIn("question", r)

    def test_first_use_question_asks_only_the_working_mode(self):
        """A blind test pays for both sides, so the skill runs one only when the operator asks for it."""
        with tempfile.TemporaryDirectory() as d:
            question = hfd.preferences(Path(d) / "p.json")["question"]
            self.assertNotIn("calibrat", question.lower())
            self.assertNotIn("blind", question.lower())
            self.assertIn("ceiling", question)

    def test_preferences_write_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "sub" / "p.json"
            hfd.preferences(f, "follow", "yes")
            r = hfd.preferences(f)
            self.assertTrue(r["defined"])
            self.assertEqual((r["mode"], r["calibrate"]), ("follow", "yes"))
            self.assertNotIn("question", r)

    def test_preferences_refuse_a_spending_field(self):
        """The file stores how to work, never how much to spend: a ceiling planted in the file is refused."""
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text('{"mode": "ceiling", "ceiling_credits": 500}', encoding="utf-8")
            with self.assertRaises(hfd.Error):
                hfd.preferences(f)
            self.assertEqual(_silent(["preferences", "--file", f])[0], 2)

    def test_preferences_invalid_mode(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit) as cm, redirect_stderr(io.StringIO()):
                hfd.main(["preferences", "--mode", "free", "--file", str(Path(d) / "p")])
            self.assertEqual(cm.exception.code, 2)
            with self.assertRaises(hfd.Error):
                hfd.preferences(Path(d) / "p.json", calibrate="yes")

    def _pair(self):
        base = {"model": "cs4", "duration": 5, "aspect_ratio": "9:16", "resolution": "480p", "generate_audio": True}
        with_ = [{"index": i, "params": {**base, "prompt": f"with {i}", "count": 1}} for i in (1, 2)]
        without = {"requests": [{"index": i, "params": {**base, "prompt": f"without {i}"}} for i in (1, 2)]}
        return with_, without

    def test_blind_draws_and_keeps_the_key_closed(self):
        with_, without = self._pair()
        for draw, x_is in ((0, "with"), (1, "without")):
            with tempfile.TemporaryDirectory() as d:
                r = hfd.blind(with_, without, Path(d) / "r", draw, order=draw)
                self.assertEqual(r["errors"], [])
                self.assertEqual(r["show_first"], "XY"[draw])
                out = json.dumps(r, ensure_ascii=False)
                self.assertNotIn('"with"', out)  # the output does not reveal who is who
                self.assertNotIn('"without"', out)
                key = json.loads((Path(d) / "r" / "blind-key.json").read_text(encoding="utf-8"))
                self.assertEqual(key[x_is], "X")
                self.assertEqual((Path(d) / "r" / "blind-key.json").stat().st_mode & 0o777, 0o600)
                requests = json.loads((Path(d) / "r" / "blind-requests.json").read_text(encoding="utf-8"))
                self.assertEqual([p["index"] for p in requests], [11, 12, 21, 22])
                self.assertEqual(requests[0]["params"]["prompt"].split()[0], x_is)
                self.assertNotIn("count", json.dumps(requests))
                with self.assertRaises(hfd.Error):  # one draw per folder
                    hfd.blind(with_, without, Path(d) / "r")

    def test_blind_refuses_a_different_format(self):
        with_, without = self._pair()
        without["requests"][1]["params"]["resolution"] = "720p"
        with tempfile.TemporaryDirectory() as d:
            r = hfd.blind(with_, without, Path(d) / "r")
            self.assertTrue(any("resolution" in e for e in r["errors"]))
            self.assertFalse((Path(d) / "r").exists())
            self.assertTrue(hfd.blind(with_, without["requests"][:1], Path(d) / "s")["errors"][0]
                            .startswith("--with has"))

    def test_result_translates_the_vote_through_the_key(self):
        rec, errors = hfd.result({"with": "Y", "without": "X"}, "Y", "trailer", "cs4", 3, 90, "5.1.0+abcdef1",
                                 evaluation_x=_evaluation(6), evaluation_y=_evaluation(8), reason="more emotion",
                                 first="X")
        self.assertEqual(errors, [])
        self.assertEqual(rec["vote"], "with")
        self.assertEqual(rec["scores"]["with"]["total"], 80.0)
        self.assertEqual(rec["scores"]["without"]["total"], 60.0)
        self.assertEqual(rec["rater"], "blind-auto")
        self.assertEqual(rec["seen_first"], "without")

    def test_record_allowlist(self):
        rec, _ = hfd.result({"with": "X", "without": "Y"}, "tie", "loop", "cs4", 1, 10, "5.1.0")
        self.assertEqual(hfd.check_record(rec), [])
        for bad in ({**rec, "prompt": "a shoe"}, {**rec, "reason": "write to a@b.com"},
                    {**rec, "reason": "see https://x.y"}, {**rec, "category": "client-acme"},
                    {**rec, "shots": True}, {**rec, "scores": {"with": {"total": 120}}},
                    {**rec, "seen_first": "X"}):
            self.assertTrue(hfd.check_record(bad), bad)

    def test_result_cli_writes_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            key = Path(d) / "key.json"
            key.write_text('{"with": "X", "without": "Y"}', encoding="utf-8")
            out = Path(d) / "calibration" / "2026-01-01-trailer-a1.json"
            args = ["result", "--key", key, "--vote", "X", "--category", "trailer", "--model", "cs4",
                    "--shots", "3", "--cost", "90", "--version", "5.1.0", "--out", out]
            self.assertEqual(_silent(args)[0], 0)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["cost_credits"], 90)
            self.assertEqual(_silent(args)[0], 2)

    def test_repository_records_pass(self):
        folder = ROOT.parent / "calibration"
        files = sorted(folder.glob("*.json")) if folder.exists() else []
        for f in files:
            self.assertEqual(hfd.check_record(json.loads(f.read_text(encoding="utf-8"))), [], f.name)


# --------------------------------------------------------------------------- 6.x compatibility with the 5.x names
# The Portuguese names below are the old 5.x names on purpose: 6.x must still read them.

def _warnings(err):
    """The stderr warnings, one JSON object per line."""
    return [json.loads(line)["warning"] for line in err.splitlines() if line.strip()]


def _to_old_snapshot(cat):
    """The catalog written with the 5.x names, as an old data/modelos.json or --retrato file."""
    model = {"name": "nome", "provider": "fornecedor", "type": "tipo", "description": "descricao",
             "media": "midias", "modes": "modos", "parameters": "parametros", "aspect_ratios": "proporcoes",
             "resolution": "resolucao", "duration": "duracao", "audio_in_tags": "audio_nas_tags",
             "generated_at": "gerado_em"}
    inner = {"parameter": "parametro", "options": "opcoes", "default": "padrao", "range": "faixa"}
    models = {}
    for k, m in cat["models"].items():
        old = {}
        for field, v in m.items():
            if field in ("audio", "resolution", "duration") and isinstance(v, dict):
                v = {inner.get(a, a): b for a, b in v.items()}
            old[model.get(field, field)] = v
        models[k] = old
    models["ranged"] = {"id": "ranged", "tipo": "video", "proporcoes": [], "midias": [],
                        "duracao": {"faixa": {"min": 4, "max": 15}}}
    return {"fonte": "test", "gerado_em": cat["generated_at"], "modelos": models}


OLD_FULL_PROJECT = {
    "titulo": "Old", "modelo": "cs4", "modo": "t2v", "proporcao": "9:16", "resolucao": "720p",
    "biblias": {"P01": {"tipo": "produto", "descricao": "A black bottle", "fixo": {"color": "black"},
                        "variavel": {"position": "can change"}}},
    "restricoes": ["Keep the label readable."], "preservar": ["label"], "referencias": ["start_image"],
    "alvo": "the cap", "sujeito": "A bottle", "ambiente": "A studio", "luz": "Soft light", "estetica": "Noir",
    "eixo": [[0, 0], [4, 0]],
    "tomadas": [{"id": "T01", "duracao": 5, "entidades": ["P01"], "sujeito": "A glass bottle",
                 "ambiente": "A dark studio", "acao": "It rests", "microacao": "Mist drifts", "enquadramento": "Close-up",
                 "camera": "slow orbit", "otica": "85mm look", "luz": "Rim light", "estetica": "Luxury",
                 "atmosfera": "Haze", "secundario": "Dust", "final": "Cap on top", "som": "Hum",
                 "falas": [{"quem": "A", "idioma": "English", "texto": "Hi."}],
                 "inicio": {"P01": {"position": "plinth"}}, "fim": {"P01": {"position": "plinth"}},
                 "mudancas_aprovadas": ["P01.position"], "camera_xy": [1, -2], "cruzamento_motivado": True,
                 "linha_do_tempo": [{"trilha": "camera", "de": 0, "ate": 3}], "custo_teste": 1000,
                 "custo_final": 3000, "tentativas": 3, "referencias": ["ref"], "preservar": ["shape"],
                 "restricoes": ["No text."], "alvo": "the label"}],
}
NEW_FULL_PROJECT = {
    "title": "Old", "model": "cs4", "mode": "t2v", "aspect_ratio": "9:16", "resolution": "720p",
    "bibles": {"P01": {"type": "product", "description": "A black bottle", "fixed": {"color": "black"},
                       "variable": {"position": "can change"}}},
    "constraints": ["Keep the label readable."], "preserve": ["label"], "references": ["start_image"],
    "target": "the cap", "subject": "A bottle", "setting": "A studio", "lighting": "Soft light", "aesthetic": "Noir",
    "axis": [[0, 0], [4, 0]],
    "shots": [{"id": "T01", "duration": 5, "entities": ["P01"], "subject": "A glass bottle",
               "setting": "A dark studio", "action": "It rests", "micro_action": "Mist drifts", "framing": "Close-up",
               "camera": "slow orbit", "optics": "85mm look", "lighting": "Rim light", "aesthetic": "Luxury",
               "atmosphere": "Haze", "secondary": "Dust", "final": "Cap on top", "sound": "Hum",
               "dialogue": [{"speaker": "A", "language": "English", "text": "Hi."}],
               "start": {"P01": {"position": "plinth"}}, "end": {"P01": {"position": "plinth"}},
               "approved_changes": ["P01.position"], "camera_xy": [1, -2], "motivated_crossing": True,
               "timeline": [{"track": "camera", "from": 0, "to": 3}], "test_cost": 1000,
               "final_cost": 3000, "attempts": 3, "references": ["ref"], "preserve": ["shape"],
               "constraints": ["No text."], "target": "the label"}],
}


# language-check: off  (these tests feed the old Portuguese names on purpose)
class OldNames(unittest.TestCase):
    """6.x still accepts the 5.x Portuguese names, with a warning that names the new one; output is English only."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = Path(self.dir.name)
        (self.d / "catalog.json").write_text(json.dumps(CATALOG))

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name, data):
        (self.d / name).write_text(json.dumps(data), encoding="utf-8")
        return self.d / name

    def test_old_subcommand_works_and_warns(self):
        f = self.write("p.json", project())
        code, out, err = _cli("validar", f, "--snapshot", self.d / "catalog.json")
        new_code, new_out, new_err = _cli("validate", f, "--snapshot", self.d / "catalog.json")
        self.assertEqual((code, out), (new_code, new_out))
        self.assertEqual(new_err, "")
        self.assertEqual(_warnings(err),
                         ["deprecated: 'validar' is now 'validate'; the old name will be removed in 7.0"])
        for old, new in (("compilar", "compile"), ("pontuar", "score"), ("otica", "optics")):
            arg = ROOT / "templates/evaluation.json" if new == "score" else f
            args = ["50", "4"] if new == "optics" else [arg]
            code, out, err = _cli(old, *args)
            self.assertEqual((code, out), _cli(new, *args)[:2], old)
            self.assertEqual(len(_warnings(err)), 1, old)

    def test_old_options_and_values_work_and_warn(self):
        key = self.write("key.json", {"com": "X", "sem": "Y"})
        out = self.d / "calibration" / "2026-01-01-product-ad-a1.json"
        code, stdout, err = _cli("resultado", "--chave", key, "--voto", "empate", "--categoria=anuncio-produto",
                                 "--modelo", "cs4", "--tomadas", "3", "--custo", "90", "--versao", "5.1.0",
                                 "--primeiro", "juntos", "--saida", out)
        self.assertEqual(code, 0, err)
        rec = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual((rec["vote"], rec["category"], rec["seen_first"]), ("tie", "product-ad", "together"))
        self.assertLessEqual(set(rec), hfd.RECORD_FIELDS)
        self.assertEqual(set(json.loads(stdout)), {"errors", "record", "file", "reminder"})
        warnings = _warnings(err)
        for old, new in (("resultado", "result"), ("--chave", "--key"), ("--voto", "--vote"), ("empate", "tie"),
                         ("--categoria", "--category"), ("anuncio-produto", "product-ad"), ("--saida", "--out"),
                         ("--primeiro", "--first"), ("juntos", "together"), ("--versao", "--version")):
            self.assertIn(f"deprecated: '{old}' is now '{new}'; the old name will be removed in 7.0", warnings)
        self.assertEqual(len([w for w in warnings if w.startswith("deprecated:")]), 13)
        self.assertEqual(len([w for w in warnings if "old 5.x names" in w and "com, sem" in w]), 1)  # the key file

    def test_old_project_file_loads_with_one_warning(self):
        self.assertEqual(hfd.translate_project(copy.deepcopy(OLD_FULL_PROJECT))[0], NEW_FULL_PROJECT)
        old = {"modelo": "cs4", "modo": "t2v", "proporcao": "9:16",
               "tomadas": [{"id": "T01", "duracao": 5, "sujeito": "A glass bottle", "acao": "It rests on a plinth",
                            "camera": "slow orbit", "som": "soft glass chime",
                            "falas": [{"quem": "A", "idioma": "English", "texto": "Hi."}],
                            "linha_do_tempo": [{"trilha": "camera", "de": 0, "ate": 3}],
                            "custo_teste": 1000, "custo_final": 3000, "tentativas": 1}]}
        new = shot(project(), sound="soft glass chime", dialogue=[{"speaker": "A", "language": "English", "text": "Hi."}],
                   timeline=[{"track": "camera", "from": 0, "to": 3}], test_cost=1000, final_cost=3000, attempts=1)
        old_f, new_f = self.write("old.json", old), self.write("new.json", new)
        for cmd in ("validate", "compile", "budget"):
            with self.subTest(cmd):
                extra = [] if cmd == "budget" else ["--snapshot", self.d / "catalog.json"]
                code, out, err = _cli(cmd, old_f, *extra)
                new_code, new_out, _ = _cli(cmd, new_f, *extra)
                self.assertEqual((code, err), (new_code, ""))
                r, expected = json.loads(out), json.loads(new_out)
                first = r["warnings"].pop(0)
                self.assertEqual(r, expected)
                self.assertTrue(first.startswith(f"{old_f}: read with old 5.x names ("), first)
                for name in ("tomadas", "falas", "quem", "linha_do_tempo", "custo_teste"):
                    self.assertIn(name, first)
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.assertEqual(_cli("exportar", old_f, a, "--retrato", self.d / "catalog.json")[0], 0)
            _cli("export", new_f, b, "--snapshot", self.d / "catalog.json")
            for name in ("script.md", "shots.csv", "subtitles.srt"):
                self.assertEqual((Path(a) / name).read_text(), (Path(b) / name).read_text(), name)

    def test_old_and_new_name_of_the_same_field_is_an_error(self):
        cases = {
            "project": ("validate", {**project(), "tomadas": project()["shots"]}, ("'tomadas'", "'shots'")),
            "shot": ("validate", shot(project(), duracao=5), ("'duracao'", "'duration'")),
            "dialogue": ("compile", shot(project(), dialogue=[{"speaker": "A", "quem": "B", "text": "Hi."}]),
                         ("'quem'", "'speaker'")),
            "evaluation": ("score", {**json.loads((ROOT / "templates/evaluation.json").read_text()), "tipo": "result"},
                           ("'tipo'", "'type'")),
        }
        for name, (cmd, data, words) in cases.items():
            with self.subTest(name):
                code, out, err = _cli(cmd, self.write("x.json", data))
                self.assertEqual((code, out), (2, ""))
                error = json.loads(err)["error"]
                for w in words:
                    self.assertIn(w, error)
        f = self.write("prefs.json", {"modo": "follow", "mode": "follow"})
        self.assertEqual(_cli("preferences", "--file", f)[0], 2)
        with self.assertRaises(hfd.Error):
            hfd.translate_record({"voto": "com", "vote": "with"})

    def test_old_preferences_file_is_read(self):
        cwd = os.getcwd()
        os.chdir(self.d)
        try:
            folder = Path(".higgsfield-director")
            folder.mkdir()
            old = folder / "preferencias.json"
            old.write_text('{"modo": "acompanhar", "calibrar": "sim", "atualizado_em": "2026-01-01"}\n',
                           encoding="utf-8")
            code, out, err = _cli("preferences")
            self.assertEqual(code, 0)
            r = json.loads(out)
            self.assertEqual((r["defined"], r["mode"], r["calibrate"], r["updated_at"], r["file"]),
                             (True, "follow", "yes", "2026-01-01", str(old)))
            warnings = _warnings(err)
            self.assertEqual(len(warnings), 2)
            self.assertIn("preferences.json", warnings[0])
            self.assertIn("modo", warnings[1])
            code, out, err = _cli("preferencias", "--modo", "preco")
            self.assertEqual(code, 0)
            new = json.loads((folder / "preferences.json").read_text(encoding="utf-8"))
            self.assertEqual((new["mode"], new["calibrate"]), ("price", "yes"))
            self.assertEqual(set(new), {"mode", "calibrate", "updated_at"})
            self.assertIn("deprecated: 'preco' is now 'price'; the old name will be removed in 7.0", _warnings(err))
            self.assertIn('"modo": "acompanhar"', old.read_text(encoding="utf-8"))  # the old file is left as it was
            code, out, err = _cli("preferences")
            self.assertEqual((code, err, json.loads(out)["mode"]), (0, "", "price"))
        finally:
            os.chdir(cwd)

    def test_old_snapshot_loads(self):
        old = self.write("old.json", _to_old_snapshot(CATALOG))
        warnings = []
        cat = hfd.load_models(old, warnings)
        self.assertEqual({k: v for k, v in cat["models"].items() if k != "ranged"}, CATALOG["models"])
        self.assertEqual(cat["generated_at"], CATALOG["generated_at"])
        self.assertEqual(len(warnings), 1)
        p = self.write("p.json", project())
        code, out, err = _cli("validate", p, "--snapshot", old)
        self.assertEqual((code, err), (0, ""))
        r = json.loads(out)
        self.assertEqual(len(r["warnings"]), 1)
        self.assertIn("modelos", r["warnings"][0])
        code, out, err = _cli("models", "--snapshot", old, "--id", "cs4")
        self.assertEqual(json.loads(out), hfd.with_capabilities(CATALOG["models"]["cs4"], CATALOG))
        self.assertEqual(len(_warnings(err)), 1)
        ranged = self.write("ranged.json", shot(project(model="ranged"), duration=16))
        code, out, _ = _cli("validate", ranged, "--snapshot", old)
        self.assertEqual(code, 1)
        self.assertTrue(any("above the maximum" in e for e in json.loads(out)["errors"]))

    def test_old_evaluation_scores_the_same(self):
        new = json.loads((ROOT / "templates/evaluation.json").read_text())
        names = {"identity": "identidade", "motion": "movimento", "lighting": "luz", "materials": "materiais",
                 "continuity": "continuidade"}
        fields = {"score": "nota", "evidence": "evidencia", "not_applicable": "nao_se_aplica"}
        old = {"tipo": "resultado", "arquivo": new["file"], "falha_critica": new["critical_failure"],
               "criterios": {names.get(k, k): {fields[a]: b for a, b in c.items()}
                             for k, c in new["criteria"].items()}}
        code, out, err = _cli("score", self.write("old.json", old))
        self.assertEqual((code, json.loads(out)), (0, hfd.score(new)))
        self.assertEqual(len(_warnings(err)), 1)

    def test_old_calibration_record_translates(self):
        old = {"formato": 1, "data": "2026-11-24", "versao_skill": "5.1.0+e4dee7b", "categoria": "anuncio-produto",
               "modelo": "cs4", "tomadas": 3, "custo_creditos": 92, "referencia_de_imagem": True, "voto": "com",
               "avaliador": "cego-automatico", "visto_primeiro": "sem", "motivo": "free text",
               "notas": {"com": {"total": 82.5, "criterios": {"identidade": 8.7, "luz": 9.0}},
                         "sem": {"total": 73.8}}}
        new, found = hfd.translate_record(old)
        self.assertEqual(new, {"format": 1, "date": "2026-11-24", "skill_version": "5.1.0+e4dee7b",
                               "category": "product-ad", "model": "cs4", "shots": 3, "cost_credits": 92,
                               "image_reference": True, "vote": "with", "rater": "blind-auto",
                               "seen_first": "without", "reason": "free text",
                               "scores": {"with": {"total": 82.5, "criteria": {"identity": 8.7, "lighting": 9.0}},
                                          "without": {"total": 73.8}}})
        self.assertEqual(hfd.check_record(new), [])
        self.assertIn("anuncio-produto", found)



class MutationKillersOldNames(unittest.TestCase):
    """Mutants of the old-name translation that the first suite let live."""

    def test_old_budget_command_and_reserve_option_still_work(self):  # OLD03, OLD04
        old = _cli("orcamento", "--tomadas", "1", "--custo-teste", "1000", "--custo-final", "3000", "--reserva", "30")
        new = _cli("budget", "--shots", "1", "--test-cost", "1000", "--final-cost", "3000", "--reserve", "30")
        self.assertEqual(old[:2], new[:2])

    def test_old_image_mode_translates(self):  # OLD05
        self.assertEqual(hfd.translate_project({"modo": "imagem"})[0]["mode"], "image")


# language-check: on

class Crop(unittest.TestCase):
    """Phase B of the sketch: hfd writes the crop commands; it runs nothing."""

    def test_valid_box_becomes_a_fractional_crop(self):
        r = hfd.crop("sheet.png", "frames", ["T01:0.04,0.07,0.33,0.48"])
        self.assertEqual(r["errors"], [])
        cmd = r["commands"][0]["command"]
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("-n", cmd, "never overwrites an existing crop")
        self.assertIn("crop=w=iw*0.2700:h=ih*0.3900:x=iw*0.0500:y=ih*0.0800", cmd)
        self.assertEqual(cmd[-1], str(Path("frames") / "T01.png"))

    def test_invalid_boxes_become_errors_without_a_command(self):
        r = hfd.crop("f.png", "q", ["A:0.5,0.1,0.4,0.9", "B:0,0,1", "C D:0,0,1,1", "E:0,0,0.02,0.02",
                                    "F:0,0,1,1", "F:0,0,0.5,0.5"])
        self.assertEqual([c["frame"] for c in r["commands"]], ["F"])
        self.assertEqual(len(r["errors"]), 5)

    def test_cli_exits_with_1_when_there_is_an_error(self):
        code, out, _ = _cli("crop", "f.png", "q", "A:0,0,0.5,0.5", "B:2,0,3,1")
        self.assertEqual(code, 1)
        self.assertEqual(len(json.loads(out)["commands"]), 1)
        code, _, err = _cli("crop", "f.png", "q", "A:0,0,1,1", "--margin", "0.5")
        self.assertEqual(code, 2)
        self.assertIn("margin", err)

    @unittest.skipUnless(__import__("shutil").which("ffmpeg"), "no ffmpeg on this machine")
    def test_real_crop(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            sheet = Path(d) / "sheet.png"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=white:s=400x200", "-frames:v", "1",
                            str(sheet)], check=True)
            r = hfd.crop(sheet, d, ["Q1:0,0,0.5,1", "Q2:0.5,0,1,1"], margin=0)
            for c in r["commands"]:
                subprocess.run(c["command"], check=True)
            for name in ("Q1", "Q2"):
                out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of",
                                      "csv=p=0", str(Path(d) / f"{name}.png")], capture_output=True, text=True)
                self.assertEqual(out.stdout.strip(), "200,200")


class MutationKillers(unittest.TestCase):
    """One test per mutant that lived through the suite: each pins a line that a review changed without a test
    failing (the comment names the mutant)."""

    # ----- money
    def test_budget_reports_the_reserve_in_credits(self):  # BUD03
        r = hfd.budget([{"id": "T01", "test_cost": 1000, "final_cost": 3000}], reserve=20)
        self.assertEqual(r["reserve"], 1000.0)

    def test_cli_budget_applies_default_reserve_and_attempts(self):  # BUD04, BUD07
        args = ["budget", "--shots", "1", "--test-cost", "1000", "--final-cost", "3000"]
        self.assertEqual(json.loads(_cli(*args)[1])["total"], 6000.0)
        self.assertEqual(json.loads(_cli(*args, "--attempts", "0")[1])["total"], 3600.0)

    def test_budget_refuses_a_negative_reserve(self):  # BUD05
        with self.assertRaises(hfd.Error):
            hfd.budget([{"id": "T01", "test_cost": 1000, "final_cost": 3000}], reserve=-20)

    def test_budget_refuses_a_partial_or_negative_price(self):  # BUD09, BUD10
        for t in ({"id": "T01", "test_cost": 1000}, {"id": "T01", "test_cost": -1000, "final_cost": 3000}):
            with self.subTest(t=t), self.assertRaises(hfd.Error):
                hfd.budget([t])

    def test_blind_refuses_a_different_duration(self):  # BLD08
        base = {"model": "cs4", "duration": 5, "aspect_ratio": "9:16"}
        with tempfile.TemporaryDirectory() as d:
            r = hfd.blind([base], [{**base, "duration": 10}], Path(d) / "r")
        self.assertTrue(any("'duration'" in e for e in r["errors"]))

    def test_compile_sends_the_duration(self):  # CMP09
        self.assertEqual(hfd.compile_project(project(), CATALOG)["shots"][0]["parameters"]["duration"], 5)

    def test_image_mode_refuses_a_video_model(self):  # VAL17
        r = hfd.validate(project(mode="image"), CATALOG)
        self.assertTrue(any("image mode with a video model" in e for e in r["errors"]))

    def test_reference_mode_without_a_reference_warns(self):  # VAL16
        r = hfd.validate(project(mode="i2v"), CATALOG)
        self.assertTrue(any("needs a reference" in w for w in r["warnings"]))

    def test_an_old_model_warns_in_a_new_snapshot(self):  # IMP04
        cat = copy.deepcopy(CATALOG)
        cat["generated_at"] = datetime.date.today().isoformat()
        cat["models"]["cs4"]["generated_at"] = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
        self.assertTrue(any("60 days old" in w for w in hfd.validate(project(), cat)["warnings"]))

    def test_snapshot_older_than_30_days_warns(self):  # IMP06
        cat = copy.deepcopy(CATALOG)
        cat["generated_at"] = (datetime.date.today() - datetime.timedelta(days=45)).isoformat()
        self.assertTrue(any("45 days old" in w for w in hfd.validate(project(), cat)["warnings"]))

    # ----- preferences: how to work, never how much to spend
    def test_preferences_refuse_every_spending_key(self):  # PRF02
        for key in ("max_credits", "budget", "ceiling"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as d:
                f = Path(d) / "p.json"
                f.write_text(json.dumps({"mode": "ceiling", key: 500}), encoding="utf-8")
                with self.assertRaises(hfd.Error):
                    hfd.preferences(f)

    def test_preferences_write_refuses_a_spending_field(self):  # PRF03
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text('{"mode": "ceiling", "ceiling_credits": 500}', encoding="utf-8")
            with self.assertRaises(hfd.Error):
                hfd.preferences(f, mode="price")

    def test_preferences_with_an_unknown_mode_ask_again(self):  # PRF04
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text('{"mode": "free"}', encoding="utf-8")
            r = hfd.preferences(f)
            self.assertFalse(r["defined"])
            self.assertIn("question", r)

    # ----- privacy: blind key, records, exports
    def _blind_pair(self):
        base = {"model": "cs4", "duration": 5, "aspect_ratio": "9:16", "resolution": "480p", "generate_audio": True}
        return [{**base, "prompt": "a"}], [{**base, "prompt": "b"}]

    def test_blind_requests_do_not_name_the_condition(self):  # BLD01
        w, wo = self._blind_pair()
        with tempfile.TemporaryDirectory() as d:
            hfd.blind(w, wo, Path(d) / "r", 0, 0)
            text = (Path(d) / "r" / "blind-requests.json").read_text(encoding="utf-8")
        self.assertNotIn('"with"', text)
        self.assertNotIn('"without"', text)

    def test_blind_draws_when_nothing_is_injected(self):  # BLD03, BLD04
        w, wo = self._blind_pair()
        with tempfile.TemporaryDirectory() as d, mock.patch.object(hfd.secrets, "randbelow", return_value=1):
            r = hfd.blind(w, wo, Path(d) / "r")
            key = json.loads((Path(d) / "r" / "blind-key.json").read_text(encoding="utf-8"))
        self.assertEqual((key["with"], r["show_first"]), ("Y", "Y"))

    def test_second_draw_leaves_the_round_untouched(self):  # BLD07
        w, wo = self._blind_pair()
        with tempfile.TemporaryDirectory() as d:
            hfd.blind(w, wo, Path(d) / "r", 0, 0)
            before = (Path(d) / "r" / "blind-requests.json").read_bytes()
            with self.assertRaises(hfd.Error):
                hfd.blind(w, wo, Path(d) / "r", 1, 1)
            self.assertEqual((Path(d) / "r" / "blind-requests.json").read_bytes(), before)

    def test_record_reason_refuses_a_long_number(self):  # PRV01
        rec, _ = hfd.result({"with": "X", "without": "Y"}, "tie", "loop", "cs4", 1, 10, "5.1.0")
        self.assertTrue(hfd.check_record({**rec, "reason": "call 5562999998888"}))

    def test_csv_cells_neutralize_every_formula_prefix(self):  # PRV02
        for s in ("+1", "-1", "@SUM(A1)"):
            self.assertTrue(hfd._csv_safe(s).startswith("'"), s)

    # ----- correctness: validate
    def test_fixed_attribute_contradicted_at_the_start(self):  # VAL02
        p = shot(project(bibles={"P01": {"fixed": {"color": "black"}}}), entities=["P01"],
                 start={"P01": {"color": "red"}})
        self.assertTrue(any("the bible fixes" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_dialogue_just_over_the_speech_rate_warns(self):  # VAL06
        p = shot(project(), dialogue=[{"speaker": "A", "text": " ".join(["word"] * 13)}])  # 13 > 2.5 * 5
        self.assertTrue(any("do not fit" in w for w in hfd.validate(p, CATALOG)["warnings"]))

    def test_overlap_when_the_second_event_starts_first(self):  # VAL08
        p = shot(project(), timeline=[{"track": "camera", "from": 2, "to": 5},
                                      {"track": "camera", "from": 0, "to": 3}])
        self.assertTrue(any("overlapping" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_timeline_event_past_the_end_of_the_shot(self):  # VAL09
        p = shot(project(), timeline=[{"track": "camera", "from": 0, "to": 6}])
        self.assertTrue(any("invalid timeline event" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_invalid_project_mode(self):  # VAL15
        self.assertTrue(any("is invalid" in e for e in hfd.validate(project(mode="video"), CATALOG)["errors"]))

    # ----- correctness: compile
    def test_empty_camera_and_style_add_no_line(self):  # CMP01, CMP02
        p = project()
        del p["shots"][0]["camera"]
        self.assertEqual(hfd.compile_project(p, CATALOG)["shots"][0]["prompt"], "A glass bottle. It rests on a plinth.")

    def test_project_and_shot_constraints_both_reach_the_prompt(self):  # CMP03, CMP04
        p = shot(project(constraints=["Keep the label readable"]), constraints=["No text on screen"])
        prompt = hfd.compile_project(p, CATALOG)["shots"][0]["prompt"]
        self.assertIn("Keep the label readable.", prompt)
        self.assertIn("No text on screen.", prompt)

    def test_prompt_keeps_the_field_order(self):  # CMP05, CMP06
        p = shot(project(bibles={"P01": {"description": "A black bottle with a gold cap"}}), entities=["P01"],
                 setting="A dark studio", framing="Close-up")
        self.assertEqual(hfd.compile_project(p, CATALOG)["shots"][0]["prompt"],
                         "A black bottle with a gold cap. A glass bottle. A dark studio. It rests on a plinth. "
                         "Close-up. Slow orbit.")

    def test_edit_targets_the_shot_first(self):  # CMP10
        p = shot(project(mode="edit", target="the cap", references=["clip"]), target="the label")
        self.assertTrue(hfd.compile_project(p, CATALOG)["shots"][0]["prompt"].startswith("Change only the label;"))

    # ----- correctness: score
    def test_verdict_boundaries(self):  # SCR02, SCR03
        for value, verdict in ((9, "excellent"), (8.9, "approved with adjustments"), (8, "approved with adjustments"),
                               (7.9, "revise"), (6.5, "revise"), (6.4, "rejected")):
            with self.subTest(value=value):
                self.assertEqual(hfd.score(_evaluation(value))["verdict"], verdict)

    def test_score_refuses_blank_evidence(self):  # SCR05
        x = _evaluation(8)
        x["criteria"]["camera"]["evidence"] = "   "
        with self.assertRaises(hfd.Error):
            hfd.score(x)

    def test_score_refuses_a_score_above_10(self):  # SCR06
        x = _evaluation(8)
        x["criteria"]["camera"]["score"] = 11
        with self.assertRaises(hfd.Error):
            hfd.score(x)

    def test_score_refuses_a_missing_criterion(self):  # SCR07
        x = _evaluation(8)
        del x["criteria"]["audio"]
        with self.assertRaises(hfd.Error):
            hfd.score(x)

    # ----- exit codes
    def test_cli_export_exits_1_with_errors(self):  # EXT03
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text(json.dumps({"shots": []}), encoding="utf-8")
            self.assertEqual(_cli("export", f, Path(d) / "out")[0], 1)

    def test_cli_result_exits_1_when_the_record_breaks_the_allowlist(self):  # EXT04
        with tempfile.TemporaryDirectory() as d:
            key = Path(d) / "key.json"
            key.write_text('{"with": "X", "without": "Y"}', encoding="utf-8")
            out = Path(d) / "r.json"
            code = _cli("result", "--key", key, "--vote", "X", "--category", "trailer", "--model", "cs4",
                        "--shots", "99", "--cost", "90", "--version", "5.1.0", "--out", out)[0]
            self.assertEqual(code, 1)
            self.assertFalse(out.exists())

    def test_cli_blind_exits_1_when_the_formats_differ(self):  # EXT05
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "w.json").write_text('[{"model": "cs4"}]', encoding="utf-8")
            (Path(d) / "wo.json").write_text('[{"model": "veo"}]', encoding="utf-8")
            code = _cli("blind", "--with", Path(d) / "w.json", "--without", Path(d) / "wo.json", "--out", Path(d) / "r")[0]
            self.assertEqual(code, 1)


class ReviewFixes(unittest.TestCase):
    """A skeptical review reproduced each of these on e2810a5, before 6.0.0; every test fails there."""

    def test_operator_capitals_survive_the_sentence(self):
        self.assertEqual(hfd.sentence("iPhone 17 on a desk"), "iPhone 17 on a desk.")
        self.assertEqual(hfd.sentence("eBay seller"), "eBay seller.")
        self.assertEqual(hfd.sentence("a glass bottle"), "A glass bottle.")
        self.assertEqual(hfd.sentence("4K render"), "4K render.")

    def test_a_resolution_the_model_cannot_take_warns(self):
        r = hfd.validate(project(model="kling", aspect_ratio="16:9", resolution="4k"), CATALOG)
        self.assertTrue(any("resolution 4k is not sent" in w for w in r["warnings"]))
        unknown = hfd.validate(project(model="nobody"), CATALOG)
        self.assertTrue(any("no resolution, no audio, no mode" in w for w in unknown["warnings"]))

    def test_edit_and_extend_need_a_model_with_that_mode(self):
        for mode in ("edit", "extend"):
            with self.subTest(mode=mode):
                p = project(model="kling", aspect_ratio="16:9", mode=mode, target="the cap", references=["clip"])
                self.assertTrue(any(f"no {mode} mode" in e for e in hfd.validate(p, CATALOG)["errors"]))
                ok = project(mode=mode, target="the cap", references=["clip"])
                self.assertEqual(hfd.validate(ok, CATALOG)["errors"], [])

    def test_edit_without_a_target_is_an_error(self):
        p = project(mode="edit", references=["clip"])
        self.assertTrue(any("needs a 'target'" in e for e in hfd.validate(p, CATALOG)["errors"]))

    def test_blank_sound_or_dialogue_turns_no_audio_on(self):
        p = shot(project(), sound="  ", dialogue=[{"speaker": "A", "text": " "}])
        self.assertIs(hfd.compile_project(p, CATALOG)["shots"][0]["parameters"]["generate_audio"], False)
        k = shot(project(model="kling", aspect_ratio="16:9"), dialogue=[{"speaker": "A", "text": ""}])
        self.assertEqual(hfd.compile_project(k, CATALOG)["shots"][0]["parameters"]["sound"], "off")

    def test_image_mode_names_the_fields_it_drops(self):
        p = project(model="photo", mode="image", aspect_ratio="1:1",
                    shots=[{"id": "I1", "subject": "A bottle", "action": "it spins", "final": "it stops"}])
        warnings = hfd.validate(p, CATALOG)["warnings"]
        for k in ("action", "final"):
            with self.subTest(k=k):
                self.assertTrue(any(f"'{k}' is not used for a still image" in w for w in warnings))

    def test_an_entity_without_a_description_keeps_the_project_subject(self):
        p = project(subject="A grey cat", bibles={"C01": {"fixed": {"fur": "grey"}}})
        del p["shots"][0]["subject"]
        p["shots"][0]["entities"] = ["C01"]
        self.assertTrue(hfd.compile_project(p, CATALOG)["shots"][0]["prompt"].startswith("A grey cat."))
        alone = copy.deepcopy(p)
        del alone["subject"]
        self.assertTrue(any("missing subject" in e for e in hfd.validate(alone, CATALOG)["errors"]))

    def test_two_moves_joined_by_and_warn_even_with_a_later_phase(self):
        w, _ = hfd.check_camera("dolly in and pan left, then static")
        self.assertTrue(any("more than one movement" in x for x in w))

    def test_blind_compares_every_format_field_the_compiler_sends(self):
        base = {"model": "kling", "duration": 5, "aspect_ratio": "16:9"}
        for k, a, b in (("sound", "on", "off"), ("mode", "pro", "std"), ("quality", "high", "basic")):
            with self.subTest(k=k), tempfile.TemporaryDirectory() as d:
                r = hfd.blind([{**base, k: a}], [{**base, k: b}], Path(d) / "r")
                self.assertTrue(any(f"'{k}' differs" in e for e in r["errors"]))
                self.assertFalse((Path(d) / "r").exists())

    def test_blind_refuses_a_round_that_has_the_old_key(self):
        base = {"model": "cs4", "duration": 5}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "r").mkdir()
            (Path(d) / "r" / ("chave" + "-cega.json")).write_text("{}", encoding="utf-8")
            with self.assertRaises(hfd.Error):
                hfd.blind([base], [base], Path(d) / "r")

    def test_preferences_refuse_a_value_outside_the_choices(self):
        for content in ({"mode": "follow", "calibrate": {"max_credits": 500}},
                        {"mode": "follow", "updated_at": {"budget": 9}}, {"mode": "follow", "updated_at": "soon"}):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as d:
                f = Path(d) / "p.json"
                f.write_text(json.dumps(content), encoding="utf-8")
                with self.assertRaises(hfd.Error):
                    hfd.preferences(f)

    def test_score_refuses_an_unknown_criterion(self):
        x = _evaluation(8)
        x["criteria"]["pacing"] = {"score": 2, "evidence": "slow"}
        with self.assertRaises(hfd.Error):
            hfd.score(x)

    def test_budget_figures_add_up(self):
        r = hfd.budget([{"id": "T01", "test_cost": 0, "final_cost": 1000.1, "attempts": 0}], reserve=15)
        # rounding the raw total would give 1150.12, which is not 1000.1 + 150.01
        self.assertEqual((r["base"], r["reserve"], r["total"]), (1000.1, 150.01, 1150.11))

    def test_frame_width_uses_the_same_thin_lens_as_the_focus(self):
        self.assertAlmostEqual(hfd.optics(85, 2, 1.8)["frame_width_m"], 0.811, places=3)
        self.assertAlmostEqual(hfd.optics(50, 4)["frame_width_m"], 2.844, places=3)

    def test_a_record_date_must_exist(self):
        rec, _ = hfd.result({"with": "X", "without": "Y"}, "tie", "loop", "cs4", 1, 10, "5.1.0")
        self.assertTrue(any("real date" in e for e in hfd.check_record({**rec, "date": "2026-02-30"})))

    def test_usage_errors_are_json_with_exit_2(self):
        for args in (["validate"], ["optics", "abc", "2"], ["nothing"]):
            with self.subTest(args=args):
                code, out, err = _usage(args)
                self.assertEqual(code, 2)
                self.assertIn("error", json.loads(err))


class ThisFile(unittest.TestCase):
    def test_running_the_file_directly_runs_every_class(self):
        text = Path(__file__).read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^if __name__ ==", text, re.M)), 1)
        self.assertTrue(text.rstrip().endswith("unittest.main()"))

    def test_no_made_up_price_can_pass_for_a_real_one(self):
        """Every price written in these tests is 0 or at least 1000 credits (see the note above CATALOG)."""
        text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(Path(__file__).parent.glob("test_*.py")))
        keys = "test_cost|final_cost|credits|credits_exact|custo_teste|custo_final"
        found = re.findall(r'"(?:' + keys + r')": *"?(-?[0-9][0-9.]*)', text)
        found += re.findall(r"\b(?:test_cost|final_cost)=(-?[0-9][0-9.]*)", text)
        found += re.findall(r'"--(?:test-cost|final-cost|custo-teste|custo-final)", *"(-?[0-9][0-9.]*)"', text)
        for listed in re.findall(r"_answers\(plan, \[([^\]]*)\]", text):
            found += re.findall(r"-?[0-9][0-9.]*", listed)
        self.assertGreater(len(found), 30)
        self.assertEqual([v for v in found if float(v) != 0 and abs(float(v)) < 1000], [])


def _usage(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = hfd.main(args)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Prices(unittest.TestCase):
    """The day's price table: quoted once a day of use (or on request), kept with its date in the project folder,
    used to choose a model and plan; the ok still waits for the exact quote."""

    def _answers(self, plan, credits):
        return [{"params": r["params"], "credits": c} for r, c in zip(plan["requests"], credits)]

    def _table(self, d, rows=None, date=None):
        f = Path(d) / "prices.json"
        plan = hfd.price_plan(CATALOG, "video", ["cs4", "kling"])
        (Path(d) / "a.json").write_text(json.dumps(self._answers(plan, [5000, 10000, 20000, 4000])), encoding="utf-8")
        hfd.prices(f, Path(d) / "a.json", CATALOG)
        if date:
            x = json.loads(f.read_text(encoding="utf-8"))
            x["date"] = date
            f.write_text(json.dumps(x), encoding="utf-8")
        return f

    def test_the_plan_asks_one_quote_per_model_and_tier(self):
        plan = hfd.price_plan(CATALOG, "video", ["cs4", "kling", "veo", "nobody"])
        cs4 = [r["params"] for r in plan["requests"] if r["params"]["model"] == "cs4"]
        self.assertEqual([x["resolution"] for x in cs4], ["480p", "720p", "1080p"])
        self.assertTrue(all(x["duration"] == 5 and x["generate_audio"] is True for x in cs4))
        kling = [r["params"] for r in plan["requests"] if r["params"]["model"] == "kling"]
        self.assertEqual(kling, [{"model": "kling", "prompt": "price check", "aspect_ratio": "16:9", "duration": 5,
                                  "sound": "on"}])
        veo = [r["params"] for r in plan["requests"] if r["params"]["model"] == "veo"]
        self.assertEqual(veo[0]["duration"], 4)  # the nearest option to 5 s, the shorter on a tie
        self.assertEqual(plan["not_in_snapshot"], ["nobody"])
        self.assertTrue(all(r["tool"] == "estimate_video_cost" for r in plan["requests"]))
        image = hfd.price_plan(CATALOG, "image", ["photo"])["requests"]
        self.assertEqual(image, [{"tool": "estimate_image_cost",
                                  "params": {"model": "photo", "prompt": "price check", "aspect_ratio": "1:1"}}])

    def test_a_model_new_in_the_catalog_joins_the_plan_for_30_days(self):
        cat = copy.deepcopy(CATALOG)
        today = datetime.date.today()
        cat["models"]["kling"]["added_at"] = (today - datetime.timedelta(days=3)).isoformat()
        cat["models"]["veo"]["added_at"] = (today - datetime.timedelta(days=31)).isoformat()
        plan = hfd.price_plan(cat, "video")
        self.assertEqual(plan["new_in_catalog"], ["kling"])
        self.assertEqual({r["params"]["model"] for r in plan["requests"]}, {"kling"})

    def test_the_connectors_shortlist_joins_the_plan(self):
        page = {"items": [{"id": "brand_new", "name": "Brand New", "output_type": "video", "parameters": [],
                           "purpose": "Default video model"}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.json").write_text(json.dumps(CATALOG), encoding="utf-8")
            (Path(d) / "page.json").write_text(json.dumps(page), encoding="utf-8")
            hfd.import_models([Path(d) / "page.json"], Path(d) / "new.json", Path(d) / "base.json")
            cat = hfd.load_models(Path(d) / "new.json")
        self.assertEqual(cat["models"]["brand_new"]["purpose"], "Default video model")
        cat["models"]["brand_new"].pop("added_at")
        plan = hfd.price_plan(cat, "video")
        self.assertEqual(plan["connector_shortlist"], ["brand_new"])
        self.assertIn("brand_new", {r["params"]["model"] for r in plan["requests"]})

    def test_the_import_keeps_prices_with_the_date_and_the_price_per_second(self):
        with tempfile.TemporaryDirectory() as d:
            f = self._table(d)
            table = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual(table["date"], datetime.date.today().isoformat())
        row = next(x for x in table["rows"] if x["model"] == "cs4" and x["tier"] == "720p")
        self.assertEqual((row["credits"], row["duration"], row["credits_per_second"]), (10000, 5, 2000.0))
        self.assertEqual(set(table), {"format", "date", "rows"})

    def test_the_import_takes_the_estimate_answer_as_it_comes(self):
        plan = hfd.price_plan(CATALOG, "video", ["kling"])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.json").write_text(json.dumps(
                [{"params": plan["requests"][0]["params"], "cost": {"credits": 4001, "credits_exact": 4000.5}}]),
                encoding="utf-8")
            r = hfd.prices(Path(d) / "p.json", Path(d) / "a.json", CATALOG)
        self.assertEqual(r["rows"][0]["credits"], 4000.5)

    def test_a_list_of_credits_takes_the_params_from_the_plan(self):
        plan = hfd.price_plan(CATALOG, "video", ["cs4", "kling"])
        n = len(plan["requests"])
        self.assertGreater(n, 1)
        credits = [1000.0 * (i + 1) for i in range(n - 1)] + [None]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            (Path(d) / "c.json").write_text(json.dumps(credits), encoding="utf-8")
            r = hfd.prices(Path(d) / "p.json", Path(d) / "c.json", CATALOG, Path(d) / "plan.json")
        self.assertEqual(r["count"], n - 1)
        first = plan["requests"][0]["params"]
        row = next(x for x in r["rows"] if x["model"] == first["model"]
                   and x["tier"] == first.get(x["tier_parameter"] or "", None))
        self.assertEqual(row["credits"], 1000.0)

    def test_a_list_of_credits_needs_its_own_plan(self):
        plan = hfd.price_plan(CATALOG, "video", ["cs4", "kling"])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
            for credits, plan_file in (([1000] * len(plan["requests"]), None), ([1000], Path(d) / "plan.json"),
                                       ([None] * len(plan["requests"]), Path(d) / "plan.json")):
                (Path(d) / "c.json").write_text(json.dumps(credits), encoding="utf-8")
                with self.subTest(credits=credits[:2], plan_file=plan_file), self.assertRaises(hfd.Error):
                    hfd.prices(Path(d) / "p.json", Path(d) / "c.json", CATALOG, plan_file)
            self.assertFalse((Path(d) / "p.json").exists())

    def test_the_import_refuses_what_it_cannot_trust(self):
        for answers in ([{"params": {"model": "nobody", "duration": 5}, "credits": 1000}],
                        [{"params": {"model": "cs4", "duration": 5, "resolution": "720p"}, "credits": "1000"}],
                        [{"params": {"model": "cs4", "resolution": "720p"}, "credits": 1000}], []):
            with self.subTest(answers=answers), tempfile.TemporaryDirectory() as d:
                (Path(d) / "a.json").write_text(json.dumps(answers), encoding="utf-8")
                with self.assertRaises(hfd.Error):
                    hfd.prices(Path(d) / "p.json", Path(d) / "a.json", CATALOG)
                self.assertFalse((Path(d) / "p.json").exists())

    def test_reading_says_when_the_table_is_missing_or_not_from_today(self):
        with tempfile.TemporaryDirectory() as d:
            missing = hfd.prices(Path(d) / "none.json", catalog=CATALOG)
            self.assertFalse(missing["defined"])
            self.assertIn("prices --plan", missing["next"])
            fresh = hfd.prices(self._table(d), catalog=CATALOG)
            self.assertTrue(fresh["today"])
            self.assertNotIn("next", fresh)
            old = hfd.prices(self._table(d, date="2026-01-02"), catalog=CATALOG)
            self.assertFalse(old["today"])
            self.assertIn("not today", old["next"])

    def test_reading_says_when_the_catalog_is_a_week_old(self):
        cat = copy.deepcopy(CATALOG)
        cat["generated_at"] = (datetime.date.today() - datetime.timedelta(days=8)).isoformat()
        with tempfile.TemporaryDirectory() as d:
            r = hfd.prices(Path(d) / "none.json", catalog=cat)
            self.assertIn("models_explore list", r["next_catalog"])
            cat["generated_at"] = datetime.date.today().isoformat()
            self.assertNotIn("next_catalog", hfd.prices(Path(d) / "none.json", catalog=cat))

    def test_budget_plans_from_the_table_and_keeps_real_quotes(self):
        p = project(resolution="720p", shots=[{"id": "T01", "duration": 8, "subject": "A", "action": "B"},
                                              {"id": "T02", "duration": 5, "subject": "A", "action": "B",
                                               "test_cost": 1000, "final_cost": 2000}])
        with tempfile.TemporaryDirectory() as d:
            f = self._table(d)
            shots, filled = hfd._fill_from_table(p, f, CATALOG)
        self.assertEqual(filled, ["T01"])
        self.assertEqual((shots[0]["test_cost"], shots[0]["final_cost"]), (8000.0, 16000.0))  # 1000 and 2000 credits a second
        self.assertEqual((shots[1]["test_cost"], shots[1]["final_cost"]), (1000, 2000))

    def test_budget_from_the_table_needs_todays_table_and_a_known_tier(self):
        p = project(resolution="720p")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(hfd.Error):
                hfd._fill_from_table(p, Path(d) / "none.json", CATALOG)
            with self.assertRaises(hfd.Error):
                hfd._fill_from_table(p, self._table(d, date="2026-01-02"), CATALOG)
            f = self._table(d)
            with self.assertRaises(hfd.Error):
                hfd._fill_from_table(project(model="veo", aspect_ratio="16:9"), f, CATALOG)
            with self.assertRaises(hfd.Error):
                hfd._fill_from_table(project(resolution="4k"), f, CATALOG)

    def test_cli_budget_with_the_table_is_marked_as_planning(self):
        with tempfile.TemporaryDirectory() as d:
            f = self._table(d)
            snap = Path(d) / "s.json"
            snap.write_text(json.dumps(CATALOG), encoding="utf-8")
            proj = Path(d) / "p.json"
            proj.write_text(json.dumps(project(resolution="720p")), encoding="utf-8")
            code, out, _ = _silent(["budget", proj, "--prices", f, "--snapshot", snap, "--attempts", "1"])
        r = json.loads(out)
        self.assertEqual(code, 0)
        self.assertTrue(r["planning"])
        self.assertEqual(r["base"], 15000.0)  # the draft at 480p (5000) and the final at 720p (10000)
        self.assertTrue(any("price table" in w for w in r["warnings"]))
        self.assertIn("quote the exact request", r["reminder"])

    def test_cli_refuses_plan_and_import_together(self):
        self.assertEqual(_silent(["prices", "--plan", "--import", "x.json"])[0], 2)

    def test_the_day_says_what_changed_or_that_nothing_did(self):
        plan = hfd.price_plan(CATALOG, "video", ["cs4", "kling"])
        with tempfile.TemporaryDirectory() as d:
            f, a = Path(d) / "p.json", Path(d) / "a.json"
            a.write_text(json.dumps(self._answers(plan, [5000, 10000, 20000, 4000])), encoding="utf-8")
            first = hfd.prices(f, a, CATALOG)
            self.assertEqual(first["summary"], "first price table of this project")
            same = hfd.prices(f, a, CATALOG)
            self.assertEqual(same["changes"], [])
            self.assertIn("no change since", same["summary"])
            a.write_text(json.dumps(self._answers(plan, [5000, 11000, 20000])), encoding="utf-8")
            moved = hfd.prices(f, a, CATALOG)
        self.assertIn("cs4 720p 5 s: 10000 -> 11000 credits", moved["changes"])
        self.assertIn("not quoted today: kling 5 s", moved["changes"])
        self.assertEqual(moved["summary"].split(" since ")[0], "2 change(s)")

    def test_a_catalog_import_says_when_nothing_changed(self):
        page = {"items": [{"id": m, "name": m, "output_type": "video", "parameters": []}
                          for m in ("cs4", "veo", "silent", "kling")]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.json").write_text(json.dumps(CATALOG), encoding="utf-8")
            (Path(d) / "page.json").write_text(json.dumps(page), encoding="utf-8")
            r = hfd.import_models([Path(d) / "page.json"], Path(d) / "new.json", Path(d) / "base.json")
        self.assertEqual((r["added"], r["removed"]), ([], []))
        self.assertIn("no model appeared or disappeared", r["summary"])

    def test_a_catalog_import_lists_the_new_models_and_dates_them(self):
        page = {"items": [{"id": "cs4", "name": "Cinema Studio 4.0", "output_type": "video", "parameters": []},
                          {"id": "brand_new", "name": "Brand New", "output_type": "video", "parameters": []}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.json").write_text(json.dumps(CATALOG), encoding="utf-8")
            (Path(d) / "page.json").write_text(json.dumps(page), encoding="utf-8")
            r = hfd.import_models([Path(d) / "page.json"], Path(d) / "new.json", Path(d) / "base.json")
            snap = json.loads((Path(d) / "new.json").read_text(encoding="utf-8"))
        self.assertEqual(r["added"], ["brand_new"])
        self.assertIn("veo", r["removed"])
        self.assertEqual(snap["models"]["brand_new"]["added_at"], datetime.date.today().isoformat())
        self.assertNotIn("added_at", snap["models"]["cs4"])


class Routes(unittest.TestCase):
    """budget --routes (#62): the routes to the delivery resolution side by side, credits and local time apart."""

    def routes(self):
        q = lambda t, f: {"T01": {"test_cost": t, "final_cost": f}, "T02": {"test_cost": t, "final_cost": f}}
        return {"delivery": "1080p", "reserve": 10, "fps": 24, "local_seconds_per_frame": 2,
                "shots": [{"id": "T01", "duration": 5, "attempts": 1}, {"id": "T02", "duration": 5}],
                "routes": [
                    {"name": "native", "kind": "native", "model": "m", "resolution": "1080p", "quotes": q(1000, 4000)},
                    {"name": "ai", "kind": "local_ai", "model": "m", "resolution": "480p", "quotes": q(1000, 1000)},
                    {"name": "lanczos", "kind": "local_lanczos", "model": "m", "resolution": "480p",
                     "quotes": q(1000, 1000)},
                    {"name": "paid", "kind": "paid_upscale", "model": "m", "resolution": "480p", "upscaler": "u",
                     "quotes": q(1000, 1000), "upscale_quotes": {"T01": 1000, "T02": 1000}}]}

    def test_the_routes_side_by_side(self):
        r = hfd.routes_budget(self.routes())
        rows = {x["name"]: x for x in r["routes"]}
        # T01 one attempt + final, T02 two attempts (the default) + final
        self.assertEqual(rows["native"]["credits"], {"generation": 11000, "upscale": 0, "reserve": 1100,
                                                     "total": 12100})
        self.assertEqual(rows["ai"]["credits"]["total"], 5500)
        self.assertEqual(rows["ai"]["credits"]["saved_vs_native"], 6600)
        self.assertEqual(rows["paid"]["credits"]["upscale"], 2000)
        self.assertEqual(rows["paid"]["credits"]["total"], 7700)
        self.assertEqual(rows["ai"]["local_time"], {"frames": 240, "seconds": 480,
                                                    "basis": "2 s a frame, measured on this machine (an hfd.py "
                                                             "upscale report)"})
        self.assertIsNone(rows["lanczos"]["local_time"]["seconds"])   # never a guessed time
        self.assertIsNone(rows["native"]["local_time"])
        self.assertIn(r["cheapest_in_credits"], ("ai", "lanczos"))
        self.assertIn("never widens", r["reminder"])

    def test_missing_quotes_are_listed_once_each_never_guessed(self):
        d = self.routes()
        del d["routes"][1]["quotes"]["T02"]
        d["routes"][3]["upscale_quotes"] = {}
        with self.assertRaises(hfd.Error) as e:
            hfd.routes_budget(d)
        msg = str(e.exception)
        self.assertIn("2 estimate(s) missing", msg)
        self.assertIn("m at 480p, 5 s", msg)
        self.assertIn("u at 1080p, 5 s (upscale_quotes", msg)
        template = json.loads((ROOT / "templates" / "routes.json").read_text(encoding="utf-8"))
        with self.assertRaises(hfd.Error) as e:
            hfd.routes_budget(template)
        self.assertIn("3 estimate(s) missing", str(e.exception))

    def test_the_cli_and_what_it_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "routes.json"
            f.write_text(json.dumps(self.routes()), encoding="utf-8")
            code, out, err = _cli("budget", "--routes", f)
            self.assertEqual(code, 0, err)
            self.assertEqual(len(json.loads(out)["routes"]), 4)
            code, _, err = _cli("budget", f, "--routes", f)
            self.assertEqual(code, 2)
            self.assertIn("not both", err)
            bad = self.routes()
            bad["routes"][0]["kind"] = "magic"
            f.write_text(json.dumps(bad), encoding="utf-8")
            code, _, err = _cli("budget", "--routes", f)
            self.assertEqual(code, 2)
            self.assertIn("'kind'", err)


HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
FAKE_UPSCALER = """#!/usr/bin/env python3
# a stand-in for realesrgan-ncnn-vulkan: copies each frame unchanged, or with FAIL set writes none (no GPU)
import os, shutil, sys
a = sys.argv
src, dst = a[a.index("-i") + 1], a[a.index("-o") + 1]
if os.environ.get("HFD_FAKE_FAIL"):
    print("vkCreateInstance failed -9", file=sys.stderr)
    sys.exit(0)
for name in os.listdir(src):
    shutil.copy(os.path.join(src, name), os.path.join(dst, name))
"""


def _clip(path, size="320x180", seconds=1, rate=12, audio=True):
    cmd = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:rate={rate}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-c:a", "aac", "-shortest"]
    subprocess.run(cmd + ["-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def _digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Upscale(unittest.TestCase):
    """hfd.py upscale (#61): the size, the programs it needs, what it refuses, and real runs when FFmpeg is here."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        env = mock.patch.dict(os.environ, {"HFD_REALESRGAN": ""})
        env.start()
        self.addCleanup(env.stop)

    def fake_backend(self):
        folder = self.dir / "upscaler"
        (folder / "models").mkdir(parents=True)
        for scale in (2, 3, 4):
            (folder / "models" / f"realesr-animevideov3-x{scale}.param").write_text("")
        (folder / "models" / "realesrgan-x4plus.param").write_text("")
        exe = folder / "realesrgan-ncnn-vulkan"
        exe.write_text(FAKE_UPSCALER)
        exe.chmod(0o755)
        return folder

    def test_the_delivery_size_keeps_the_aspect_ratio(self):
        cases = {(854, 480, "1080p"): (1920, 1080, "16:9"), (480, 854, "1080p"): (1080, 1920, "9:16"),
                 (1280, 720, "1080p"): (1920, 1080, "16:9"), (720, 720, "1080p"): (1080, 1080, "1:1"),
                 (1080, 1920, "4k"): (2160, 3840, "9:16"), (1000, 700, "1080p"): (1542, 1080, "1000:700"),
                 (640, 480, "720p"): (960, 720, "4:3")}
        for (w, h, target), want in cases.items():
            d = hfd.delivery_size(w, h, target)
            self.assertEqual((d["width"], d["height"], d["aspect_ratio"]), want, (w, h, target))
            self.assertLessEqual(d["stretch_percent"], 1)

    def test_a_target_that_would_not_enlarge_or_is_unknown_is_refused(self):
        for w, h, target in ((1920, 1080, "1080p"), (1080, 1920, "720p"), (854, 480, "8k")):
            with self.assertRaises(hfd.Error):
                hfd.delivery_size(w, h, target)

    def test_the_licence_of_an_ffmpeg_build(self):
        self.assertEqual(hfd.ffmpeg_licence("--enable-gpl --enable-version3 --enable-libx264"), "GPL-3.0-or-later")
        self.assertEqual(hfd.ffmpeg_licence("--enable-gpl --enable-nonfree"), "nonfree")
        self.assertEqual(hfd.ffmpeg_licence("--enable-shared --enable-videotoolbox"), "LGPL-2.1-or-later")

    def test_without_ffmpeg_it_says_so_and_installs_nothing(self):
        take = self.dir / "take.mp4"
        take.write_bytes(b"not a video")
        with mock.patch.dict(os.environ, {"PATH": str(self.dir / "empty")}):
            code, out, err = _cli("upscale", take, "--out", self.dir / "big.mp4")
        self.assertEqual(code, 2, err)
        self.assertIn("ffmpeg and ffprobe not found", err)
        self.assertIn("installs nothing", err)
        self.assertFalse((self.dir / "big.mp4").exists())

    def test_the_original_and_an_existing_output_are_never_written_over(self):
        take, done = self.dir / "take.mp4", self.dir / "done.mp4"
        take.write_bytes(b"x")
        done.write_bytes(b"y")
        for out, words in ((take, "input itself"), (done, "already exists"), (self.dir / "x.gif", "must end in"),
                           (self.dir / "nowhere" / "big.mp4", "does not exist")):
            code, _, err = _cli("upscale", take, "--out", out)
            self.assertEqual(code, 2)
            self.assertIn(words, err)
        self.assertEqual((take.read_bytes(), done.read_bytes()), (b"x", b"y"))

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_a_file_that_is_not_media_is_refused(self):
        take = self.dir / "take.mp4"
        take.write_text("plain text")
        code, _, err = _cli("upscale", take, "--out", self.dir / "big.mp4", "--backend", "lanczos")
        self.assertEqual(code, 2)
        self.assertIn("cannot read it as media", err)

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_lanczos_keeps_size_frames_duration_and_audio(self):
        take, big = self.dir / "take.mp4", self.dir / "big.mp4"
        _clip(take)
        before = _digest(take)
        code, out, err = _cli("upscale", take, "--out", big, "--target", "720p", "--backend", "lanczos")
        r = json.loads(out)
        self.assertEqual((code, r["status"]), (0, "ok"), r)
        self.assertEqual((r["delivery"]["width"], r["delivery"]["height"]), (1280, 720))
        self.assertTrue(all(c["ok"] for c in r["checks"]), r["checks"])
        self.assertIn("audio offset from video (s)", [c["check"] for c in r["checks"]])
        self.assertEqual((r["credits_spent"], r["method"]["backend"]), (0, "lanczos"))
        self.assertGreater(r["seconds_per_frame"], 0)   # what budget --routes prices the local time with
        self.assertEqual(_digest(take), before)
        self.assertEqual([p.name for p in self.dir.iterdir() if p.name.startswith(".")], [])   # no partial left

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_auto_without_an_ai_upscaler_says_it_is_not_ai(self):
        take = self.dir / "take.mp4"
        _clip(take, audio=False)
        which = shutil.which   # the same module as hfd's: keep the real one before patching it
        with mock.patch("hfd.shutil.which", side_effect=lambda n: None if n == hfd.REALESRGAN else which(n)):
            r = hfd.upscale(take, self.dir / "big.mp4", "720p")
        self.assertEqual((r["status"], r["method"]["backend"]), ("ok", "lanczos"))
        self.assertTrue(any("not AI enhancement" in w for w in r["warnings"]), r["warnings"])
        self.assertTrue(any(c["check"] == "audio streams" and c["got"] == 0 and c["ok"] for c in r["checks"]))
        with self.assertRaises(hfd.Error) as e:
            hfd.upscale(take, self.dir / "other.mp4", "720p", backend="realesrgan")
        self.assertIn("THIRD_PARTY_NOTICES.md", str(e.exception))

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_the_ai_path_runs_the_upscaler_with_its_models_and_cleans_up(self):
        take, big = self.dir / "take.mp4", self.dir / "big.mp4"
        _clip(take, size="180x320")
        r = hfd.upscale(take, big, "720p", backend_path=self.fake_backend())
        self.assertEqual(r["status"], "ok", r)
        self.assertEqual((r["delivery"]["width"], r["delivery"]["height"]), (720, 1280))
        self.assertEqual((r["method"]["model"], r["method"]["model_scale"]), ("realesr-animevideov3", 4))
        ai = next(s for s in r["steps"] if s["step"] == "AI upscale")["command"]
        self.assertEqual(ai[ai.index("-m") + 1], str((self.dir / "upscaler" / "models").resolve()))
        self.assertTrue(all(c["ok"] for c in r["checks"]), r["checks"])
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["big.mp4", "take.mp4", "upscaler"])

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_an_upscaler_that_cannot_run_leaves_the_original_and_offers_lanczos(self):
        take, big = self.dir / "take.mp4", self.dir / "big.mp4"
        _clip(take)
        before = _digest(take)
        with mock.patch.dict(os.environ, {"HFD_FAKE_FAIL": "1", "HFD_REALESRGAN": str(self.fake_backend())}):
            code, out, err = _cli("upscale", take, "--out", big, "--target", "720p")
        r = json.loads(out)
        self.assertEqual((code, r["status"], r["original"]), (1, "failed", "untouched"))
        self.assertIn("vkCreateInstance", r["error"])
        self.assertIn("--backend lanczos", r["fallback"])
        self.assertFalse(big.exists())
        self.assertEqual(_digest(take), before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["take.mp4", "upscaler"])

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_a_dry_run_runs_nothing_and_writes_nothing(self):
        take = self.dir / "take.mp4"
        _clip(take)
        r = hfd.upscale(take, self.dir / "big.mp4", "720p", backend_path=self.fake_backend(), dry_run=True)
        self.assertEqual(r["status"], "planned")
        self.assertEqual([p["step"] for p in r["plan"]], ["extract frames", "AI upscale",
                                                          "resize, encode and add the audio"])
        self.assertTrue(all(isinstance(p["command"], list) for p in r["plan"]))
        self.assertGreater(r["frames_disk_estimate_mb"], 0)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["take.mp4", "upscaler"])


class Compare(unittest.TestCase):
    """hfd.py compare (#63): the sheets to judge an upscaled take by looking, with the checks and two numbers beside."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_the_frames_a_review_looks_at(self):
        self.assertEqual(hfd.review_frames(24, "24"), {"start": 5, "middle": 12, "next": 13, "end": 18})
        self.assertEqual(hfd.review_frames(2, "24"), {"start": 0, "middle": 0, "next": 1, "end": 1})
        with self.assertRaises(hfd.Error):
            hfd.review_frames(1, "24")

    def test_what_it_refuses(self):
        a, b = self.dir / "a.mp4", self.dir / "b.mp4"
        a.write_bytes(b"x")
        b.write_bytes(b"y")
        busy = self.dir / "busy"
        busy.mkdir()
        (busy / "old.png").write_bytes(b"z")
        for args, words in (([a, a], "twice"), ([a, b, "--crop", "face:0.5,0,0.2,1"], "--crop"),
                            ([a, self.dir / "none.mp4"], "is not a file")):
            code, _, err = _cli("compare", *args, "--out", self.dir / "sheets")
            if HAS_FFMPEG:
                self.assertEqual(code, 2, err)
                self.assertIn(words, err)
        if HAS_FFMPEG:
            code, _, err = _cli("compare", a, b, "--out", busy)
            self.assertIn("not an empty folder", err)
        self.assertEqual([p.name for p in busy.iterdir()], ["old.png"])

    @unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg and ffprobe")
    def test_the_sheets_the_checks_and_no_verdict(self):
        take, big = self.dir / "take.mp4", self.dir / "big.mp4"
        _clip(take, size="320x180", rate=24)
        self.assertEqual(hfd.upscale(take, big, "720p", backend="lanczos")["status"], "ok")
        sheets = self.dir / "sheets"
        code, out, err = _cli("compare", take, big, "--out", sheets, "--crop", "corner:0,0,0.5,0.5")
        r = json.loads(out)
        self.assertEqual(code, 0, err)
        self.assertIsNone(r["verdict"])
        self.assertIn("no score", r["next"])
        self.assertEqual(r["frames"], {"start": 5, "middle": 12, "next": 13, "end": 18})
        names = sorted(Path(x["file"]).name for x in r["sheets"])
        self.assertEqual(names, ["end-corner.png", "end-frame18.png", "flicker-corner.png", "middle-corner.png",
                                 "middle-frame12.png", "start-corner.png", "start-frame5.png"])
        self.assertEqual(sorted(p.name for p in sheets.iterdir()), names)   # the frames folder is gone
        self.assertTrue(all(x["columns"] == ["original", "big"] for x in r["sheets"]))
        info = hfd.probe_media(sheets / "flicker-corner.png", shutil.which("ffprobe"))
        self.assertEqual((info["width"], info["height"]), (2 * (640 + 8), 2 * (360 + 8)))   # 1:1, two frames high
        self.assertTrue(all(c["ok"] for c in r["checks"]["big"]), r["checks"])
        self.assertGreater(r["metrics"]["big"]["ssim_vs_original"], 0.5)
        self.assertIn("favour the Lanczos", r["metrics_note"])


class UpscalePage(unittest.TestCase):
    """hfd.py upscale-page (#64): the review page's section for an upscaled take, from the reports alone."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        for name in ("take.mp4", "take-ai.mp4"):
            (self.dir / name).write_bytes(b"x")
        (self.dir / "sheets").mkdir()
        (self.dir / "sheets" / "start-frame5.png").write_bytes(b"x")

    def upscale(self, **kw):
        r = {"status": "ok", "input": str(self.dir / "take.mp4"), "output": str(self.dir / "take-ai.mp4"),
             "source": {"width": 854, "height": 480, "frames": 24, "rate": "24", "duration": 1.0, "audio": [{}]},
             "delivery": {"width": 1920, "height": 1080, "target": "1080p", "aspect_ratio": "16:9",
                          "stretch_percent": 0.078},
             "method": {"kind": "AI upscaling", "model": "realesr-animevideov3", "model_scale": 3},
             "ffmpeg": {"version": "ffmpeg version 9", "licence": "GPL-3.0-or-later", "encoder": "libx264"},
             "credits_spent": 0, "seconds_total": 15.2, "seconds_per_frame": 0.63, "peak_child_memory_mb": 480,
             "checks": [{"check": "frames", "expected": 24, "got": 24, "ok": True}], "warnings": ["AI invents detail"]}
        r.update(kw)
        return r

    def compare(self):
        return {"sheets": [{"file": str(self.dir / "sheets" / "start-frame5.png"), "what": "the whole start frame (5)",
                            "columns": ["original", "take-ai"]}],
                "metrics": {"take-ai": {"ssim_vs_original": 0.8, "temporal_psnr_vs_original": 32.6}},
                "metrics_note": "they favour the Lanczos version", "checks": {"take-ai": []}}

    def routes(self):
        return {"routes": [{"name": "native", "kind": "native", "credits": {"total": 5000}},
                           {"name": "ai", "kind": "local_ai", "credits": {"total": 2000, "saved_vs_native": 3000}}]}

    def test_the_page_holds_every_item_and_links_relative(self):
        page = self.dir / "upscale-take.html"
        r = hfd.upscale_page(self.upscale(), page, self.compare(), self.routes(), "ai", 2000, "accepted", "pending",
                             "the digits keep their shape")
        text = page.read_text(encoding="utf-8")
        for item in ('src="take.mp4"', 'src="take-ai.mp4"', 'src="sheets/start-frame5.png"', "854×480", "1920×1080",
                     "realesr-animevideov3 ×3", "15.2 s, 0.63 s a frame", "Credits spent by the upscale",
                     "3000 credits against native (ai, from the quotes)",
                     "3000 credits: native quoted 5000, 2000 charged", "Verdict:</b> accepted",
                     "waiting for the operator", "AI invents detail", "favour the Lanczos",
                     "Columns: original, take-ai"):
            self.assertIn(item, text)
        self.assertEqual(r["saving"]["actual"], "3000 credits: native quoted 5000, 2000 charged (as the operator "
                                                "confirmed)")

    def test_nothing_is_claimed_that_was_not_given(self):
        page = self.dir / "p.html"
        hfd.upscale_page(self.upscale(), page)
        text = page.read_text(encoding="utf-8")
        self.assertIn("not judged yet: nobody has looked", text)
        self.assertIn("No comparison sheets yet", text)
        self.assertEqual(text.count("not recorded"), 2)   # neither saving, without the routes and the charge
        for kw, words in (({"verdict": "accepted"}, "needs the sheets"), ({"route": "ai"}, "need --routes"),
                          ({"spent": 2000}, "need --routes")):
            with self.assertRaises(hfd.Error) as e:
                hfd.upscale_page(self.upscale(), page, **kw)
            self.assertIn(words, str(e.exception))
        with self.assertRaises(hfd.Error):
            hfd.upscale_page(self.upscale(), page, routes_report=self.routes(), route="magic")
        with self.assertRaises(hfd.Error):
            hfd.upscale_page(self.upscale(status="planned"), page)

    def test_a_failed_upscale_shows_the_error_and_the_fallback_not_run(self):
        page = self.dir / "p.html"
        hfd.upscale_page(self.upscale(status="failed", error="the AI upscaler wrote 0 of 24 frames",
                                      original="untouched", fallback="python3 hfd.py upscale ... --backend lanczos"),
                         page)
        text = page.read_text(encoding="utf-8")
        self.assertIn("The upscale failed: the AI upscaler wrote 0 of 24 frames. The original is untouched.", text)
        self.assertIn("Offered, not run: python3 hfd.py upscale", text)
        self.assertNotIn('src="take-ai.mp4"', text)

    def test_it_escapes_text_and_keeps_other_files(self):
        page = self.dir / "p.html"
        hfd.upscale_page(self.upscale(), page, notes="<script>alert(1)</script>")
        self.assertNotIn("<script>", page.read_text(encoding="utf-8"))
        hfd.upscale_page(self.upscale(), page)   # its own page is rewritten
        other = self.dir / "review.html"
        other.write_text("<p>the operator's page</p>", encoding="utf-8")
        with self.assertRaises(hfd.Error):
            hfd.upscale_page(self.upscale(), other)
        self.assertEqual(other.read_text(encoding="utf-8"), "<p>the operator's page</p>")
        report = self.dir / "upscale.json"
        report.write_text(json.dumps(self.upscale()), encoding="utf-8")
        code, out, err = _cli("upscale-page", report, "--out", self.dir / "q.html")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["verdict"], "pending")


if __name__ == "__main__":
    unittest.main()
