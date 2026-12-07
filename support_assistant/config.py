"""Central configuration for the Pehla Kadam support assistant."""
from dataclasses import dataclass
import os

DEFAULT_MODEL = os.getenv("HF_MODEL", "Qwen/Qwen2.5-7B-Instruct-1M")
HF_API_BASE = "https://router.huggingface.co/v1/chat/completions"
BATCH_SIZE = 20
DEFAULT_DRAFT_COUNT = 10
MAX_REPLY_WORDS = 59

@dataclass
class RunConfig:
    csv_path: str
    policy_path: str
    output_dir: str
    hf_token: str = ""
    model: str = DEFAULT_MODEL
    draft_count: int = DEFAULT_DRAFT_COUNT
