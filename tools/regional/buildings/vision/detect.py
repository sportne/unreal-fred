"""Offline, fixed-prompt façade experiment on upright anonymized JPEGs.

Run with the isolated interpreter from detect_setup.py. The order, prompts and
thresholds are shared across photos. Box coordinates refer to the supplied crop.
"""

from time import perf_counter

START = perf_counter()
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from detect_setup import OUT, DINO, DINO_REV, SIGLIP, SIGLIP_REV

os.environ.update(HF_HOME=str(OUT / "hf"), HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                  TOKENIZERS_PARALLELISM="false")
import torch
from PIL import Image
from tokenizers import Tokenizer
from torchvision.ops import box_convert, nms
from transformers import AutoImageProcessor, AutoModelForZeroShotObjectDetection, AutoProcessor, SiglipModel

from detect_layout import Box, facade, observe


PROMPTS = (
    {"window": .26, "door": .27, "shutter": .28},
    {"building": .24, "roof": .22, "chimney": .25, "dormer": .28, "porch": .25,
     "column": .27, "railing": .27, "awning": .27, "stairs": .27},
)

# Contrastive image classification. An undecided pair or insufficient evidence
# can abstain downstream. Raw logits have no calibrated probability interpretation.
CLASSES = {
    "use": {"house": "a residential house", "shop": "a shop with storefront display windows",
            "other": "a public or institutional building"},
    "wall": {"siding": "a building with horizontal clapboard siding", "brick": "a brick building",
             "stone": "a stone masonry building", "stucco": "a building with stucco walls"},
    "roof": {"front_gable": "a triangular gable facing the street",
             "side_gable": "a side gabled roof with a horizontal ridge parallel to the street",
             "hip": "a hipped roof sloping down on all four sides",
             "flat": "a flat roof with a parapet at the top of the wall",
             "shed": "a single sloping shed roof", "mansard": "a French mansard roof",
             "gambrel": "a gambrel barn roof", "cross_gable": "a roof with intersecting gables"},
    "shutters": {"yes": "windows flanked by exterior shutters", "no": "plain windows with bare frames"},
    "porch": {"yes": "a covered front porch supported by posts",
              "no": "an exposed front door set in a plain wall"},
    "chimneys": {"yes": "a chimney sticking up above the roof", "no": "a clear unbroken roofline"},
    "dormers": {"yes": "dormer windows projecting from a roof", "no": "a plain uninterrupted roof"},
    "awning": {"yes": "a fabric awning over an entrance", "no": "an uncovered entrance"},
    "rail": {"yes": "a porch with a railing", "no": "an open porch with no railing"},
    "cover": {"shed": "a porch with a single slope shed roof", "hip": "a porch with a hipped roof",
              "flat": "a porch with a flat roof", "gable": "a porch with a triangular pediment"},
}


def detect(image, processor, model, prompt):
    # Assign one label per query via the best non-punctuation token in each phrase.
    text = ". ".join(prompt) + "."
    inputs = processor(images=image, text=text, return_tensors="pt")
    outputs = model(**inputs)
    token_scores = outputs.logits[0].sigmoid()
    periods = (inputs.input_ids[0] == processor.tokenizer.convert_tokens_to_ids(".")).nonzero().flatten()
    assert len(periods) == len(prompt)
    starts = [1] + (periods[:-1] + 1).tolist()
    scores = torch.stack([token_scores[:, lo:hi].amax(1) for lo, hi in zip(starts, periods.tolist())])
    best, labels = scores.max(0)
    boxes = box_convert(outputs.pred_boxes[0], "cxcywh", "xyxy").clamp(0, 1)
    results = []
    for index, (name, threshold) in enumerate(prompt.items()):
        keep = (labels == index) & (best >= threshold)
        coords, conf = boxes[keep], best[keep]
        for idx in nms(coords, conf, .45):
            xyxy = tuple(round(float(x), 6) for x in coords[idx])
            if xyxy[2] > xyxy[0] and xyxy[3] > xyxy[1]:
                results.append(Box(name, round(float(conf[idx]), 5), xyxy))
    return results


def text_features(model):
    # Use the publisher's JSON tokenizer and 64-token EOS padding.
    tokenizer = Tokenizer.from_file(str(OUT / "siglip" / "tokenizer.json"))
    tokenizer.enable_padding(length=64, pad_id=tokenizer.token_to_id("</s>"), pad_token="</s>")
    texts = ["a photo of " + phrase for group in CLASSES.values() for phrase in group.values()]
    ids = torch.tensor([entry.ids for entry in tokenizer.encode_batch(texts)])
    return torch.nn.functional.normalize(model.get_text_features(input_ids=ids), dim=-1)


def classify(image, frame, porch, processor, model, features):
    def crop(bounds):
        return image.crop(tuple(round(v * n) for v, n in zip(bounds, image.size * 2)))

    whole = crop(frame.box)
    w, h = whole.size
    crops = [whole, whole.crop((0, 0, w, round(.55 * h))), whole.crop((0, round(.30 * h), w, h))]
    if porch:
        crops.append(crop(porch.box))
    pixels = processor(images=crops, return_tensors="pt").pixel_values
    vectors = torch.nn.functional.normalize(model.get_image_features(pixel_values=pixels), dim=-1)
    logits = (vectors @ features.T) * model.logit_scale.exp() + model.logit_bias
    scores, start = {}, 0
    for key, options in CLASSES.items():
        end = start + len(options)
        index = {"roof": 1, "dormers": 1, "chimneys": 1, "wall": 2, "shutters": 2,
                 "awning": 2, "cover": 3, "rail": 3}.get(key, 0)
        if index < len(crops):
            votes = (logits[0, start:end] + logits[index, start:end]) / 2
            scores[key] = {k: round(float(s), 4) for k, s in zip(options, votes)}
        start = end
    return scores


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, help="Read input/*.jpg and write detector/*.json under this folder")
    study = parser.parse_args().study
    base = study or OUT.parent
    inputs = sorted((base / "input").glob("*.jpg" if study else "V[0-9][0-9].jpg"))
    if not inputs:
        raise FileNotFoundError(f"Expected upright JPEG photos in {base / 'input'}")
    output = base / "detector"
    output.mkdir(exist_ok=True)

    def write(name, values):
        (output / f"{name}.json").write_text(json.dumps(values, indent=2, allow_nan=False) + "\n", encoding="utf8")

    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    torch.manual_seed(0)
    timings = {"threads": torch.get_num_threads(), "imports": perf_counter() - START,
               "setup": json.loads((OUT / "setup.json").read_text(encoding="utf8")), "images": {}}

    def timed(log, key, operation):
        start = perf_counter()
        result = operation()
        log[key] = round(perf_counter() - start, 6)
        return result

    def load(folder, processor_cls, model_cls):
        processor = processor_cls.from_pretrained(OUT / folder, local_files_only=True, use_fast=False)
        model = model_cls.from_pretrained(OUT / folder, local_files_only=True, use_safetensors=True).eval()
        return processor, model

    dino = timed(timings, "dino_load", lambda: load("model", AutoProcessor, AutoModelForZeroShotObjectDetection))
    siglip = timed(timings, "siglip_load", lambda: load("siglip", AutoImageProcessor, SiglipModel))
    features = timed(timings, "encode_class_prompts", lambda: text_features(siglip[1]))
    gray = Image.new("RGB", (960, 720), (128, 128, 128))
    timed(timings, "dino_warmup", lambda: detect(gray, *dino, PROMPTS[0]))
    timed(timings, "siglip_warmup", lambda: classify(gray, *facade([]), *siglip, features))
    print("Ready", flush=True)
    boxes, observations, votes, hashes = {}, {}, {}, {}
    for path in inputs:
        start = perf_counter()
        key = path.stem
        record = timings["images"][key] = {}
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        with Image.open(path) as source:
            image = source.convert("RGB")
        record["read"] = perf_counter() - start
        hits = timed(record, "openings", lambda: detect(image, *dino, PROMPTS[0]))
        hits += timed(record, "structure", lambda: detect(image, *dino, PROMPTS[1]))
        frame, porch = timed(record, "select_frame", lambda: facade(hits))
        votes[key] = timed(record, "classify", lambda: classify(image, frame, porch, *siglip, features))
        observations[key] = timed(record, "interpret", lambda: observe(image, hits, frame, porch, votes[key]))
        boxes[key] = [vars(item) for item in hits]
        record["total"] = round(perf_counter() - start, 6)
        print(key, record, flush=True)
    write("boxes", boxes)
    write("observations", observations)
    write("logits", votes)
    write("provenance", {"model_revisions": {DINO: DINO_REV, SIGLIP: SIGLIP_REV}, "sha256": hashes,
                         "detection": PROMPTS, "classification": CLASSES})
    timings["total_excluding_setup"] = perf_counter() - START
    write("timings", timings)


if __name__ == "__main__":
    main()
