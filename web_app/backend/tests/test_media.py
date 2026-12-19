import numpy as np

from app.services import image_processor


class FakeDeepFace:
    def analyze(self, **kwargs):
        return {
            "emotion": {"joy": np.float32(81.5), "neutral": np.float32(18.5)},
            "dominant_emotion": "joy",
        }


def test_image_processor_returns_json_native_numbers(monkeypatch):
    monkeypatch.setattr(image_processor, "_deepface", FakeDeepFace())
    result = image_processor.ImageProcessor().detect_emotion("synthetic.jpg")

    assert result["success"] is True
    assert result["dominant_emotion"] == "joy"
    assert all(type(value) is float for value in result["emotions"].values())
    assert type(result["confidence"]) is float
