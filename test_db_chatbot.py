import asyncio
import json
import os
import sys

# Add backend directory to sys.path
sys.path.insert(0, r"c:\Users\Dell\Desktop\trinethra-backend\trinethra-backend")

from app.config import get_settings
from app.catalyst_client import get_catalyst_client
from app.services.catalyst_service import CatalystService
from app.services.chatbot_service import ChatbotService

async def run_tests():
    settings = get_settings()
    client = get_catalyst_client()
    catalyst_service = CatalystService(client, request=None)
    service = ChatbotService(settings, catalyst_service)

    test_queries = [
        "1. Find all theft cases.",
        "2. Find cases under investigation.",
        "3. Find cases in Bengaluru Urban.",
        "4. Show accused details for FIR HAV-U69/2020/000001.",
        "5. Count cases by crime category.",
        "6. Find cases registered during 2024."
    ]

    print("=== TESTING 6 REQUIRED DATABASE-GROUNDED QUERIES ===")
    for q_text in test_queries:
        clean_q = q_text.split(". ", 1)[1]
        print(f"\n=======================================================")
        print(f"QUESTION: {clean_q}")
        print(f"=======================================================")
        try:
            answer, sources = await service.get_rag_response(clean_q)
            print(f"ANSWER:\n{answer}\n")
            print(f"SOURCES ({len(sources)}):")
            for s in sources[:5]:
                print(f"  - {s}")
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_tests())
