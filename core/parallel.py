from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor


def run_parallel(tasks):
    """Run zero-argument callables concurrently. Results come back in input order."""
    if not tasks:
        return []
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        futures = [pool.submit(task) for task in tasks]
        return [future.result() for future in futures]
