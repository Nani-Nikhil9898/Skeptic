import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY_02")

GEN_MODEL = "gemini-3.1-flash-lite"
llm = ChatGoogleGenerativeAI(model=GEN_MODEL, google_api_key=api_key, temperature=0)

def invoke_text(prompt: str) -> str:
    """llm.invoke(prompt).content is NOT guaranteed to be a plain string --
    Gemini responses can come back as a list of content blocks instead,
    e.g. [{"type": "text", "text": "...", "extras": {...}}]. Every node
    that wants plain text should call this instead of touching
    llm.invoke(...).content directly, so this normalization lives in one
    place rather than being reimplemented (and possibly gotten wrong) in
    every node file."""
    response = llm.invoke(prompt)
    content = response.content
 
    if isinstance(content, str):
        return content
 
    # content is a list of content blocks -- concatenate the text parts
    return "".join(
        block.get("text", "") for block in content if isinstance(block, dict)
    )
 
 
def get_structured_llm(schema_model):
    """Returns a Runnable whose .invoke() gives back a parsed instance of
    schema_model directly -- no manual JSON parsing needed."""
    return llm.with_structured_output(schema_model, method="json_schema")
