import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
payload = {
    "model": "qwen2.5:1.5b",
    "messages": [
        {
            "role": "user",
            "content": "Explique en une phrase ce qu'est un logement immobilier."
        }
    ],
    "stream": False
}

if __name__ == "__main__":
    response = requests.post(OLLAMA_URL, json=payload, timeout=120)
    response.raise_for_status()
    print(response.json()["message"]["content"])