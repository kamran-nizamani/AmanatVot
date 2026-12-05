"""Biometric Quality Analysis, Multi-Cue PAD, and Face Embedding Extraction (OpenCV + ONNX Runtime)."""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import numpy as np

try:
    import onnxruntime as ort
except ImportError:
    ort = None


_CASCADE_PATH = os.path.join(os.path.dirname(__file__), "models", "haarcascade_frontalface_default.xml")
_CASCADE = None
MIN_FACE_PX = 60          # smallest accepted face width/height in the captured frame
FACE_MARGIN = 0.20        # context kept around the detected face box


@dataclass
class BiometricAssessment:
    face_count: int
    face_ok: bool
    quality_score: float
    quality_passed: bool
    pad_score: float
    pad_passed: bool
    pad_flags: List[str]
    embedding: np.ndarray
    embedding_backend: str
    metrics: dict


def _get_cascade():
    global _CASCADE
    if _CASCADE is None:
        c = cv2.CascadeClassifier(_CASCADE_PATH)
        if c.empty():
            raise RuntimeError(f"Face detector model missing or unreadable: {_CASCADE_PATH}")
        _CASCADE = c
    return _CASCADE


def detect_faces(img: np.ndarray) -> List[Tuple[int, int, int, int]]:
    """Frontal-face boxes (x, y, w, h) found by an OpenCV Haar cascade.

    This is a classical detector: it rejects non-face images (blank frames, test patterns,
    noise) but is not robust to pose/lighting and is not a liveness or identity check.
    """
    gray = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    min_px = max(MIN_FACE_PX, int(min(gray.shape) * 0.15))
    boxes = _get_cascade().detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(min_px, min_px))
    return [tuple(int(v) for v in b) for b in boxes]


def crop_face(img: np.ndarray, box: Tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = box
    mx, my = int(w * FACE_MARGIN), int(h * FACE_MARGIN)
    x0, y0 = max(0, x - mx), max(0, y - my)
    x1, y1 = min(img.shape[1], x + w + mx), min(img.shape[0], y + h + my)
    return img[y0:y1, x0:x1]


def decode_image_b64(img_b64: str) -> np.ndarray:
    raw = base64.b64decode(img_b64)
    arr = np.frombuffer(raw, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Invalid or corrupted image payload")
    return img


def encode_image_b64(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise ValueError("Failed to encode image")
    return base64.b64encode(buf.tobytes()).decode("ascii")


def analyze_quality(img: np.ndarray) -> Tuple[float, bool, dict]:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    blur_norm = min(blur_var / 150.0, 1.0)
    bright_norm = max(0.0, 1.0 - abs(brightness - 128.0) / 110.0)
    contrast_norm = min(contrast / 45.0, 1.0)
    res_norm = 1.0 if min(h, w) >= 96 else min(h, w) / 96.0

    quality_score = round(0.35 * blur_norm + 0.25 * bright_norm + 0.25 * contrast_norm + 0.15 * res_norm, 4)
    passed = (min(h, w) >= 64) and (blur_var >= 15.0) and (25.0 <= brightness <= 235.0) and (contrast >= 12.0)
    return quality_score, passed, {
        "blur_variance": round(blur_var, 2),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "width": w,
        "height": h,
    }


def analyze_pad(img: np.ndarray, second_frame: Optional[np.ndarray] = None, pad_threshold: float = 0.55) -> Tuple[float, bool, List[str], dict]:
    flags: List[str] = []
    resized = cv2.resize(img, (128, 128), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY).astype(np.float32)

    # Cue 1: 2D FFT periodic screen/Moire spike ratio
    fft = np.fft.fftshift(np.fft.fft2(gray))
    mag = np.log1p(np.abs(fft))
    cy, cx = 64, 64
    yy, xx = np.ogrid[:128, :128]
    dist = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    mid_ring = (dist >= 16) & (dist <= 56)
    ring_vals = mag[mid_ring]
    fft_peak_ratio = float((np.max(ring_vals) - np.mean(ring_vals)) / (np.std(ring_vals) + 1e-6))
    moire_score = max(0.0, min(1.0, 1.0 - max(0.0, (fft_peak_ratio - 4.2) / 3.5)))
    if fft_peak_ratio > 5.2:
        flags.append("screen_moire_detected")

    # Cue 2: Micro-texture sharpness
    lap_var = float(cv2.Laplacian(gray, cv2.CV_32F).var())
    texture_score = max(0.0, min(1.0, (lap_var - 15.0) / 140.0))
    if lap_var < 45.0:
        flags.append("low_microtexture_print_suspect")

    # Cue 3: Color gamut & specular glare
    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
    ycrcb = cv2.cvtColor(resized, cv2.COLOR_BGR2YCrCb)
    sat_std = float(np.std(hsv[:, :, 1]))
    cr_std = float(np.std(ycrcb[:, :, 1]))
    glare_ratio = float(np.mean(hsv[:, :, 2] > 245))
    color_score = max(0.0, min(1.0, (sat_std / 35.0) * 0.5 + (cr_std / 14.0) * 0.5 - glare_ratio * 2.5))
    if glare_ratio > 0.12:
        flags.append("specular_screen_glare")
    if cr_std < 5.0:
        flags.append("compressed_color_gamut")

    # Cue 4: Multi-frame liveness motion
    motion_score = 1.0
    motion_diff = None
    if second_frame is not None:
        g2 = cv2.cvtColor(cv2.resize(second_frame, (128, 128), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        motion_diff = float(np.mean(np.abs(gray - g2)))
        if motion_diff < 0.8:
            motion_score = 0.1
            flags.append("static_replay_no_motion")
        elif motion_diff > 45.0:
            motion_score = 0.5
            flags.append("abrupt_frame_jump")
        else:
            motion_score = 1.0

    bona_fide_score = 0.35 * moire_score + 0.30 * texture_score + 0.20 * color_score + 0.15 * motion_score
    bona_fide_score = round(float(max(0.0, min(1.0, bona_fide_score))), 4)
    passed = bona_fide_score >= pad_threshold and ("static_replay_no_motion" not in flags)
    return bona_fide_score, passed, flags, {
        "fft_peak_ratio": round(fft_peak_ratio, 3),
        "laplacian_var": round(lap_var, 2),
        "glare_ratio": round(glare_ratio, 4),
        "cr_std": round(cr_std, 2),
        "motion_diff": round(motion_diff, 3) if motion_diff is not None else None,
    }


_ONNX_SESSION = None


def _get_onnx_session():
    global _ONNX_SESSION
    model_path = os.environ.get("ARCFACE_ONNX_PATH", "")
    if model_path and os.path.isfile(model_path) and ort is not None:
        if _ONNX_SESSION is None:
            _ONNX_SESSION = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        return _ONNX_SESSION
    return None


def extract_embedding(img: np.ndarray) -> Tuple[np.ndarray, str]:
    sess = _get_onnx_session()
    if sess is not None:
        face = cv2.resize(img, (112, 112))
        rgb = cv2.cvtColor(face, cv2.COLOR_BGR2RGB).astype(np.float32)
        rgb = (rgb - 127.5) / 128.0
        blob = np.transpose(rgb, (2, 0, 1))[None, ...]
        input_name = sess.get_inputs()[0].name
        emb = sess.run(None, {input_name: blob})[0].flatten().astype(np.float32)
        emb = emb / (np.linalg.norm(emb) + 1e-8)
        return emb, "arcface_onnx"

    face = cv2.resize(img, (64, 64), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag, ang = cv2.cartToPolar(gx, gy, angleInDegrees=True)

    hog_feats = []
    for r in range(4):
        for c in range(4):
            m_cell = mag[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16]
            a_cell = ang[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16]
            hist, _ = np.histogram(a_cell, bins=4, range=(0, 360), weights=m_cell)
            hog_feats.extend(hist.tolist())

    dct = cv2.dct(gray)[:8, :8].flatten().tolist()
    vec = np.array(hog_feats + dct, dtype=np.float32)
    vec = vec / (np.linalg.norm(vec) + 1e-8)
    return vec, "opencv_hog_dct_offline"


def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
    denom = float(np.linalg.norm(emb1) * np.linalg.norm(emb2))
    if denom < 1e-8:
        return 0.0
    return float(np.dot(emb1, emb2) / denom)


def _empty_assessment(face_count: int, note: str) -> BiometricAssessment:
    return BiometricAssessment(
        face_count=face_count, face_ok=False, quality_score=0.0, quality_passed=False, pad_score=0.0,
        pad_passed=False, pad_flags=[note], embedding=np.zeros(1, dtype=np.float32),
        embedding_backend="none", metrics={"face_count": face_count},
    )


def assess_biometric(img: np.ndarray, second_frame: Optional[np.ndarray] = None, pad_threshold: float = 0.55) -> BiometricAssessment:
    """Detect exactly one face in each frame, then run quality, PAD and embedding on the face crop.

    Frames without exactly one detected face are rejected before any other analysis, so a blank
    frame, test pattern or multi-person scene can never be enrolled, matched or accepted.
    """
    boxes = detect_faces(img)
    if len(boxes) != 1:
        return _empty_assessment(len(boxes), "no_face_detected" if not boxes else "multiple_faces")
    face = crop_face(img, boxes[0])
    face2 = None
    if second_frame is not None:
        boxes2 = detect_faces(second_frame)
        if len(boxes2) != 1:
            return _empty_assessment(len(boxes2), "no_face_in_second_frame" if not boxes2 else "multiple_faces")
        face2 = crop_face(second_frame, boxes2[0])

    q_score, q_pass, q_metrics = analyze_quality(face)
    p_score, p_pass, p_flags, p_metrics = analyze_pad(face, second_frame=face2, pad_threshold=pad_threshold)
    emb, backend = extract_embedding(face)
    return BiometricAssessment(
        face_count=1, face_ok=True, quality_score=q_score, quality_passed=q_pass, pad_score=p_score,
        pad_passed=p_pass, pad_flags=p_flags, embedding=emb, embedding_backend=backend,
        metrics={**q_metrics, **p_metrics, "face_count": 1},
    )
