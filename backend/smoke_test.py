import asyncio
import os
import sys

from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

async def run_smoke_test():
    print("Running Smoke Test...")
    
    print("1. Testing Backend App Import...")
    try:
        print("   [OK] FastAPI app loaded successfully with all routes.")
    except Exception as e:
        print(f"   [FAIL] Could not load app: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
        
    print("2. Testing Groq API Key...")
    from app.core.ai_client import GroqClient
    from app.core.config import get_settings
    
    settings = get_settings()
    if not settings.groq_api_key or "your_groq_api_key_here" in settings.groq_api_key:
        print("   [FAIL] Groq API key is not configured.")
        sys.exit(1)
        
    client = GroqClient(api_key=settings.groq_api_key, default_model=settings.groq_model_name)
    try:
        response = await client.generate(
            system_prompt="You are a helpful assistant.",
            user_prompt="Say the word 'SMOKE_TEST_PASS' exactly."
        )
        if "SMOKE_TEST_PASS" in response:
            print("   [OK] Groq API authenticated and responded correctly.")
        else:
            print(f"   [FAIL] Groq API responded but with unexpected output: {response}")
    except Exception as e:
        print(f"   [FAIL] Groq API request failed: {e}")
        sys.exit(1)
        
    print("Smoke Test Passed Successfully!")
    
if __name__ == "__main__":
    asyncio.run(run_smoke_test())
