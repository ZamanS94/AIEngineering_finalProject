import os
from dotenv import load_dotenv
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

def get_model():
    return LiteLlm(
        model="openai/jwwqblcgkizlhxjjbkcp",
        api_base="https://api.lehmus-ai.oulu.fi/v1",
        api_key=os.environ["LEHMUS_API_KEY"],
    )