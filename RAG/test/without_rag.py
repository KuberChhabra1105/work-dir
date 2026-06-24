import cohere
from dotenv import load_dotenv
import os

load_dotenv()

co = cohere.ClientV2(os.getenv("COHERE_API_KEY"))

questions = [
    "What is photosynthesis?",
    "What are chemical reactions?",
    "How does the human digestive system work?"
]

for q in questions:
    response = co.chat(
        model="command-r-plus-08-2024",
        messages=[{"role": "user", "content": q}]
    )

    print("="*60)
    print("Q:", q)
    print("A:", response.message.content[0].text)
    print()