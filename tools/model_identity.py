#!/usr/bin/env python3
"""Model identity and the freshness of the pictures that show it (EC-4, issue #108).

One identity names the geometry every current-facing representation shows: the approved geometry baseline
(`references/baselines.json`) and a digest of its geometry fingerprint. A published site's geometry equals that baseline, because
`web_export.pipeline_record` takes only a pipeline run whose fingerprint diff against it is empty; so the viewer, the Godot package
and release.json carry the baseline's identity, and a source commit that leaves the geometry alone keeps it.

A picture of the model (web/thumbs/thumbs.json, class MODEL) records the identity it was made from. It is CURRENT while that digest
is the baseline's, so a change that leaves the geometry alone reuses it; HISTORICAL when its record names the configuration it shows
(its chip says so); otherwise STALE or UNRECORDED, and a release build fails. The digest covers the placed geometry the fingerprint
records, not materials or the look: a visible change of those still needs the pictures captured again.

The person has a version of their own (`figure`): a digest of the crew recipes, outfits and colours and of the code that dresses them.
A picture that shows a person (SHOWS_A_PERSON, of any class) also records it, and is STALE once the figure changes; no label excuses it.

  python3 tools/model_identity.py                    # the current identity and every model picture's freshness
  python3 tools/model_identity.py --live <site url>  # the deployed release.json and thumbs.json against this checkout
"""
import argparse
import hashlib
import json
import sys
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINES = 'references/baselines.json'
THUMBS = 'web/thumbs/thumbs.json'
DIGEST_CHARS = 12
SHOWS_A_PERSON = ('aboard-inside', 'aboard-outside', 'sim-flight', 'sim-first-ignition')
CREW_TABLES = ('human', 'outfit', 'crew_palette')
DRESSING_CODE = ('src/wayfarer/build/outfit.py', 'src/wayfarer/build/eva_geometry.py')


def fingerprint_digest(fingerprint):
    """Canonical JSON of the geometry fingerprint, so the digest depends on the geometry, not on the file's layout."""
    text = json.dumps(fingerprint, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()[:DIGEST_CHARS]


def baseline_identity(baseline_dir):
    fingerprint = json.loads((Path(baseline_dir) / 'geometry_fingerprint.json').read_text())
    digest = fingerprint_digest(fingerprint)
    return {'contract': 'WF_MODEL_IDENTITY', 'baseline': Path(baseline_dir).name, 'id': f'{Path(baseline_dir).name}@{digest}', 'digest': digest}


def figure_digest(crew, eva_suit, dressing_code):
    """The person as drawn: who they are, what they wear, its colours and the code that makes the clothes."""
    text = json.dumps([{k: crew[k] for k in CREW_TABLES}, eva_suit, dressing_code], sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()[:DIGEST_CHARS]


def current(root=ROOT):
    """The approved model: the current baseline and its digest, and the version of the people on board."""
    root = Path(root)
    table = lambda name: tomllib.loads((root / 'data' / name).read_text())
    return {**baseline_identity(root / json.loads((root / BASELINES).read_text())['current']),
            'figure': figure_digest(table('characters.toml'), table('eva_suit.toml'), [(root / p).read_text() for p in DRESSING_CODE])}


def picture_state(name, record, identity):
    model = record.get('model') or {}
    recorded = model.get('identity') or {}
    row = {'picture': name, 'expected': identity['digest'], 'recorded': recorded.get('digest'), 'baseline': recorded.get('baseline')}
    if recorded.get('digest') == identity['digest']:
        return {**row, 'state': 'CURRENT'}
    if model.get('historical'):
        return {**row, 'state': 'HISTORICAL', 'label': model['historical']}
    return {**row, 'state': 'STALE' if recorded else 'UNRECORDED'}


def figure_state(name, record, identity):
    shown = record.get('figure')
    return {'picture': name, 'expected': identity['figure'], 'recorded': shown, 'baseline': 'figure',
            'state': 'CURRENT' if shown == identity['figure'] else 'STALE' if shown else 'UNRECORDED'}


def freshness(thumbs, identity):
    """Every model picture's state against the identity, and that of every picture of a person against the figure; `fresh` only when
    each one is CURRENT or labelled HISTORICAL."""
    pictures = sorted(thumbs['thumbs'].items())
    rows = [picture_state(name, record, identity) for name, record in pictures if record['class'] == 'MODEL']
    if 'figure' in identity:
        rows += [figure_state(name, record, identity) for name, record in pictures if name in SHOWS_A_PERSON]
    return {'model': identity['id'], 'figure': identity.get('figure'), 'fresh': all(r['state'] in ('CURRENT', 'HISTORICAL') for r in rows), 'pictures': rows}


def problems(report):
    return [f"{r['picture']}: {r['state']} (shows {r['baseline']} {r['recorded']}, current {r['expected']}): "
            'recapture it (tools/thumbs.py) or label the configuration it shows (model.historical)'
            for r in report['pictures'] if r['state'] not in ('CURRENT', 'HISTORICAL')]


def check(root=ROOT):
    root = Path(root)
    return freshness(json.loads((root / THUMBS).read_text()), current(root))


def live(url, root=ROOT):
    """The deployed site against this checkout: release.json names this model and its pictures are fresh for it."""
    url = url if url.endswith('/') else url + '/'
    fetch = lambda path: json.loads(urllib.request.urlopen(urllib.request.Request(url + path, headers={'Cache-Control': 'no-cache'})).read())
    identity, release, thumbs = current(root), fetch('release.json'), fetch('thumbs/thumbs.json')
    deployed = (release.get('model') or {}).get('identity') or {}
    report = freshness(thumbs, identity)
    report['deployed_model'] = deployed.get('id')
    report['identity_matches'] = deployed.get('id') == identity['id']
    report['result'] = 'PASS' if report['identity_matches'] and report['fresh'] else 'FAIL'
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--live', metavar='URL', help='check a deployed site against this checkout')
    a = ap.parse_args()
    report = live(a.live) if a.live else {**check(), 'result': None}
    if not a.live:
        report['result'] = 'PASS' if report['fresh'] else 'FAIL'
    print(json.dumps(report, indent=1))
    return 0 if report['result'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
