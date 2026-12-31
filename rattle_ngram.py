"""Batched multiset similarity of padded Unicode trigrams."""
import subprocess
from pathlib import Path


def _execute(payload):
    binary = Path(__file__).with_name('_rattle_ngram_data') / 'worker'
    if not binary.is_file():
        raise RuntimeError('Build and install the package before using the worker')
    reply = subprocess.run([str(binary)], input=payload, capture_output=True, timeout=60)
    if reply.returncode == 2:
        raise ValueError('Input violates the worker contract')
    if reply.returncode:
        raise RuntimeError(f'Worker failed with exit status {reply.returncode}')
    return reply.stdout

from array import array
import sys


def compare_many(pairs):
    '''Compute the padded trigram similarity of each pair.'''
    if type(pairs) not in (list, tuple) or len(pairs) > 100000:
        raise ValueError('Expected up to 100,000 pairs')
    if not pairs:
        return []
    message = bytearray()
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise ValueError('Expected a pair of strings')
        for text in pair:
            if type(text) is not str or len(text) > 128:
                raise ValueError('Expected up to 128 Unicode characters')
            data = text.encode('utf-8')
            message.extend(len(data).to_bytes(2, 'little'))
            message.extend(data)
        if len(message) > 8*1024**2:
            raise ValueError('Encoded batch exceeds 8 MiB')
    result = array('d', _execute(message))
    if sys.byteorder != 'little' or result.itemsize != 8 or len(result) != len(pairs):
        raise RuntimeError('Unexpected result layout')
    return result.tolist()
