"""Overlap tiled YOLO predictions, suppress duplicates, associate once per frame."""

import cv2
import numpy as np
from ultralytics.engine.results import Boxes
from ultralytics.trackers.byte_tracker import BYTETracker
from ultralytics.utils import YAML, IterableSimpleNamespace
from ultralytics.utils.checks import check_yaml


class TiledTracker:
    def __init__(self, net, rate):
        self.net = net
        self.state = BYTETracker(
            IterableSimpleNamespace(**YAML.load(check_yaml("bytetrack.yaml"))),
            frame_rate=round(rate),
        )

    def track(self, frame, options):
        h, w = frame.shape[:2]
        boxes = []
        scores = []
        patch_w = min(w, max(320, round(w * 0.38)))
        patch_h = min(h, max(320, round(h * 0.57)))
        for y in np.linspace(0, h - patch_h, 2, dtype=int):
            for x in np.linspace(0, w - patch_w, 3, dtype=int):
                result = self.net.predict(
                    frame[y : y + patch_h, x : x + patch_w], **options
                )[0].boxes
                for box, score in zip(
                    result.xyxy.cpu().numpy(), result.conf.cpu().tolist()
                ):
                    x1, y1, x2, y2 = box
                    boxes.append(
                        [float(x1 + x), float(y1 + y), float(x2 - x1), float(y2 - y1)]
                    )
                    scores.append(score)
        keep = np.asarray(cv2.dnn.NMSBoxes(boxes, scores, 0.0, options["iou"])).reshape(
            -1
        )
        obs = []
        for i in sorted(keep, key=lambda j: -scores[j])[: options["max_det"]]:
            x, y, dx, dy = boxes[i]
            obs.append([x, y, x + dx, y + dy, scores[i], 0])
        inputs = Boxes(np.asarray(obs, dtype=np.float32).reshape(-1, 6), (h, w))
        return [
            (r[:4], int(r[4]), float(r[5])) for r in self.state.update(inputs, frame)
        ]
