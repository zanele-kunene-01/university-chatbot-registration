import os
import joblib

# Use a robust relative path to find the model
MODEL_PATH = os.getenv(
    "MODEL_PATH",
    os.path.join(os.path.dirname(__file__), "..", "zee_intent_pipeline.pkl")
)

def load_model():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model file not found at {MODEL_PATH}")
    model = joblib.load(MODEL_PATH)
    return model

# Load the model at import
_model = load_model()

def predict_intent(text):
    """
    Predict intent of a given text using the trained model.
    Returns: (predicted_intent: str, confidence: float)
    """
    proba = _model.predict_proba([text])[0]  # probability for each class
    pred = _model.predict([text])[0]        # predicted class
    class_index = list(_model.classes_).index(pred)
    confidence = proba[class_index]
    return pred, float(confidence)