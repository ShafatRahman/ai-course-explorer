"""Configuration settings for the AI Course Explorer application."""

import os
from pathlib import Path

# Load .env file
from dotenv import load_dotenv

# Base paths
BASE_DIR = Path(__file__).parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / ".env")
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Data files
COURSES_FILE = DATA_DIR / "courses.json"
FAISS_INDEX_FILE = DATA_DIR / "courses.faiss"
METADATA_FILE = DATA_DIR / "courses_metadata.json"

# Scraping settings
CAB_URL = "https://cab.brown.edu/"
BULLETIN_URL = "https://bulletin.brown.edu/"
BULLETIN_CONCENTRATIONS_URL = "https://bulletin.brown.edu/the-college/concentrations/"

# Embedding settings
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_DIMENSION = 384  # For MiniLM-L6-v2

# LLM settings
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
HUGGINGFACE_API_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.1"
HUGGINGFACE_API_TOKEN = os.getenv("HUGGINGFACE_API_TOKEN", "")

# OpenAI fallback (optional - set via environment variable)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

# OpenRouter settings (supports many providers including Cerebras)
# Get your API key at: https://openrouter.ai/
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
# Cerebras models are extremely fast - use llama or other open-source models
# Options: "cerebras/llama-3.3-70b", "cerebras/llama3.1-8b", "meta-llama/llama-3-70b-instruct"
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-oss-20b")

# RAG settings
DEFAULT_TOP_K = 5
HYBRID_ALPHA = 0.7  # Weight for semantic search (1-alpha for keyword)

# API settings
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = os.getenv("LOG_DIR", str(BASE_DIR / "logs"))

# LangSmith (LLM Observability)
# Set LANGCHAIN_API_KEY to enable tracing at https://smith.langchain.com/
LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY", "")
LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "ai-course-explorer")
