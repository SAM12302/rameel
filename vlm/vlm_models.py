"""VLM Model Handler for Driver License Extraction.

Supports:
  - base: original Qwen3-VL-2B-Instruct
  - seal: single merged model (LoRA already merged into weights)

IMPORTANT:
  - No PeftModel is used for "seal" because it's merged and has
    NO adapter_config.json.
"""
import os
import json
import re
from datetime import datetime
from typing import Dict, Optional

from PIL import Image
import torch
from transformers import (
    AutoModelForVision2Seq,
    AutoProcessor
)

# Paths
BASE_MODEL_PATH = (
    "/mnt/nvme1n1/SEAL/models/Qwen__Qwen3-VL-2B-Instruct"
)
SEAL_MODEL_PATH = (
    "/mnt/nvme0n1/seal164/models/qwen3vl_2b_dl_merged_bf16"
)

FIELDS = [
    "state", "dob", "last_name", "first_name", "gender", "address"
]

# Caches
_base_model = None
_base_processor = None
_seal_model = None
_seal_processor = None


# ------------------------ normalization helpers ------------------------ #

def _norm_text(s: str) -> str:
    """Normalize text field.

    Args:
        s: Input text string.

    Returns:
        str: Normalized lowercase text with normalized whitespace.
    """
    s = (s or "na").strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s


def _norm_gender(s: str) -> str:
    """Normalize gender field.

    Args:
        s: Input gender string.

    Returns:
        str: Normalized gender ('m', 'f', or 'na').
    """
    s = _norm_text(s)
    if s in ["m", "male"]:
        return "m"
    if s in ["f", "female"]:
        return "f"
    return "na"


def _norm_dob(s: str) -> str:
    """Normalize date of birth field.

    Args:
        s: Input date string.

    Returns:
        str: Normalized date in YYYY-MM-DD format or 'na'.
    """
    s = _norm_text(s)
    if s == "na":
        return "na"
    # remove time part like "1956-08-06 00:00:00"
    s = s.split()[0]
    fmts = [
        "%m/%d/%Y", "%m-%d-%Y", "%Y-%m-%d",
        "%d-%m-%Y", "%d/%m/%Y"
    ]
    for fmt in fmts:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except Exception:
            pass
    return s


def normalize_record(rec: Dict[str, str]) -> Dict[str, str]:
    """Normalize all fields in a record.

    Args:
        rec: Dictionary with raw field values.

    Returns:
        Dict[str, str]: Dictionary with normalized field values.
    """
    out = {}
    out["state"] = _norm_text(rec.get("state", "na"))
    out["dob"] = _norm_dob(rec.get("dob", "na"))
    out["first_name"] = _norm_text(rec.get("first_name", "na"))
    out["last_name"] = _norm_text(rec.get("last_name", "na"))
    out["gender"] = _norm_gender(rec.get("gender", "na"))
    out["address"] = _norm_text(rec.get("address", "na"))
    return out


def safe_parse_json(text: str) -> Optional[Dict[str, str]]:
    """Safely parse JSON from text, handling normalization.

    Args:
        text: Text containing JSON.

    Returns:
        Optional[Dict[str, str]]: Parsed and normalized dictionary
        if successful, None otherwise.
    """
    try:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        parsed = json.loads(text[start:end + 1])
        out = {}
        for f in FIELDS:
            v = parsed.get(f, "na")
            if not isinstance(v, str):
                v = "na"
            if f == "gender":
                out[f] = _norm_gender(v)
            elif f == "dob":
                out[f] = _norm_dob(v)
            else:
                out[f] = _norm_text(v)
        return out
    except Exception:
        return None


# ------------------------ model loading ------------------------ #

def _get_torch_dtype():
    """Get appropriate torch dtype based on CUDA availability.

    Returns:
        torch.dtype: bfloat16 if CUDA available, float32 otherwise.
    """
    if torch.cuda.is_available():
        return torch.bfloat16
    return torch.float32


def load_base_model():
    """Load base Qwen model + processor.

    Returns:
        Tuple[AutoModelForVision2Seq, AutoProcessor]: Model and
        processor tuple.
    """
    global _base_model, _base_processor

    if _base_model is None or _base_processor is None:
        print("Loading base Qwen3-VL model...")
        _base_processor = AutoProcessor.from_pretrained(
            BASE_MODEL_PATH,
            trust_remote_code=True
        )

        _base_model = AutoModelForVision2Seq.from_pretrained(
            BASE_MODEL_PATH,
            device_map="auto" if torch.cuda.is_available() else None,
            torch_dtype=_get_torch_dtype(),
            trust_remote_code=True,
        )
        if not torch.cuda.is_available():
            _base_model = _base_model.to("cpu")

        _base_model.eval()
        print("Base model loaded.")
    return _base_model, _base_processor


def load_seal_model():
    """Load MERGED SEAL model + processor (NO LoRA, NO PEFT).

    Returns:
        Tuple[AutoModelForVision2Seq, AutoProcessor]: Model and
        processor tuple.
    """
    global _seal_model, _seal_processor

    if _seal_model is None or _seal_processor is None:
        print("Loading merged SEAL model...")
        try:
            _seal_processor = AutoProcessor.from_pretrained(
                SEAL_MODEL_PATH,
                trust_remote_code=True
            )
        except Exception as e:
            # Fallback: try to load processor from base model
            print(
                f"Warning: Could not load processor from "
                f"{SEAL_MODEL_PATH}, trying base model processor..."
            )
            _seal_processor = AutoProcessor.from_pretrained(
                BASE_MODEL_PATH,
                trust_remote_code=True
            )

        _seal_model = AutoModelForVision2Seq.from_pretrained(
            SEAL_MODEL_PATH,
            device_map="auto" if torch.cuda.is_available() else None,
            torch_dtype=_get_torch_dtype(),
            trust_remote_code=True,
        )
        if not torch.cuda.is_available():
            _seal_model = _seal_model.to("cpu")

        _seal_model.eval()
        print("Merged SEAL model loaded.")
    return _seal_model, _seal_processor


# ------------------------ inference ------------------------ #

SYSTEM_TEXT = (
    "Infer only for driving licences, if it is not a driving "
    "license output \"na\" for all fields. "
    "you are an expert system that extracts structured information "
    "Only from images of US driving licenses. output valid JSON only."
)

USER_TEXT = (
    "extract these fields from the driving license image and return "
    "only a valid json object with lowercase keys exactly: state, "
    "dob, last_name, first_name, gender, address. "
    "do not guess. if any field is missing or unreadable so "
    "output-> \"na\". "
    "all values must be strings. output json only, no extra text."
)


@torch.inference_mode()
def extract_fields(
    image_path: str,
    model_type: str = "seal",
    max_new_tokens: int = 128
) -> str:
    """Extract fields from a driving license image.

    Args:
        image_path: Path to the image file.
        model_type: Model type to use ('base' or 'seal').
        max_new_tokens: Maximum number of tokens to generate.

    Returns:
        str: JSON string with extracted fields.

    Raises:
        FileNotFoundError: If image file does not exist.
        ValueError: If model_type is unknown.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    img = Image.open(image_path).convert("RGB").resize((640, 640))

    if model_type == "base":
        model, processor = load_base_model()
    elif model_type == "seal":
        model, processor = load_seal_model()
    else:
        raise ValueError(f"Unknown model_type: {model_type}")

    messages = [
        {
            "role": "system",
            "content": [{"type": "text", "text": SYSTEM_TEXT}]
        },
        {
            "role": "user",
            "content": [
                {"type": "image", "image": img},
                {"type": "text", "text": USER_TEXT}
            ]
        }
    ]

    prompt = processor.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )
    enc = processor(
        text=prompt,
        images=img,
        return_tensors="pt"
    )
    enc = {k: v.to(model.device) for k, v in enc.items()}

    out = model.generate(
        **enc,
        max_new_tokens=max_new_tokens,
        do_sample=False
    )
    gen = out[:, enc["input_ids"].shape[1]:]
    text = processor.tokenizer.decode(
        gen[0],
        skip_special_tokens=True
    )

    parsed = safe_parse_json(text)
    if parsed:
        normalized = normalize_record(parsed)
        return json.dumps(normalized, indent=2)
    return json.dumps({f: "na" for f in FIELDS}, indent=2)
