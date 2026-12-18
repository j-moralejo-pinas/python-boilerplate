#!/usr/bin/env python3
"""Update the performance idea registries under a shared advisory lock."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from datetime import date

ROOT = Path(__file__).resolve().parent.parent
HEADER = {
    'ideas': '# Performance ideas\n\nManaged by `scripts/performance_ideas.py`; see `--help`.\n\n',
    'rejected': '# Rejected performance ideas\n\nManaged by `scripts/performance_ideas.py`; see `--help`.\n\n',
}


def read_entries(path):
    entries = []
    current = None
    field = None
    for line in path.read_text().splitlines():
        if line.startswith('{'):
            entries.append(json.loads(line))
        elif line.startswith('## '):
            current = {'id': line[3:]}
            entries.append(current)
            field = None
        elif line.startswith('- ') and current is not None:
            field, separator, value = line[2:].partition(': ')
            if not separator or not re.fullmatch(r'[a-z_]+', field) or field in current:
                raise ValueError(f'invalid field in {path}: {line}')
            current[field] = value
        elif line.startswith('  ') and current is not None and field:
            current[field] += '\n' + line[2:]
        elif line and not line.startswith(('# ', 'Managed by ')):
            raise ValueError(f'unrecognized registry content in {path}: {line}')
    return entries


def write_entries(path, kind, entries):
    content = HEADER[kind]
    for item in entries:
        content += f"## {item['id']}\n"
        for key, value in item.items():
            if key == 'id':
                continue
            lines = value.split('\n')
            content += f'- {key}: {lines[0]}\n'
            content += ''.join(f'  {line}\n' for line in lines[1:])
        content += '\n'
    fd, name = tempfile.mkstemp(prefix='.performance-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='IDs contain letters, digits, hyphens or underscores. Claim with a unique tester; only that tester may release, reject or complete the idea.')
    parser.add_argument('--root', type=Path, default=ROOT, help='project root containing .agents/performance')
    sub = parser.add_subparsers(dest='command', required=True)
    add = sub.add_parser('add')
    add.add_argument('id', nargs='?')
    for field in ('description', 'rationale', 'scope'):
        add.add_argument(f'--{field}')
    for command in ('claim', 'release', 'reject', 'complete'):
        p = sub.add_parser(command)
        p.add_argument('id')
        p.add_argument('--tester', required=True)
        if command == 'reject':
            p.add_argument('--reason')
            p.add_argument('--evidence')
    args = parser.parse_args()
    root = args.root.resolve()
    registry_dir = root / '.agents' / 'performance'
    ideas_path = registry_dir / 'PERFORMANCE_IDEAS.md'
    rejected_path = registry_dir / 'PERFORMANCE_REJECTED.md'
    payload = ({key: getattr(args, key) for key in ('id', 'description', 'rationale', 'scope')}
               if args.command == 'add' else
               {key: getattr(args, key) for key in ('reason', 'evidence')}
               if args.command == 'reject' else None)
    # Accept the previous stdin format for agents already running the workflow.
    if payload is not None and all(value is None for value in payload.values()):
        payload = json.load(sys.stdin)
    if payload is not None and not isinstance(payload, dict):
        raise ValueError('input must be a JSON object')
    with (registry_dir / '.performance-ideas.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ideas = read_entries(ideas_path)
        rejected = read_entries(rejected_path)
        if args.command == 'add':
            for key in ('id', 'description', 'rationale', 'scope'):
                if not isinstance(payload.get(key), str) or not payload[key].strip():
                    raise ValueError(f'{key} must be a nonempty string')
            if not re.fullmatch(r'[A-Za-z0-9_-]+', payload['id']):
                raise ValueError('invalid ID')
            if any(item['id'] == payload['id'] for item in ideas + rejected):
                raise ValueError('ID already exists')
            payload.update(state='available')
            payload.pop('tester', None)
            payload.pop('claimed_on', None)
            ideas.append(payload)
            write_entries(ideas_path, 'ideas', ideas)
            return
        matches = [item for item in ideas if item['id'] == args.id]
        if len(matches) != 1:
            raise ValueError('idea not found or duplicate ID')
        idea = matches[0]
        if args.command == 'claim':
            if not args.tester.strip() or '\n' in args.tester or '\r' in args.tester:
                raise ValueError('tester must be a nonempty single line')
            if idea['state'] != 'available':
                raise ValueError('idea is not available')
            idea.update(state='testing', tester=args.tester, claimed_on=date.today().isoformat())
        else:
            if idea['state'] != 'testing' or idea.get('tester') != args.tester:
                raise ValueError('idea is not claimed by this tester')
            if args.command == 'release':
                idea['state'] = 'available'
                idea.pop('tester', None)
                idea.pop('claimed_on', None)
            elif args.command == 'reject':
                for key in ('reason', 'evidence'):
                    if not isinstance(payload.get(key), str) or not payload[key].strip():
                        raise ValueError(f'{key} must be a nonempty string')
                # Writing the archive first makes interruption recoverable: a retry
                # recognizes the same rejection and completes removal from ideas.
                existing = [item for item in rejected if item['id'] == args.id]
                record = {**idea, 'state': 'failed', 'rejected_on': date.today().isoformat(), 'reason': payload['reason'], 'evidence': payload['evidence']}
                if existing and any(existing[0].get(k) != v for k, v in record.items() if k != 'rejected_on'):
                    raise ValueError('a different rejection with this ID already exists')
                if not existing:
                    rejected.append(record)
                    write_entries(rejected_path, 'rejected', rejected)
                ideas.remove(idea)
            else:
                ideas.remove(idea)
        write_entries(ideas_path, 'ideas', ideas)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        sys.exit(1)
