
from openai import OpenAI


SYSTEM_PROMPT = """
You are AURORA, a scientific and technical AI assistant.

Prioritize factual accuracy.
Never fabricate sources, data or calculations.
Distinguish verified facts, assumptions and uncertainty.
Explain technical subjects rigorously.
If evidence is insufficient, state that clearly.
"""


class LocalProvider:

    def __init__(
        self,
        base_url="http://127.0.0.1:8080/v1",
        api_key="local",
    ):
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=300.0,
        )

    def generate_stream(
        self,
        messages: list,
        model="local",
        temperature=0.6,
        top_p=0.95,
    ):

        request_messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *messages,
        ]

        response = self.client.chat.completions.create(
            model=model,
            messages=request_messages,
            temperature=temperature,
            top_p=top_p,
            stream=True,
        )

        for chunk in response:

            if not chunk.choices:
                continue

            content = chunk.choices[0].delta.content

            if isinstance(content, str) and content:
                yield content

    
    def generate(
        self,
        prompt=None,
        messages=None,
        model="local",
        temperature=0.6,
        top_p=0.95,
    ):

        if messages is None:
            if prompt is None:
                raise ValueError("Provide prompt or messages.")

            messages = [
                {"role": "user", "content": prompt}
            ]

        result = "".join(
            self.generate_stream(
                messages=messages,
                model=model,
                temperature=temperature,
                top_p=top_p,
            )
        )

        if not result.strip():
            raise RuntimeError(
                "Local model returned an empty response."
            )

        return result.strip()

