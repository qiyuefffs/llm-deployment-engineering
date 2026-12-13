"""Replay an identical workload across output budgets after the standard CPU run."""
from concurrent.futures import ThreadPoolExecutor
import time

EXPECTED = ','.join(str(i) for i in range(1, 31))
ORDER = ((32, 1), (128, 2), (128, 1), (32, 2))
IDS = ('c1-r0', 'c2-r0', 'c1-r1', 'c2-r1')


RANGES = ((1, 30), (3, 12), (8, 19), (11, 21))
FORMAT = '只输出数字和英文逗号，不要添加任何解释或前缀。'


def exact_list(text, start=1, end=30):
    """Allow whitespace around the comma-separated fields, but no omissions or extras."""
    return [item.strip() for item in text.split(',')] == [str(i) for i in range(start, end + 1)]


def score(rows):
    ok = [row for row in rows if row['success']]
    return {
        'streams': len(ok),
        'length_stops': sum(r['finish_reason'] == 'length' for r in ok),
        'correct_lists': sum(exact_list(r['content']) for r in ok),
        'output_tokens': sum(r['usage']['completion_tokens'] for r in ok),
    }


def run_study(url, baseline, request_json, stream_request):
    by_id = {r['id']: r for r in baseline}
    if not all(by_id[key]['success'] for key in IDS):
        raise RuntimeError('Missing baseline stream. Inspect requests.jsonl before replay.')
    tasks = [(key, by_id[key]['prompt']) for key in IDS]
    pieces = request_json(url + '/tokenize', {
        'content': EXPECTED, 'add_special': False, 'with_pieces': True})['tokens']
    groups = []
    for cap, concurrency in ORDER:
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            rows = list(pool.map(lambda task: stream_request(url, task, max_tokens=cap), tasks))
        group = {'max_tokens': cap, 'concurrency': concurrency,
                 'duration_s': time.perf_counter() - start, 'rows': rows, **score(rows)}
        groups.append(group)
        print(f"max_tokens={cap} c={concurrency}: {group['correct_lists']}/{len(rows)} lists correct")
    # Follow-up control: retain client IDs while removing the tracking prefix
    # from the model input. Four repeats of ONE task are not four new tasks.
    plain = [(key, prompt.split('。', 1)[1]) for key, prompt in tasks]
    control = [stream_request(url, task, max_tokens=128) for task in plain]
    # Exploratory follow-up. Keep the original scoring rule for every range.
    pairs = []
    for i, (start, end) in enumerate(RANGES):
        prompt = f'依次列出从{start}到{end}的整数，用逗号分隔。'
        pair = {'start': start, 'end': end}
        for label, suffix in [('plain', ''), ('explicit', FORMAT)]:
            row = stream_request(url, (f'pair-{i}-{label}', prompt + suffix), max_tokens=128)
            pair[label] = row
        pairs.append(pair)
    return {'reference': EXPECTED, 'format_pairs': pairs, 'reference_tokens': pieces, 'groups': groups,
            'without_prefix': {'max_tokens': 128, 'concurrency': 1,
                               'rows': control, **score(control)}}
