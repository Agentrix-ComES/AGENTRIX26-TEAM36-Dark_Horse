"""
Shared LLM instance for SmartBasket AI workflow.
Uses Google Gemini 2.5 Flash model as per global instructions.
"""
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# Load environment variables (contains GEMINI_API_KEY)
load_dotenv()

# Initialize the Gemini model following instructions
# Standard key name used by langchain-google-genai is GEMINI_API_KEY
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.7
)
