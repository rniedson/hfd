#!/usr/bin/env python3
"""hfd — local tools of the higgsfield-director skill.

Independent, unofficial project, not affiliated with or endorsed by Higgsfield.

Standard library only (Python 3.9+). It does not touch the network, generate anything or spend credits.
What generates and charges is the Higgsfield connector, called by the agent, after the operator's "ok".
Only `upscale` and `compare` run other programs: ffmpeg, ffprobe and, for `upscale`, an AI upscaler if the operator
installed one; they download and install nothing.

Subcommands:
  validate  <project.json>            rules, camera, continuity, axis, dialogue and model
  compile   <project.json> [--text]   one prompt per shot + parameters ready for the connector
  budget    <project.json> | --shots N --test-cost X --final-cost Y | --routes routes.json
  optics    <mm> <distance_m> [aperture]
  export    <project.json> <folder>   script.md, shots.csv and (with dialogue) subtitles.srt
  score     <evaluation.json>         score 0-100 with mandatory evidence
  models    [--type video|image] [--search term] [--id ID]
  models    --import list.json [more.json ...] --out snapshot.json
  preferences [--mode follow|price|ceiling] [--calibrate yes|no|later] [--file path]
  prices    [--plan [--type video|image|all] [--models a,b]] [--import answers.json] [--file path]
            the day's price table, for choosing and planning; budget <project.json> --prices uses it
  blind     --with with.json --without without.json --out <folder>   draws X and Y and writes the key unseen
  result    --key blind-key.json --vote X|Y|tie ... --out calibration/<file>.json
  crop      <sheet.png> <folder> name:x0,y0,x1,y1 [...]   ffmpeg commands that crop the sketch sheet
  upscale   <take.mp4> --out <new.mp4> [--target 1080p] [--backend auto|realesrgan|lanczos] [--dry-run] [--force]
            an approved take enlarged locally to the delivery size, checked against the source; no credits
  compare   <original> <candidate> [...] --out <folder> [--crop name:x0,y0,x1,y1]   sheets to judge an upscale by
  upscale-page <upscale.json> --out <page.html> [--compare c.json] [--routes r.json --route NAME] [--verdict ...]

--snapshot file.json (in validate, compile, export and models) uses another models snapshot instead of
data/models.json. No command writes inside the skill folder unless the path is given. `preferences` uses
.higgsfield-director/preferences.json and `prices` .higgsfield-director/prices.json in the current folder, unless
--file.

Old names (6.x only): the Portuguese subcommands, options, fields and values of 5.x still work, translated with a
warning that names the new one. They will be removed in 7.0.

Output: JSON on stdout. Exit code: 0 ok; 1 the project has errors (listed in "errors"); 2 usage, file or input
out of format (message in "error", on stderr). Warnings that are not part of the output go to stderr, one JSON
object per line ({"warning": ...}). Never a traceback: HFD_DEBUG=1 shows the traceback.
"""
import argparse
import csv
import datetime as _dt
import json
import math
import os
import re
import fractions
import html
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import resource   # not on Windows: the peak memory of the programs run is then not reported
except ImportError:
    resource = None

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MODELS = DATA / "models.json"

MODES = ("t2v", "i2v", "edit", "extend", "image")
WORDS_PER_SECOND = 2.5  # natural speech; above this the dialogue does not fit in the shot


class Error(Exception):
    """Usage or file error (exits with code 2)."""


# --------------------------------------------------------------------------- utilities

def _invalid_constant(value):
    raise Error(f"non-finite JSON constant: {value}")


def read_json(path):
    try:
        with Path(path).open("rb") as f:
            raw = f.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise Error("JSON exceeds the 16 MiB limit")
        return json.loads(raw.decode("utf-8"), parse_constant=_invalid_constant)
    except FileNotFoundError:
        raise Error(f"file not found: {path}")
    except json.JSONDecodeError as e:
        raise Error(f"invalid JSON in {path}: {e}")
    except (OSError, UnicodeDecodeError) as e:
        raise Error(f"could not read {path}: {e}")


def is_number(v):
    return type(v) in (int, float) and abs(v) <= 1e9 and math.isfinite(v)


def is_text(v):
    return isinstance(v, str) and v.strip() != ""


def sentence(s):
    """A whole sentence: a capital first letter (unless the first word has its own capitals) and a final period."""
    s = " ".join(str(s).split())
    if not s:
        return ""
    first = s.split(" ", 1)[0]
    if first.islower() and first.isalpha():  # "a glass bottle" -> "A glass bottle"; "iPhone" and "eBay" stay
        s = s[0].upper() + s[1:]
    return s if s[-1] in ".!?\"'”" else s + "."


def _warn(message):
    """A warning that is not part of the JSON output: one JSON object per line on stderr."""
    print(json.dumps({"warning": message}, ensure_ascii=False), file=sys.stderr)


# --------------------------------------------------------------------------- old names (6.x only)
# language-check: off  (the Portuguese names accepted until 7.0)
# 5.x used Portuguese names. 6.x still accepts them, translates them and warns; 7.0 removes them.

_REMOVAL = "the old name will be removed in 7.0"

OLD_COMMANDS = {"validar": "validate", "compilar": "compile", "orcamento": "budget", "exportar": "export",
                "otica": "optics", "pontuar": "score", "modelos": "models", "preferencias": "preferences",
                "cego": "blind", "resultado": "result", "recortar": "crop"}
OLD_OPTIONS = {"--retrato": "--snapshot", "--texto": "--text", "--tomadas": "--shots",
               "--custo-teste": "--test-cost", "--custo-final": "--final-cost", "--tentativas": "--attempts",
               "--reserva": "--reserve", "--tipo": "--type", "--buscar": "--search", "--importar": "--import",
               "--saida": "--out", "--modo": "--mode", "--calibrar": "--calibrate", "--arquivo": "--file",
               "--margem": "--margin", "--com": "--with", "--sem": "--without", "--chave": "--key",
               "--voto": "--vote", "--categoria": "--category", "--modelo": "--model", "--custo": "--cost",
               "--versao": "--version", "--referencia": "--reference", "--motivo": "--reason",
               "--avaliacao-x": "--evaluation-x", "--avaliacao-y": "--evaluation-y", "--avaliador": "--rater",
               "--primeiro": "--first", "--data": "--date"}
OLD_CATEGORIES = {"anuncio-produto": "product-ad", "cena-com-personagem": "character-scene",
                  "institucional": "corporate", "clipe": "music-video", "imagem": "image", "outro": "other"}
OLD_WORK_MODES = {"acompanhar": "follow", "preco": "price", "teto": "ceiling"}
OLD_CALIBRATE = {"sim": "yes", "nao": "no", "depois": "later"}
OLD_RATERS = {"cego-automatico": "blind-auto", "pessoa": "person", "nenhum": "none"}
OLD_OPTION_VALUES = {"--vote": {"empate": "tie"}, "--first": {"juntos": "together"}, "--rater": OLD_RATERS,
                     "--category": OLD_CATEGORIES, "--mode": OLD_WORK_MODES, "--calibrate": OLD_CALIBRATE}

_OLD_PROJECT = {"titulo": "title", "modelo": "model", "modo": "mode", "proporcao": "aspect_ratio",
                "resolucao": "resolution", "biblias": "bibles", "restricoes": "constraints",
                "referencias": "references", "preservar": "preserve", "alvo": "target", "eixo": "axis",
                "tomadas": "shots", "sujeito": "subject", "ambiente": "setting", "luz": "lighting",
                "estetica": "aesthetic"}
_OLD_PROJECT_MODES = {"imagem": "image"}
_OLD_BIBLE = {"tipo": "type", "descricao": "description", "fixo": "fixed", "variavel": "variable"}
_OLD_BIBLE_TYPES = {"produto": "product", "personagem": "character", "lugar": "place", "marca": "brand",
                    "objeto": "object"}
_OLD_SHOT = {"duracao": "duration", "entidades": "entities", "sujeito": "subject", "ambiente": "setting",
             "acao": "action", "microacao": "micro_action", "enquadramento": "framing", "otica": "optics",
             "luz": "lighting", "estetica": "aesthetic", "atmosfera": "atmosphere", "secundario": "secondary",
             "som": "sound", "falas": "dialogue", "inicio": "start", "fim": "end",
             "mudancas_aprovadas": "approved_changes", "cruzamento_motivado": "motivated_crossing",
             "linha_do_tempo": "timeline", "custo_teste": "test_cost", "custo_final": "final_cost",
             "tentativas": "attempts", "referencias": "references", "preservar": "preserve",
             "restricoes": "constraints", "alvo": "target"}
_OLD_DIALOGUE = {"quem": "speaker", "idioma": "language", "texto": "text"}
_OLD_TIMELINE = {"trilha": "track", "de": "from", "ate": "to"}
_OLD_EVALUATION = {"tipo": "type", "arquivo": "file", "criterios": "criteria", "falha_critica": "critical_failure"}
_OLD_EVALUATION_TYPES = {"resultado": "result"}
_OLD_CRITERIA = {"identidade": "identity", "movimento": "motion", "luz": "lighting", "materiais": "materials",
                 "continuidade": "continuity"}
_OLD_CRITERION = {"nota": "score", "evidencia": "evidence", "nao_se_aplica": "not_applicable"}
_OLD_PREFERENCES = {"modo": "mode", "calibrar": "calibrate", "atualizado_em": "updated_at"}
_OLD_SNAPSHOT = {"fonte": "source", "gerado_em": "generated_at", "modelos": "models"}
_OLD_MODEL = {"nome": "name", "fornecedor": "provider", "tipo": "type", "descricao": "description",
              "midias": "media", "modos": "modes", "parametros": "parameters", "proporcoes": "aspect_ratios",
              "resolucao": "resolution", "duracao": "duration", "audio_nas_tags": "audio_in_tags",
              "gerado_em": "generated_at"}
_OLD_MODEL_OPTION = {"parametro": "parameter", "opcoes": "options", "padrao": "default", "faixa": "range"}
_OLD_RECORD = {"formato": "format", "data": "date", "versao_skill": "skill_version", "categoria": "category",
               "modelo": "model", "tomadas": "shots", "custo_creditos": "cost_credits",
               "referencia_de_imagem": "image_reference", "voto": "vote", "avaliador": "rater",
               "motivo": "reason", "notas": "scores", "visto_primeiro": "seen_first"}
_OLD_VOTES = {"com": "with", "sem": "without", "empate": "tie"}
_OLD_SEEN_FIRST = {"com": "with", "sem": "without", "juntos": "together"}
_OLD_CONDITIONS = {"com": "with", "sem": "without"}
_OLD_SCORES = {"criterios": "criteria"}


# language-check: on
def _deprecated(old, new):
    _warn(f"deprecated: '{old}' is now '{new}'; {_REMOVAL}")


def translate_argv(argv):
    """The old subcommand, options and option values become the new ones, with one warning for each use."""
    out, command_seen, values, rest = [], False, None, False
    for tok in argv:
        if rest:
            out.append(tok)
            continue
        if tok == "--":
            rest = True
        elif values is not None:
            if tok in values:
                _deprecated(tok, values[tok])
                tok = values[tok]
            values = None
        elif tok.startswith("--"):
            name, eq, value = tok.partition("=")
            if name in OLD_OPTIONS:
                _deprecated(name, OLD_OPTIONS[name])
                name = OLD_OPTIONS[name]
            table = OLD_OPTION_VALUES.get(name)
            if table and eq and value in table:
                _deprecated(value, table[value])
                value = table[value]
            elif table and not eq:
                values = table
            tok = name + eq + value
        elif not command_seen and not tok.startswith("-"):
            command_seen = True
            if tok in OLD_COMMANDS:
                _deprecated(tok, OLD_COMMANDS[tok])
                tok = OLD_COMMANDS[tok]
        out.append(tok)
    return out


def _renamed(obj, table, where, found):
    """Copy of `obj` with the old keys of `table` renamed. The old and the new name of one field together is an
    error: there is no way to tell which one the author meant."""
    if not isinstance(obj, dict):
        return obj
    out = {}
    for k, v in obj.items():
        new = table.get(k)
        if new is None:
            out[k] = v
            continue
        if new in obj:
            raise Error(f"{where}: '{k}' is the old name of '{new}' and both are present; keep only '{new}'")
        found.add(k)
        out[new] = v
    return out


def _old_value(obj, field, table, found):
    if isinstance(obj, dict) and isinstance(obj.get(field), str) and obj[field] in table:
        found.add(obj[field])
        obj[field] = table[obj[field]]


def translate_project(p, where="project"):
    """(project with the new names, old names found). Attribute names inside start/end/fixed are the author's."""
    found = set()
    p = _renamed(p, _OLD_PROJECT, where, found)
    if not isinstance(p, dict):
        return p, found
    _old_value(p, "mode", _OLD_PROJECT_MODES, found)
    if isinstance(p.get("bibles"), dict):
        bibles = {}
        for k, b in p["bibles"].items():
            b = _renamed(b, _OLD_BIBLE, f"{where}: bible '{k}'", found)
            _old_value(b, "type", _OLD_BIBLE_TYPES, found)
            bibles[k] = b
        p["bibles"] = bibles
    if isinstance(p.get("shots"), list):
        shots = []
        for n, t in enumerate(p["shots"], 1):
            w = f"{where}: shot {n}"
            t = _renamed(t, _OLD_SHOT, w, found)
            if isinstance(t, dict):
                for field, table in (("dialogue", _OLD_DIALOGUE), ("timeline", _OLD_TIMELINE)):
                    if isinstance(t.get(field), list):
                        t[field] = [_renamed(x, table, f"{w}: {field}", found) for x in t[field]]
            shots.append(t)
        p["shots"] = shots
    return p, found


def translate_evaluation(x, where="evaluation"):
    found = set()
    x = _renamed(x, _OLD_EVALUATION, where, found)
    if not isinstance(x, dict):
        return x, found
    _old_value(x, "type", _OLD_EVALUATION_TYPES, found)
    if isinstance(x.get("criteria"), dict):
        criteria = _renamed(x["criteria"], _OLD_CRITERIA, f"{where}: criteria", found)
        x["criteria"] = {k: _renamed(c, _OLD_CRITERION, f"{where}: criterion '{k}'", found)
                         for k, c in criteria.items()}
    return x, found


def translate_preferences(d, where="preferences"):
    found = set()
    d = _renamed(d, _OLD_PREFERENCES, where, found)
    _old_value(d, "mode", OLD_WORK_MODES, found)
    _old_value(d, "calibrate", OLD_CALIBRATE, found)
    return d, found


def translate_snapshot(cat, where="snapshot"):
    found = set()
    cat = _renamed(cat, _OLD_SNAPSHOT, where, found)
    if isinstance(cat, dict) and isinstance(cat.get("models"), dict):
        models = {}
        for k, m in cat["models"].items():
            w = f"{where}: model '{k}'"
            m = _renamed(m, _OLD_MODEL, w, found)
            if isinstance(m, dict):
                for field in ("audio", "resolution", "duration"):
                    if isinstance(m.get(field), dict):
                        m[field] = _renamed(m[field], _OLD_MODEL_OPTION, f"{w}: {field}", found)
            models[k] = m
        cat["models"] = models
    return cat, found


def translate_key(k, where="key"):
    found = set()
    return _renamed(k, _OLD_CONDITIONS, where, found), found


def translate_record(d, where="record"):
    found = set()
    d = _renamed(d, _OLD_RECORD, where, found)
    if not isinstance(d, dict):
        return d, found
    _old_value(d, "category", OLD_CATEGORIES, found)
    _old_value(d, "vote", _OLD_VOTES, found)
    _old_value(d, "rater", OLD_RATERS, found)
    _old_value(d, "seen_first", _OLD_SEEN_FIRST, found)
    if isinstance(d.get("scores"), dict):
        scores = {}
        for cond, v in _renamed(d["scores"], _OLD_CONDITIONS, f"{where}: scores", found).items():
            v = _renamed(v, _OLD_SCORES, f"{where}: scores.{cond}", found)
            if isinstance(v, dict) and isinstance(v.get("criteria"), dict):
                v["criteria"] = _renamed(v["criteria"], _OLD_CRITERIA, f"{where}: scores.{cond}.criteria", found)
            scores[cond] = v
        d["scores"] = scores
    return d, found


def old_names_warning(where, found):
    return (f"{where}: read with old 5.x names ({', '.join(sorted(found))}); use the English names, "
            "the old names will be removed in 7.0")


def _translated(data, translator, where, warnings):
    """Translates on load. One warning per file: into `warnings` when the output has them, else on stderr."""
    data, found = translator(data, str(where))
    if found:
        msg = old_names_warning(where, found)
        if warnings is None:
            _warn(msg)
        else:
            warnings.append(msg)
    return data


def load_project(path, warnings=None):
    return _translated(read_json(path), translate_project, path, warnings)


def load_evaluation(path, warnings=None):
    return _translated(read_json(path), translate_evaluation, path, warnings)


def load_key(path, warnings=None):
    return _translated(read_json(path), translate_key, path, warnings)


# --------------------------------------------------------------------------- camera

_STATIC = re.compile(
    r"\b(static|locked[- ]?off|stationary|fixed|tripod|still)\s+(camera|shot|frame|framing)\b"
    r"|\b(locked[- ]?off|static shot|fixed camera|camera (?:is |stays |remains )?(?:static|still|fixed|locked))\b"
    r"|^\s*(static|locked[- ]?off|fixed)\s*$",
    re.I,
)
_MOVES = {
    "orbit": r"orbit(?:s|ing)?|arc(?:s|ing)?|360",
    "dolly": r"dolly(?:ing)?|push(?:es|ing)?[- ]in|pull(?:s|ing)?[- ](?:back|out)",
    "tracking": r"track(?:s|ing)?|follow(?:s|ing)? (?:the|her|him|them)",
    "pan": r"pan(?:s|ning)?|whip[- ]pan",
    "tilt": r"tilt(?:s|ing)?",
    "crane": r"crane(?:s)?|jib(?:s)?|pedestal",
    "truck": r"truck(?:s|ing)?",
    "zoom": r"zoom(?:s|ing)?|crash[- ]zoom",
    "handheld": r"handheld|hand-held|shaky",
    "aerial": r"fpv|drone|aerial|fly[- ]?(?:through|over|by)",
}
_MOVE_RE = {k: re.compile(r"\b(?:" + v + r")\b", re.I) for k, v in _MOVES.items()}
_NEGATION = re.compile(r"\b(no|not|without|never|avoid|zero|nor)\b|\bdon'?t\b", re.I)
_PHASE = re.compile(r"\bthen\b|\bafter that\b|\bfollowed by\b|\bfinally\b|\bbefore\b|->|→|;", re.I)
_SIMULTANEOUS = re.compile(r"\bwhile\b|\bas it\b|\bat the same time\b|\bsimultaneously\b|\band\b", re.I)


def _clause_moves(c):
    """Movements stated in a clause; what comes after a negation does not count."""
    m = _NEGATION.search(c)
    stated = c[: m.start()] if m else c
    return [k for k, r in _MOVE_RE.items() if r.search(stated)]


def check_camera(txt):
    """Returns (warnings, movements). Never refuses: a camera conflict is a warning with the phrase that caused it."""
    warnings, all_moves = [], []
    if not is_text(txt):
        return warnings, all_moves
    phases = [f for f in _PHASE.split(txt) if f.strip()]
    for phase in phases:
        clauses = [c for c in re.split(r",|\bbut\b|\.", phase) if c.strip()]
        static = any(_STATIC.search(c) for c in clauses)
        moves = []
        for c in clauses:
            moves += _clause_moves(c)
        moves = list(dict.fromkeys(moves))
        if static and moves:
            warnings.append(f'camera static and moving in the same phase: "{phase.strip()}" '
                            f"({', '.join(moves)}); split it into phases (\"static, then ...\") or pick one")
        if len([m for m in moves if m != "handheld"]) > 1 and (_SIMULTANEOUS.search(phase) or len(phases) == 1):
            warnings.append(f'more than one movement at the same time: "{phase.strip()}" ({", ".join(moves)}); '
                            "rule: one main movement per shot")
        all_moves += moves
    return warnings, list(dict.fromkeys(all_moves))


# --------------------------------------------------------------------------- models

def load_models(path=None, warnings=None):
    """The given snapshot (must exist) or the one shipped with the skill (if missing, an empty catalog)."""
    if path:
        cat = read_json(path)
    elif MODELS.exists():
        cat = read_json(MODELS)
    else:
        return {"generated_at": None, "models": {}}
    cat = _translated(cat, translate_snapshot, path or MODELS, warnings)
    if not isinstance(cat, dict) or not isinstance(cat.get("models"), dict):
        raise Error(f"{path or MODELS} is not a models snapshot (the 'models' object is missing)")
    return cat


def _normalize_model(m):
    ps = {p.get("name"): p for p in m.get("parameters") or [] if isinstance(p, dict)}
    dur = ps.get("duration") or {}
    duration = None
    if dur.get("options"):
        duration = {"options": dur["options"], "default": dur.get("default")}
    elif dur.get("min") is not None or dur.get("max") is not None:
        duration = {"min": dur.get("min"), "max": dur.get("max"), "default": dur.get("default")}
    elif m.get("duration_range"):
        duration = {"range": m["duration_range"]}
    audio = None
    for name in ("generate_audio", "sound"):
        if name in ps:
            audio = {"parameter": name, "default": ps[name].get("default"), "options": ps[name].get("options")}
            break
    res = ps.get("resolution") or ps.get("quality") or {}
    roles = sorted({r for md in m.get("medias") or [] if isinstance(md, dict)
                    for r in (md.get("roles") or []) if isinstance(r, str)})
    return {
        "id": m.get("id"),
        "name": m.get("name"),
        "provider": m.get("provider_name"),
        "type": m.get("output_type"),
        "description": m.get("description"),
        "aspect_ratios": m.get("aspect_ratios") or [],
        "duration": duration,
        "resolution": {"parameter": "resolution" if "resolution" in ps else "quality",
                       "options": res.get("options"), "default": res.get("default")} if res else None,
        "audio": audio,
        "audio_in_tags": any(t in ("audio", "sound") for t in m.get("tags") or []),
        "modes": (ps.get("mode") or {}).get("options"),
        "media": roles,
        "parameters": sorted(k for k in ps if k),
        "tags": m.get("tags") or [],
        # the connector's own shortlist: the default model of the type and the models for specific tasks
        **({"purpose": m["purpose"]} if is_text(m.get("purpose")) else {}),
    }


def _duration_limits(d):
    """Reads direct limits or the range returned by some models of the catalog."""
    rng = d.get("range") if isinstance(d.get("range"), dict) else {}
    minimum = d.get("min") if d.get("min") is not None else rng.get("min")
    maximum = d.get("max") if d.get("max") is not None else rng.get("max")
    return minimum, maximum


def import_models(files, out, base=None):
    """Builds a new snapshot from the models_explore lists and writes it to `out`.

    Starts from the `base` snapshot (or the one shipped with the skill). Takes two models_explore formats:
    - `list` (a list of models): for each type present (video, image...), what is not in the list leaves the
      snapshot, because the connector's list is the truth for that type. All pages of a type go in the same command.
    - `get` (a single model): it is added or updated, without removing any other. This is how to validate the
      project against the live limits of the chosen model.
    """
    if not out:
        raise Error("use --out <file>: the new snapshot goes to a given path, never into the skill folder "
                    "unless asked")
    new, from_list = {}, {}
    for f in files:
        raw = read_json(f)
        single = isinstance(raw, dict) and is_text(raw.get("id")) and "items" not in raw
        items = [raw] if single else (raw.get("items") if isinstance(raw, dict) else raw)
        if not isinstance(items, list) or not items or not all(isinstance(m, dict) for m in items):
            raise Error(f"{f}: not a models_explore response (list with 'items', or get of one model)")
        for m in items:
            n = _normalize_model(m)
            if is_text(n["id"]):
                new[n["id"]] = n
                if not single:
                    from_list[n["id"]] = n
    if not new:
        raise Error("no model with an id in the imported lists")
    current = load_models(base)
    previous_date = current.get("generated_at")
    models = {}
    for k, m in current["models"].items():
        models[k] = dict(m) if isinstance(m, dict) else m
        if isinstance(models[k], dict) and previous_date and not models[k].get("generated_at"):
            models[k]["generated_at"] = previous_date
    imported_types = {n["type"] for n in from_list.values()}
    removed = sorted(k for k, m in models.items() if isinstance(m, dict) and m.get("type") in imported_types
                     and k not in new)
    for k in removed:
        del models[k]
    today = _dt.date.today().isoformat()
    added = sorted(k for k in new if k not in models)
    for k, n in new.items():
        n["generated_at"] = today
        # the day a model first entered this snapshot: the day's price table quotes it for its first 30 days
        n["added_at"] = today if k in added else (models.get(k) or {}).get("added_at")
        if n["added_at"] is None:
            del n["added_at"]
    models.update(new)
    dates = [m.get("generated_at") for m in models.values() if isinstance(m, dict) and m.get("generated_at")]
    snapshot = {"generated_at": min(dates) if dates else today, "models": models,
                "source": "Higgsfield connector, models_explore list/get (imported by hfd.py models --import)"}
    # what models_explore does not state stays as the dated record it was; the import says what left the catalog
    record_note = None
    if isinstance(current.get("capabilities"), dict):
        snapshot["capabilities"] = current["capabilities"]
        rec = current["capabilities"].get("elements")
        if isinstance(rec, dict) and isinstance(rec.get("models"), dict):
            gone = sorted(k for k in rec["models"] if k not in models)
            record_note = (f"the Elements record of {rec.get('read_at')} is kept (models_explore does not state "
                           "Elements); " + (f"{len(gone)} of its models are no longer in the catalog: "
                                            f"{', '.join(gone)}; read the connector's elements tools again"
                                            if gone else "all of its models are still in the catalog"))
    dest = Path(out)
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    except OSError as e:
        raise Error(f"could not write {dest}: {e}")
    types = {}
    for n in new.values():
        types[n["type"]] = types.get(n["type"], 0) + 1
    summary = (f"{len(added)} new model(s), {len(removed)} gone" if added or removed else
               "no model appeared or disappeared since the previous snapshot")
    return {"out": str(dest), "imported": len(new), "by_type": types, "added": added, "removed": removed,
            "summary": summary, **({"elements_record": record_note} if record_note else {}),
            "total_in_snapshot": len(models), "generated_at": snapshot["generated_at"]}


def with_capabilities(m, catalog):
    """A copy of the model's entry with what it can take as an identity, and where each answer comes from.

    - `soul`: the catalog itself says it, by a `soul_id` parameter.
    - `elements`: models_explore does not say it; the snapshot keeps a dated record (`capabilities.elements`) read
      from the connector's tool description. Without that record the answer is None: unknown, never a guess.
    """
    if not isinstance(m, dict):
        return m
    m = dict(m)
    date = m.get("generated_at") or catalog.get("generated_at")
    sources = {"soul": f"the catalog: {'a' if 'soul_id' in (m.get('parameters') or []) else 'no'} soul_id parameter "
                       f"(snapshot of {date})"}
    m["soul"] = "soul_id" in (m.get("parameters") or [])
    rec = (catalog.get("capabilities") or {}).get("elements")
    if "elements" in m:   # stated by the catalog itself one day: it wins over the record
        sources["elements"] = f"the catalog (snapshot of {date})"
    elif isinstance(rec, dict) and isinstance(rec.get("models"), dict):
        m["elements"] = m.get("id") in rec["models"]
        sources["elements"] = f"{rec.get('source')}, read {rec.get('read_at')}"
    else:
        m["elements"] = None
        sources["elements"] = "unknown: this snapshot has no Elements record; check elements_search live"
    if m["elements"] and isinstance(rec, dict):
        m["elements_need_start_image"] = m.get("id") in (rec.get("start_image_required") or [])
        m["elements_refused_output_formats"] = list(rec.get("output_formats_without_references") or [])
    m["capabilities_source"] = sources
    return m


def check_model(p, catalog):
    """Errors and warnings of the project against the catalog snapshot."""
    errors, warnings = [], []
    mid = p.get("model")
    date = catalog.get("generated_at")
    if not is_text(mid):
        warnings.append("no 'model': pick one in the live catalog (models_explore) before estimating the cost")
        return errors, warnings, None
    m = with_capabilities(catalog.get("models", {}).get(mid), catalog)
    if not m:
        warnings.append(f"model '{mid}' is not in the snapshot of {date}; check the id live (models_explore get). "
                        "Until it is imported, only model, duration and aspect ratio are sent: no resolution, no "
                        "audio, no mode")
        return errors, warnings, None
    date = m.get("generated_at") or date
    if p.get("mode") == "image" and m["type"] != "image":
        errors.append(f"image mode with a {m['type']} model ({mid})")
    if p.get("mode") in ("t2v", "i2v", "edit", "extend") and m["type"] != "video":
        errors.append(f"{p.get('mode')} mode with a {m['type']} model ({mid})")
    ratio = p.get("aspect_ratio")
    if ratio and m["aspect_ratios"] and ratio not in m["aspect_ratios"]:
        errors.append(f"aspect ratio {ratio} not accepted by {mid} (accepts: {', '.join(m['aspect_ratios'])})")
    res = p.get("resolution")
    if res and m.get("resolution") and m["resolution"].get("options") and res not in m["resolution"]["options"]:
        errors.append(f"resolution {res} not accepted by {mid} "
                      f"(accepts: {', '.join(map(str, m['resolution']['options']))})")
    if res and not m.get("resolution"):
        warnings.append(f"{mid} has no resolution parameter in the snapshot, so resolution {res} is not sent; its "
                        f"quality may be another parameter ({', '.join(m.get('parameters') or []) or 'none listed'}): "
                        "check models_explore get")
    if p.get("mode") == "i2v" and m["media"] and not ({"start_image", "image", "image_references"} & set(m["media"])):
        errors.append(f"{mid} does not take a start image; i2v needs another model")
    if p.get("mode") in ("edit", "extend") and not _mode_name(p["mode"], m):
        errors.append(f"{mid} has no {p['mode']} mode in the snapshot (modes: "
                      f"{', '.join(m.get('modes') or []) or 'none listed'}); {p['mode']} needs another model")
    d = m.get("duration") or {}
    minimum, maximum = _duration_limits(d)
    for t in p.get("shots") or []:
        if not isinstance(t, dict) or not is_number(t.get("duration")):
            continue
        dur = t["duration"]
        if d.get("options") and dur not in d["options"]:
            errors.append(f"{t.get('id')}: {dur} s is not an option of {mid} (options: {d['options']})")
        if maximum is not None and dur > maximum:
            errors.append(f"{t.get('id')}: {dur} s is above the maximum of {mid} ({maximum} s)")
        if minimum is not None and minimum > 0 and dur < minimum:
            errors.append(f"{t.get('id')}: {dur} s is below the minimum of {mid} ({minimum} s)")
        if _wants_audio(t) and not (m.get("audio") or m.get("audio_in_tags")):
            warnings.append(f"{t.get('id')}: {mid} shows no native audio in the snapshot; sound goes to "
                            "post-production")
    if is_text(p.get("output_format")) and "output_format" not in (m.get("parameters") or []):
        warnings.append(f"{mid} has no output_format parameter in the snapshot, so output_format "
                        f"{p['output_format']} is not sent")
    if len(p.get("shots") or []) > 1 and "multi_shots" not in m.get("parameters", []):
        warnings.append(f"{mid} has no multi-shot in the snapshot: each shot is a separate generation")
    if date:
        age = (_dt.date.today() - _dt.date.fromisoformat(date)).days
        if age > 30:
            warnings.append(f"models snapshot is {age} days old; update it (references/models.md)")
    return errors, warnings, m


# --------------------------------------------------------------------------- validation

def _entities(t):
    e = t.get("entities") or []
    return e if isinstance(e, list) else []


def _list_of(v, kind):
    return isinstance(v, list) and all(isinstance(x, kind) for x in v)


def _point(v):
    return isinstance(v, list) and len(v) == 2 and all(is_number(x) for x in v)


# The identity a bible can hold besides its text (issue #115): an Element of the Higgsfield connector (its id is a UUID),
# a trained Soul character, and the image job of the approved character sheet. Offline these are checked for their
# form only; whether the connector has them, completed, is checked live (elements_search, show_characters).
_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_REF_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
IDENTITY_FIELDS = {"element_id": (_UUID, "the Element's id, a UUID like 3f2b7c1e-8d4a-4f6b-9c2e-1a5d7e9f0b3c"),
                   "soul_id": (_REF_ID, "the Soul character's id: letters, digits, '.', '_', ':' or '-', at most 128"),
                   "sheet": (_REF_ID, "the image job id of the approved character sheet: letters, digits, '.', '_', "
                                      "':' or '-', at most 128")}


def shape(p):
    """Type errors. The rest of the validation assumes these formats; if any fails, it stops here."""
    errors = []
    bibles = p.get("bibles")
    if bibles is not None:
        if not isinstance(bibles, dict):
            errors.append("'bibles' must be an object {id: entry}")
        else:
            for k, b in bibles.items():
                if not isinstance(b, dict):
                    errors.append(f"bible entry '{k}' must be an object")
                else:
                    if b.get("fixed") is not None and not isinstance(b["fixed"], dict):
                        errors.append(f"bible entry '{k}': 'fixed' must be an object {{attribute: value}}")
                    for field, (pattern, what) in IDENTITY_FIELDS.items():
                        v = b.get(field)
                        if v is not None and not (isinstance(v, str) and pattern.match(v)):
                            errors.append(f"bible entry '{k}': '{field}' must be {what} (got {v!r})")
    if p.get("output_format") is not None and not is_text(p["output_format"]):
        errors.append("'output_format' must be a text, like png or svg")
    for field in ("constraints", "preserve"):
        if p.get(field) is not None and not _list_of(p[field], str):
            errors.append(f"'{field}' must be a list of strings")
    if p.get("axis") is not None and not (isinstance(p["axis"], list) and len(p["axis"]) == 2
                                          and all(_point(x) for x in p["axis"])):
        errors.append("'axis' must be [[x1, y1], [x2, y2]] with numbers")
    for n, t in enumerate(p["shots"], 1):
        if not isinstance(t, dict):
            errors.append(f"shot {n}: must be an object")
            continue
        tid = t.get("id") if is_text(t.get("id")) else f"shot {n}"
        for field in ("entities", "approved_changes", "constraints", "preserve"):
            if t.get(field) is not None and not _list_of(t[field], str):
                errors.append(f"{tid}: '{field}' must be a list of strings")
        for field in ("dialogue", "timeline"):
            if t.get(field) is not None and not _list_of(t[field], dict):
                errors.append(f"{tid}: '{field}' must be a list of objects")
        for field in ("start", "end"):
            v = t.get(field)
            if v is not None and not (isinstance(v, dict) and all(isinstance(a, dict) for a in v.values())):
                errors.append(f"{tid}: '{field}' must be an object {{entity: {{attribute: value}}}}")
        if t.get("camera_xy") is not None and not _point(t["camera_xy"]):
            errors.append(f"{tid}: 'camera_xy' must be [x, y] with numbers")
    return errors


def continuity(p):
    errors, warnings = [], []
    bibles = p.get("bibles") or {}
    last = {}  # entity -> (shot, state)
    shots = [t for t in p.get("shots") or [] if isinstance(t, dict)]
    for i, t in enumerate(shots):
        tid = t.get("id")
        for ent in _entities(t) + list((t.get("start") or {}).keys()) + list((t.get("end") or {}).keys()):
            if ent not in bibles:
                errors.append(f"{tid}: entity '{ent}' has no entry in 'bibles'")
        for phase in ("start", "end"):
            for ent, attrs in (t.get(phase) or {}).items():
                fixed = (bibles.get(ent) or {}).get("fixed") or {}
                for k, v in (attrs or {}).items():
                    if k in fixed and fixed[k] != v:
                        errors.append(f"{tid} {phase}: {ent}.{k} = {v!r}, but the bible fixes {fixed[k]!r}")
        approved = set(t.get("approved_changes") or [])
        for ent, attrs in (t.get("start") or {}).items():
            if ent in last:
                who, before = last[ent]
                for k, v in (attrs or {}).items():
                    if k in before and before[k] != v and f"{ent}.{k}" not in approved:
                        errors.append(f"{tid}: {ent}.{k} starts {v!r}, but ended {before[k]!r} in {who} "
                                      f"(if it is on purpose, put \"{ent}.{k}\" in approved_changes)")
        for ent, attrs in (t.get("start") or {}).items():
            base = dict(last.get(ent, (None, {}))[1])
            base.update(attrs or {})
            last[ent] = (tid, base)
        if t.get("end"):
            for ent, attrs in t["end"].items():
                base = dict(last.get(ent, (None, {}))[1])
                base.update(attrs or {})
                last[ent] = (tid, base)
        elif t.get("start") and i + 1 < len(shots):
            warnings.append(f"{tid}: no 'end'; the next shot will be checked against this one's 'start'")
    return errors, warnings


def axis(p):
    """180° rule: warns when the camera changes sides of the axis without a stated reason."""
    warnings = []
    ax = p.get("axis")
    if not ax:
        return warnings
    (x1, y1), (x2, y2) = ax  # format already checked in shape()
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return ["'axis' is degenerate (two equal points)"]
    side = None
    for t in p.get("shots") or []:
        xy = t.get("camera_xy") if isinstance(t, dict) else None
        if not xy:
            continue
        x, y = xy
        cross = dx * (y - y1) - dy * (x - x1)
        s = (cross > 0) - (cross < 0)
        if s and side and s != side and not t.get("motivated_crossing"):
            warnings.append(f"{t.get('id')}: camera crossed the axis of action (180° rule); "
                            "set motivated_crossing if it is intentional")
        if s:
            side = s
    return warnings


def validate(p, catalog=None):
    catalog = catalog if catalog is not None else load_models()
    errors, warnings = [], []
    if not isinstance(p, dict):
        return {"errors": ["the project must be a JSON object"], "warnings": []}
    mode = p.get("mode", "t2v")
    if mode not in MODES:
        errors.append(f"mode '{mode}' is invalid (use {', '.join(MODES)})")
    shots = p.get("shots")
    if not isinstance(shots, list) or not shots:
        return {"errors": errors + ["'shots' is required: a non-empty list of shots"], "warnings": warnings}
    shape_errors = shape(p)
    if shape_errors:
        return {"errors": errors + shape_errors, "warnings": warnings}
    model = with_capabilities(catalog.get("models", {}).get(p.get("model")), catalog) if is_text(p.get("model")) \
        else None
    ids = set()
    for t in shots:
        tid = t.get("id")
        if not is_text(tid) or tid in ids:
            errors.append(f"shot without an id or with a repeated id: {tid!r}")
        else:
            ids.add(tid)
        subject = is_text(t.get("subject")) or is_text(p.get("subject")) or _entity_descriptions(p, t, model) or \
            (mode == "i2v" and _entities(t))
        if not subject:
            errors.append(f"{tid}: missing subject ('subject' field, or 'entities' whose bible entry has a "
                          "'description')")
        if mode == "edit" and not (is_text(t.get("target")) or is_text(p.get("target"))):
            errors.append(f"{tid}: edit mode needs a 'target': what changes in the clip")
        if mode != "image":
            if not is_number(t.get("duration")) or t["duration"] <= 0:
                errors.append(f"{tid}: 'duration' in seconds is required")
            if not is_text(t.get("action")):
                errors.append(f"{tid}: missing 'action' (one dominant action)")
        else:
            for k in ("duration", "camera", "sound", "dialogue", "timeline"):
                if t.get(k):
                    warnings.append(f"{tid}: '{k}' does not apply to a still image; it will be ignored")
            for k in ("action", "micro_action", "secondary", "final"):
                if is_text(t.get(k)):
                    warnings.append(f"{tid}: '{k}' is not used for a still image; write what the image shows in "
                                    "'subject' or 'setting'")
        cw, _ = check_camera(t.get("camera", ""))
        warnings += [f"{tid}: {w}" for w in cw]
        dialogue = t.get("dialogue") or []
        words = sum(len(str(d.get("text", "")).split()) for d in dialogue if isinstance(d, dict))
        if dialogue and is_number(t.get("duration")) and words > WORDS_PER_SECOND * t["duration"]:
            warnings.append(f"{tid}: {words} words of dialogue do not fit in {t['duration']} s "
                            f"(~{int(WORDS_PER_SECOND * t['duration'])} at most); shorten it or lengthen the shot")
        for d in dialogue:
            if not is_text(d.get("speaker")):
                errors.append(f"{tid}: every dialogue line needs a 'speaker' (the character's label)")
        tracks = {}
        for ev in t.get("timeline") or []:
            a, b, tr = ev.get("from"), ev.get("to"), ev.get("track")
            if not is_text(tr) or not is_number(a) or not is_number(b) or not (0 <= a < b) or \
                    (is_number(t.get("duration")) and b > t["duration"]):
                errors.append(f"{tid}: invalid timeline event: {ev}")
                continue
            for c, z in tracks.get(tr, []):
                if a < z and c < b:
                    errors.append(f"{tid}: overlapping events on track '{tr}' ({c}-{z} and {a}-{b})")
            tracks.setdefault(tr, []).append((a, b))
        if mode in ("i2v", "edit", "extend") and not (t.get("references") or p.get("references")):
            warnings.append(f"{tid}: {mode} mode needs a reference (image/video) before generating")
    e, w = continuity(p)
    errors += e
    warnings += w
    warnings += axis(p)
    e, w, _ = check_model(p, catalog)
    errors += e
    warnings += w
    e, w = check_identities(p, model, catalog)
    errors += e
    warnings += w
    # the connector's identities are checked for their form here, never for being there: say so once a bible
    for k, b in (p.get("bibles") or {}).items():
        held = [f"{f} {b[f]}" for f in IDENTITY_FIELDS if is_text(b.get(f))]
        if held:
            warnings.append(f"bible '{k}': {', '.join(held)} not verified offline; check live before generating "
                            "(elements_search: only an Element with status 'completed' can be used; show_characters "
                            "for a Soul)")
    return {"errors": errors, "warnings": warnings}


def check_identities(p, model, catalog):
    """What the connector would refuse or ignore of an Element or a Soul on this model, found before any credit."""
    errors, warnings = [], []
    bibles = p.get("bibles") or {}
    for k, b in bibles.items():
        if is_text(b.get("element_id")) and not is_text(b.get("description")):
            warnings.append(f"bible '{k}' has an element_id and no 'description': a model without Elements gets "
                            "nothing for it; write the description too")
    if not model:
        return errors, warnings
    mid, models = model["id"], catalog.get("models", {})
    used = [e for t in p.get("shots") or [] for e in _entities(t)]
    with_element = [k for k in dict.fromkeys(used) if is_text((bibles.get(k) or {}).get("element_id"))]
    with_soul = [k for k in dict.fromkeys(used) if is_text((bibles.get(k) or {}).get("soul_id"))]
    rec = (catalog.get("capabilities") or {}).get("elements") or {}
    taking = sorted(k for k in rec.get("models") or {} if k in models)
    if with_element and model.get("elements") is False:
        warnings.append(f"{mid} takes no Elements (record of {rec.get('read_at')}, from the connector's tool "
                        f"description), so {', '.join(with_element)} get their description instead of the Element; "
                        f"for the Element pick one of: {', '.join(taking)}")
    elif with_element and model.get("elements") is None:
        warnings.append(f"the snapshot does not say whether {mid} takes Elements; {', '.join(with_element)} get their "
                        "description. Check elements_search live")
    if with_element and model.get("elements"):
        if model.get("elements_need_start_image") and p.get("mode", "t2v") != "i2v":
            others = [k for k in taking if k != mid]
            errors.append(f"{mid} ignores an Element without a start frame ({', '.join(with_element)}): use mode "
                          f"'i2v' with a start_image reference, or another model that takes Elements "
                          f"({', '.join(others)})")
        fmt = p.get("output_format")
        if is_text(fmt) and fmt.strip().lower() in model.get("elements_refused_output_formats", []):
            errors.append(f"output_format {fmt} takes no references, so {mid} would drop the Element of "
                          f"{', '.join(with_element)}: choose another format (png) or leave the Element out of "
                          "this image")
    souls = sorted(k for k, m in models.items() if isinstance(m, dict) and "soul_id" in (m.get("parameters") or []))
    for k in with_soul:
        carried = model.get("elements") and k in with_element
        if not model.get("soul") and not carried:
            errors.append(f"bible '{k}': {mid} takes no Soul (no soul_id parameter in the snapshot), so its soul_id "
                          f"would be lost: use {' or '.join(souls) or 'a model with a soul_id parameter'} for its "
                          "shots, or give it an element_id on a model that takes Elements")
    if model.get("soul"):
        for t in p.get("shots") or []:
            two = [e for e in dict.fromkeys(_entities(t)) if is_text((bibles.get(e) or {}).get("soul_id"))]
            if len(two) > 1:
                errors.append(f"{t.get('id')}: {', '.join(two)} each carry a soul_id, and a generation takes one "
                              "Soul: give the others an element_id (Elements) or put each in its own shot")
    return errors, warnings


# --------------------------------------------------------------------------- compilation

def _entity_descriptions(p, t, model=None):
    """What opens the prompt for each entity of the shot: its bible's description, word for word. When the model takes
    Elements (the snapshot's `elements` capability) and the bible has an `element_id`, the Element instead, as
    <<<element_id>>>, followed by the bible's fixed attributes, which the Element's image may not show."""
    bibles = p.get("bibles") or {}
    out = []
    for ent in _entities(t):
        b = bibles.get(ent) or {}
        if model and model.get("elements") is True and is_text(b.get("element_id")):
            fixed = b.get("fixed") or {}
            details = "; ".join(f"{k}: {v}" for k, v in fixed.items() if is_text(str(v)))
            out.append(f"<<<{b['element_id']}>>>" + (f" ({details})" if details else ""))
        elif is_text(b.get("description")):
            out.append(b["description"])
    return out


def _soul_ids(p, t):
    """The Soul characters of the shot's entities, in their order."""
    bibles = p.get("bibles") or {}
    return [b["soul_id"] for b in ((bibles.get(e) or {}) for e in _entities(t)) if is_text(b.get("soul_id"))]


MODE_NAMES = {"i2v": ("omni_reference", "image-to-video", "i2v"), "edit": ("video_edit", "video-edit", "edit"),
              "extend": ("video_extension", "extend")}


def _mode_name(mode, model):
    """The model's own name for a mode (it changes from model to model); the first one that exists wins."""
    return next((n for n in MODE_NAMES[mode] if n in (model.get("modes") or [])), None)


def _wants_audio(t):
    """Sound or a dialogue line with real text: a blank field turns no audio on."""
    return is_text(t.get("sound")) or any(isinstance(d, dict) and is_text(d.get("text"))
                                          for d in (t.get("dialogue") or []))


def compile_shot(p, t, model=None):
    mode = p.get("mode", "t2v")
    parts = []
    if mode == "i2v":
        keep = list(dict.fromkeys((p.get("preserve") or []) + (t.get("preserve") or [])))
        parts.append("The reference image is the opening frame" +
                     (f"; preserve {', '.join(keep)}" if keep else "") + ".")
    elif mode == "edit":
        parts.append(f"Change only {t.get('target') or p.get('target') or 'the specified target'}; "
                     "preserve everything else exactly as it is.")
    elif mode == "extend":
        parts.append("Continue seamlessly from the final frame of the previous clip.")
    if mode == "i2v":
        # in image to video the image already brings subject and scene: the text focuses on motion and camera. An
        # Element still goes in, because it is how a model such as Kling 3.0 holds the identity past the first frame
        scene_fields = [d for d in _entity_descriptions(p, t, model) if d.startswith("<<<")]
    else:
        described = _entity_descriptions(p, t, model)
        scene_fields = described + [t.get("subject") or ("" if described else p.get("subject", "")),
                                    t.get("setting") or p.get("setting", "")]
    temporal = ["action", "micro_action"] if mode != "image" else []
    order = scene_fields + [t.get(k, "") for k in temporal] + [t.get("framing", "")]
    if mode != "image":
        order.append(t.get("camera", ""))
    order += [t.get("optics", ""), t.get("lighting", "") or p.get("lighting", ""),
              t.get("aesthetic", "") or p.get("aesthetic", ""), t.get("atmosphere", "")]
    if mode != "image":
        order += [t.get("secondary", ""), t.get("final", "")]
    parts += [sentence(x) for x in order if is_text(x)]
    parts += [sentence(x) for x in (p.get("constraints") or []) + (t.get("constraints") or []) if is_text(x)]
    audio = []
    if mode != "image":
        if is_text(t.get("sound")):
            audio.append(sentence(t["sound"]))
        for d in t.get("dialogue") or []:
            if isinstance(d, dict) and is_text(d.get("text")):
                language = f" in {d['language']}" if is_text(d.get("language")) else ""
                audio.append(f'{d.get("speaker", "A character")} says{language}: "{d["text"].strip()}"')
    prompt = " ".join(parts)
    if audio:
        prompt += "\n\nAudio: " + " ".join(audio)
    params = {}
    if model:
        params["model"] = model["id"]
        if mode != "image" and is_number(t.get("duration")):
            params["duration"] = t["duration"]
        if p.get("aspect_ratio"):
            params["aspect_ratio"] = p["aspect_ratio"]
        if p.get("resolution") and model.get("resolution"):
            params[model["resolution"]["parameter"]] = p["resolution"]
        wants_audio = _wants_audio(t)
        if model.get("audio") and mode != "image":
            a = model["audio"]
            params[a["parameter"]] = (("on" if wants_audio else "off") if a.get("options") == ["on", "off"]
                                      else wants_audio)
        if mode in ("i2v", "edit", "extend") and _mode_name(mode, model):
            params["mode"] = _mode_name(mode, model)
        if is_text(p.get("output_format")) and "output_format" in (model.get("parameters") or []):
            params["output_format"] = p["output_format"]
        souls = _soul_ids(p, t)
        if model.get("soul") is True and len(souls) == 1:   # one Soul a generation: two are an error of validate
            params["soul_id"] = souls[0]
    elif p.get("model"):
        params = {"model": p["model"], "aspect_ratio": p.get("aspect_ratio")}
        if mode != "image":
            params["duration"] = t.get("duration")
    return {"id": t.get("id"), "prompt": prompt, "parameters": {k: v for k, v in params.items() if v is not None},
            "references": t.get("references") or p.get("references") or []}


def compile_project(p, catalog=None):
    catalog = catalog if catalog is not None else load_models()
    report = validate(p, catalog)
    if report["errors"]:
        return report
    _, _, model = check_model(p, catalog)
    model_date = (model or {}).get("generated_at") or catalog.get("generated_at")
    return {**report, "model": p.get("model"), "models_snapshot": model_date,
            "shots": [compile_shot(p, t, model) for t in p["shots"]]}


# --------------------------------------------------------------------------- budget, optics, score

def budget(shots, reserve=20.0, attempts=None):
    """Total in credits. `attempts` (from the command line) applies to the shots that do not bring their own."""
    if not is_number(reserve) or reserve < 0:
        raise Error("invalid reserve")
    if not isinstance(shots, list) or not shots or not all(isinstance(t, dict) for t in shots):
        raise Error("'shots' must be a non-empty list of objects")
    default = attempts if attempts is not None else 2
    lines, warnings, base = [], [], 0.0
    for t in shots:
        tc, fc = t.get("test_cost"), t.get("final_cost")
        n = t.get("attempts", default)
        if not is_number(tc) or not is_number(fc) or tc < 0 or fc < 0:
            raise Error(f"{t.get('id')}: no test_cost/final_cost. Run the connector's estimate "
                        "(estimate_video_cost / estimate_image_cost) and fill them in; do not invent a price")
        if type(n) is not int or not 0 <= n <= 10**9:
            raise Error(f"{t.get('id')}: attempts must be an integer between 0 and 1000000000")
        if attempts is not None and "attempts" in t and n != attempts:
            warnings.append(f"{t.get('id')}: the shot's own attempts={n} applies, not --attempts {attempts}")
        sub = round(n * tc + fc, 2)
        lines.append({"id": t.get("id"), "attempts": n, "test_cost": tc, "final_cost": fc, "subtotal": sub})
        base += sub
    base = round(base, 2)
    kept = round(base * reserve / 100, 2)
    return {"shots": lines, "base": base, "reserve_pct": reserve, "reserve": kept,
            "total": round(base + kept, 2), "warnings": warnings,
            "reminder": "the cost is the connector's estimate; generate only after the operator's ok with this total"}


ROUTE_KINDS = {"native": "generated at the delivery resolution",
               "local_ai": "generated low, enlarged here by the AI upscaler (hfd.py upscale)",
               "local_lanczos": "generated low, enlarged here by Lanczos (hfd.py upscale --backend lanczos)",
               "paid_upscale": "generated low, enlarged by Higgsfield's own upscaler (credits)"}


def routes_budget(d):
    """The routes to the delivery resolution side by side (#62): the credits of each, from the connector's quotes, and
    the local time of each, apart. A missing quote is named, never guessed; a local route's time comes only from a
    measurement on this machine (the seconds_per_frame of an hfd.py upscale report)."""
    if not isinstance(d, dict) or not isinstance(d.get("routes"), list) or not d["routes"]:
        raise Error("the routes file needs 'shots' and a non-empty 'routes' list (references/workflow.md §8)")
    shots = d.get("shots")
    if not isinstance(shots, list) or not shots or not all(isinstance(t, dict) and is_text(t.get("id"))
                                                           for t in shots):
        raise Error("'shots' must be a non-empty list of objects with an 'id'")
    reserve = d.get("reserve", 20)
    fps, spf = d.get("fps"), d.get("local_seconds_per_frame")
    out, native, missing = [], None, {}   # each distinct estimate to ask for -> the route/shot pairs it fills
    for r in d["routes"]:
        if not isinstance(r, dict) or r.get("kind") not in ROUTE_KINDS or not is_text(r.get("name")):
            raise Error(f"every route needs a 'name' and a 'kind' ({', '.join(ROUTE_KINDS)})")
        quotes, up = r.get("quotes") or {}, r.get("upscale_quotes") or {}
        lines = []
        for t in shots:
            q = quotes.get(t["id"]) if isinstance(quotes, dict) else None
            if not isinstance(q, dict) or not is_number(q.get("test_cost")) or not is_number(q.get("final_cost")):
                missing.setdefault(f"{r.get('model') or 'the model'} at {r.get('resolution') or 'the route resolution'}"
                                   f", {t.get('duration', '?')} s (test_cost and final_cost)", []).append(
                    f"{r['name']}/{t['id']}")
                continue
            lines.append({"id": t["id"], "test_cost": q["test_cost"], "final_cost": q["final_cost"],
                          **({"attempts": t["attempts"]} if "attempts" in t else {})})
        upscale_credits = 0.0
        if r["kind"] == "paid_upscale":
            for t in shots:
                c = up.get(t["id"]) if isinstance(up, dict) else None
                if not is_number(c) or c < 0:
                    missing.setdefault(f"{r.get('upscaler') or 'the upscaler model'} at "
                                       f"{d.get('delivery') or 'the delivery resolution'}, {t.get('duration', '?')} s "
                                       "(upscale_quotes, once per approved take)", []).append(f"{r['name']}/{t['id']}")
                    continue
                upscale_credits += c
        if missing:
            continue
        gen = budget(lines, 0)
        base = round(gen["base"] + upscale_credits, 2)
        kept = round(base * reserve / 100, 2) if is_number(reserve) and reserve >= 0 else 0
        local = None
        if r["kind"] in ("local_ai", "local_lanczos"):
            seconds = sum(t["duration"] for t in shots if is_number(t.get("duration")))
            frames = seconds * fps if is_number(fps) else None
            measured = r.get("local_seconds_per_frame", spf if r["kind"] == "local_ai" else None)
            local = ({"frames": round(frames), "seconds": round(frames * measured), "basis":
                      f"{measured} s a frame, measured on this machine (an hfd.py upscale report)"}
                     if frames and is_number(measured) else
                     {"frames": round(frames) if frames else None, "seconds": None,
                      "basis": "not measured: run hfd.py upscale on one approved take and read its seconds_per_frame"})
        row = {"name": r["name"], "kind": r["kind"], "what": ROUTE_KINDS[r["kind"]],
               "model": r.get("model"), "resolution": r.get("resolution"),
               "credits": {"generation": gen["base"], "upscale": round(upscale_credits, 2), "reserve": kept,
                           "total": round(base + kept, 2)},
               "local_time": local}
        if r["kind"] == "native" and native is None:
            native = row
        out.append(row)
    if missing:
        raise Error(f"{len(missing)} estimate(s) missing; ask the connector for each (free) and fill them in, never "
                    "a remembered price: " + "; ".join(f"{k} for {', '.join(v)}" for k, v in missing.items()))
    for row in out:
        if native and row is not native:
            row["credits"]["saved_vs_native"] = round(native["credits"]["total"] - row["credits"]["total"], 2)
    cheapest = min(out, key=lambda x: x["credits"]["total"])["name"]
    return {"delivery": d.get("delivery"), "reserve_pct": reserve, "routes": out, "cheapest_in_credits": cheapest,
            "reminder": "credits and local time are apart: zero credits is not zero time. The ok covers the credits "
                        "of the route chosen; local processing never widens it. Only an approved take is upscaled, "
                        "and a local route is judged by looking at it (references/quality.md)"}


def optics(f, d, n=2.8, sensor=36.0, coc=0.03):
    if not all(is_number(x) and x > 0 for x in (f, d, n, sensor, coc)):
        raise Error("use positive numbers: focal length (mm), distance (m), aperture")
    s = d * 1000
    if s <= f:
        raise Error("the distance must be greater than the focal length")
    h = f * f / (n * coc)
    near = s * h / (h + (s - f))
    far = s * h / (h - (s - f)) if h > (s - f) else None
    return {"horizontal_fov_degrees": round(math.degrees(2 * math.atan(sensor / (2 * f))), 2),
            "frame_width_m": round((s - f) * sensor / f / 1000, 3),
            "focus_from_m": round(near / 1000, 3),
            "focus_to_m": round(far / 1000, 3) if far else "infinity",
            "hyperfocal_m": round((h + f) / 1000, 2),
            "note": "thin lens, full-frame 36 mm sensor; describes the look, it is not a model parameter"}


def score(x):
    weights = read_json(DATA / "weights.json")
    if not isinstance(x, dict):
        raise Error("the evaluation must be a JSON object (see templates/evaluation.json)")
    if x.get("type") not in ("prompt", "result"):
        raise Error("type must be 'prompt' or 'result'")
    if x["type"] == "result" and not is_text(x.get("file")):
        raise Error("a result score requires 'file' (what was watched)")
    crit = x.get("criteria") or {}
    if not isinstance(crit, dict):
        raise Error("'criteria' must be an object {criterion: {score, evidence}}")
    unknown = sorted(set(crit) - set(weights))
    if unknown:
        raise Error(f"unknown criteria {unknown} (criteria: {', '.join(weights)})")
    total = den = 0.0
    missing = []
    for k, w in weights.items():
        c = crit.get(k)
        if c is None:
            missing.append(k)
            continue
        if not isinstance(c, dict):
            raise Error(f"{k}: must be an object with 'score' and 'evidence'")
        if not is_text(c.get("evidence")):
            raise Error(f"{k}: evidence is required (what was seen, at which second)")
        v = c.get("score")
        if v is None:
            if not is_text(c.get("not_applicable")):
                raise Error(f"{k}: no score requires 'not_applicable' with the reason")
            continue
        if not is_number(v) or not 0 <= v <= 10:
            raise Error(f"{k}: score from 0 to 10")
        total += w * v / 10
        den += w
    if missing:
        raise Error("missing criteria: " + ", ".join(missing))
    if not den:
        raise Error("no applicable criterion")
    value = round(total / den * 100, 1)
    if x.get("critical_failure"):
        verdict = "blocked (critical failure)"
    else:
        verdict = ("excellent" if value >= 90 else "approved with adjustments" if value >= 80
                   else "revise" if value >= 65 else "rejected")
    return {"type": x["type"], "score": value, "verdict": verdict}


# --------------------------------------------------------------------------- working mode and calibration

WORK_MODES = ("follow", "price", "ceiling")
CALIBRATE = ("yes", "no", "later")
PREFERENCES = Path(".higgsfield-director") / "preferences.json"
OLD_PREFERENCES = Path(".higgsfield-director") / "preferencias.json"
CATEGORIES = ("product-ad", "character-scene", "trailer", "corporate", "music-video", "loop", "image", "other")
FORMAT_FIELDS = ("model", "duration", "aspect_ratio", "resolution", "quality", "mode", "generate_audio", "sound")
QUESTION = ("Before we start: how do you prefer to work? (a) follow and approve each step, seeing every preview, "
            "image and video; (b) see only the total price and give one ok; (c) give me a credit ceiling per session "
            "and not be asked. In every mode I show what each step costs and the total spent so far.")
REMINDER = ("the file stores how to work, never how much to spend: authorization to spend only comes from the "
            "conversation (references/modes.md)")
RECORD_FIELDS = {"format", "date", "skill_version", "category", "model", "shots", "cost_credits",
                 "image_reference", "vote", "rater", "reason", "scores", "seen_first"}
OPTIONAL_RECORD_FIELDS = {"reason", "scores", "seen_first"}


def _real_date(s):
    try:
        _dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def preferences(file=None, mode=None, calibrate=None):
    path = Path(file) if file else PREFERENCES
    source = path
    if not file and not path.exists() and OLD_PREFERENCES.exists():
        source = OLD_PREFERENCES
        _warn(f"read {OLD_PREFERENCES}, the old name of {PREFERENCES}; the next write goes to {PREFERENCES} "
              f"({_REMOVAL})")
    current = {}
    if source.exists():
        current = read_json(source)
        if not isinstance(current, dict):
            raise Error(f"{source}: must be a JSON object")
        current = _translated(current, translate_preferences, source, None)
        extras = sorted(set(current) - {"mode", "calibrate", "updated_at"})
        if extras:
            raise Error(f"{source}: unknown fields {extras}; the file stores only how to work, "
                        "never how much to spend")
        if "calibrate" in current and current["calibrate"] not in CALIBRATE:
            raise Error(f"{source}: 'calibrate' must be one of {', '.join(CALIBRATE)}")
        if "updated_at" in current and not (isinstance(current["updated_at"], str)
                                            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", current["updated_at"])):
            raise Error(f"{source}: 'updated_at' must be a date, YYYY-MM-DD")
    if mode is None and calibrate is None:
        defined = current.get("mode") in WORK_MODES
        r = {"defined": defined, "file": str(source)}
        r.update({k: current[k] for k in ("mode", "calibrate", "updated_at") if k in current})
        if not defined:
            r["question"] = QUESTION
        r["reminder"] = REMINDER
        return r
    if mode is not None and mode not in WORK_MODES:
        raise Error(f"--mode must be one of: {', '.join(WORK_MODES)}")
    if calibrate is not None and calibrate not in CALIBRATE:
        raise Error(f"--calibrate must be one of: {', '.join(CALIBRATE)}")
    new = dict(current)
    if mode:
        new["mode"] = mode
    if calibrate:
        new["calibrate"] = calibrate
    if new.get("mode") not in WORK_MODES:
        raise Error("set --mode too (follow, price or ceiling)")
    new["updated_at"] = _dt.date.today().isoformat()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except OSError as e:
        raise Error(f"could not write {path}: {e}")
    return {"defined": True, "file": str(path), **new, "reminder": REMINDER}


# --------------------------------------------------------------------------- the day's price table

PRICES = Path(".higgsfield-director") / "prices.json"
# The starting list of the daily table: the "start with" column of references/models.md, as of 2026-11-24. The plan
# adds to it what the live catalog says today: the connector's shortlist (`purpose`) and the models new in the
# catalog, both brought in by the weekly import. Any other model is quoted on request (--models).
PRICE_MODELS = {
    "video": ("cinematic_studio_video_4_0", "seedance_2_5", "kling4_0", "kling3_0", "magi_2", "wan3_0",
              "cinematic_studio_video_3_5", "minimax_h3", "veo3_1", "veo3_1_lite", "gemini_omni_flash_1_2"),
    "image": ("soul_2", "soul_cinematic", "cinematic_studio_image", "nano_banana_pro", "ideogram_4_6", "gpt_image_2_6",
              "seedream_5_5", "recraft_v4_1"),
}
NEW_MODEL_DAYS = 30   # a model new in the catalog joins the day's table for this many days
CATALOG_DAYS = 7      # read the live catalog again after this many days, or when the operator asks
PRICE_REMINDER = ("the day's table is for choosing a model and planning; before generating, quote the exact request "
                  "and wait for the operator's ok (references/connector.md)")


def _days_since(date):
    if not (isinstance(date, str) and _real_date(date)):
        return None
    return (_dt.date.today() - _dt.date.fromisoformat(date)).days


def _catalog_note(catalog):
    """How old the catalog is, and what to do when it is a week old: new models appear every day."""
    age = _days_since(catalog.get("generated_at"))
    r = {"catalog_date": catalog.get("generated_at"), "catalog_age_days": age}
    if age is None or age > CATALOG_DAYS:
        r["next_catalog"] = (f"the models catalog is {age if age is not None else '?'} days old: once a week, or when "
                             "the operator asks, read it again (models_explore list, video and image, every page) "
                             "and import it into the project (models --import <pages> --snapshot .higgsfield-director/models.json "
                             "--out .higgsfield-director/models.json, without --snapshot the first time); the result lists the models that appeared and "
                             "disappeared, and the new ones join the day's price table")
    return r


def _tier(m):
    """The parameter that changes a model's price tier and its options: resolution (or quality), else a mode such
    as Kling's std/pro/4k when the model has no resolution."""
    r = m.get("resolution") or {}
    if r.get("options"):
        return r["parameter"], list(r["options"])
    modes = [x for x in (m.get("modes") or []) if x not in sum(MODE_NAMES.values(), ("t2v", "text-to-video"))]
    if modes:
        return "mode", modes
    return None, [None]


def _quote_duration(m, wanted):
    d = m.get("duration") or {}
    if d.get("options"):
        return min(d["options"], key=lambda o: (abs(o - wanted), o))
    minimum, maximum = _duration_limits(d)
    dur = wanted
    if maximum is not None:
        dur = min(dur, maximum)
    if minimum is not None and minimum > 0:
        dur = max(dur, minimum)
    return dur


def price_plan(catalog, kind="video", models=None, duration=5):
    """The estimate requests that make the day's table, one per model and price tier. It asks nothing of the
    connector: the agent sends each one to the connector's estimate, which is free."""
    if kind not in ("video", "image", "all"):
        raise Error("--type must be video, image or all")
    if not is_number(duration) or not 1 <= duration <= 60:
        raise Error("--duration must be between 1 and 60 seconds")
    kinds = ("video", "image") if kind == "all" else (kind,)
    new_models = sorted(k for k, m in catalog.get("models", {}).items() if isinstance(m, dict)
                        and m.get("type") in kinds and _days_since(m.get("added_at")) is not None
                        and _days_since(m["added_at"]) <= NEW_MODEL_DAYS)
    shortlist = sorted(k for k, m in catalog.get("models", {}).items() if isinstance(m, dict)
                       and m.get("type") in kinds and is_text(m.get("purpose")))
    ids = list(models) if models else list(dict.fromkeys(
        shortlist + new_models + [i for k in kinds for i in PRICE_MODELS[k]]))
    requests, missing = [], []
    for mid in ids:
        m = catalog.get("models", {}).get(mid)
        if not isinstance(m, dict) or m.get("type") not in ("video", "image"):
            missing.append(mid)
            continue
        ratio = "16:9" if "16:9" in (m.get("aspect_ratios") or []) else next(
            (r for r in m.get("aspect_ratios") or [] if r != "auto"), None)
        param, options = _tier(m)
        for option in options:
            params = {"model": mid, "prompt": "price check"}
            if ratio:
                params["aspect_ratio"] = ratio
            if m["type"] == "video":
                params["duration"] = _quote_duration(m, duration)
                a = m.get("audio")
                if a:
                    params[a["parameter"]] = "on" if a.get("options") == ["on", "off"] else True
            if param:
                params[param] = option
            requests.append({"tool": f"estimate_{m['type']}_cost", "params": params})
    return {"requests": requests, "count": len(requests), "not_in_snapshot": missing,
            "new_in_catalog": [] if models else new_models, "connector_shortlist": [] if models else shortlist,
            "next": "send each params to its tool (free), save [{\"params\": ..., \"credits\": <credits_exact>}] in "
                    "a file and run: hfd.py prices --import <file>",
            "reminder": PRICE_REMINDER}


def _price_row(catalog, item):
    if not isinstance(item, dict) or not isinstance(item.get("params"), dict):
        raise Error("each answer is {\"params\": {...}, \"credits\": N} (or the estimate's \"cost\")")
    params = item["params"]
    cost = item.get("cost") if isinstance(item.get("cost"), dict) else {}
    credits = item.get("credits", cost.get("credits_exact", cost.get("credits")))
    if not is_number(credits) or not 0 <= credits <= 100000:
        raise Error(f"{params.get('model')}: 'credits' must be a number from 0 to 100000, as the estimate gave it")
    m = catalog.get("models", {}).get(params.get("model"))
    if not isinstance(m, dict):
        raise Error(f"{params.get('model')!r} is not in the snapshot; import it first (models --import)")
    param, _ = _tier(m)
    row = {"model": m["id"], "type": m["type"], "tier_parameter": param, "tier": params.get(param) if param else None,
           "credits": credits}
    if m["type"] == "video":
        dur = params.get("duration")
        if not is_number(dur) or dur <= 0:
            raise Error(f"{m['id']}: a video quote needs the 'duration' it was asked with")
        a = m.get("audio")
        row.update({"duration": dur, "audio": params.get(a["parameter"]) if a else None,
                    "credits_per_second": round(credits / dur, 4)})
    return row


def _answers_from_credits(credits, plan_file, name):
    """Only the credits, in the order of `prices --plan`: whoever quotes types numbers, not the requests again."""
    if not plan_file:
        raise Error(f"{name}: a list of credits needs --plan-file, the plan it answers")
    plan = read_json(plan_file)
    reqs = plan.get("requests") if isinstance(plan, dict) else None
    if not isinstance(reqs, list) or not all(isinstance(r, dict) and isinstance(r.get("params"), dict) for r in reqs):
        raise Error(f"{plan_file}: not the output of prices --plan")
    if len(reqs) != len(credits):
        raise Error(f"{name}: {len(credits)} credits for the {len(reqs)} requests of {plan_file}")
    # null is a request that came back with no price: it is left out, and price_changes names it
    return [{"params": r["params"], "credits": c} for r, c in zip(reqs, credits) if c is not None]


def prices(file=None, import_file=None, catalog=None, plan_file=None):
    """Read the day's table, or write it from the estimates' answers. It stores prices only, with their date."""
    path = Path(file) if file else PRICES
    today = _dt.date.today().isoformat()
    if import_file is not None:
        raw = read_json(import_file)
        items = raw.get("answers") if isinstance(raw, dict) else raw
        if not isinstance(items, list) or not items:
            raise Error(f"{import_file}: a non-empty list of answers")
        if all(x is None or is_number(x) for x in items):
            items = _answers_from_credits(items, plan_file, import_file)
            if not items:
                raise Error(f"{import_file}: no request came back with a price")
        rows = [_price_row(catalog, x) for x in items]
        table = {"format": 1, "date": today, "rows": sorted(rows, key=lambda r: (r["type"], r["model"], str(r["tier"])))}
        previous = None
        if path.exists():
            try:
                previous = read_json(path)
            except Error:
                previous = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        except OSError as e:
            raise Error(f"could not write {path}: {e}")
        return {"file": str(path), "date": today, "today": True, "count": len(rows), "rows": table["rows"],
                **price_changes(previous, table), "reminder": PRICE_REMINDER}
    note = _catalog_note(catalog) if catalog is not None else {}
    if not path.exists():
        return {"file": str(path), "defined": False, "today": False,
                "next": "no price table yet: run hfd.py prices --plan, send each request to the connector's estimate "
                        "(free) and import the answers", **note, "reminder": PRICE_REMINDER}
    table = read_json(path)
    if not (isinstance(table, dict) and table.get("format") == 1 and isinstance(table.get("rows"), list)
            and isinstance(table.get("date"), str) and _real_date(table["date"])):
        raise Error(f"{path}: not a price table (format 1, date, rows); make it again with prices --plan")
    fresh = table["date"] == today
    r = {"file": str(path), "defined": True, "date": table["date"], "today": fresh, "rows": table["rows"]}
    video = [x for x in table["rows"] if x.get("type") == "video" and is_number(x.get("credits_per_second"))]
    r["cheapest_video_per_second"] = [f"{x['model']} {x['tier'] or ''}".strip() + f": {x['credits_per_second']:g}"
                                      for x in sorted(video, key=lambda x: x["credits_per_second"])[:5]]
    if not fresh:
        r["next"] = (f"the table is from {table['date']}, not today: refresh it (prices --plan) before choosing or "
                     "planning by price")
    r.update(note)
    r["reminder"] = PRICE_REMINDER
    return r


def _row_key(r):
    return (r.get("model"), r.get("tier"), r.get("duration"), r.get("audio"))


def _row_name(r):
    return " ".join(str(x) for x in (r.get("model"), r.get("tier"), f"{r['duration']:g} s" if is_number(r.get("duration"))
                                     else None) if x)


def price_changes(previous, table):
    """What changed since the previous table, in words the operator reads: every price that moved, every row that
    appeared or went away, or that nothing changed."""
    if not (isinstance(previous, dict) and isinstance(previous.get("rows"), list)):
        return {"changes": [], "summary": "first price table of this project"}
    before = {_row_key(r): r for r in previous["rows"] if isinstance(r, dict)}
    now = {_row_key(r): r for r in table["rows"]}
    changes = []
    for k, r in now.items():
        old = before.get(k)
        if old is None:
            changes.append(f"new: {_row_name(r)} = {r['credits']:g} credits")
        elif old.get("credits") != r["credits"]:
            changes.append(f"{_row_name(r)}: {old.get('credits')} -> {r['credits']:g} credits")
    gone = [k for k in before if k not in now]
    changes += [f"not quoted today: {_row_name(before[k])}" for k in gone]
    since = previous.get("date")
    summary = (f"{len(changes)} change(s) since {since}" if changes else
               f"no change since {since}: the same {len(now)} prices")
    return {"changes": changes, "summary": summary}


def price_from_table(table, model, tier, duration):
    """A shot's planned cost from the day's table: the price per second of that model and tier, times the duration.
    The draft is the cheapest tier of the same model. Returns (test, final) or raises naming what is missing."""
    rows = [x for x in table["rows"] if x.get("model") == model and is_number(x.get("credits_per_second"))]
    if not rows:
        raise Error(f"{model} is not in the price table of {table['date']}: quote it (prices --plan --models {model})")
    final = [x for x in rows if x.get("tier") == tier] if tier is not None else rows
    if tier is not None and not final:
        raise Error(f"{model} at {tier} is not in the price table of {table['date']}")
    if tier is None and len({x.get('tier') for x in rows}) > 1:
        raise Error(f"{model}: the table has several price tiers ({', '.join(str(x.get('tier')) for x in rows)}) and "
                    "the project does not say which one goes out; quote the shot")
    per_second = final[0]["credits_per_second"]
    cheapest = min(x["credits_per_second"] for x in rows)
    return round(cheapest * duration, 2), round(per_second * duration, 2)


def _requests(x, name):
    items = x.get("requests") if isinstance(x, dict) else x
    if not isinstance(items, list) or not items:
        raise Error(f"{name}: must be a list of requests or {{\"requests\": [...]}}")
    out = []
    for i, r in enumerate(items, 1):
        p = r.get("params", r) if isinstance(r, dict) else None
        if not isinstance(p, dict) or not is_text(p.get("model")):
            raise Error(f"{name}: request {i} has no 'model'")
        out.append({k: v for k, v in p.items() if k != "count"})
    return out


def blind(with_requests, without_requests, folder, draw=None, order=None):
    """Checks that both conditions ask for the same format, draws who is X and who is Y and, separately, who is
    shown first (whoever is seen first tends to be chosen; the separate draw spreads that effect)."""
    a, b = _requests(with_requests, "--with"), _requests(without_requests, "--without")
    errors = []
    if len(a) != len(b):
        errors.append(f"--with has {len(a)} requests and --without has {len(b)}: both conditions generate the same "
                      "number of shots")
    for i, (x, y) in enumerate(zip(a, b), 1):
        for k in FORMAT_FIELDS:
            if x.get(k) != y.get(k):
                errors.append(f"shot {i}: '{k}' differs ({x.get(k)!r} with the skill, {y.get(k)!r} without); format "
                              "and price must be the same in both conditions")
    if errors:
        return {"errors": errors}
    folder = Path(folder)
    key_file = folder / "blind-key.json"
    # language-check: off  (the key's name before 6.0)
    if (folder / "chave-cega.json").exists():
        raise Error(f"{folder / 'chave-cega.json'} already exists (the key's name before 6.0): one draw per round")
    # language-check: on
    if key_file.exists():
        raise Error(f"{key_file} already exists: one draw per round; use another folder")
    with_is_x = (secrets.randbelow(2) if draw is None else draw) == 0
    first = "XY"[secrets.randbelow(2) if order is None else order]
    key = {"with": "X" if with_is_x else "Y", "without": "Y" if with_is_x else "X"}
    requests = []
    for cond, items in (("with", a), ("without", b)):
        base = 10 if key[cond] == "X" else 20
        requests += [{"index": base + i, "params": p} for i, p in enumerate(items, 1)]
    requests.sort(key=lambda r: r["index"])
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "blind-requests.json").write_text(json.dumps(requests, ensure_ascii=False, indent=1) + "\n",
                                                    encoding="utf-8")
        fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(key, f)
    except OSError as e:
        raise Error(f"could not write to {folder}: {e}")
    return {"errors": [], "requests": len(requests), "requests_file": str(folder / "blind-requests.json"),
            "key": f"{key_file} (do not open it before the vote)",
            "indices": "10+n are the shots of X; 20+n, those of Y",
            "show_first": first,
            "how_to_show": f"{first} first (on the left, or played first); then both together, side by side"}


def check_record(d):
    """Allowlist of the calibration record: what is not here does not go into the repository."""
    if not isinstance(d, dict):
        return ["the record must be a JSON object"]
    e = []
    extras = sorted(set(d) - RECORD_FIELDS)
    if extras:
        e.append(f"fields outside the allowlist: {extras} (prompts, media, names and clients never go in)")
    missing = sorted(RECORD_FIELDS - OPTIONAL_RECORD_FIELDS - set(d))
    if missing:
        e.append(f"required fields missing: {missing}")
    if d.get("format") != 1:
        e.append("'format' must be 1")
    if not (isinstance(d.get("date"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d["date"]) and _real_date(d["date"])):
        e.append("'date' in the format YYYY-MM-DD, a real date")
    if not (isinstance(d.get("skill_version"), str)
            and re.fullmatch(r"\d+\.\d+\.\d+(\+[0-9a-f]{7,12})?", d["skill_version"])):
        e.append("'skill_version' like 5.1.0 or 5.1.0+<commit>")
    if d.get("category") not in CATEGORIES:
        e.append(f"'category' must be one of: {', '.join(CATEGORIES)}")
    if not (isinstance(d.get("model"), str) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,63}", d["model"])):
        e.append("'model' is the catalog id (lowercase, digits, _ . -)")
    t = d.get("shots")
    if not (type(t) is int and 1 <= t <= 30):
        e.append("'shots' an integer from 1 to 30 (per condition)")
    c = d.get("cost_credits")
    if not (is_number(c) and 0 <= c <= 100000):
        e.append("'cost_credits' a number from 0 to 100000")
    if not isinstance(d.get("image_reference"), bool):
        e.append("'image_reference' true or false")
    if d.get("vote") not in ("with", "without", "tie"):
        e.append("'vote' must be with, without or tie")
    if d.get("rater") not in ("blind-auto", "person", "none"):
        e.append("'rater' must be blind-auto, person or none")
    if "seen_first" in d and d["seen_first"] not in ("with", "without", "together"):
        e.append("'seen_first' must be with, without or together")
    if "reason" in d:
        m = d["reason"]
        if not (isinstance(m, str) and 1 <= len(m.strip()) <= 160):
            e.append("'reason' with 1 to 160 characters")
        elif re.search(r"https?:|www\.|@|\d{5,}", m, re.I):
            e.append("'reason' cannot have a link, an email, an @ or a long number")
    if "scores" in d:
        n = d["scores"]
        weights = read_json(DATA / "weights.json")
        if not (isinstance(n, dict) and n and set(n) <= {"with", "without"}):
            e.append("'scores' must have 'with' and/or 'without'")
        else:
            for cond, v in n.items():
                if not (isinstance(v, dict) and set(v) <= {"total", "criteria"} and is_number(v.get("total"))
                        and 0 <= v["total"] <= 100):
                    e.append(f"'scores.{cond}' needs a 'total' from 0 to 100 (and, optionally, 'criteria')")
                    continue
                cr = v.get("criteria", {})
                if not (isinstance(cr, dict) and set(cr) <= set(weights)
                        and all(is_number(x) and 0 <= x <= 10 for x in cr.values())):
                    e.append(f"'scores.{cond}.criteria' only with {', '.join(weights)}, from 0 to 10")
    return e


def result(key, vote, category, model, shots, cost, version, reference=False, reason=None,
           evaluation_x=None, evaluation_y=None, rater=None, date=None, first=None):
    if not (isinstance(key, dict) and set(key) == {"with", "without"} and sorted(key.values()) == ["X", "Y"]):
        raise Error("invalid key: expected {\"with\": \"X\" or \"Y\", \"without\": the other}")
    if vote not in ("X", "Y", "tie"):
        raise Error("--vote must be X, Y or tie")
    cond = {v: k for k, v in key.items()}
    rec = {"format": 1, "date": date or _dt.date.today().isoformat(), "skill_version": version,
           "category": category, "model": model, "shots": shots, "cost_credits": cost,
           "image_reference": bool(reference), "vote": "tie" if vote == "tie" else cond[vote],
           "rater": rater or ("blind-auto" if evaluation_x else "none")}
    if first:
        if first not in ("X", "Y", "together"):
            raise Error("--first must be X, Y or together")
        rec["seen_first"] = "together" if first == "together" else cond[first]
    if reason:
        rec["reason"] = reason.strip()
    if evaluation_x or evaluation_y:
        if not (evaluation_x and evaluation_y):
            raise Error("use --evaluation-x and --evaluation-y together")
        rec["scores"] = {}
        for letter, ev in (("X", evaluation_x), ("Y", evaluation_y)):
            total = score(ev)["score"]
            crit = {k: round(c["score"], 1) for k, c in (ev.get("criteria") or {}).items()
                    if isinstance(c, dict) and is_number(c.get("score"))}
            rec["scores"][cond[letter]] = {"total": total, "criteria": crit}
    return rec, check_record(rec)


# --------------------------------------------------------------------------- export

def _csv_safe(v):
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def _timestamp(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def export(p, folder, catalog=None):
    c = compile_project(p, catalog)
    if c.get("errors"):
        return c
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    by_id = {t["id"]: t for t in p["shots"]}
    start = 0.0
    md = [f"# {p.get('title', 'Script')}", "",
          f"Model: `{p.get('model', '?')}` · mode {p.get('mode', 't2v')} · "
          f"aspect ratio {p.get('aspect_ratio', '?')} · models snapshot of {c.get('models_snapshot')}", "",
          "| Shot | From | To | Action | Camera |", "|---|---|---|---|---|"]
    srt, n = [], 0
    with (out / "shots.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "start_s", "end_s", "duration_s", "prompt", "parameters"])
        for tc in c["shots"]:
            t = by_id[tc["id"]]
            dur = float(t["duration"]) if is_number(t.get("duration")) else 0.0
            end = start + dur
            w.writerow([_csv_safe(tc["id"]), start, end, dur, _csv_safe(tc["prompt"]),
                        _csv_safe(json.dumps(tc["parameters"], ensure_ascii=False))])
            cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ")
            md.append(f"| {tc['id']} | {start:g} | {end:g} | {cell(t.get('action'))} | {cell(t.get('camera'))} |")
            # several dialogue lines split the shot into consecutive segments, proportional to their word count
            lines = [d for d in t.get("dialogue") or [] if isinstance(d, dict) and is_text(d.get("text"))]
            weights = [len(d["text"].split()) for d in lines]
            frm = start
            for i, d in enumerate(lines if dur > 0 else []):
                to = end if i == len(lines) - 1 else frm + dur * weights[i] / sum(weights)
                n += 1
                srt.append(f"{n}\n{_timestamp(frm)} --> {_timestamp(to)}\n{d.get('speaker')}: {d['text'].strip()}\n")
                frm = to
            start = end
    md += ["", "## Prompts", ""]
    for tc in c["shots"]:
        md += [f"### {tc['id']}", "", "```text", tc["prompt"], "```", "",
               "Parameters: `" + json.dumps(tc["parameters"], ensure_ascii=False) + "`", ""]
    if c["warnings"]:
        md += ["## Warnings", ""] + [f"- {w}" for w in c["warnings"]] + [""]
    (out / "script.md").write_text("\n".join(md), encoding="utf-8")
    files = ["script.md", "shots.csv"]
    if srt:
        (out / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
        files.append("subtitles.srt")
    else:
        (out / "subtitles.srt").unlink(missing_ok=True)
    return {"folder": str(out), "files": files, "total_duration_s": start, "warnings": c["warnings"]}


# --------------------------------------------------------------------------- local upscaling (#58)
# `upscale` runs programs, unlike `crop`, which only prints its commands: each step needs the one before (the frame
# count, the sizes), and the result has to be checked before anyone delivers it. `--dry-run` prints the same commands
# and runs nothing. It runs ffmpeg, ffprobe and, if the operator installed one, an upscaling program, always as
# argument lists, never through a shell. It downloads and installs nothing, never writes over the input, and writes
# over an existing output only with --force.

UPSCALE_TARGETS = {"720p": 720, "1080p": 1080, "1440p": 1440, "2160p": 2160, "4k": 2160}
# geometry, not catalog data: the aspect ratios a generated take is cut to, so 854x480 is delivered as 1920x1080
ASPECT_RATIOS = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1), "4:3": (4, 3), "3:4": (3, 4), "3:2": (3, 2),
                 "2:3": (2, 3), "4:5": (4, 5), "5:4": (5, 4), "21:9": (21, 9), "9:21": (9, 21)}
UPSCALE_BACKENDS = ("auto", "realesrgan", "lanczos")
REALESRGAN = "realesrgan-ncnn-vulkan"
REALESRGAN_MODEL = "realesr-animevideov3"   # the choice measured in #59 (rniedson/hfd#59, 2026-11-28)
_PARAM = re.compile(r"^(.+?)(?:-x(\d))?\.param$")


def delivery_size(width, height, target):
    """The delivery size for a target: the short side becomes the target, the aspect ratio stays. A source within 1%
    of a common ratio (854x480 is 16:9 rounded) is delivered at that ratio exactly; any other keeps its own. Never
    cropped, never reframed; the stretch left by rounding is reported and refused above 1%."""
    if target not in UPSCALE_TARGETS:
        raise Error(f"--target must be one of {', '.join(UPSCALE_TARGETS)}")
    if not (isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0):
        raise Error(f"invalid source size {width}x{height}")
    short = UPSCALE_TARGETS[target]
    if short <= min(width, height):
        raise Error(f"the source is {width}x{height}: {target} would not enlarge it (its short side is already "
                    f"{min(width, height)} px)")
    ratio = width / height
    named = min(((n, a / b) for n, (a, b) in ASPECT_RATIOS.items()), key=lambda x: abs(ratio / x[1] - 1))
    if abs(ratio / named[1] - 1) <= 0.01:
        name, ratio = named
    else:
        name = f"{width}:{height}"
    if width >= height:
        w, h = 2 * round(short * ratio / 2), short
    else:
        w, h = short, 2 * round(short / ratio / 2)
    stretch = abs((w / h) / (width / height) - 1)
    if stretch > 0.01:
        raise Error(f"{width}x{height} cannot reach {target} without stretching it {100 * stretch:.2f}%")
    return {"width": w, "height": h, "aspect_ratio": name, "stretch_percent": round(100 * stretch, 3),
            "scale": round(h / height, 4)}


def _fraction(text):
    try:
        f = fractions.Fraction(str(text))
    except (ValueError, ZeroDivisionError):
        return None
    return f if f > 0 else None


def _cmd(cmd, timeout=None):
    """Runs an argument list (never a shell); returns (code, stdout, stderr) and turns a missing program into Error."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise Error(f"{cmd[0]} was not found")
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout} s"
    return p.returncode, p.stdout, p.stderr


def probe_media(path, ffprobe, count=False):
    """What ffprobe says about the file: size, rate, frames, duration and audio. Error if it is not a video."""
    code, out, err = _cmd([ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams"] +
                          (["-count_frames"] if count else []) + [str(path)])
    try:
        data = json.loads(out) if code == 0 else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        raise Error(f"{path}: ffprobe cannot read it as media ({(err or 'no output').strip()[:300]})")
    streams = [s for s in data.get("streams") or [] if isinstance(s, dict)]
    v = next((s for s in streams if s.get("codec_type") == "video"
              and not (s.get("disposition") or {}).get("attached_pic")), None)
    if not v or not v.get("width") or not v.get("height"):
        raise Error(f"{path}: no video stream")
    w, h = int(v["width"]), int(v["height"])
    rotation = 0
    for sd in v.get("side_data_list") or []:
        if isinstance(sd, dict) and is_number(sd.get("rotation")):
            rotation = int(sd["rotation"])
    if is_text((v.get("tags") or {}).get("rotate")):
        rotation = int(float(v["tags"]["rotate"]))
    if abs(rotation) % 180 == 90:   # ffmpeg turns the frames upright when it decodes them
        w, h = h, w
    sar = _fraction(v.get("sample_aspect_ratio")) if v.get("sample_aspect_ratio") not in (None, "0:1") else None
    if sar and sar != 1:   # non-square pixels: the size the picture is shown at
        w = int(round(w * sar))
    rate, avg = _fraction(v.get("r_frame_rate")), _fraction(v.get("avg_frame_rate"))
    frames = v.get("nb_read_frames") if count else v.get("nb_frames")
    duration = v.get("duration") or (data.get("format") or {}).get("duration")
    audio = [{"codec": a.get("codec_name"), "duration": float(a["duration"]) if a.get("duration") else None,
              "start": float(a.get("start_time") or 0)} for a in streams if a.get("codec_type") == "audio"]
    return {"width": w, "height": h, "rotation": rotation, "pixel_format": v.get("pix_fmt"),
            "codec": v.get("codec_name"),
            "rate": str(rate) if rate else None, "average_rate": str(avg) if avg else None,
            "variable_rate": bool(rate and avg and rate != avg),
            "frames": int(frames) if str(frames or "").isdigit() else None,
            "duration": float(duration) if duration else None, "start": float(v.get("start_time") or 0),
            "audio": audio}


def ffmpeg_licence(buildconf):
    """The licence class of an ffmpeg build, from `ffmpeg -buildconf` (https://ffmpeg.org/legal.html)."""
    v3 = "--enable-version3" in buildconf
    if "--enable-nonfree" in buildconf:
        return "nonfree"
    if "--enable-gpl" in buildconf:
        return "GPL-3.0-or-later" if v3 else "GPL-2.0-or-later"
    return "LGPL-3.0-or-later" if v3 else "LGPL-2.1-or-later"


def upscale_tools(backend_path=None, model=REALESRGAN_MODEL):
    """The programs on this machine: ffmpeg and ffprobe (required), their licence class, the H.264 encoder at hand,
    and the AI upscaler with its models, if installed. Looks only at PATH, HFD_REALESRGAN and the path given."""
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    tools = {"ffmpeg": ffmpeg, "ffprobe": ffprobe, "missing": [n for n, p in (("ffmpeg", ffmpeg),
                                                                              ("ffprobe", ffprobe)) if not p]}
    if ffmpeg:
        _, out, _ = _cmd([ffmpeg, "-hide_banner", "-version"], timeout=30)
        tools["ffmpeg_version"] = (out.splitlines() or ["?"])[0]
        _, conf, _ = _cmd([ffmpeg, "-hide_banner", "-buildconf"], timeout=30)
        tools["ffmpeg_licence"] = ffmpeg_licence(conf)
        _, enc, _ = _cmd([ffmpeg, "-hide_banner", "-encoders"], timeout=30)
        names = {line.split()[1] for line in enc.splitlines() if len(line.split()) > 1}
        tools["encoder"] = next((e for e in ("libx264", "h264_videotoolbox") if e in names), None)
    path = backend_path or os.environ.get("HFD_REALESRGAN") or shutil.which(REALESRGAN)
    backend = None
    if path:
        exe = Path(path).expanduser()
        if exe.is_dir():
            exe = exe / REALESRGAN
        models_dir = exe.parent / "models"
        found = {}
        if models_dir.is_dir():
            for f in sorted(models_dir.glob("*.param")):
                m = _PARAM.match(f.name)
                name, scale = m.group(1), m.group(2)
                if not scale:
                    s = re.search(r"x(\d)", name)
                    scale = s.group(1) if s else "4"
                found.setdefault(name, []).append(int(scale))
        backend = {"path": str(exe.resolve()) if exe.exists() else str(exe), "exists": exe.is_file(),
                   "executable": exe.is_file() and os.access(exe, os.X_OK), "models_dir": str(models_dir.resolve())
                   if models_dir.is_dir() else None, "models": {k: sorted(v) for k, v in found.items()},
                   "model": model, "has_model": model in found}
    tools["realesrgan"] = backend
    return tools


def _encoder_args(encoder, w, h, rate):
    if encoder == "libx264":
        return ["-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p"]
    # h264_videotoolbox (an LGPL build on macOS) takes a bitrate: 0.2 bits a pixel a frame (about 10 Mb/s at 1080p24)
    bits = int(0.2 * w * h * float(fractions.Fraction(rate or "24")))
    return ["-c:v", "h264_videotoolbox", "-b:v", str(bits), "-pix_fmt", "yuv420p"]


def _audio_sync(info):
    return round(info["audio"][0]["start"] - info["start"], 4) if info["audio"] else None


def _checks(src, out, size):
    """The output against the source: size, frames, rate, duration, audio and its offset."""
    frame = 1 / float(fractions.Fraction(src["rate"])) if src.get("rate") else 0.05
    rows = [("width", size["width"], out["width"], out["width"] == size["width"]),
            ("height", size["height"], out["height"], out["height"] == size["height"]),
            ("frames", src["frames"], out["frames"], out["frames"] == src["frames"]),
            ("frame rate", src["rate"], out["rate"], out["rate"] == src["rate"] or src["variable_rate"])]
    if src.get("duration") and out.get("duration"):
        rows.append(("duration (s)", src["duration"], out["duration"],
                     abs(out["duration"] - src["duration"]) <= frame + 0.01))
    rows.append(("audio streams", len(src["audio"]), len(out["audio"]), len(out["audio"]) == len(src["audio"])))
    if src["audio"] and out["audio"]:
        a, b = src["audio"][0].get("duration"), out["audio"][0].get("duration")
        if a and b:
            rows.append(("audio duration (s)", a, b, abs(a - b) <= 0.05))
        rows.append(("audio offset from video (s)", _audio_sync(src), _audio_sync(out),
                     abs(_audio_sync(out) - _audio_sync(src)) <= frame))
    return [{"check": c, "expected": e, "got": g, "ok": bool(ok)} for c, e, g, ok in rows]


def _peak_child_mb():
    if resource is None:
        return None
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss   # bytes on macOS, kilobytes on Linux
    return round(peak / (1 << 20 if sys.platform == "darwin" else 1 << 10))


def upscale(src, out, target="1080p", backend="auto", backend_path=None, model=REALESRGAN_MODEL, dry_run=False,
            force=False, work=None, keep_frames=False):
    """Enlarges a take to the delivery size, locally: AI frames (Real-ESRGAN NCNN Vulkan) or Lanczos, then the exact
    size, the audio copied, and the output checked against the source. Spends no credits; reports the time it takes."""
    if backend not in UPSCALE_BACKENDS:
        raise Error(f"--backend must be one of {', '.join(UPSCALE_BACKENDS)}")
    src, out = Path(src).expanduser(), Path(out).expanduser()
    if not src.is_file():
        raise Error(f"{src} is not a file")
    if out.resolve() == src.resolve():
        raise Error("--out is the input itself: the original is never written over")
    if out.exists() and not force and not dry_run:
        raise Error(f"{out} already exists; choose another name, or --force to replace it")
    if out.suffix.lower() not in (".mp4", ".mov", ".mkv"):
        raise Error("--out must end in .mp4, .mov or .mkv")
    if not out.parent.is_dir():
        raise Error(f"{out.parent} does not exist; create the output's folder first")
    if work and not Path(work).expanduser().is_dir():
        raise Error(f"--work {work} is not a folder")
    tools = upscale_tools(backend_path, model)
    if tools["missing"]:
        raise Error(f"{' and '.join(tools['missing'])} not found: install FFmpeg (THIRD_PARTY_NOTICES.md in the "
                    "repository); hfd.py installs nothing")
    if tools["ffmpeg_licence"] == "nonfree":
        raise Error("this ffmpeg is a nonfree build (--enable-nonfree), which may not be redistributed; use an LGPL or "
                    "GPL build")
    if not tools["encoder"]:
        raise Error("this ffmpeg has no H.264 encoder (libx264 or h264_videotoolbox)")
    info = probe_media(src, tools["ffprobe"])
    if info["frames"] is None:
        info = {**probe_media(src, tools["ffprobe"], count=True), "rate": info["rate"]}
    size = delivery_size(info["width"], info["height"], target)
    warnings = []
    rb = tools["realesrgan"]
    usable = bool(rb and rb["executable"] and rb["has_model"])
    if backend == "realesrgan" and not usable:
        why = ("not found (PATH, HFD_REALESRGAN or --backend-path)" if not rb else
               f"{rb['path']} is not an executable file" if not rb["executable"] else
               f"model {model} is not in {rb['models_dir'] or 'a models folder beside it'}")
        raise Error(f"{REALESRGAN} {why}; install it as THIRD_PARTY_NOTICES.md says, or use --backend lanczos")
    chosen = "realesrgan" if backend == "realesrgan" or (backend == "auto" and usable) else "lanczos"
    if backend == "auto" and chosen == "lanczos":
        warnings.append(f"no usable AI upscaler ({REALESRGAN} with model {model}): this is conventional Lanczos "
                        "scaling, not AI enhancement")
    if info["variable_rate"]:
        warnings.append(f"variable frame rate ({info['average_rate']} on average): the frames are kept one for one, "
                        "check the timing")
    if info["pixel_format"] and re.search(r"1[02]", info["pixel_format"]):
        warnings.append(f"the source is {info['pixel_format']}; the output is 8-bit yuv420p")
    rate = info["rate"] or "24"
    vf = f"scale={size['width']}:{size['height']}:flags=lanczos,setsar=1"
    enc = _encoder_args(tools["encoder"], size["width"], size["height"], rate)
    partial = out.with_name(f".{out.stem}.hfd-partial{out.suffix}")
    workdir = Path(work).expanduser() if work else out.parent
    tag = "<work>"
    frames_in, frames_up = f"{tag}/in/%08d.png", f"{tag}/up/%08d.png"
    tail = ["-c:a", "copy"] + (["-movflags", "+faststart"] if out.suffix.lower() in (".mp4", ".mov") else [])
    ff = [tools["ffmpeg"], "-hide_banner", "-v", "error", "-nostdin", "-y"]
    if chosen == "lanczos":
        plan = [("resize and encode", ff + ["-i", str(src), "-map", "0:v:0", "-map", "0:a?", "-fps_mode",
                                            "passthrough", "-vf", vf] + enc + tail + [str(partial)])]
        method = {"backend": "lanczos", "kind": "conventional scaling (no AI)"}
        need = 0
    else:
        scales = rb["models"][model]
        short = min(info["width"], info["height"])
        scale = next((s for s in scales if short * s >= UPSCALE_TARGETS[target]), max(scales))
        plan = [("extract frames", ff + ["-i", str(src), "-map", "0:v:0", "-fps_mode", "passthrough", "-pix_fmt",
                                          "rgb24", frames_in]),
                ("AI upscale", [rb["path"], "-i", f"{tag}/in", "-o", f"{tag}/up", "-n", model, "-s", str(scale),
                                "-f", "png", "-m", rb["models_dir"]]),
                ("resize, encode and add the audio", ff + ["-framerate", rate, "-i", frames_up, "-i", str(src),
                                                            "-map", "0:v:0", "-map", "1:a?", "-vf", vf] + enc + tail +
                 [str(partial)])]
        method = {"backend": "realesrgan", "kind": "AI upscaling", "program": rb["path"], "model": model,
                  "model_scale": scale, "models_dir": rb["models_dir"]}
        px = info["width"] * info["height"]
        need = int(0.6 * 3 * (info["frames"] or 0) * (px + px * scale * scale))   # PNG frames, measured ~60% of raw
        warnings.append("AI upscaling invents detail: before delivering, compare faces, hands, text, logos and grain "
                        "with the original and with a Lanczos version (references/quality.md)")
    report = {"input": str(src), "output": str(out), "source": info, "delivery": {**size, "target": target},
              "method": method, "ffmpeg": {"path": tools["ffmpeg"], "version": tools["ffmpeg_version"],
                                           "licence": tools["ffmpeg_licence"], "encoder": tools["encoder"]},
              "credits_spent": 0, "frames_disk_estimate_mb": round(need / (1 << 20)) if need else 0,
              "warnings": warnings}
    if dry_run:
        return {"status": "planned", **report,
                "plan": [{"step": n, "command": c, "shell": shlex.join(c)} for n, c in plan],
                "note": f"nothing was run; {tag} is a new folder made in {workdir} at run time"}
    if need and shutil.disk_usage(workdir).free < need * 1.2:
        raise Error(f"about {need >> 20} MB of frames are needed in {workdir} and there is not enough free space; "
                    "choose another folder with --work")
    steps, started = [], time.monotonic()
    tmp = Path(tempfile.mkdtemp(prefix="hfd-upscale-", dir=workdir)) if chosen == "realesrgan" else None
    failure = None
    try:
        for name, cmd in plan:
            if tmp:
                cmd = [c.replace(tag, str(tmp)) for c in cmd]
                for sub in ("in", "up"):
                    (tmp / sub).mkdir(exist_ok=True)
            t0 = time.monotonic()
            code, _, err = _cmd(cmd)
            steps.append({"step": name, "command": cmd, "seconds": round(time.monotonic() - t0, 2), "exit": code})
            if code != 0:
                failure = f"{name} failed (exit {code}): {err.strip()[-600:] or 'no message'}"
                break
            if tmp and name == "extract frames":
                count = len(list((tmp / "in").glob("*.png")))
                if count != info["frames"]:
                    failure = f"extracted {count} frames, the source has {info['frames']}"
                    break
            if tmp and name == "AI upscale":
                count = len(list((tmp / "up").glob("*.png")))
                if count != info["frames"]:
                    failure = (f"the AI upscaler wrote {count} of {info['frames']} frames (it may not run on this "
                               f"machine's GPU): {err.strip()[-300:] or 'no message'}")
                    break
        if not failure:
            got = probe_media(partial, tools["ffprobe"], count=True)
            checks = _checks(info, got, size)
            report["checks"] = checks
            bad = [c["check"] for c in checks if not c["ok"]]
            if bad:
                failure = f"the output failed its checks: {', '.join(bad)}"
            else:
                os.replace(partial, out)
                report["output_bytes"] = out.stat().st_size
                # what a route plan uses to price the local time (budget --routes): this machine, this take
                report["seconds_per_frame"] = round(sum(x["seconds"] for x in steps) / max(info["frames"], 1), 3)
    finally:
        if partial.exists():
            partial.unlink()
        if tmp and not keep_frames:
            shutil.rmtree(tmp, ignore_errors=True)
    report.update({"steps": steps, "seconds_total": round(time.monotonic() - started, 2),
                   "peak_child_memory_mb": _peak_child_mb(), **({"frames_kept": str(tmp)} if tmp and keep_frames
                                                                else {})})
    if failure:
        report.update({"status": "failed", "error": failure, "original": "untouched"})
        if chosen == "realesrgan":
            again = ["python3", str(Path(__file__).resolve()), "upscale", str(src), "--out", str(out), "--target",
                     target, "--backend", "lanczos"]
            report["fallback"] = "conventional Lanczos scaling, named as such in its report: " + shlex.join(again)
        return report
    return {"status": "ok", **report}


def review_frames(frames, rate):
    """The frame numbers a review looks at: start, middle and end (0.2 s in from each edge, as references/quality.md
    takes them), and the middle frame's next one, for flicker."""
    if not isinstance(frames, int) or frames < 2:
        raise Error("a take needs at least 2 frames to be compared")
    edge = max(0, min(frames // 4, round(0.2 * float(fractions.Fraction(rate or "24")))))
    middle = frames // 2 if frames // 2 + 1 < frames else frames - 2
    return {"start": edge, "middle": middle, "next": middle + 1, "end": frames - 1 - edge}


def _metric(ffmpeg, cand, orig, w, h, kind):
    """SSIM of a candidate against the original scaled up (Lanczos), or the PSNR of their frame-to-frame differences
    (higher is steadier). Numbers to read beside the sheets, never a verdict."""
    ref = f"[1]scale={w}:{h}:flags=lanczos,setsar=1,format=rgb24"
    cnd = "[0]setsar=1,format=rgb24"
    if kind == "ssim":
        graph, pat = f"{cnd}[c];{ref}[r];[c][r]ssim", r"All:([0-9.]+)"
    else:
        graph, pat = f"{cnd},tblend=all_mode=difference[c];{ref},tblend=all_mode=difference[r];[c][r]psnr", \
            r"average:([0-9.]+|inf)"
    code, _, err = _cmd([ffmpeg, "-hide_banner", "-nostdin", "-i", str(cand), "-i", str(orig), "-lavfi", graph,
                         "-f", "null", "-"])
    m = re.search(pat, err)
    return (None if m.group(1) == "inf" else round(float(m.group(1)), 4)) if code == 0 and m else None


def compare(original, candidates, out, crops=()):
    """The sheets to judge an enhanced take by looking (#63): the original and each candidate side by side at the
    start, middle and end, 1:1 crops of the regions that matter, and two consecutive frames for flicker. With them,
    the checks of `upscale` against the original and two numbers. The verdict is left to the person who looks."""
    tools = upscale_tools()
    if tools["missing"]:
        raise Error(f"{' and '.join(tools['missing'])} not found: install FFmpeg; hfd.py installs nothing")
    original = Path(original).expanduser()
    files = [Path(c).expanduser() for c in candidates]
    if not files:
        raise Error("give at least one candidate after the original (the upscaled take, the Lanczos version...)")
    for f in [original] + files:
        if not f.is_file():
            raise Error(f"{f} is not a file")
    if len({f.resolve() for f in [original] + files}) != len(files) + 1:
        raise Error("the same file is given twice")
    out = Path(out).expanduser()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise Error(f"{out} exists and is not an empty folder; the sheets go to a new folder")
    regions = []
    for item in crops:
        m = BOX.fullmatch(item)
        x0, y0, x1, y1 = (float(v) for v in m.groups()[1:]) if m else (0, 0, 0, 0)
        if not m or not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise Error(f"--crop {item!r}: use name:x0,y0,x1,y1 with fractions from 0 to 1 (x0 < x1, y0 < y1)")
        regions.append((m.group(1), x0, y0, x1, y1))
    if not regions:
        regions = [("centre", 0.375, 0.375, 0.625, 0.625)]
    src = probe_media(original, tools["ffprobe"], count=True)
    infos = [probe_media(f, tools["ffprobe"], count=True) for f in files]
    w, h = max(i["width"] for i in infos), max(i["height"] for i in infos)
    pick = review_frames(src["frames"], src["rate"])
    labels = ["original"] + [f.stem for f in files]
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".frames-", dir=out))
    ff = [tools["ffmpeg"], "-hide_banner", "-v", "error", "-nostdin", "-y"]
    order = sorted(set(pick.values()))
    try:
        for k, f in enumerate([original] + files):
            # every column at the delivery size; the original enlarged by nearest neighbour, so its own pixels show
            sel = "+".join(f"eq(n\\,{n})" for n in order)
            code, _, err = _cmd(ff + ["-i", str(f), "-vf", f"select={sel},scale={w}:{h}:flags=neighbor,setsar=1",
                                      "-fps_mode", "passthrough", str(work / f"{k}_%d.png")])
            got = sorted(work.glob(f"{k}_*.png"))
            if code != 0 or len(got) != len(order):
                raise Error(f"{f}: could not take frames {order} ({err.strip()[-300:] or f'{len(got)} written'})")
            for j, n in enumerate(order, 1):
                (work / f"{k}_{j}.png").rename(work / f"{k}-f{n}.png")
        cols = len(labels)

        def sheet(name, frame_files, filt, layout):
            inputs = [a for p in frame_files for a in ("-i", str(p))]
            pre = ";".join(f"[{i}]{filt}[v{i}]" for i in range(len(frame_files)))
            stack = "".join(f"[v{i}]" for i in range(len(frame_files)))
            graph = pre + ";" + stack + (f"hstack=inputs={len(frame_files)}" if layout == "row" else
                                         f"xstack=inputs={len(frame_files)}:layout=" + layout)
            if len(frame_files) == 1:
                graph = f"[0]{filt}"
            dest = out / f"{name}.png"
            code, _, err = _cmd(ff + inputs + ["-filter_complex", graph, "-frames:v", "1", str(dest)])
            if code != 0:
                raise Error(f"could not build {dest.name}: {err.strip()[-300:]}")
            return dest

        sheets, gap = [], ",pad=iw+8:ih:0:0:white"   # a white line after each column, so the columns read apart
        tile = f"scale={min(w, 960)}:-2" + gap
        for moment in ("start", "middle", "end"):
            n = pick[moment]
            sheets.append({"file": str(sheet(f"{moment}-frame{n}", [work / f"{k}-f{n}.png" for k in range(cols)],
                                             tile, "row")), "what": f"the whole {moment} frame ({n}), scaled to fit",
                           "columns": labels})
            for name, x0, y0, x1, y1 in regions:
                box = f"crop={round((x1 - x0) * w)}:{round((y1 - y0) * h)}:{round(x0 * w)}:{round(y0 * h)}"
                sheets.append({"file": str(sheet(f"{moment}-{name}", [work / f"{k}-f{n}.png" for k in range(cols)],
                                                 box + gap, "row")), "what": f"{name} at 1:1, {moment} frame ({n})",
                               "columns": labels})
        name, x0, y0, x1, y1 = regions[0]
        box = f"crop={round((x1 - x0) * w)}:{round((y1 - y0) * h)}:{round(x0 * w)}:{round(y0 * h)}"
        a, b = pick["middle"], pick["next"]
        cw, ch = round((x1 - x0) * w) + 8, round((y1 - y0) * h) + 8
        layout = "|".join(f"{k * cw}_{r * ch}" for r in (0, 1) for k in range(cols))
        pair = [work / f"{k}-f{n}.png" for n in (a, b) for k in range(cols)]
        sheets.append({"file": str(sheet(f"flicker-{name}", pair, box + ",pad=iw+8:ih+8:0:0:white", layout)),
                       "what": f"{name} at 1:1, frame {a} above and frame {b} below: what changes between them that "
                               "does not move in the original is flicker", "columns": labels})
    finally:
        shutil.rmtree(work, ignore_errors=True)
    checks, metrics = {}, {}
    for f, info in zip(files, infos):
        checks[f.stem] = _checks(src, info, {"width": info["width"], "height": info["height"]})
        metrics[f.stem] = {"ssim_vs_original": _metric(tools["ffmpeg"], f, original, info["width"], info["height"],
                                                       "ssim"),
                           "temporal_psnr_vs_original": _metric(tools["ffmpeg"], f, original, info["width"],
                                                                info["height"], "temporal")}
    return {"status": "ready to look at", "original": str(original), "candidates": [str(f) for f in files],
            "delivery": {"width": w, "height": h}, "frames": pick, "sheets": sheets, "checks": checks,
            "metrics": metrics,
            "metrics_note": "against the original scaled up by Lanczos, so they favour the Lanczos version: on "
                            "the synthetic clips of #59 the AI scored lower while its text looked sharper. Read them "
                            "beside the sheets, never instead",
            "verdict": None,
            "next": "look at every sheet and judge as references/quality.md says (An upscaled take); no score for a "
                    "take nobody looked at"}


VERDICTS = ("pending", "accepted", "rejected")
APPROVALS = ("pending", "approved", "refused")


def _rel(path, base):
    """A path as the page links it: relative to the page's folder, so the project folder can move as a whole."""
    try:
        return Path(os.path.relpath(Path(path).resolve(), base.resolve())).as_posix()
    except ValueError:   # another drive on Windows
        return Path(path).resolve().as_uri()


def upscale_page(upscale_report, out, compare_report=None, routes_report=None, route=None, spent=None,
                 verdict="pending", approval="pending", notes=None, title=None):
    """The review page's section for an upscaled take (#64): one HTML file written from the JSON reports of `upscale`,
    `compare` and `budget --routes`. It states only what the reports and the operator give; a saving is estimated
    from quotes, and actual only from the credits the operator says were charged."""
    if verdict not in VERDICTS or approval not in APPROVALS:
        raise Error(f"--verdict must be one of {', '.join(VERDICTS)}; --approval one of {', '.join(APPROVALS)}")
    u = upscale_report
    if not isinstance(u, dict) or "status" not in u or "source" not in u or "delivery" not in u:
        raise Error("the first file must be the JSON report of hfd.py upscale (saved with > upscale.json)")
    if u["status"] == "planned":
        raise Error("that report is a --dry-run: nothing was upscaled yet")
    c = compare_report
    if c is not None and (not isinstance(c, dict) or "sheets" not in c):
        raise Error("--compare must be the JSON report of hfd.py compare")
    if verdict != "pending" and not c:
        raise Error("a verdict needs the sheets it was given on: add --compare (references/quality.md)")
    out = Path(out).expanduser()
    if out.suffix.lower() != ".html":
        raise Error("--out must be an .html file")
    if not out.parent.is_dir():
        raise Error(f"{out.parent} does not exist")
    base = out.parent
    esc = html.escape
    s, d, m = u["source"], u["delivery"], u.get("method") or {}
    rows, problems = [], []

    def row(k, v):
        rows.append(f"<tr><th>{esc(k)}</th><td>{esc(str(v))}</td></tr>")

    row("Source", f"{s['width']}×{s['height']}, {s.get('frames')} frames at {s.get('rate')} fps, "
                  f"{s.get('duration')} s, {len(s.get('audio') or [])} audio stream(s)")
    row("Delivery", f"{d['width']}×{d['height']} ({d.get('target')}, {d.get('aspect_ratio')}, stretch "
                    f"{d.get('stretch_percent')}%)")
    row("Method", m.get("kind", "?") + (f": {m['model']} ×{m['model_scale']}" if m.get("model") else ""))
    if m.get("program"):
        row("Program", m["program"])
    ff = u.get("ffmpeg") or {}
    row("FFmpeg", f"{ff.get('version')} ({ff.get('licence')}), encoder {ff.get('encoder')}")
    row("Processing time", f"{u.get('seconds_total')} s"
        + (f", {u['seconds_per_frame']} s a frame" if u.get("seconds_per_frame") else "")
        + (f", peak memory of the programs run {u['peak_child_memory_mb']} MB" if u.get("peak_child_memory_mb")
           else ""))
    row("Credits spent by the upscale", u.get("credits_spent", 0))
    estimated = actual = "not recorded"
    if routes_report is not None:
        rs = {r.get("name"): r for r in (routes_report.get("routes") or []) if isinstance(r, dict)} \
            if isinstance(routes_report, dict) else {}
        if route not in rs:
            names = ", ".join(map(str, rs)) or "none"
            raise Error(f"--route must name a route of the budget --routes report ({names})")
        cr = rs[route]["credits"]
        native = next((r for r in rs.values() if r.get("kind") == "native"), None)
        n = lambda v: int(v) if float(v).is_integer() else v   # 3000, not 3000.0
        if "saved_vs_native" in cr:
            estimated = f"{n(cr['saved_vs_native'])} credits against native ({route}, from the quotes)"
        if spent is not None and native:
            actual = (f"{n(round(native['credits']['total'] - spent, 2))} credits: native quoted "
                      f"{n(native['credits']['total'])}, {n(spent)} charged (as the operator confirmed)")
    elif route or spent is not None:
        raise Error("--route and --spent need --routes (the budget --routes report)")
    row("Credit saving, estimated", estimated)
    row("Credit saving, actual", actual)
    checks = u.get("checks") or []
    crow = "".join(f"<tr class={'ok' if x['ok'] else 'bad'}><td>{esc(x['check'])}</td><td>{esc(str(x['expected']))}"
                   f"</td><td>{esc(str(x['got']))}</td><td>{'yes' if x['ok'] else 'NO'}</td></tr>" for x in checks)
    if u["status"] == "failed":
        problems.append(f"The upscale failed: {u.get('error')}. The original is {u.get('original', 'untouched')}.")
        if u.get("fallback"):
            problems.append(f"Offered, not run: {u['fallback']}")
    problems += [w for w in u.get("warnings") or []]
    videos = [f"<figure><video controls preload=metadata src=\"{esc(_rel(u['input'], base))}\"></video>"
              f"<figcaption>original</figcaption></figure>"]
    if u["status"] == "ok" and Path(u["output"]).exists():
        videos.append(f"<figure><video controls preload=metadata src=\"{esc(_rel(u['output'], base))}\"></video>"
                      f"<figcaption>upscaled ({esc(m.get('kind', ''))})</figcaption></figure>")
    sheets = ""
    if c:
        for sh in c["sheets"]:
            sheets += (f"<figure><img loading=lazy src=\"{esc(_rel(sh['file'], base))}\" alt=\"{esc(sh['what'])}\">"
                       f"<figcaption>{esc(sh['what'])}. Columns: {esc(', '.join(sh['columns']))}</figcaption>"
                       "</figure>")
        metrics = "; ".join(f"{k}: SSIM {v.get('ssim_vs_original')}, frame-difference PSNR "
                            f"{v.get('temporal_psnr_vs_original')}" for k, v in (c.get("metrics") or {}).items())
        sheets += f"<p class=note>{esc(metrics)}. {esc(c.get('metrics_note', ''))}</p>"
        problems += [f"{k}: check failed: {x['check']}" for k, v in (c.get("checks") or {}).items() for x in v
                     if not x["ok"]]
    else:
        sheets = "<p class=bad>No comparison sheets yet: run hfd.py compare before judging (references/quality.md).</p>"
    judged = {"pending": "not judged yet: nobody has looked at the sheets", "accepted": "accepted",
              "rejected": "rejected: the original stays, see the notes"}[verdict]
    approved = {"pending": "waiting for the operator", "approved": "approved by the operator",
                "refused": "refused by the operator"}[approval]
    name = title or Path(u["input"]).stem
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Upscale review: {esc(name)}</title>
<style>body{{font:15px/1.45 system-ui,sans-serif;margin:24px;max-width:1400px}}
table{{border-collapse:collapse;margin:8px 0}}
th,td{{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}}figure{{margin:12px 0}}
img,video{{max-width:100%}}.videos{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}.bad{{color:#a00}}
.ok td:last-child{{color:#070}}.note{{color:#555}}</style></head><body>
<h1>Upscale review: {esc(name)}</h1>
<p><b>Status:</b> {esc(u['status'])} · <b>Verdict:</b> {esc(judged)} · <b>Approval:</b> {esc(approved)}</p>
{f"<p><b>Notes:</b> {esc(notes)}</p>" if notes else ""}
<div class=videos>{''.join(videos)}</div>
<h2>Take and processing</h2><table>{''.join(rows)}</table>
<h2>Checks against the source</h2><table><tr><th>Check</th><th>Expected</th><th>Got</th><th>OK</th></tr>{crow}</table>
<h2>Side by side</h2>{sheets}
<h2>Errors and limitations</h2>{''.join(f'<p>{esc(p)}</p>' for p in problems) or '<p>None reported.</p>'}
<p class=note>Written by hfd.py upscale-page from the reports of hfd.py upscale and compare. A saving is estimated from
the connector's quotes; it is actual only from the credits the operator confirms were charged.</p>
</body></html>
"""
    if out.exists() and out.read_text(encoding="utf-8", errors="replace").find("hfd.py upscale-page") < 0:
        raise Error(f"{out} exists and was not written by upscale-page; choose another name")
    out.write_text(page, encoding="utf-8")
    return {"page": str(out), "status": u["status"], "verdict": verdict, "approval": approval,
            "saving": {"estimated": estimated, "actual": actual},
            "next": "link this file from the project's review.html and open it for the operator"}


# --------------------------------------------------------------------------- CLI

def _models_cli(a):
    if a.import_files:
        return import_models(a.import_files, a.out, a.snapshot)
    if a.out:
        raise Error("--out only works with --import")
    cat = load_models(a.snapshot)
    ms = list(cat.get("models", {}).values())
    if a.id:
        m = cat.get("models", {}).get(a.id)
        if not m:
            raise Error(f"'{a.id}' is not in the snapshot of {cat.get('generated_at')}; check it live")
        return with_capabilities(m, cat)
    if a.type:
        ms = [m for m in ms if m["type"] == a.type]
    if a.search:
        terms = a.search.casefold().split()
        ms = [m for m in ms if all(t in json.dumps(m, ensure_ascii=False).casefold() for t in terms)]
    summary = []
    for m in sorted(ms, key=lambda m: (m["type"] or "", m["id"])):
        d = m.get("duration") or {}
        minimum, maximum = _duration_limits(d)
        dur = (f"{minimum}-{maximum} s" if maximum is not None else
               f"{d['options']} s" if d.get("options") else "?")
        summary.append({"id": m["id"], "name": m["name"], "type": m["type"], "duration": dur,
                        "generated_at": m.get("generated_at") or cat.get("generated_at"),
                        "audio": bool(m.get("audio") or m.get("audio_in_tags")),
                        "start_image": "start_image" in m["media"],
                        "end_image": "end_image" in m["media"],
                        "elements": with_capabilities(m, cat)["elements"],
                        "soul": "soul_id" in (m.get("parameters") or []),
                        "modes": m.get("modes")})
    return {"generated_at": cat.get("generated_at"), "count": len(summary), "models": summary}


BOX = re.compile(r"([A-Za-z0-9_-]{1,40}):([0-9.]+),([0-9.]+),([0-9.]+),([0-9.]+)")


def crop(sheet, folder, boxes, margin=0.01):
    """ffmpeg commands that crop each frame of a sketch sheet (Phase A → Phase B, references/preproduction.md).

    Each box is name:x0,y0,x1,y1 in fractions of the width and the height (0 to 1), noted by looking at the sheet;
    the margin removes the drawn frame border. It runs nothing: it returns the commands, which do not overwrite an
    existing file (-n).
    """
    if not 0 <= margin < 0.2:
        raise Error("--margin must be between 0 and 0.2")
    errors, commands, names = [], [], set()
    for item in boxes:
        m = BOX.fullmatch(item)
        if not m:
            errors.append(f"{item!r}: use name:x0,y0,x1,y1, with fractions from 0 to 1 and a name with only letters, "
                          "digits, _ and -")
            continue
        name = m.group(1)
        try:
            x0, y0, x1, y1 = (float(v) for v in m.groups()[1:])
        except ValueError:
            errors.append(f"{item!r}: a coordinate that is not a number")
            continue
        if name in names:
            errors.append(f"{name}: repeated name")
            continue
        names.add(name)
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            errors.append(f"{name}: the box needs 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1")
            continue
        w, h = x1 - x0 - 2 * margin, y1 - y0 - 2 * margin
        if w <= 0.02 or h <= 0.02:
            errors.append(f"{name}: box too small after removing the frame margin")
            continue
        filt = f"crop=w=iw*{w:.4f}:h=ih*{h:.4f}:x=iw*{x0 + margin:.4f}:y=ih*{y0 + margin:.4f}"
        cmd = ["ffmpeg", "-v", "error", "-n", "-i", str(sheet), "-vf", filt, "-frames:v", "1",
               str(Path(folder) / f"{name}.png")]
        commands.append({"frame": name, "command": cmd, "shell": shlex.join(cmd)})
    return {"errors": errors, "folder": str(folder), "commands": commands,
            "reminder": "create the folder first; check each crop before sending it as a reference"}


def main(argv=None):
    argv = translate_argv(list(sys.argv[1:] if argv is None else argv))
    ap = _Parser(prog="hfd", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--snapshot", help="models snapshot to use instead of data/models.json")
    for name in ("validate", "compile", "score"):
        s = sub.add_parser(name, parents=[common] if name != "score" else [])
        s.add_argument("file")
        if name == "compile":
            s.add_argument("--text", action="store_true", help="only the prompts, ready to copy")
    s = sub.add_parser("budget")
    s.add_argument("file", nargs="?")
    s.add_argument("--shots", type=int)
    s.add_argument("--test-cost", type=float)
    s.add_argument("--final-cost", type=float)
    s.add_argument("--attempts", type=int)
    s.add_argument("--reserve", type=float, default=20.0)
    s.add_argument("--prices", nargs="?", const="", metavar="TABLE",
                   help="fill the shots without a price from today's table (default .higgsfield-director/prices.json)")
    s.add_argument("--snapshot", help="models snapshot to use instead of data/models.json")
    s.add_argument("--routes", metavar="ROUTES",
                   help="compare the routes to the delivery resolution (native, local AI, Lanczos, paid upscale)")
    s = sub.add_parser("prices", help="the day's price table: --plan the free quotes, --import the answers, or read it")
    s.add_argument("--plan", action="store_true", help="list the estimate requests that make the table")
    s.add_argument("--type", choices=["video", "image", "all"], default="video")
    s.add_argument("--models", help="comma-separated model ids, instead of the default list")
    s.add_argument("--duration", type=float, default=5, help="seconds quoted for a video (default 5)")
    s.add_argument("--import", dest="import_file", metavar="ANSWERS",
                   help="the estimates' answers (JSON): [{\"params\": ..., \"credits\": N}], or only the credits "
                        "in the plan's order, with --plan-file")
    s.add_argument("--plan-file", metavar="PLAN", help="the saved output of prices --plan that a list of credits answers")
    s.add_argument("--file", help="default: .higgsfield-director/prices.json in the current folder")
    s.add_argument("--snapshot", help="models snapshot to use instead of data/models.json")
    s = sub.add_parser("optics")
    s.add_argument("values", nargs="+", type=float)
    s = sub.add_parser("export", parents=[common])
    s.add_argument("file")
    s.add_argument("folder")
    s = sub.add_parser("models", parents=[common])
    s.add_argument("--type", choices=["video", "image", "audio", "3d"])
    s.add_argument("--search")
    s.add_argument("--id")
    s.add_argument("--import", dest="import_files", nargs="+", metavar="LIST",
                   help="models_explore list responses (JSON)")
    s.add_argument("--out", help="where to write the new snapshot (required with --import)")
    s = sub.add_parser("preferences")
    s.add_argument("--mode", choices=WORK_MODES)
    s.add_argument("--calibrate", choices=CALIBRATE)
    s.add_argument("--file", help="default: .higgsfield-director/preferences.json in the current folder")
    s = sub.add_parser("blind")
    s.add_argument("--with", dest="with_file", required=True, help="requests of the condition WITH the skill (JSON)")
    s.add_argument("--without", dest="without_file", required=True,
                   help="requests of the condition WITHOUT the skill (JSON)")
    s.add_argument("--out", required=True, help="new folder for blind-requests.json and blind-key.json")
    s = sub.add_parser("result")
    s.add_argument("--key", required=True)
    s.add_argument("--vote", required=True, choices=["X", "Y", "tie"])
    s.add_argument("--category", required=True, choices=CATEGORIES)
    s.add_argument("--model", required=True)
    s.add_argument("--shots", required=True, type=int, help="shots per condition")
    s.add_argument("--cost", required=True, type=float, help="credits spent on the whole calibration")
    s.add_argument("--version", required=True, help="skill version tested, like 5.1.0 or 5.1.0+<commit>")
    s.add_argument("--reference", action="store_true", help="the shots used a reference image")
    s.add_argument("--reason", help="the reason for the vote, in a few words, approved by the person")
    s.add_argument("--evaluation-x")
    s.add_argument("--evaluation-y")
    s.add_argument("--rater", choices=["blind-auto", "person", "none"], help="who gave the scores")
    s.add_argument("--first", choices=["X", "Y", "together"], help="which one the person saw first")
    s.add_argument("--date")
    s.add_argument("--out", required=True, help="new file in calibration/")
    s = sub.add_parser("crop", help="ffmpeg commands that crop a sketch sheet into frames")
    s.add_argument("sheet")
    s.add_argument("folder")
    s.add_argument("boxes", nargs="+", metavar="name:x0,y0,x1,y1")
    s.add_argument("--margin", type=float, default=0.01, help="fraction removed from each side (the frame border)")
    s = sub.add_parser("upscale", help="enlarge an approved take to the delivery size, locally, and check it")
    s.add_argument("input")
    s.add_argument("--out", required=True, help="the new file (.mp4, .mov or .mkv); the input is never written over")
    s.add_argument("--target", default="1080p", choices=list(UPSCALE_TARGETS), help="the short side (default 1080p)")
    s.add_argument("--backend", default="auto", choices=UPSCALE_BACKENDS,
                   help="auto: AI if installed, else Lanczos, named as such (default)")
    s.add_argument("--backend-path", help=f"the {REALESRGAN} program or its folder (default: HFD_REALESRGAN or PATH)")
    s.add_argument("--model", default=REALESRGAN_MODEL, help=f"AI model (default {REALESRGAN_MODEL})")
    s.add_argument("--dry-run", action="store_true", help="probe and print the plan; run nothing, write nothing")
    s.add_argument("--force", action="store_true", help="replace --out if it exists")
    s.add_argument("--work", help="folder for the temporary frames (default: the output's folder)")
    s.add_argument("--keep-frames", action="store_true", help="keep the frames folder after the run")
    s = sub.add_parser("compare", help="sheets to judge an upscaled take against its original, by looking")
    s.add_argument("original")
    s.add_argument("candidates", nargs="+", help="the upscaled take, the Lanczos version, a native take...")
    s.add_argument("--out", required=True, help="a new (or empty) folder for the sheets")
    s.add_argument("--crop", action="append", default=[], metavar="name:x0,y0,x1,y1",
                   help="a region to see at 1:1 (a face, a logo, the product), in fractions; default the centre")
    s = sub.add_parser("upscale-page", help="the review page's section for an upscaled take, from the reports")
    s.add_argument("upscale_report", help="the JSON report of hfd.py upscale")
    s.add_argument("--out", required=True, help="the .html file to write, in the project's review folder")
    s.add_argument("--compare", help="the JSON report of hfd.py compare")
    s.add_argument("--routes", help="the JSON report of hfd.py budget --routes")
    s.add_argument("--route", help="the route this take followed, as named in --routes")
    s.add_argument("--spent", type=float, help="credits actually charged for the take, as the operator confirmed")
    s.add_argument("--verdict", default="pending", choices=VERDICTS, help="after looking at the sheets")
    s.add_argument("--approval", default="pending", choices=APPROVALS, help="the operator's, never assumed")
    s.add_argument("--notes", help="what was seen, and why the verdict")
    s.add_argument("--title")
    a = ap.parse_args(argv)
    try:
        return _run(a)
    except Error as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as e:  # never a traceback with code 1, which the agent would read as a "content error"
        if os.environ.get("HFD_DEBUG"):
            raise
        print(json.dumps({"error": f"input out of the expected format or internal failure ({type(e).__name__}: "
                                   f"{e}); run it again with HFD_DEBUG=1 to see the traceback"}, ensure_ascii=False),
              file=sys.stderr)
        return 2


class _Parser(argparse.ArgumentParser):
    """Usage errors come out as JSON on stderr with exit 2, like every other error."""

    def error(self, message):
        print(json.dumps({"error": f"{self.prog}: {message}"}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)


def _fill_from_table(p, file, catalog):
    """The project's shots, with the ones that have no price filled from today's table."""
    table = prices(file or None)
    if not table.get("defined"):
        raise Error("no price table: " + table["next"])
    if not table["today"]:
        raise Error(table["next"])
    m = catalog.get("models", {}).get(p.get("model"))
    if not isinstance(m, dict):
        raise Error(f"model {p.get('model')!r} is not in the snapshot; the table cannot price it")
    param, _ = _tier(m)
    # the project's resolution goes out as the model's resolution (or quality) parameter; without one, the model's
    # default applies. A tier set by 'mode' (Kling 3.0's std/pro/4k) is not sent by compile, so it stays unknown.
    tier = (p.get("resolution") or (m.get("resolution") or {}).get("default")) if param and param != "mode" else None
    shots, filled = [], []
    for t in p.get("shots") or []:
        if isinstance(t, dict) and not (is_number(t.get("test_cost")) and is_number(t.get("final_cost"))):
            dur = t.get("duration") if m["type"] == "video" else 1
            if not is_number(dur) or dur <= 0:
                raise Error(f"{t.get('id')}: no duration, so the table cannot price it")
            test, final = price_from_table(table, m["id"], tier, dur)
            t = {**t, "test_cost": test, "final_cost": final}
            filled.append(str(t.get("id")))
        shots.append(t)
    return shots, filled


def _run(a):
    loaded = []  # warnings about the input files (old names), put before the command's own warnings
    if a.cmd == "validate":
        p = load_project(a.file, loaded)
        r = validate(p, load_models(a.snapshot, loaded))
        r["warnings"] = loaded + r["warnings"]
        code = 1 if r["errors"] else 0
    elif a.cmd == "compile":
        p = load_project(a.file, loaded)
        r = compile_project(p, load_models(a.snapshot, loaded))
        r["warnings"] = loaded + r["warnings"]
        code = 1 if r.get("errors") else 0
        if a.text and not code:
            for t in r["shots"]:
                print(f"## {t['id']}\n{t['prompt']}\n\nparameters: {json.dumps(t['parameters'], ensure_ascii=False)}\n")
            for w in r["warnings"]:
                print(f"WARNING: {w}")
            return 0
    elif a.cmd == "budget" and a.routes:
        if a.file:
            raise Error("use a project or --routes, not both")
        r = routes_budget(read_json(a.routes))
        code = 0
    elif a.cmd == "budget":
        if a.file:
            p = load_project(a.file, loaded)
            if not isinstance(p, dict):
                raise Error("the project must be a JSON object")
            shots, filled = p.get("shots"), []
            if a.prices is not None:
                shots, filled = _fill_from_table(p, a.prices, load_models(a.snapshot, loaded))
            r = budget(shots, a.reserve, a.attempts)
            if filled:
                r["planning"] = True
                r["warnings"].append(f"planned from the price table of {_dt.date.today().isoformat()} "
                                     f"({', '.join(filled)}): price per second times the duration, the draft at the "
                                     "model's cheapest tier; quote the exact requests before the ok")
                r["reminder"] = PRICE_REMINDER
            r["warnings"] = loaded + r["warnings"]
        else:
            if a.shots is None or a.test_cost is None or a.final_cost is None:
                raise Error("use a project.json or --shots, --test-cost and --final-cost")
            if not 1 <= a.shots <= 10000:
                raise Error("--shots must be between 1 and 10000")
            n = a.attempts if a.attempts is not None else 2
            r = budget([{"id": f"T{i + 1:02}", "test_cost": a.test_cost, "final_cost": a.final_cost,
                         "attempts": n} for i in range(a.shots)], a.reserve)
        code = 0
    elif a.cmd == "prices":
        if a.plan and a.import_file:
            raise Error("use --plan or --import, not both")
        cat = load_models(a.snapshot, loaded)
        if a.plan:
            ids = [x.strip() for x in a.models.split(",") if x.strip()] if a.models else None
            dur = int(a.duration) if float(a.duration).is_integer() else a.duration
            r = price_plan(cat, a.type, ids, dur)
        else:
            r = prices(a.file, a.import_file, cat, a.plan_file)
        if loaded:
            r["warnings"] = loaded
        code = 0
    elif a.cmd == "optics":
        if len(a.values) not in (2, 3):
            raise Error("usage: optics <mm> <distance_m> [aperture]")
        r = optics(*a.values)
        code = 0
    elif a.cmd == "export":
        p = load_project(a.file, loaded)
        catalog = load_models(a.snapshot, loaded)
        try:
            r = export(p, a.folder, catalog)
        except OSError as e:
            raise Error(f"could not write to {a.folder}: {e}")
        r["warnings"] = loaded + r["warnings"]
        code = 1 if r.get("errors") else 0
    elif a.cmd == "score":
        r = score(load_evaluation(a.file))
        code = 0
    elif a.cmd == "preferences":
        r = preferences(a.file, a.mode, a.calibrate)
        code = 0
    elif a.cmd == "blind":
        r = blind(read_json(a.with_file), read_json(a.without_file), a.out)
        code = 1 if r["errors"] else 0
    elif a.cmd == "result":
        cost = int(a.cost) if a.cost == int(a.cost) else a.cost
        rec, errors = result(load_key(a.key), a.vote, a.category, a.model, a.shots, cost, a.version,
                             a.reference, a.reason, load_evaluation(a.evaluation_x) if a.evaluation_x else None,
                             load_evaluation(a.evaluation_y) if a.evaluation_y else None, a.rater, a.date,
                             a.first)
        if not errors:
            dest = Path(a.out)
            if dest.exists():
                raise Error(f"{dest} already exists; choose another name")
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            except OSError as e:
                raise Error(f"could not write {dest}: {e}")
        r = {"errors": errors, "record": rec, "file": None if errors else str(a.out),
             "reminder": "the person reads the whole record before any PR"}
        code = 1 if errors else 0
    elif a.cmd == "crop":
        r = crop(a.sheet, a.folder, a.boxes, a.margin)
        code = 1 if r["errors"] else 0
    elif a.cmd == "upscale-page":
        r = upscale_page(read_json(a.upscale_report), a.out, read_json(a.compare) if a.compare else None,
                         read_json(a.routes) if a.routes else None, a.route, a.spent, a.verdict, a.approval, a.notes,
                         a.title)
        code = 0
    elif a.cmd == "compare":
        r = compare(a.original, a.candidates, a.out, a.crop)
        code = 0
    elif a.cmd == "upscale":
        r = upscale(a.input, a.out, a.target, a.backend, a.backend_path, a.model, a.dry_run, a.force, a.work,
                    a.keep_frames)
        code = 0 if r["status"] in ("ok", "planned") else 1
    else:
        r = _models_cli(a)
        code = 0
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
