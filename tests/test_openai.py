
from marketmind.llm import get_openai_client
import os

client = get_openai_client()

model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

response = client.responses.create(
    model=model,
    input="Reply with exactly: MarketMind AI connection successful."
)

print(response.output_text)
