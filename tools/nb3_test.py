#!/usr/bin/env python3
"""Nano Banana 3 test runner (Todd's go, Dec 10, 2026: "$5 cap", Wobblebop site and social pictures only, never in
the game). Runs each step of nb3/plan.json once against Google's Interactions API with the GEMINI_API_KEY secret
(sent only as a request header, scrubbed from every saved text, never printed), saves the pictures under nb3/out/
and adds what each call cost to nb3/out/ledger.json. The spend cap is code: a step whose worst case would take the
ledger past CAP_USD is refused before anything is sent. Standard library only.

Prices (two third-party pages, Dec 10, 2026; not on Google's own pricing page yet): one output picture is $0.0336 at
1K, $0.0504 at 2K, $0.113 at 4K, $0.3402 at 8K; text and thinking tokens $7.50 per million. Input tokens are counted at
a cautious $4 per million because no page gave that number.

  python3 tools/nb3_test.py            run every step not yet done
  python3 tools/nb3_test.py --selftest offline checks (cap, mask maker, picture finder)
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import struct
import sys
import time
import zlib
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = 'https://generativelanguage.googleapis.com/v1beta/interactions'
MODEL = 'gemini-nano-banana-3'
CAP_USD = 4.00  # of Todd's $5; the rest is kept for the Recraft side and any slack in the price guesses
PICTURE_USD = {'1K': 0.0336, '2K': 0.0504, '4K': 0.113, '8K': 0.3402}
TOKEN_USD = 7.50 / 1e6
INPUT_USD = 4.00 / 1e6
ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / 'nb3' / 'plan.json'
OUT = ROOT / 'nb3' / 'out'
LEDGER = OUT / 'ledger.json'
MIME = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
EXT = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/svg+xml': 'svg'}


def worst_case(step: dict) -> float:
    """The most a step could cost, counted before it is sent."""
    size = step.get('price_size', '1K')
    thinking = 0.06 if (step.get('generation_config') or {}).get('thinking_level') == 'high' else 0.02
    return round(step.get('max_pictures', 1) * PICTURE_USD[size] + thinking + 0.01 * len(step.get('inputs', [])) + 0.01, 4)


def refusal(spent: float, step: dict, cap: float = CAP_USD) -> str | None:
    cost = worst_case(step)
    if spent + cost > cap:
        return f'refused: ${spent:.4f} spent, this step could cost ${cost:.4f}, the cap is ${cap:.2f}'
    return None


def png_size(data: bytes) -> tuple[int, int]:
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not a PNG')
    return struct.unpack('>II', data[16:24])


def mask_png(width: int, height: int, box: list[float]) -> bytes:
    """A lossless grayscale PNG the size of the base picture: white (edit) inside box, black (keep) elsewhere.
    box is [left, top, right, bottom] as fractions of the picture."""
    x0, y0, x1, y1 = int(box[0] * width), int(box[1] * height), int(box[2] * width), int(box[3] * height)
    black, row_in = b'\x00' * width, b'\x00' * x0 + b'\xff' * (x1 - x0) + b'\x00' * (width - x1)
    raw = b''.join(b'\x00' + (row_in if y0 <= y < y1 else black) for y in range(height))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 0, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def pictures(resp: dict) -> list[tuple[str, bytes]]:
    """Every picture the model returned, once each: output_image, outputs[] and the content of model output steps.
    Input steps are skipped so a reference picture is never counted as made."""
    found, seen = [], set()

    def take(item):
        if isinstance(item, dict) and isinstance(item.get('data'), str) and len(item['data']) > 100:
            mime = item.get('mime_type') or item.get('mimeType') or 'image/png'
            if not (mime.startswith('image/')):
                return
            data = base64.b64decode(item['data'])
            h = hashlib.sha256(data).hexdigest()
            if h not in seen:
                seen.add(h)
                found.append((mime, data))
    take(resp.get('output_image'))
    for item in resp.get('outputs') or []:
        take(item)
    for step in resp.get('steps') or []:
        if 'input' in str(step.get('type', '')):
            continue
        for item in step.get('content') or []:
            take(item)
    return found


def tokens(usage, keys=('thought', 'thinking', 'text')) -> int:
    """Sum the numeric usage fields whose names hold one of keys (field names vary between API revisions)."""
    total = 0
    if isinstance(usage, dict):
        for k, v in usage.items():
            if isinstance(v, (int, float)) and any(w in k.lower() for w in keys) and 'image' not in k.lower():
                total += int(v)
    return total


def slim(obj, key: str):
    """The response without picture data, long strings or the key, for the saved record."""
    if isinstance(obj, dict):
        return {k: ('<%d chars>' % len(v) if isinstance(v, str) and len(v) > 300 else slim(v, key)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [slim(v, key) for v in obj]
    if isinstance(obj, str) and key:
        return obj.replace(key, '[key]')
    return obj


def load_image(ref: dict) -> tuple[str, bytes]:
    if 'file' in ref:
        p = ROOT / ref['file']
        if '..' in ref['file'] or not ref['file'].startswith('nb3/'):
            raise ValueError('inputs come only from nb3/')
        return MIME[p.suffix.lower()], p.read_bytes()
    done = json.loads((OUT / f"{ref['from']}.json").read_text())
    pick = done['files'][ref.get('index', 0)]
    p = OUT / pick
    return MIME[p.suffix.lower()], p.read_bytes()


def body_for(step: dict, prev: dict) -> dict:
    parts = []
    for ref in step.get('inputs', []):
        mime, data = load_image(ref)
        item = {'type': 'image', 'mime_type': mime, 'data': base64.b64encode(data).decode()}
        if ref.get('role'):
            item['annotations'] = [{'type': 'image_metadata', 'reference_type': ref['role']}]
        parts.append(item)
        if ref.get('role') == 'base_image' and step.get('mask_box'):
            w, h = png_size(data)
            mask = mask_png(w, h, step['mask_box'])
            (OUT / f"{step['id']}-mask.png").write_bytes(mask)
            parts.append({'type': 'image', 'mime_type': 'image/png', 'data': base64.b64encode(mask).decode(),
                          'annotations': [{'type': 'image_metadata', 'reference_type': 'mask'}]})
    if step.get('prompt'):
        parts.append({'type': 'text', 'text': step['prompt']})
    body = {'model': MODEL, 'input': parts if (len(parts) > 1 or not step.get('prompt')) else step['prompt']}
    for k in ('response_format', 'generation_config', 'response_modalities'):
        if k in step:
            body[k] = step[k]
    if step.get('previous'):
        body['previous_interaction_id'] = prev[step['previous']]
    return body


def send(body: dict, key: str, revision: str | None) -> tuple[int, dict | str, float]:
    headers = {'Content-Type': 'application/json', 'x-goog-api-key': key}
    if revision:
        headers['Api-Revision'] = revision
    start = time.time()
    try:
        with urlopen(Request(API, data=json.dumps(body).encode(), headers=headers, method='POST'), timeout=420) as r:
            return r.status, json.loads(r.read()), time.time() - start
    except HTTPError as e:
        return e.code, e.read().decode('utf8', 'replace').replace(key, '[key]')[:2000], time.time() - start
    except (URLError, TimeoutError, OSError) as e:
        return 0, str(e).replace(key, '[key]')[:500], time.time() - start


def run() -> int:
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key:
        print('no GEMINI_API_KEY in this run; nothing sent')
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN.read_text())
    ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {'cap_usd': CAP_USD, 'calls': [], 'spent_usd': 0.0}
    prev = {}
    for p in OUT.glob('*.json'):
        if p.name != 'ledger.json':
            rec = json.loads(p.read_text())
            if rec.get('interaction_id'):
                prev[rec['step']] = rec['interaction_id']
    rerun = set(plan.get('rerun', []))
    for step in plan['steps']:
        sid = step['id']
        rec_path = OUT / f'{sid}.json'
        if rec_path.exists() and sid not in rerun:
            continue
        needs = [r['from'] for r in step.get('inputs', []) if 'from' in r] + ([step['previous']] if step.get('previous') else [])
        missing = [n for n in needs if not (OUT / f'{n}.json').exists() or not json.loads((OUT / f'{n}.json').read_text()).get('files')]
        if missing or (step.get('previous') and step['previous'] not in prev):
            print(f'{sid}: skipped, needs {missing or step["previous"]}')
            continue
        no = refusal(ledger['spent_usd'], step)
        if no:
            print(f'{sid}: {no}')
            break
        attempts = [step] + [{**step, **alt} for alt in step.get('alternates', [])]
        for n, attempt in enumerate(attempts):
            status, resp, secs = send(body_for(attempt, prev), key, attempt.get('api_revision'))
            if status != 400:
                break  # a 400 is refused before any work and costs nothing; only then is the next shape tried
            print(f'{sid}: shape {n + 1} refused (400): {str(resp)[:300]}')
        rec = {'step': sid, 'what': step.get('what', ''), 'http': status, 'seconds': round(secs, 1), 'attempt': n + 1,
               'worst_case_usd': worst_case(step), 'files': []}
        cost = 0.0
        if status == 200 and isinstance(resp, dict):
            rec['interaction_id'] = resp.get('id')
            usage = resp.get('usage') or resp.get('usage_metadata') or {}
            pics = pictures(resp)
            for i, (mime, data) in enumerate(pics):
                name = f'{sid}.{EXT.get(mime, "bin")}' if len(pics) == 1 else f'{sid}-{i}.{EXT.get(mime, "bin")}'
                (OUT / name).write_bytes(data)
                rec['files'].append(name)
            billed = sum(1 for m, _ in pics if m != 'image/svg+xml')
            cost = billed * PICTURE_USD[step.get('price_size', '1K')] + tokens(usage) * TOKEN_USD + tokens(usage, ('input', 'prompt')) * INPUT_USD
            if not usage:
                cost = max(cost, worst_case(step))  # no usage numbers: count the worst case
            rec['usage'] = usage
            rec['text'] = [c.get('text', '').replace(key, '[key]')[:1500] for s in resp.get('steps') or [] if 'input' not in str(s.get('type', ''))
                           for c in (s.get('content') or []) if isinstance(c, dict) and c.get('type') == 'text']
            rec['response'] = slim(resp, key)
        else:
            rec['error'] = resp if isinstance(resp, str) else slim(resp, key)
        rec['cost_usd'] = round(cost, 4)
        rec_path.write_text(json.dumps(rec, indent=2) + '\n')
        ledger['calls'].append({'step': sid, 'http': status, 'cost_usd': rec['cost_usd'], 'pictures': len(rec['files']),
                                'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        ledger['spent_usd'] = round(sum(c['cost_usd'] for c in ledger['calls']), 4)
        LEDGER.write_text(json.dumps(ledger, indent=2) + '\n')
        if rec.get('interaction_id'):
            prev[sid] = rec['interaction_id']
        print(f'{sid}: http {status}, {len(rec["files"])} pictures, ${rec["cost_usd"]:.4f}, {secs:.0f}s; total ${ledger["spent_usd"]:.4f}')
        if status in (401, 403, 429):
            print('stopping: the key was refused or is out of quota')
            break
    return 0


def selftest() -> int:
    step = {'price_size': '2K', 'max_pictures': 5, 'generation_config': {'thinking_level': 'high'}, 'inputs': [{}]}
    assert abs(worst_case(step) - (5 * 0.0504 + 0.06 + 0.01 + 0.01)) < 1e-9
    assert refusal(3.70, step) and not refusal(0.0, step)
    m = mask_png(40, 20, [0.5, 0.0, 1.0, 0.5])
    assert png_size(m) == (40, 20)
    raw = zlib.decompress(m[m.index(b'IDAT') + 4:m.index(b'IEND') - 8])
    assert raw[1] == 0 and raw[1 + 39] == 255 and raw[41 * 15 + 1 + 39] == 0
    b = base64.b64encode(b'x' * 200).decode()
    resp = {'output_image': {'data': b, 'mime_type': 'image/png'},
            'steps': [{'type': 'user_input', 'content': [{'type': 'image', 'data': base64.b64encode(b'y' * 200).decode()}]},
                      {'type': 'model_output', 'content': [{'type': 'image', 'data': b}, {'type': 'image', 'mime_type': 'image/svg+xml',
                                                                                             'data': base64.b64encode(b'z' * 200).decode()}]}]}
    got = pictures(resp)
    assert [m for m, _ in got] == ['image/png', 'image/svg+xml'], got
    assert slim({'a': 'k3y here'}, 'k3y') == {'a': '[key] here'}
    print('selftest ok')
    return 0


if __name__ == '__main__':
    sys.exit(selftest() if '--selftest' in sys.argv else run())
