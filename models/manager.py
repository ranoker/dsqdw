from models.local_provider import LocalProvider
from core.session_manager import SessionManager
from core.conversation_manager import ConversationManager

from config.settings import (
    LOCAL_MODELS,
    DEFAULT_LOCAL_MODEL,
    DEFAULT_CONTEXT_SIZE,
)


class ModelManager:
    def __init__(self):
        self.providers = {"local": LocalProvider()}
        self.session_manager = SessionManager()
        self.conversation_manager = ConversationManager()
        self.active_provider = None
        self.active_model = None
        self.active_mode = None
        self.active_provider_name = None

    def start_session(self, provider="local", model=DEFAULT_LOCAL_MODEL, mode="fast"):
        if provider not in self.providers:
            raise ValueError(f"Unsupported provider: {provider}")
        if mode not in ("fast", "deep"):
            raise ValueError("Mode must be 'fast' or 'deep'.")
        if model not in LOCAL_MODELS:
            raise ValueError(f"Unknown local model: {model}")

        self.session_manager.start(
            model_path=LOCAL_MODELS[model]["path"],
            mode=mode,
            context_size=DEFAULT_CONTEXT_SIZE,
        )
        self.active_provider_name = provider
        self.active_provider = self.providers[provider]
        self.active_model = model
        self.active_mode = mode

    def switch_mode(self, mode):
        if mode not in ("fast", "deep"):
            raise ValueError("Mode must be 'fast' or 'deep'.")
        if self.active_provider is None:
            raise RuntimeError("Start an AURORA session first.")
        self.session_manager.switch_mode(mode)
        self.active_mode = mode

    def switch_model(self, model):
        if model not in LOCAL_MODELS:
            raise ValueError(f"Unknown local model: {model}")
        if self.active_provider is None:
            self.start_session(model=model, mode="fast")
            return
        if model == self.active_model:
            return

        mode = self.active_mode
        provider_name = self.active_provider_name
        self.session_manager.stop()
        try:
            self.session_manager.start(
                model_path=LOCAL_MODELS[model]["path"],
                mode=mode,
                context_size=DEFAULT_CONTEXT_SIZE,
            )
        except Exception:
            # Restore the previous model if the requested one cannot start.
            previous_path = LOCAL_MODELS[self.active_model]["path"]
            try:
                self.session_manager.start(
                    model_path=previous_path,
                    mode=mode,
                    context_size=DEFAULT_CONTEXT_SIZE,
                )
            except Exception as rollback_error:
                self.active_provider = None
                self.active_model = None
                self.active_mode = None
                self.active_provider_name = None
                raise RuntimeError(
                    f"Model switch failed and rollback failed: {rollback_error}"
                )
            raise

        self.active_provider_name = provider_name
        self.active_provider = self.providers[provider_name]
        self.active_model = model
        self.active_mode = mode

    def new_conversation(self):
        return self.conversation_manager.create_conversation()

    def load_conversation(self, conversation_id):
        return self.conversation_manager.load_conversation(conversation_id)

    def list_conversations(self):
        return self.conversation_manager.list_conversations()

    def _require_ready(self):
        if self.active_provider is None:
            raise RuntimeError("Start an AURORA session first.")
        if self.conversation_manager.active_data is None:
            raise RuntimeError("Create or load a conversation first.")

    def generate_stream(self, prompt: str):
        self._require_ready()
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        history = self.conversation_manager.get_context_messages()
        messages = history + [{"role": "user", "content": prompt}]
        answer_parts = []

        for token in self.active_provider.generate_stream(
            messages=messages,
            model=LOCAL_MODELS[self.active_model]["api_name"],
        ):
            answer_parts.append(token)
            yield token

        answer = "".join(answer_parts)
        if not answer.strip():
            raise RuntimeError("Model returned an empty response.")

        self.conversation_manager.add_turn(
            user_message=prompt,
            assistant_message=answer,
        )

    def generate(self, prompt: str) -> str:
        return "".join(self.generate_stream(prompt)).strip()

    def generate_task(self, prompt: str) -> str:
        """Run an agent subtask without polluting the user's chat history."""
        if self.active_provider is None:
            raise RuntimeError("Start an AURORA session first.")
        if not prompt or not prompt.strip():
            raise ValueError("Task prompt cannot be empty.")
        return self.active_provider.generate(
            prompt=prompt,
            model=LOCAL_MODELS[self.active_model]["api_name"],
        )

    def stop_session(self):
        self.session_manager.stop()
        self.active_provider = None
        self.active_model = None
        self.active_mode = None
        self.active_provider_name = None
