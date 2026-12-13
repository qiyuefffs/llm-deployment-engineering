"""Estimate dense attention KV payload. Uses MiB, per-sequence tokens and no prefix reuse."""
import argparse
import json
import math


def estimate(*, layers, kv_heads, head_dim, tokens, sequences, element_bytes=2,
             block_size=1, budget_mib=None):
    inputs = (layers, kv_heads, head_dim, tokens, sequences, element_bytes, block_size)
    if any(type(x) is not int or x <= 0 for x in inputs):
        raise ValueError('All dimensions must be positive integers')
    if element_bytes not in (1, 2, 4):
        raise ValueError('Use 1, 2 or 4 bytes per element')
    bytes_per_token = 2 * layers * kv_heads * head_dim * element_bytes
    rounded_tokens = ((tokens + block_size - 1) // block_size) * block_size
    one = rounded_tokens * bytes_per_token
    result = {
        'bytes_per_token': bytes_per_token,
        'allocated_tokens_per_sequence': rounded_tokens,
        'mib_per_sequence': one / 2**20,
        'kv_mib': sequences * one / 2**20,
    }
    if budget_mib is not None:
        if not math.isfinite(budget_mib) or budget_mib < 0:
            raise ValueError('KV budget must be finite and nonnegative')
        limit = int(budget_mib * 2**20) // one
        result.update(max_sequences_by_kv_only=limit, within_kv_budget=sequences <= limit)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layers', type=int, required=True, help='identical full-attention layers')
    parser.add_argument('--kv-heads', type=int, required=True, help='KV heads per layer')
    parser.add_argument('--head-dim', type=int, required=True, help='equal K and V head widths')
    parser.add_argument('--tokens', type=int, required=True, help='cached tokens per sequence')
    parser.add_argument('--sequences', type=int, required=True, help='independent active sequences')
    parser.add_argument('--element-bytes', type=int, default=2, choices=[1, 2, 4])
    parser.add_argument('--block-size', type=int, default=1, help='round each sequence up to this many tokens')
    parser.add_argument('--budget-mib', type=float, help='remaining capacity reserved for KV alone')
    args = parser.parse_args()
    try:
        result = estimate(**vars(args))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
