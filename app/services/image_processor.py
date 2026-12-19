import contextlib
import io
import logging
import os
import sys
import threading

# DeepFace's logger emits Unicode status symbols even when analysis is running
# on a legacy Windows console. Make those messages lossless instead of allowing
# an encoding error to abort the request.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

logger = logging.getLogger(__name__)

_deepface = None
_deepface_lock = threading.Lock()


def _load_deepface():
    """Load the optional DeepFace stack lazily and safely on Windows consoles.

    DeepFace prints an emoji-containing warning during import. On machines
    whose console uses CP-1252, that warning can terminate the whole API before
    startup. Keeping the import lazy also prevents image-only dependencies from
    breaking journal, analytics, and assistant features.
    """
    global _deepface
    if _deepface is not None:
        return _deepface

    with _deepface_lock:
        if _deepface is not None:
            return _deepface

        try:
            # The repository already uses PyTorch for text emotion analysis. Reusing
            # that backend avoids the fragile TensorFlow/Keras bridge in DeepFace.
            os.environ["DEEPFACE_BACKEND_ENGINE"] = "pytorch"

            # DeepFace's startup banner contains Unicode characters that cannot
            # be encoded by every Windows console. It is informational only.
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                from deepface import DeepFace
        except Exception as exc:
            raise RuntimeError(
                "Image analysis dependencies are unavailable. Install the TensorFlow/DeepFace requirements and try again."
            ) from exc

        _deepface = DeepFace
        return _deepface

class ImageProcessor:
    """
    Handles facial emotion detection using DeepFace.
    """
    def __init__(self):
        # We don't pre-load the model here because DeepFace handles caching
        # and model loading dynamically when analyze is called.
        pass

    def detect_emotion(self, image_path: str, enforce_detection: bool = False) -> dict:
        """
        Detect emotion from an image using DeepFace.
        
        Args:
            image_path: Path to the image file
            enforce_detection: Whether to raise an error if no face is detected
            
        Returns:
            Dictionary containing detected emotions and confidence
        """
        try:
            # DeepFace.analyze returns a list when multiple faces are detected;
            # keep the first (most prominent) result and turn detector failures
            # into a user-friendly response.
            logger.info("Analyzing image for emotions...")
            deepface = _load_deepface()
            result = deepface.analyze(
                img_path=image_path,
                actions=['emotion'],
                detector_backend='yunet',
                enforce_detection=enforce_detection
            )
            
            if isinstance(result, list):
                # Prioritize faces with positive face_confidence and expressive emotions
                valid_faces = [f for f in result if float(f.get('face_confidence', 1.0) or 0.0) > 0.0]
                if not valid_faces:
                    valid_faces = result
                expressive_faces = [f for f in valid_faces if str(f.get('dominant_emotion', '')).lower() not in ('neutral', '')]
                result = expressive_faces[0] if expressive_faces else valid_faces[0]

            face_confidence = float(result.get('face_confidence', 1.0) or 0.0)
            face_detected = face_confidence > 0.0

            label_map = {
                'angry': 'anger',
                'happy': 'joy',
                'sad': 'sadness',
            }
            emotions = {
                label_map.get(str(label).lower(), str(label).lower()): float(score)
                for label, score in (result.get('emotion', {}) or {}).items()
            }
            raw_dominant = str(result.get('dominant_emotion', 'unknown')).lower()
            dominant_emotion = label_map.get(raw_dominant, raw_dominant)
            confidence = float(emotions.get(dominant_emotion, 0.0) / 100.0)

            # Convert NumPy scalar values to native Python numbers so the
            # result can be serialized by FastAPI and stored by callers.
            return {
                'success': True,
                'face_detected': face_detected,
                'dominant_emotion': dominant_emotion,
                'emotions': emotions,
                'confidence': confidence,
                'face_confidence': face_confidence
            }
            
        except ValueError as e:
            if "Face could not be detected" in str(e):
                logger.warning("No face detected in the image.")
                return {
                    'success': False,
                    'error': 'No face detected in the image. Please try another image with a clear view of a face.'
                }
            logger.error(f"ValueError in DeepFace: {str(e)}")
            return {'success': False, 'error': str(e)}
            
        except Exception as e:
            logger.error(f"Error processing image file: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to analyze image: {str(e)}"
            }

    def analyze_scene_mood(self, image_path: str) -> dict:
        """
        Analyzes the cinematic color, lighting, contrast, and action energy of a visual frame
        when facial emotion is unavailable or to augment scene atmosphere analysis.
        """
        try:
            import cv2
            import numpy as np

            img = cv2.imread(image_path)
            if img is None:
                return {"success": False, "error": "Could not read image"}

            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            brightness = float(np.mean(gray))
            contrast = float(np.std(gray))
            saturation = float(np.mean(hsv[:, :, 1]))
            warmth = float(np.mean(img[:, :, 2]) - np.mean(img[:, :, 0]))
            laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

            # 1. Dark, high contrast/shadows (Horror / Thriller / Mystery suspense)
            if brightness < 60 and contrast > 20:
                dominant = "fear" if warmth < 15 else "anger"
                conf = min(0.92, 0.65 + (60 - brightness) / 120.0)
            elif brightness < 65:
                dominant = "sadness"
                conf = 0.75
            # 2. High action energy (Explosions / Fast movement / Action climax)
            elif laplacian_var > 300 and contrast > 35:
                dominant = "surprise" if brightness > 90 else "fear"
                conf = 0.82
            # 3. Bright, vibrant, warm (Adventure / Comedy / High-energy)
            elif brightness > 120 and saturation > 65 and warmth > 10:
                dominant = "joy"
                conf = min(0.90, 0.65 + saturation / 300.0)
            elif brightness > 135 and saturation > 55:
                dominant = "joy"
                conf = 0.78
            # 4. Low saturation, grey/cool (Melancholy / Bleak drama)
            elif saturation < 35 and brightness < 110:
                dominant = "sadness"
                conf = 0.72
            else:
                dominant = "neutral"
                conf = 0.65

            scores = {
                "fear": 0.05,
                "sadness": 0.05,
                "joy": 0.05,
                "surprise": 0.05,
                "anger": 0.05,
                "disgust": 0.02,
                "neutral": 0.05,
            }
            scores[dominant] = conf
            tot = sum(scores.values())
            scores = {k: float(v / tot) for k, v in scores.items()}

            return {
                "success": True,
                "dominant_emotion": dominant,
                "confidence": float(conf),
                "emotions": scores,
                "metrics": {
                    "brightness": round(brightness, 1),
                    "contrast": round(contrast, 1),
                    "saturation": round(saturation, 1),
                    "warmth": round(warmth, 1),
                    "action_energy": round(laplacian_var, 1),
                }
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

