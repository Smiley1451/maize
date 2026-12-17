import os
try:
    from openai import OpenAI
    client = OpenAI(
        api_key=os.environ.get("GROQ_API_KEY", "temp_key"),
        base_url="https://api.groq.com/openai/v1",
    )
    print("Methods in client:", dir(client))
    if hasattr(client, 'responses'):
        print("Methods in client.responses:", dir(client.responses))
except Exception as e:
    print("Error:", e)
