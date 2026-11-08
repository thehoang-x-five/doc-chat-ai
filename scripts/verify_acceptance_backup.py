"""Back up/restore only the disposable acceptance DB to a new isolated DB.

The dump stays local in evaluation results. Never publish DB content or target
the serving database. No database is dropped, reset or used by serving workers.
"""
import hashlib
import json
from pathlib import Path
import subprocess

from review_to145_contracts import BASE, runtime_fingerprint

SOURCE = 'thedocai_acceptance_20261024_r1'
TARGET = 'thedocai_acceptance_restore_20261101_to170'
CONTAINER = 'thedocai-postgres'


def run():
    out = BASE / '20261101_to170_backup_v1'
    out.mkdir(exist_ok=False)
    assert SOURCE != TARGET and 'acceptance' in SOURCE and 'acceptance_restore_' in TARGET
    before = runtime_fingerprint()
    def pg(*args):
        return subprocess.check_output(['docker', 'exec', CONTAINER, *args], text=True, timeout=120)
    exists = pg('psql', '-U', 'postgres', '-d', 'postgres', '-Atc', f"SELECT count(*) FROM pg_database WHERE datname='{TARGET}'").strip()
    assert exists == '0', 'Do not overwrite any existing database'
    counts_sql = "SELECT json_build_object('users',(SELECT count(*) FROM users),'workspaces',(SELECT count(*) FROM workspaces),'documents',(SELECT count(*) FROM documents),'agent_runs',(SELECT count(*) FROM agent_runs),'facts',(SELECT count(*) FROM memori_entity_facts),'schema_version',(SELECT string_agg(version_num,',') FROM alembic_version))"
    counts = json.loads(pg('psql', '-U', 'postgres', '-d', SOURCE, '-Atc', counts_sql))
    remote = '/tmp/thedocai_acceptance_backup_20261101_to170.dump'
    code, error = None, None
    try:
        subprocess.run(['docker', 'exec', CONTAINER, 'pg_dump', '-U', 'postgres', '-d', SOURCE,
                        '--no-owner', '--no-acl', '-Fc', '-f', remote], check=True, capture_output=True, timeout=120)
        dump = out / 'acceptance_only.private.dump'
        subprocess.run(['docker', 'cp', f'{CONTAINER}:{remote}', str(dump)], check=True, capture_output=True, timeout=60)
        toc = pg('pg_restore', '--list', remote)
        assert 'TABLE DATA' in toc and 'workspaces' in toc
        pg('createdb', '-U', 'postgres', TARGET)
        subprocess.run(['docker', 'exec', CONTAINER, 'pg_restore', '-U', 'postgres', '--no-owner', '--no-acl',
                        '--exit-on-error', '-d', TARGET, remote], check=True, capture_output=True, timeout=180)
        restored = json.loads(pg('psql', '-U', 'postgres', '-d', TARGET, '-Atc', counts_sql))
        code = 0
        result = {'source_database': SOURCE, 'isolated_restore_database': TARGET, 'source_before': before,
            'source_after': runtime_fingerprint(), 'counts_source': counts, 'counts_restored': restored,
            'dump_bytes': dump.stat().st_size, 'dump_sha256': hashlib.sha256(dump.read_bytes()).hexdigest(),
            'toc_sha256': hashlib.sha256(toc.encode()).hexdigest(), 'dump_private_do_not_distribute': True,
            'passed': counts == restored and before == runtime_fingerprint(),
            'scope': 'Actual pg_dump and pg_restore of disposable acceptance DB into a newly created isolated DB. Selected row counts and Alembic version match. Not serving DB/MinIO/Neo4j backup or an end-to-end disaster-recovery proof. No database deleted/reset.'}
    except Exception as exc:
        error = type(exc).__name__
        result = {'passed': False, 'error_type': error, 'source_database': SOURCE, 'isolated_restore_database': TARGET}
    result.update(exit_code=code, error_type=error)
    (out / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))
    return result['passed']


if __name__ == '__main__':
    raise SystemExit(0 if run() else 1)
