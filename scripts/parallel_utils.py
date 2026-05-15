#!/usr/bin/env python3
"""Shared parallelism helpers for eval scripts."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Iterable, TypeVar, List
import threading

T = TypeVar("T")
R = TypeVar("R")

_thread_local = threading.local()


def get_thread_client(api_cfg: dict) -> object:
    """Get or create a thread-local OpenAI client."""
    client = getattr(_thread_local, "client", None)
    cfg_key = getattr(_thread_local, "client_cfg_key", None)
    key = (api_cfg.get("api_key"), api_cfg.get("base_url"))
    if client is None or cfg_key != key:
        from openai import OpenAI
        kwargs: dict = {"api_key": api_cfg["api_key"], "base_url": api_cfg["base_url"]}
        if api_cfg.get("api_version"):
            kwargs["default_query"] = {"api-version": api_cfg["api_version"]}
        client = OpenAI(**kwargs)
        _thread_local.client = client
        _thread_local.client_cfg_key = key
    return client


def parallel_map(items: Iterable[T], fn: Callable[[T], R], max_parallel: int) -> List[R]:
    """Run fn over items with bounded parallelism, preserving order."""
    items_list = list(items)
    if max_parallel <= 1 or len(items_list) <= 1:
        return [fn(item) for item in items_list]
    results: List[R] = [None] * len(items_list)  # type: ignore[list-item]
    with ThreadPoolExecutor(max_workers=max_parallel) as executor:
        futures = {executor.submit(fn, item): idx for idx, item in enumerate(items_list)}
        for future in as_completed(futures):
            idx = futures[future]
            results[idx] = future.result()
    return results
