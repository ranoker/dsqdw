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

        self.providers = {
            "local": LocalProvider()
        }

        self.session_manager = SessionManager()
        self.conversation_manager = ConversationManager()

        self.active_provider = None
        self.active_model = None
        self.active_mode = None

    def start_session(
        self,
        provider="local",
        model=DEFAULT_LOCAL_MODEL,
        mode="fast",
    ):

        if provider not in self.providers:
            raise ValueError(
                f"Unsupported provider: {provider}"
            )

        if mode not in ("fast", "deep"):
            raise ValueError(
                "Mode must be 'fast' or 'deep'."
            )

        if model not in LOCAL_MODELS:
            raise ValueError(
                f"Unknown local model: {model}"
            )

        model_config = LOCAL_MODELS[model]

        self.session_manager.start(
            model_path=model_config["path"],
            mode=mode,
            context_size=DEFAULT_CONTEXT_SIZE,
        )

        self.active_provider = self.providers[provider]
        self.active_model = model
        self.active_mode = mode

    def new_conversation(self):
        return self.conversation_manager.create_conversation()

    def load_conversation(self, conversation_id):
        return self.conversation_manager.load_conversation(
            conversation_id
        )

    def list_conversations(self):
        return self.conversation_manager.list_conversations()

    
    def generate_stream(self, prompt: str):

        if self.active_provider is None:
            raise RuntimeError("Start an AURORA session first.")

        if self.conversation_manager.active_data is None:
            raise RuntimeError("Create or load a conversation first.")

        history = self.conversation_manager.get_context_messages()

        messages = history + [
            {"role": "user", "content": prompt}
        ]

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


    def stop_session(self):

        self.session_manager.stop()

        self.active_provider = None
        self.active_model = None
        self.active_mode = None
