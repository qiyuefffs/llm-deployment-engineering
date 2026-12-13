"""Checks shared by the Windows exercise and the offline evidence review."""
import json
import math
import statistics

SAMPLES = [
    ('arithmetic', '计算2+2。只输出一个数字。', '4'),
    ('capital', '中国首都是哪座城市？只输出城市名。', '北京'),
    ('json', '只输出这个JSON对象，不要代码块或解释：{"ready":true}', {'ready': True}),
]


def correct_answer(response, expected):
    choice = response['choices'][0]
    content = choice['message'].get('content')
    if choice.get('finish_reason') != 'stop' or not isinstance(content, str):
        return False
    if isinstance(expected, str):
        return content.strip() == expected
    try:
        answer = json.loads(content)
    except ValueError:
        return False
    # Python considers 1 equal to True. The exercise requires a JSON boolean.
    return answer == expected and answer['ready'] is True


def protocol_ok(invalid):
    return 400 <= invalid['status'] < 500 and invalid['health_after'].get('status') == 'ok'


def summarize(concurrency, rows, duration):
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Invalid group duration')
    ok = [row for row in rows if row['success']]
    for row in ok:
        n = row['usage']['completion_tokens']
        if type(n) is not int or n <= 0 or not row['content']:
            raise ValueError(f"Invalid completion: {row['id']}")
        if not 0 <= row['ttft_s'] <= row['e2e_s'] <= duration:
            raise ValueError(f"Invalid timing: {row['id']}")
        if row['finish_reason'] not in ('length', 'stop') or row.get('done', True) is not True:
            raise ValueError(f"Incomplete stream: {row['id']}")
    total = sum(row['usage']['completion_tokens'] for row in ok)
    return {
        'concurrency': concurrency, 'requests': len(rows), 'successes': len(ok),
        'failures': len(rows) - len(ok), 'duration_s': duration,
        'generated_tokens': total, 'output_token_per_s': total / duration,
        'mean_ttft_s': statistics.mean(row['ttft_s'] for row in ok) if ok else None,
        'mean_e2e_s': statistics.mean(row['e2e_s'] for row in ok) if ok else None,
        'length_stops': sum(row['finish_reason'] == 'length' for row in ok),
    }


def verdict(functional, invalid, summaries, bench):
    groups_ok = ([s['concurrency'] for s in summaries] == [1, 2]
                 and all(s['successes'] == s['requests'] == 4 for s in summaries))
    bench_ok = (sorted((r['n_prompt'], r['n_gen']) for r in bench) == [(0, 32), (64, 0)]
                and all(math.isfinite(r['avg_ts']) and r['avg_ts'] > 0 for r in bench))
    passed = sum(r['passed'] for r in functional)
    return {
        'functional_passed': passed, 'functional_total': len(functional),
        'invalid_request_passed': protocol_ok(invalid),
        'http_groups_successful': groups_ok, 'engine_benchmark_rows': len(bench),
        'engine_benchmark_passed': bench_ok,
        'exercise_passed': (passed == len(functional) == len(SAMPLES)
                            and protocol_ok(invalid) and groups_ok and bench_ok),
    }
