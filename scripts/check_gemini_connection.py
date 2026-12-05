
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types


def main():
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env")

    print("Connecting to Gemini...", flush=True)

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30000),
    )

    try:
        start = time.perf_counter()

        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            contents="Reply with exactly: VoxGuard connection successful.",
            config=types.GenerateContentConfig(
                max_output_tokens=30,
                temperature=0,
            ),
        )

        print("\nGemini response:")
        print(response.text)
        print(f"Response time: {time.perf_counter() - start:.2f}s")

    except Exception as error:
        print("Gemini request failed:", repr(error))

    finally:
        client.close()


if __name__ == "__main__":
    main()
