"""Review support for street imagery. No automated defect claims are produced."""
from __future__ import annotations

import hashlib
import io
import math
from datetime import date
from itertools import combinations

import imagehash
from PIL import Image, ImageFilter, ImageStat

from app.vision.primitives import phash_distance

PHASH_REVIEW_DISTANCE = 10


def image_quality(data):
    """Heuristic exposure and sharpness checks; road content still requires review."""
    with Image.open(io.BytesIO(data)) as source:
        gray = source.convert("L")
        gray.thumbnail((256, 256))
        mean = float(ImageStat.Stat(gray).mean[0])
        edges = gray.filter(ImageFilter.FIND_EDGES)
        if min(edges.size) > 4:
            edges = edges.crop((2, 2, edges.width - 2, edges.height - 2))
        sharpness = float(ImageStat.Stat(edges).stddev[0])
        reasons = []
        if min(source.size) < 128:
            reasons.append("low_resolution")
        if mean < 25 or mean > 230:
            reasons.append("extreme_exposure")
        if sharpness < 8:
            reasons.append("low_edge_variation")
        return {"status": "LOW_QUALITY" if reasons else "USABLE_FOR_REVIEW", "reasons": reasons,
                "mean_luminance": mean, "edge_stddev": sharpness,
                "method": "grayscale exposure and edge variation heuristic; scene content unverified"}


def perceptual_hash(data):
    with Image.open(io.BytesIO(data)) as image:
        return str(imagehash.phash(image.convert("RGB")))


def _distance_m(a, b):
    lat1, lat2 = math.radians(a["latitude"]), math.radians(b["latitude"])
    dlat = lat2 - lat1
    dlon = math.radians(b["longitude"] - a["longitude"])
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371000 * 2 * math.asin(min(1, math.sqrt(h)))


def comparison_candidates(observations):
    """Suggest review pairs only when location, view direction and date are supported."""
    pairs = []
    for a, b in combinations(observations, 2):
        if a.get("heading_degrees") is None or b.get("heading_degrees") is None:
            continue
        days = abs((date.fromisoformat(a["captured_at"][:10]) - date.fromisoformat(b["captured_at"][:10])).days)
        angle = abs((a["heading_degrees"] - b["heading_degrees"] + 180) % 360 - 180)
        distance = _distance_m(a, b)
        if days >= 30 and distance <= 25 and angle <= 15:
            pairs.append({"image_ids": [a["image_id"], b["image_id"]], "distance_m": distance,
                          "heading_difference_degrees": angle, "days_apart": days,
                          "status": "REQUIRES_VIEWPOINT_REVIEW"})
    return pairs


def analyze(records):
    observations = []
    for entry, data in records:
        observation = dict(entry)
        observation.update({"sha256": hashlib.sha256(data).hexdigest(), "phash": perceptual_hash(data),
                            "quality": image_quality(data), "review_status": "UNREVIEWED",
                            "detection_status": "UNAVAILABLE", "road_segment_status": "UNASSOCIATED"})
        observations.append(observation)
    exact, near = [], []
    for a, b in combinations(observations, 2):
        if a["sha256"] == b["sha256"]:
            exact.append([a["image_id"], b["image_id"]])
        else:
            distance = phash_distance(a["phash"], b["phash"])
            if distance <= PHASH_REVIEW_DISTANCE:
                near.append({"image_ids": [a["image_id"], b["image_id"]], "hamming_distance": distance})
    comparisons = comparison_candidates(observations)
    return {"domain": "roads", "status": "exploratory", "algorithm_id": "road-image-review",
            "algorithm_version": "1.0.0", "observations": observations,
            "summary": {"image_count": len(observations),
                        "usable_for_review": sum(o["quality"]["status"] == "USABLE_FOR_REVIEW" for o in observations),
                        "low_quality": sum(o["quality"]["status"] == "LOW_QUALITY" for o in observations),
                        "exact_duplicate_pairs": exact, "near_duplicate_candidates": near,
                        "phash_review_distance": PHASH_REVIEW_DISTANCE,
                        "historical_comparison_candidates": comparisons,
                        "historical_comparison_status": "REVIEW_REQUIRED" if comparisons else "INSUFFICIENT_COMPARABLE_VIEWS"},
            "limitations": ["Images describe conditions at capture time only; current road condition is unknown.",
                            "Camera locations do not establish defect locations or road segment association.",
                            "Quality and pHash are heuristics; visual content, duplicates and viewpoint require review.",
                            "Automated suggestions require review and have no validated defect accuracy. No physical dimensions or engineering severity are inferred."]}
