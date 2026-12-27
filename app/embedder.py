"""all-MiniLM-L6-v2 run with ONNX Runtime: same model, no PyTorch, much less memory."""
from pathlib import Path

import numpy as np
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

# Keep the model inside the project so a server downloads it once, at build time
ONNXMiniLM_L6_V2.DOWNLOAD_PATH = Path(__file__).resolve().parent.parent / "model_cache"


class Embedder:
    def __init__(self):
        self.model = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])

    def encode(self, texts):
        """Returns one normalised 384-number vector per text."""
        return np.array(self.model(list(texts)))