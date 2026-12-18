#!/usr/bin/env python3
"""Provision Vast.ai instances with durable launch recovery and optional bootstrap."""
import argparse
import fcntl
import json
import os
import re
import subprocess
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / '.vast-provisioning.json'


def save(state):
    tmp = STATE.with_suffix('.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(state, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, STATE)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--query', required=True, help='Vast.ai offer query')
    p.add_argument('--image', required=True)
    p.add_argument('--disk', required=True, type=int, help='disk size in GB')
    p.add_argument('--max-price', required=True, type=float, help='maximum hourly price per instance')
    p.add_argument('--count', type=int, default=1)
    p.add_argument('--max-attempts', type=int, default=15)
    p.add_argument('--ready-timeout', type=int, default=1200)
    p.add_argument('--bootstrap-timeout', type=int, default=3600)
    p.add_argument('--bootstrap', type=Path, help='local shell script to run on the instance')
    p.add_argument('--secret-env', action='append', default=[], metavar='NAME', help='environment variable to pass to bootstrap via stdin')
    p.add_argument('--trust-new-host-keys', action='store_true', help='accept previously unseen SSH host keys (trust on first use)')
    p.add_argument('--ssh-user', default='root')
    p.add_argument('--ssh-key')
    p.add_argument('--known-hosts', type=Path, default=ROOT / '.vast-known-hosts', help='file containing verified host keys')
    p.add_argument('--destroy-failed', action='store_true', help='destroy unsuccessful instances')
    a = p.parse_args()
    if a.count < 1 or a.max_attempts < a.count or a.disk < 1 or not 0 < a.max_price < float('inf') or a.ready_timeout < 1 or a.bootstrap_timeout < 1:
        p.error('count, disk, price and timeouts must be positive; max-attempts must cover count')
    if not os.environ.get('VAST_API_KEY'):
        p.error('VAST_API_KEY is required')
    if a.secret_env and not a.bootstrap:
        p.error('--secret-env requires --bootstrap')
    for name in a.secret_env:
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) or name not in os.environ or '\n' in os.environ[name] or '\r' in os.environ[name]:
            p.error('secret names must be valid environment variables with single-line values')
    from vastai import VastAI
    api = VastAI(api_key=os.environ['VAST_API_KEY'], retry=1)
    with (ROOT / '.vast-provisioning.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = json.loads(STATE.read_text()) if STATE.exists() else {'instances': [], 'pending': None}
        if state.get('pending'):
            matches = [i for i in api.show_instances() if i.get('label') == state['pending']]
            if len(matches) != 1:
                raise SystemExit(f"Uncertain launch {state['pending']}; reconcile in Vast.ai before clearing pending state")
            state['instances'].append({'id': matches[0]['id'], 'label': state['pending'], 'status': 'retained'})
            state['pending'] = None
            save(state)
            raise SystemExit('Recovered an interrupted launch; inspect the retained instance before retrying')
        unfinished = [item['id'] for item in state['instances'] if item.get('status') == 'initializing']
        if unfinished:
            raise SystemExit(f'Interrupted instances {unfinished}; inspect and update their status before retrying')
        query = f'{a.query} dph_total<={a.max_price}'
        offers = api.search_offers(query=query, order='dph_total', storage=a.disk)
        successes = 0
        seen = set()
        for offer in offers:
            machine = offer.get('machine_id', offer['id'])
            if machine in seen:
                continue
            seen.add(machine)
            if len(seen) > a.max_attempts or successes >= a.count:
                break
            if float(offer.get('dph_total', float('inf'))) > a.max_price:
                continue
            label = 'project-' + uuid.uuid4().hex
            state['pending'] = label
            save(state)
            result = api.create_instance(id=offer['id'], image=a.image, disk=a.disk, ssh=True, direct=True, label=label)
            instance_id = result.get('new_contract')
            if not instance_id:
                raise SystemExit(f'Uncertain launch {label}; reconcile before retrying')
            record = {'id': instance_id, 'label': label, 'status': 'initializing', 'offer': offer['id'], 'price': offer.get('dph_total')}
            state['instances'].append(record)
            state['pending'] = None
            save(state)
            try:
                deadline = time.monotonic() + a.ready_timeout
                while time.monotonic() < deadline:
                    instance = next((i for i in api.show_instances() if i['id'] == instance_id), None)
                    if instance and instance.get('actual_status') == 'running' and instance.get('ssh_host') and instance.get('ssh_port'):
                        break
                    time.sleep(10)
                else:
                    raise RuntimeError('readiness timed out')
                record.update(ssh_host=instance['ssh_host'], ssh_port=instance['ssh_port'])
                save(state)
                ssh = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=' + ('accept-new' if a.trust_new_host_keys else 'yes'), '-o', f'UserKnownHostsFile={a.known_hosts}', '-p', str(instance['ssh_port'])]
                if a.ssh_key:
                    ssh += ['-i', a.ssh_key]
                ssh += [f"{a.ssh_user}@{instance['ssh_host']}"]
                subprocess.run([*ssh, 'true'], check=True, timeout=30)
                if a.bootstrap:
                    if a.secret_env:
                        subprocess.run([*ssh, 'bash -s'], input=(ROOT / 'scripts/check_git_redirects.sh').read_bytes(), check=True, timeout=60)
                    reads = '; '.join(f'IFS= read -r {name}' for name in a.secret_env)
                    remote = (reads + '; export ' + ' '.join(a.secret_env) + '; ' if reads else '') + 'exec bash -s'
                    payload = (''.join(os.environ[n] + '\n' for n in a.secret_env)).encode() + a.bootstrap.read_bytes()
                    subprocess.run([*ssh, remote], input=payload, check=True, timeout=a.bootstrap_timeout)
                record['status'] = 'ready'
                successes += 1
                save(state)
                print(f'Instance {instance_id} ready: {instance["ssh_host"]}:{instance["ssh_port"]}', flush=True)
            except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
                record['status'] = 'failed'
                record['error'] = str(exc)
                save(state)
                if a.destroy_failed:
                    result = api.destroy_instance(id=instance_id)
                    if result.get('success') is False or any(i['id'] == instance_id for i in api.show_instances()):
                        raise RuntimeError(f'Could not confirm destruction of {instance_id}')
                    record['status'] = 'destroyed'
                    save(state)
                print(f'Instance {instance_id} failed; {record["status"]}: {exc}', flush=True)
                if isinstance(exc, (OSError, subprocess.SubprocessError)):
                    raise SystemExit('SSH or bootstrap failed; inspect the instance before retrying') from exc
        if successes < a.count:
            raise SystemExit(f'Provisioned {successes} of {a.count}; inspect {STATE}')


if __name__ == '__main__':
    main()
