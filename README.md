# AI Course Explorer

A RAG (Retrieval-Augmented Generation) application for searching Brown University courses using natural language queries.

## Overview

AI Course Explorer enables students to ask questions like "What courses cover machine learning?" or "Who teaches CSCI0320 and when does it meet?" and receive intelligent, contextual answers synthesized from course data.

**Key Features:**
- Multi-source data ingestion (CAB + Bulletin)
- Hybrid search (semantic + keyword)
- Multi-provider LLM support with automatic fallback
- Time-aware queries ("courses on Fridays after 3pm")
- Comprehensive evaluation framework
- Production-ready deployment

---

## System Architecture

```
+------------------+     +------------------+
|   CAB Scraper    |     | Bulletin Scraper |
|   (Playwright)   |     |  (BeautifulSoup) |
+--------+---------+     +--------+---------+
         |                        |
         +----------+-------------+
                    |
                    v
              +-----+-----+
              |   ETL     |
              | Pipeline  |
              +-----+-----+
                    |
                    v
              +-----+-----+              +------------------+
              |  FAISS    |              |    Streamlit     |
              |  Index    |              |    Frontend      |
              +-----+-----+              +--------+---------+
                    |                             |
                    v                             v
         +----------+----------+       +----------+----------+
         | Hybrid Retriever    |<------+      FastAPI        |
         | (Semantic + BM25)   |       |      Backend        |
         +----------+----------+       +---------------------+
                    |
                    v
         +----------+----------+
         |   LLM Generator     |
         | (OpenRouter/Ollama/ |
         |  OpenAI/HuggingFace)|
         +---------------------+
```

---

## Project Structure

```
ai-course-explorer/
├── backend/
│   ├── app.py                  # FastAPI application & endpoints
│   ├── config.py               # Configuration settings
│   ├── models.py               # Pydantic data models
│   ├── interfaces.py           # Abstract base classes
│   ├── etl/
│   │   ├── base.py             # Scraper/storage interfaces
│   │   ├── scraper_cab.py      # CAB scraper (Playwright)
│   │   ├── scraper_bulletin.py # Bulletin scraper (BeautifulSoup)
│   │   ├── pipeline.py         # ETL orchestration & merging
│   │   ├── storage.py          # File storage implementation
│   │   └── change_detector.py  # Change detection (for updates)
│   ├── rag/
│   │   ├── embeddings.py       # sentence-transformers embeddings
│   │   ├── vector_store.py     # FAISS vector store
│   │   └── retriever.py        # Hybrid search (semantic + BM25)
│   ├── llm/
│   │   └── generator.py        # Multi-provider LLM generation
│   ├── evaluation/
│   │   ├── metrics.py          # Retrieval & answer metrics
│   │   ├── evaluator.py        # Evaluation orchestration
│   │   └── llm_judge.py        # LLM-as-judge implementation
│   ├── services/
│   │   ├── container.py        # Dependency injection
│   │   ├── course_service.py   # Course data operations
│   │   └── search_service.py   # Search orchestration
│   └── utils/
│       ├── logging_config.py   # Logging setup
│       ├── observability.py    # LangSmith integration
│       └── time_parser.py      # Natural language time parsing
├── frontend/
│   ├── app.py                  # Streamlit application
│   ├── components/             # UI components
│   ├── styles/                 # Theming (Impiricus dark theme)
│   └── utils/api.py            # Backend API client
├── scripts/
│   ├── run_etl.py              # ETL pipeline runner
│   └── run_evaluation.py       # Evaluation runner
├── tests/                      # Comprehensive test suite
├── data/                       # Persisted data files
├── requirements.txt
├── Dockerfile
├── Dockerfile.fly              # Production Dockerfile
├── docker-compose.yml
├── fly.toml                    # Fly.io configuration
├── supervisord.conf            # Process management
├── pytest.ini
├── report.md                   # Technical report
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- (Optional) Ollama for local LLM support
- (Optional) Docker for containerized deployment

### 1. Clone and Setup

```bash
git clone <repository-url>
cd ai-course-explorer

# Create virtual environment
python -m venv venv

# Activate it
source venv/bin/activate        # macOS/Linux
# OR
venv\Scripts\activate           # Windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys (optional)
```

### 4. Run ETL Pipeline

```bash
# Full scrape (takes several minutes)
python scripts/run_etl.py

# Quick test with limited data
python scripts/run_etl.py --test
```

### 5. Start the Application

**Terminal 1 - Backend:**
```bash
uvicorn app:app --reload
```

**Terminal 2 - Frontend:**
```bash
streamlit run frontend/app.py
```

### 6. Access the Application

- **Frontend**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## LLM Configuration

The application supports multiple LLM providers with automatic fallback:

### Provider Priority
1. **OpenRouter** (recommended) - Fast, cost-effective
2. **Ollama** - Local, free, works offline
3. **OpenAI** - Reliable cloud option
4. **HuggingFace** - Free tier available

### Setup Options

#### Option 1: OpenRouter (Recommended)
```bash
# .env
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=openai/gpt-oss-20b
```

Get your API key at [openrouter.ai](https://openrouter.ai/)

#### Option 2: Ollama (Local)
```bash
# Install Ollama
brew install ollama  # macOS
# OR download from ollama.ai

# Pull a model
ollama pull mistral

# Start server
ollama serve
```

#### Option 3: OpenAI
```bash
# .env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-3.5-turbo
```

#### No LLM Configured
The app still works without an LLM - it returns raw course data without generated answers.

---

## Docker Deployment

### Local Development
```bash
docker-compose up --build
```

### Production (Fly.io)
```bash
# Install Fly CLI
brew install flyctl  # macOS

# Deploy
fly launch
fly deploy
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/query` | POST | Search courses and generate answer |
| `/health` | GET | Health check |
| `/stats` | GET | Index statistics |
| `/departments` | GET | List all departments |
| `/llm-status` | GET | LLM backend status |
| `/build-index` | POST | Rebuild search index |
| `/evaluate` | GET | Query metrics |
| `/run-evaluation` | POST | Run RAG evaluation |
| `/evaluate-answer` | POST | Evaluate single answer |

### Example Query

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "q": "What courses cover machine learning?",
    "department": "CSCI",
    "top_k": 5
  }'
```

### Response Format

```json
{
  "answer": "Based on the course information, here are machine learning courses...",
  "courses": [
    {
      "course_code": "CSCI1420",
      "title": "Machine Learning",
      "department": "CSCI",
      "instructor": "Chen Sun",
      "meeting_times": "MWF 2:00-2:50pm",
      "similarity": 0.92,
      "semantic_score": 0.95,
      "keyword_score": 0.85,
      "source": "Both"
    }
  ],
  "latency_ms": 450,
  "query": "What courses cover machine learning?"
}
```

---

## Example Queries

Test your deployment with these queries:

1. **Specific course lookup**
   > "Who teaches APMA2680, and when does the class meet?"

2. **Topic-based search**
   > "I am interested in Philosophy courses related to metaphysics. Which ones do you recommend?"

3. **Cross-source comparison**
   > "Find a Brown Bulletin course similar to CSCI0320 from CAB."

4. **Time-based filtering**
   > "List all CAB courses taught on Fridays after 3 pm related to machine learning."

5. **Department exploration**
   > "What introductory computer science courses are available?"

---

## Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| **LLM Settings** | | |
| `OPENROUTER_API_KEY` | (none) | OpenRouter API key |
| `OPENROUTER_MODEL` | `openai/gpt-oss-20b` | OpenRouter model |
| `OLLAMA_MODEL` | `mistral` | Ollama model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OPENAI_API_KEY` | (none) | OpenAI API key |
| `OPENAI_MODEL` | `gpt-3.5-turbo` | OpenAI model |
| `HUGGINGFACE_API_TOKEN` | (none) | HuggingFace token |
| **Embedding Settings** | | |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model |
| **RAG Settings** | | |
| `DEFAULT_TOP_K` | `5` | Default results to retrieve |
| `HYBRID_ALPHA` | `0.7` | Semantic vs keyword weight |
| **Logging** | | |
| `LOG_LEVEL` | `INFO` | Log verbosity |
| `LOG_DIR` | `./logs` | Log file directory |
| **Observability** | | |
| `LANGCHAIN_API_KEY` | (none) | LangSmith API key |
| `LANGCHAIN_PROJECT` | `ai-course-explorer` | LangSmith project |

See `.env.example` for all options.

---

## Data Files

| File | Format | Purpose |
|------|--------|---------|
| `data/courses.json` | JSON | Raw scraped course data |
| `data/courses.faiss` | Binary | FAISS vector index |
| `data/courses_metadata.json` | JSON | Course metadata for retrieval |

---

## Testing

```bash
# Run all tests
pytest

# With coverage report
pytest --cov=backend --cov-report=html

# Fast tests only (skip slow embedding tests)
pytest -m "not slow"

# Specific test file
pytest tests/test_retriever.py -v

# Integration tests only
pytest -m integration
```

### Test Coverage

| Component | Test File | Focus |
|-----------|-----------|-------|
| Data models | `test_models.py` | Validation, serialization |
| Storage | `test_storage.py` | File I/O, async |
| Embeddings | `test_embeddings.py` | Model loading, batching |
| Vector store | `test_vector_store.py` | Index, search, persistence |
| Retriever | `test_retriever.py` | Hybrid search, filtering |
| LLM | `test_llm.py`, `test_langchain.py` | Generation, fallbacks |
| Evaluation | `test_evaluation.py` | Metrics, LLM judge |
| Time parser | `test_time_parser.py` | Time query parsing |
| Integration | `test_basic.py` | End-to-end flows |

---

## Evaluation

### Run Evaluation

```bash
# Retrieval metrics only (fast)
python scripts/run_evaluation.py --no-llm

# Full evaluation with answer quality
python scripts/run_evaluation.py

# Save report
python scripts/run_evaluation.py --output evaluation_report.json
```

### Metrics

**Retrieval Metrics:**
- Precision@K, Recall@K, MRR, NDCG@K, Hit Rate

**Answer Quality (LLM-as-Judge):**
- Relevance, Faithfulness, Completeness, Coherence

See [report.md](report.md) for detailed evaluation methodology.

---

## Adding Additional Datasets

The system is designed to easily incorporate new data sources. Follow these steps:

### Step 1: Define the Data Source

Add your new source to the `DataSource` enum in `backend/models.py`:

```python
class DataSource(str, Enum):
    CAB = "CAB"
    BULLETIN = "Bulletin"
    YOUR_SOURCE = "YourSource"  # Add your new source
```

### Step 2: Create a Scraper/Loader

Create a new scraper that inherits from `BaseScraper`:

```python
# backend/etl/scraper_newsource.py
from backend.etl.base import BaseScraper
from backend.models import Course, DataSource

class NewSourceScraper(BaseScraper):
    def get_source(self) -> DataSource:
        return DataSource.YOUR_SOURCE
    
    async def scrape(self, limit: int | None = None) -> list[Course]:
        courses = []
        
        # Option A: Scrape from a website
        # async with aiohttp.ClientSession() as session:
        #     response = await session.get("https://example.com/courses")
        #     data = await response.json()
        
        # Option B: Load from a file (CSV, JSON, etc.)
        # with open("data/external_courses.json") as f:
        #     data = json.load(f)
        
        # Option C: Query an API
        # response = requests.get("https://api.example.com/courses")
        # data = response.json()
        
        for item in data:
            course = Course(
                course_code=item["code"],
                title=item["title"],
                department=item["dept"],
                description=item.get("description", ""),
                instructor=item.get("instructor"),
                meeting_times=item.get("schedule"),
                source=DataSource.YOUR_SOURCE,
            )
            courses.append(course)
            
            if limit and len(courses) >= limit:
                break
        
        return courses
```

### Step 3: Register in the Pipeline

Update `backend/etl/pipeline.py` to include your scraper:

```python
from backend.etl.scraper_newsource import NewSourceScraper

# In the ETLPipeline class, add to the scrapers list:
scrapers = [CABScraper(), BulletinScraper(), NewSourceScraper()]
```

### Step 4: Run the ETL Pipeline

```bash
# Full run with all sources
python scripts/run_etl.py

# Test with limited data first
python scripts/run_etl.py --test
```

### Step 5: Rebuild the Search Index

The ETL automatically rebuilds the FAISS index, or you can trigger manually:

```bash
curl -X POST http://localhost:8000/build-index
```

### Data Format Reference

Each `Course` object requires these fields (see `backend/models.py`):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `course_code` | str | Yes | Unique identifier (e.g., "CSCI0150") |
| `title` | str | Yes | Course title |
| `department` | str | Yes | Department code |
| `source` | DataSource | Yes | Data source enum value |
| `description` | str | No | Course description |
| `instructor` | str | No | Instructor name(s) |
| `meeting_times` | str | No | Schedule (e.g., "MWF 10-10:50am") |
| `prerequisites` | str | No | Prerequisite courses |
| `credits` | float | No | Credit hours |
| `semester` | str | No | Term offered |

### Example: Adding a JSON Dataset

If you have course data in a JSON file:

```bash
# Place your data file
cp external_courses.json data/external_courses.json

# Create a simple loader (no web scraping needed)
```

```python
# backend/etl/loader_json.py
import json
from backend.etl.base import BaseScraper
from backend.models import Course, DataSource

class JSONLoader(BaseScraper):
    def __init__(self, filepath: str = "data/external_courses.json"):
        self.filepath = filepath
    
    def get_source(self) -> DataSource:
        return DataSource.YOUR_SOURCE
    
    async def scrape(self, limit: int | None = None) -> list[Course]:
        with open(self.filepath) as f:
            data = json.load(f)
        return [Course(**item, source=self.get_source()) for item in data[:limit]]
```

---

## Logging & Observability

### Log Files

| File | Content |
|------|---------|
| `logs/app.log` | Application logs |
| `logs/error.log` | Errors only |
| `logs/llm_calls.jsonl` | LLM call traces |
| `logs/queries.jsonl` | Query analytics |

### LangSmith Integration

Enable cloud tracing for LLM calls:

```bash
export LANGCHAIN_API_KEY=lsv2_...
export LANGCHAIN_TRACING_V2=true
```

---

## Design Decisions and Trade-offs

### Embedding Model: `all-MiniLM-L6-v2`

| Factor | all-MiniLM-L6-v2 | OpenAI ada-002 | all-mpnet-base-v2 |
|--------|------------------|----------------|-------------------|
| Cost | Free | $0.00002/1K tokens | Free |
| Latency | ~5ms (local) | ~100ms (API) | ~10ms (local) |
| Quality (MTEB) | ~63 | ~70 | ~65 |
| Dimensions | 384 | 1536 | 768 |
| Memory | 80MB | N/A | 420MB |

**Why this model?**
- **Free/open source** as required
- **Best speed-quality trade-off** for dataset size (~1000 courses)
- **Low dimensionality** (384) = faster FAISS search, smaller index
- **Local inference** = no API latency, works offline, data stays private

### Vector Store: FAISS

**Trade-offs considered:**
- **FAISS** (chosen): Fast local search, no external dependencies, simple persistence, excellent for <100K vectors
- **Alternatives** (Milvus, Weaviate, Pinecone): Better for distributed/cloud deployments, but add infrastructure complexity

FAISS was chosen for simplicity and performance at our scale. For production scaling, we could migrate to IVF indexes or cloud-native solutions.

### Hybrid Search: 70% Semantic + 30% Keyword

**Why hybrid?**
- **Pure semantic** misses exact matches (course codes like "CSCI0150")
- **Pure keyword** misses conceptual matches ("ML courses" → "Machine Learning")
- **Hybrid** combines strengths: BM25 catches exact terms, embeddings understand meaning

The 70/30 weighting was tuned empirically. Courses appearing in both result sets get a reciprocal rank fusion boost.

### Multi-Provider LLM Strategy

**Design choice:** Automatic fallback chain (OpenRouter → Ollama → OpenAI → HuggingFace)

**Trade-offs:**
- **Pro:** High availability—if one provider fails, system continues working
- **Pro:** Flexibility—works in various environments (cloud, local, offline)
- **Con:** Inconsistent response quality between providers
- **Con:** Added complexity in provider detection

The app also works without any LLM configured, returning raw search results.

### Data Source Merging

When the same course appears in both CAB and Bulletin:
- **Bulletin** provides richer descriptions and prerequisites
- **CAB** provides accurate meeting times and enrollment info
- **Merge strategy:** Prefer CAB for schedule data, Bulletin for academic content

See [report.md](report.md) for detailed performance analysis and production improvement recommendations.

---

## Troubleshooting

### "Index not found" error
```bash
# Rebuild the index
curl -X POST http://localhost:8000/build-index
# OR
python scripts/run_etl.py
```

### "No LLM backend available"
- Check `http://localhost:8000/llm-status`
- Ensure Ollama is running: `ollama serve`
- Or configure an API key in `.env`

### Slow embedding on first run
The embedding model downloads on first use (~80MB). Subsequent runs are fast.

### Playwright errors
```bash
playwright install chromium
```