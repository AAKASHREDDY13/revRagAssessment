import inspect
from livekit.agents import llm

print("LLM:")
for name, member in inspect.getmembers(llm.LLM):
    if not name.startswith("__"):
        print(f"  {name}: {member}")

print("\nLLMStream:")
for name, member in inspect.getmembers(llm.LLMStream):
    if not name.startswith("__"):
        print(f"  {name}: {member}")
