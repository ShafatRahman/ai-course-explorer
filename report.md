# Technical Report: AI Course Explorer

## 1. How the RAG Pipeline Works

The RAG (Retrieval-Augmented Generation) pipeline processes user queries through three stages:

### Retrieval
When a user submits a query, the system performs **hybrid search** combining two approaches:

1. **Semantic Search**: The query is embedded using `all-MiniLM-L6-v2` and matched against pre-computed course embeddings in a FAISS vector index using cosine similarity.

2. **Keyword Search**: BM25 algorithm performs lexical matching on course text fields (title, description, instructor, etc.) to catch exact matches that semantic search might miss.

3. **Score Fusion**: Results are combined using weighted scoring (default 70% semantic, 30% keyword) with a reciprocal rank fusion boost for courses appearing in both result sets.

### Context Assembly
Retrieved courses are formatted into a structured context string containing:
- Course code, title, and department
- Instructor and meeting times
- Prerequisites and description (truncated)
- Source (CAB/Bulletin) and relevance score

### Generation
The context and original query are sent to an LLM (OpenRouter/Ollama/OpenAI), which generates a natural language answer synthesizing the retrieved information. The system includes automatic fallback between providers for reliability.

```
User Query → Semantic Search (FAISS) ─┐
                                      ├→ Score Fusion → Context Assembly → LLM → Answer
           → Keyword Search (BM25) ───┘
```

---

## 2. Embedding Model Choice

### Selected Model: `all-MiniLM-L6-v2` (sentence-transformers)

| Factor | all-MiniLM-L6-v2 | OpenAI ada-002 | all-mpnet-base-v2 |
|--------|------------------|----------------|-------------------|
| Cost | Free | $0.00002/1K tokens | Free |
| Latency | ~5ms (local) | ~100ms (API) | ~10ms (local) |
| Quality (MTEB) | ~63 | ~70 | ~65 |
| Dimensions | 384 | 1536 | 768 |
| Memory | 80MB | N/A | 420MB |

### Why This Model?

1. **Assignment Requirement**: "Free/open source models" explicitly required
2. **Best Trade-off**: Optimal quality-to-speed ratio for this dataset size
3. **Low Dimensionality**: 384 dimensions means faster FAISS search and smaller index files
4. **Local Inference**: No API calls, no latency, works offline

The model is loaded lazily on first use.

---

## 3. Performance Observations

### Latency Breakdown (Typical Query)

| Stage | Time |
|-------|------|
| Query embedding | ~5ms |
| FAISS search | ~2ms |
| BM25 search | ~10ms |
| Score fusion | ~1ms |
| Context formatting | ~1ms |
| LLM generation | ~200-2000ms |
| **Total** | **~220-2020ms** |

LLM generation dominates latency. OpenRouter with Cerebras (~200ms) is significantly faster than local Ollama (~800ms).

### Retrieval Quality

Based on manual testing:
- **Course code lookups** (e.g., "CSCI0150"): 100% precision - BM25 catches exact matches
- **Topic searches** (e.g., "machine learning"): ~80% relevance in top-5 - semantic search understands concepts
- **Time-based queries** (e.g., "Fridays after 3pm"): ~70% - depends on meeting time data quality

### Key Insight
Hybrid search outperforms pure semantic or pure keyword search. The 70/30 weighting balances semantic understanding with exact matching.

---

## 4. Production Improvements

### Immediate Priorities

1. **Change Detection**: Enable `change_detector.py` to only re-scrape sources that changed, reducing load on source websites.

2. **Caching**: Add Redis caching for frequent queries, embedding computations, and LLM responses.

3. **Query Classification**: Route query types to optimal search strategies:
   - Course lookups → keyword-heavy
   - Topic exploration → semantic-heavy

### Scaling Improvements

1. **Vector Store**: Switch to FAISS IVF index for faster search at scale, or Milvus/Weaviate for distributed deployment.

2. **LLM Infrastructure**: Deploy Ollama on GPU instances, or use vLLM for better throughput.

3. **Infrastructure**: Kubernetes with horizontal scaling, load balancing, CDN for static assets.

### Quality Improvements

1. **Re-ranking**: Add cross-encoder re-ranker for more accurate top-k refinement.

2. **Feedback Loop**: Capture click-through rates, thumbs up/down, and query refinements.

3. **Evaluation Pipeline**: Automate retrieval and answer quality evaluation in CI/CD.

---

*For detailed technical documentation, see [detailed_report.md](detailed_report.md).*
