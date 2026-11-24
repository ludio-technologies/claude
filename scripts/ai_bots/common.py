"""Shared plumbing for the AI smart-bot builds.

Every build pulls a game from PRODUCTION, layers aiBotContext on top, and can
PATCH the matching STAGING setup. Production is never written.
Engine guide: memory note ludio-ai-smart-bots.
"""
import json
import pathlib
import re
import subprocess
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKUPS = pathlib.Path(__file__).resolve().parent / 'staging_backups'
PROD_API = 'https://try.ludio.gg/api/setup/'
STAGING_API = 'https://ptr.ludio.gg/api/setup/'

# OpenRouter model ids for the party games. DeepSeek V4 Pro is text-only, so the vision
# slot (ROLF's and Clowns' image prompt cards) needs a multimodal model.
# Earlier "signal 1"-style failures on 2026-09-25 were the account being out of credits.
MODEL = 'deepseek/deepseek-v4-pro-0813'
VISION_MODEL = 'xiaomi/mimo-v2.6-pro'


def fetch(url):
    return json.load(urllib.request.urlopen(url))


def fmt(template, *args):
    """A computed formatString. Each arg is ('cached', name), ('preset', v) or a computed dict."""
    params = [{'name': 'format', 'type': 'preset', 'value': template}]
    for i, a in enumerate(args, 1):
        if isinstance(a, tuple):
            kind, value = a
        else:
            kind, value = 'computed', a
        params.append({'name': f'arg{i}', 'type': kind, 'value': value})
    return {'selector': 'formatString', 'params': params}


def at(raw, path):
    """Resolve '.gameLoop[9].actions[0]' to the node it names."""
    node = raw
    for key, idx in re.findall(r'\.(\w+)|\[(\d+)\]', path):
        node = node[key] if key else node[int(idx)]
    return node


def set_models(raw, model=MODEL, vision_model=VISION_MODEL):
    gio = raw['gameInitOptions']
    gio['aiBotModel'] = model
    gio['aiBotVisionModel'] = vision_model


# Ankit's house style for anything a bot types.
FREE_TEXT_RULE = ' Do not use em-dashes.'


def add_context(action, enabled=True, summary=None, goal=None, examples=None):
    """Attach aiBotContext. summary/goal may be a string (preset) or a computed dict."""
    payload = action['payload']
    if action.get('key') == 'createInput' and isinstance(goal, str):
        goal += FREE_TEXT_RULE
    preset = payload.setdefault('preset', {})
    for k in [k for k in preset if k.startswith('aiBotContext')]:
        del preset[k]
    preset['aiBotContext.enabled'] = enabled
    if examples:
        preset['aiBotContext.examples'] = examples
    for field, value in (('summary', summary), ('goal', goal)):
        if value is None:
            continue
        if isinstance(value, str):
            preset[f'aiBotContext.{field}'] = value
        else:
            payload.setdefault('computed', {})[f'aiBotContext.{field}'] = value


def validate_counts(path):
    out = subprocess.run(['python3', str(ROOT / 'documentation' / 'validate_game_json.py'), str(path)],
                         capture_output=True, text=True).stdout
    err = re.search(r'(\d+) error', out)
    warn = re.search(r'(\d+) warning', out)
    return (int(err.group(1)) if err else 0, int(warn.group(1)) if warn else 0)


def deploy(staging_id, raw, backup_name):
    """Back up the staging setup once, PATCH raw, and confirm the round trip."""
    BACKUPS.mkdir(exist_ok=True)
    backup = BACKUPS / f'{backup_name}.json'
    if not backup.exists():
        backup.write_text(json.dumps(fetch(STAGING_API + staging_id), indent=1, ensure_ascii=False))
    req = urllib.request.Request(STAGING_API + staging_id, data=json.dumps({'raw': raw}).encode(),
                                 method='PATCH', headers={'Content-Type': 'application/json'})
    status = urllib.request.urlopen(req).status
    return status, fetch(STAGING_API + staging_id)['raw'] == raw
