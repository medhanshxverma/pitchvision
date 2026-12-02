from collections import Counter, defaultdict, deque

import cv2
import numpy as np

COLORS = {"A": (255, 185, 85), "B": (115, 172, 255), "Unknown": (209, 203, 192)}


def ground(box):
    x1, _, x2, y2 = box
    return (float(x1 + x2) / 2, float(y2))


class Jerseys:
    """Nearest reference color in CIE Lab, then a sliding majority per ID."""

    def __init__(self, refs=None):
        self.refs = None
        if refs:
            if len(refs) != 2:
                raise ValueError("Two six-digit RGB jersey colors required")
            rgb = np.array(
                [list(bytes.fromhex(c.lstrip("#"))) for c in refs], np.uint8
            ).reshape(1, 2, 3)
            self.refs = cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)[0]
        self.history = defaultdict(lambda: deque(maxlen=7))

    def label(self, id, frame, box):
        if self.refs is None:
            return "Unknown"
        x, y, r, b = box
        h, w = frame.shape[:2]
        x1, x2 = np.clip([x + 0.28 * (r - x), x + 0.72 * (r - x)], 0, w).astype(int)
        y1, y2 = np.clip([y + 0.18 * (b - y), y + 0.48 * (b - y)], 0, h).astype(int)
        patch = frame[y1:y2, x1:x2]
        label = "Unknown"
        if patch.shape[0] >= 2 and patch.shape[1] >= 2:
            pixels = patch.reshape(-1, 3).astype(float)
            pixels = pixels[
                ~(
                    (pixels[:, 1] > pixels[:, 0] * 1.18)
                    & (pixels[:, 1] > pixels[:, 2] * 1.18)
                )
            ]
            if len(pixels) >= 4:
                bgr = (
                    np.median(pixels, axis=0).astype(np.float32).reshape(1, 1, 3) / 255
                )
                lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).reshape(3)
                d = np.linalg.norm(self.refs - lab, axis=1)
                if min(d) < 40 and abs(d[0] - d[1]) > 10:
                    label = ["A", "B"][int(np.argmin(d))]
        votes = self.history[id]
        votes.append(label)
        winner, count = Counter(votes).most_common(1)[0]
        return winner if count >= 3 and count / len(votes) >= 0.6 else "Unknown"


def draw(frame, box, track, team, trail, confidence, overlays):
    x, y, r, b = map(int, box)
    color = COLORS[team]
    if "boxes" in overlays:
        cv2.rectangle(frame, (x, y), (r, b), color, 2)
    if "trails" in overlays and len(trail) > 1:
        cv2.polylines(frame, [np.int32(trail)], False, color, 2, cv2.LINE_AA)
    if "ids" in overlays:
        text = f"#{track}" + (f" {confidence:.2f}" if "confidence" in overlays else "")
        size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)[0]
        top = max(0, y - size[1] - 7)
        cv2.rectangle(
            frame, (x, top), (x + size[0] + 6, top + size[1] + 6), (17, 34, 29), -1
        )
        cv2.putText(
            frame,
            text,
            (x + 3, top + size[1] + 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
            cv2.LINE_AA,
        )
