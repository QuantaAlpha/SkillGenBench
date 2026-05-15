#!/usr/bin/env python3
"""Minimal InvisibleWatermark dwtDct compatibility layer."""

from __future__ import annotations

import struct

import cv2
import numpy as np
import pywt


class EmbedMaxDct:
    """Port of InvisibleWatermark's default DWT+DCT embedder."""

    def __init__(self, watermarks: list[int] | None = None, wmLen: int = 8, scales: list[int] | None = None, block: int = 4):
        self._watermarks = watermarks or []
        self._wmLen = wmLen
        self._scales = scales or [0, 36, 36]
        self._block = block

    def encode(self, bgr: np.ndarray) -> np.ndarray:
        row, col, _ = bgr.shape
        yuv = cv2.cvtColor(bgr, cv2.COLOR_BGR2YUV)

        for channel in range(2):
            if self._scales[channel] <= 0:
                continue
            ca1, (h1, v1, d1) = pywt.dwt2(yuv[: row // 4 * 4, : col // 4 * 4, channel], "haar")
            self.encode_frame(ca1, self._scales[channel])
            yuv[: row // 4 * 4, : col // 4 * 4, channel] = pywt.idwt2((ca1, (v1, h1, d1)), "haar")

        return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)

    def decode(self, bgr: np.ndarray) -> np.ndarray:
        row, col, _ = bgr.shape
        yuv = cv2.cvtColor(bgr, cv2.COLOR_BGR2YUV)

        scores = [[] for _ in range(self._wmLen)]
        for channel in range(2):
            if self._scales[channel] <= 0:
                continue
            ca1, (h1, v1, d1) = pywt.dwt2(yuv[: row // 4 * 4, : col // 4 * 4, channel], "haar")
            scores = self.decode_frame(ca1, self._scales[channel], scores)

        avg_scores = list(map(lambda values: np.array(values).mean(), scores))
        return np.array(avg_scores) * 255 > 127

    def decode_frame(self, frame: np.ndarray, scale: int, scores: list[list[float]]) -> list[list[float]]:
        row, col = frame.shape
        num = 0
        for i in range(row // self._block):
            for j in range(col // self._block):
                block = frame[
                    i * self._block : i * self._block + self._block,
                    j * self._block : j * self._block + self._block,
                ]
                score = self.infer_dct_matrix(block, scale)
                wm_bit = num % self._wmLen
                scores[wm_bit].append(score)
                num += 1
        return scores

    def diffuse_dct_matrix(self, block: np.ndarray, wmBit: int, scale: int) -> np.ndarray:
        pos = np.argmax(abs(block.flatten()[1:])) + 1
        i, j = pos // self._block, pos % self._block
        val = block[i][j]
        if val >= 0.0:
            block[i][j] = (val // scale + 0.25 + 0.5 * wmBit) * scale
        else:
            val = abs(val)
            block[i][j] = -1.0 * (val // scale + 0.25 + 0.5 * wmBit) * scale
        return block

    def infer_dct_matrix(self, block: np.ndarray, scale: int) -> int:
        pos = np.argmax(abs(block.flatten()[1:])) + 1
        i, j = pos // self._block, pos % self._block
        val = block[i][j]
        if val < 0:
            val = abs(val)
        return 1 if (val % scale) > 0.5 * scale else 0

    def encode_frame(self, frame: np.ndarray, scale: int) -> None:
        row, col = frame.shape
        num = 0
        for i in range(row // self._block):
            for j in range(col // self._block):
                block = frame[
                    i * self._block : i * self._block + self._block,
                    j * self._block : j * self._block + self._block,
                ]
                wm_bit = self._watermarks[num % self._wmLen]
                frame[
                    i * self._block : i * self._block + self._block,
                    j * self._block : j * self._block + self._block,
                ] = self.diffuse_dct_matrix(block, wm_bit, scale)
                num += 1


class WatermarkEncoder:
    """Minimal bytes-only encoder compatible with the repository's API."""

    def __init__(self) -> None:
        self._watermarks: list[int] = []
        self._wmLen = 0

    def set_watermark(self, wmType: str = "bytes", content: bytes = b"") -> None:
        if wmType != "bytes":
            raise NameError(f"{wmType} is not supported in compat mode")
        seq = np.array([n for n in content], dtype=np.uint8)
        self._watermarks = list(np.unpackbits(seq))
        self._wmLen = len(self._watermarks)

    def get_length(self) -> int:
        return self._wmLen

    def encode(self, cv2Image: np.ndarray, method: str = "dwtDct") -> np.ndarray:
        row, col, _ = cv2Image.shape
        if row * col < 256 * 256:
            raise RuntimeError("image too small, should be larger than 256x256")
        if method != "dwtDct":
            raise NameError(f"{method} is not supported in compat mode")
        embed = EmbedMaxDct(self._watermarks, wmLen=self._wmLen)
        return embed.encode(cv2Image)


class WatermarkDecoder:
    """Minimal bytes-only decoder compatible with the repository's API."""

    def __init__(self, wm_type: str = "bytes", length: int = 0) -> None:
        if wm_type != "bytes":
            raise NameError(f"{wm_type} is unsupported in compat mode")
        self._wmLen = length

    def reconstruct_bytes(self, bits: np.ndarray) -> bytes:
        nums = np.packbits(bits)
        payload = b""
        for index in range(self._wmLen // 8):
            payload += struct.pack(">B", nums[index])
        return payload

    def decode(self, cv2Image: np.ndarray, method: str = "dwtDct") -> bytes:
        row, col, _ = cv2Image.shape
        if row * col < 256 * 256:
            raise RuntimeError("image too small, should be larger than 256x256")
        if method != "dwtDct":
            raise NameError(f"{method} is not supported in compat mode")
        embed = EmbedMaxDct(watermarks=[], wmLen=self._wmLen)
        bits = embed.decode(cv2Image)
        return self.reconstruct_bytes(bits)
