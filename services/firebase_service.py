import os
import logging
from typing import Any, Dict

import firebase_admin
from firebase_admin import credentials, firestore

logger = logging.getLogger(__name__)


class FirebaseService:
    """Singleton‑like service for Firebase operations.

    The first instantiation loads the service account credentials and
    initializes the Firestore client. Subsequent instantiations reuse the
    already‑initialized app.
    """

    def __init__(self) -> None:
        self.is_initialized = False
        # Path to the service account JSON file; adapt if stored elsewhere.
        config_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "firebase_config.json")
        )
        if not os.path.exists(config_path):
            logger.warning(
                "Firebase configuration file not found. Please place 'firebase_config.json' "
                f"in the project root (expected at {config_path})."
            )
            return
        try:
            # Initialize Firebase app only once.
            if not firebase_admin._apps:
                cred = credentials.Certificate(config_path)
                firebase_admin.initialize_app(cred)
            self._db = firestore.client()
            self.is_initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize Firebase: {e}")

    def add_feedback(self, data: Dict[str, Any]) -> None:
        """Add a feedback document to the ``feedback`` collection.

        Parameters
        ----------
        data: dict
            Dictionary containing ``name``, ``email``, ``feedback`` and a
            ``timestamp``. Extra keys are ignored by Firestore.
        """
        if not self.is_initialized:
            raise RuntimeError(
                "Firebase is not initialized. Please configure 'firebase_config.json'."
            )
        # Ensure required fields exist.
        if "feedback" not in data or not data["feedback"]:
            raise ValueError("Feedback text is required.")
        self._db.collection("feedback").add(data)
