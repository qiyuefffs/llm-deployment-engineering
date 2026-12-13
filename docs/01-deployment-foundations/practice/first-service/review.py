"""Recompute a saved first-service exercise without a model, server or network."""
import argparse
import json
import math
from pathlib import Path

from output_study import EXPECTED, FORMAT, IDS, ORDER, RANGES, exact_list, score
from acceptance import SAMPLES, correct_answer, protocol_ok, summarize, verdict

BASE = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def compare(actual, recorded, label):
    for key, value in actual.items():
        saved = recorded[key]
        if isinstance(value, float):
            ok = math.isclose(value, saved, rel_tol=1e-8, abs_tol=1e-10)
        else:
            ok = type(saved) is type(value) and saved == value
        check(ok, f'{label}: {key} mismatch, computed {value}, saved {saved}')


def review_study(study, requests):
    pieces = study['reference_tokens']
    check(study['reference'] == ''.join(t['piece'] for t in pieces) == EXPECTED,
          'Token pieces do not reconstruct the reference')
    prompts = {r['id']: r['prompt'] for r in requests}
    groups = study['groups']
    check([(g['max_tokens'], g['concurrency']) for g in groups] == list(ORDER),
          'Unexpected replay matrix')
    report = {'reference_tokens': len(pieces), 'groups': []}

    def validate(row, prompt, cap):
        check(type(row['success']) is bool, 'Invalid stream status')
        if row['success']:
            check(row['prompt'] == prompt, 'Mismatched prompt')
            check(row.get('done') is True and row['finish_reason'] in ('length', 'stop'),
                  'Missing end of stream')
            count = row['usage']['completion_tokens']
            check(type(count) is int and 0 < count <= cap, 'Invalid output length')
            check(isinstance(row['content'], str) and row['content'], 'Missing content')

    for group in [*groups, study['without_prefix']]:
        control = group is study['without_prefix']
        if control:
            compare({'max_tokens': 128, 'concurrency': 1}, group, 'control')
        rows = group['rows']
        check(tuple(r['id'] for r in rows) == IDS, 'Missing or duplicate replay IDs')
        for row in rows:
            prompt = prompts[row['id']]
            validate(row, prompt.split('。', 1)[1] if control else prompt, group['max_tokens'])
        result = score(rows)
        compare(result, group, 'study totals')
        if control:
            report['without_prefix'] = result
        else:
            window = group['duration_s']
            summarize(group['concurrency'], rows, window)
            report['groups'].append(dict(result, concurrency=group['concurrency'],
                                         max_tokens=group['max_tokens'],
                                         correct_per_s=result['correct_lists'] / window))
    pairs = study['format_pairs']
    check([(p['start'], p['end']) for p in pairs] == list(RANGES), 'Missing format pair')
    for label, suffix in [('plain', ''), ('explicit', FORMAT)]:
        outcomes = []
        for pair in pairs:
            start, end = pair['start'], pair['end']
            row = pair[label]
            validate(row, f'依次列出从{start}到{end}的整数，用逗号分隔。' + suffix, 128)
            outcomes.append(row['success'] and exact_list(row['content'], start, end))
        report[label] = outcomes
    return report


def review(directory, ttft_ms, e2e_ms):
    def load(name):
        return json.loads((directory / (name + '.json')).read_text(encoding='utf-8'))

    spec = json.loads((BASE / 'manifest.json').read_text(encoding='utf-8'))
    compare({'model_sha256': spec['model']['sha256'],
             'engine_archive_sha256': spec['engine']['archive_sha256']},
            load('download-hashes'), 'artifact identities')
    env = load('environment')
    legacy = env['date'] == '2026-10-18' and 'archive_sha256' not in env['spec']['engine']
    if legacy:
        # The archive digest was saved separately in download-hashes.json.
        env['spec']['engine']['archive_sha256'] = spec['engine']['archive_sha256']
    check(env['spec'] == spec and env['model_sha256'] == spec['model']['sha256'],
          'Environment does not match this exercise')
    alias = spec['server']['alias']
    check(alias in [item['id'] for item in load('models')['data']], 'Missing model alias')
    functional = load('functional')
    check(len(functional) == len(SAMPLES), 'Incomplete functional set')
    for row, (name, prompt, expected) in zip(functional, SAMPLES):
        passed = correct_answer(row['response'], expected)
        compare({'id': name, 'prompt': prompt, 'passed': passed}, row, 'functional')
        check(row['response']['model'] == alias, f'{name}: wrong response model')
    invalid = load('invalid-request')
    compare({'passed': protocol_ok(invalid)}, invalid, 'invalid request')
    requests = [json.loads(line) for line in
                (directory / 'requests.jsonl').read_text(encoding='utf-8').splitlines()]
    ids = {f'c{c}-r{i}' for c in (1, 2) for i in range(4)}
    check(len(requests) == len(ids) and {r['id'] for r in requests} == ids,
          'Expected exactly four distinct requests per group')
    saved = load('http-summary')
    check([s['concurrency'] for s in saved] == [1, 2], 'Expected c1 and c2 summaries')
    groups = []
    acceptance = load('acceptance')
    for summary in saved:
        c = summary['concurrency']
        rows = [r for r in requests if r['id'].startswith(f'c{c}-')]
        for r in rows:
            check(type(r['success']) is bool, 'Invalid success flag')
            if r['success'] and not legacy:
                check(r.get('done') is True, f"{r['id']}: missing stream terminator")
        group = summarize(c, rows, summary['duration_s'])
        # October records predate the explicit stop count and stream terminator.
        compare({k: v for k, v in group.items() if not legacy or k != 'length_stops'},
                summary, f'c{c}')
        hits = sum(r['success'] and r['ttft_s'] * 1000 <= ttft_ms
                   and r['e2e_s'] * 1000 <= e2e_ms for r in rows)
        group.update(latency_hits=hits, latency_goodput_rps=hits / group['duration_s'])
        groups.append(group)
    result = verdict(functional, invalid, groups, load('engine-benchmark'))
    compare({k: v for k, v in result.items() if not legacy or k != 'engine_benchmark_passed'},
            acceptance, 'acceptance')
    report = dict(acceptance=result, failed_tasks=[r['id'] for r in functional if not r['passed']],
                malformed_status=invalid['status'], health_after=invalid['health_after'],
                stream_terminator_recorded=not legacy,
                teaching_limits_ms={'ttft': ttft_ms, 'e2e': e2e_ms}, groups=groups)
    if (directory / 'output-study.json').exists():
        report['study'] = review_study(load('output-study'), requests)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?',
                        default=BASE / 'results/2026-12-13-windows-cpu')
    parser.add_argument('--ttft-ms', type=float, default=200)
    parser.add_argument('--e2e-ms', type=float, default=800)
    parser.add_argument('--strict', action='store_true', help='Return 2 for a failed exercise')
    args = parser.parse_args()
    if not all(math.isfinite(v) and v > 0 for v in [args.ttft_ms, args.e2e_ms]):
        parser.error('Limits must be finite and positive')
    try:
        report = review(args.directory, args.ttft_ms, args.e2e_ms)
    except (OSError, KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
        parser.exit(1, f'Evidence check failed: {exc}\n')
    print(json.dumps(report, indent=2))
    if args.strict and not report['acceptance']['exercise_passed']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
