"""
Configuration settings
"""
from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )

    # Application settings
    APP_ENV: str = Field(default="dev", description="Application environment")
    HOST: str = Field(default="0.0.0.0", description="Host to bind to")
    PORT: int = Field(default=8000, description="Port to bind to")
    CORS_ORIGINS: str = Field(default="http://localhost:5173,http://localhost:8080,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:8080,http://127.0.0.1:3000", description="CORS origins (comma-separated)")
    FRONTEND_URL: str = Field(default="http://localhost:5173", description="Frontend URL used for OAuth redirects")
    
    # Debug mode
    debug: bool = Field(default=False, description="Debug mode")
    
    # Database settings
    database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/ragdb",
        description="PostgreSQL database URL"
    )
    
    # Redis settings
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis URL for caching and job queue"
    )
    
    # MinIO/S3 settings
    minio_endpoint: str = Field(default="localhost:9000", description="MinIO endpoint")
    minio_access_key: str = Field(default="minioadmin", description="MinIO access key")
    minio_secret_key: str = Field(default="minioadmin", description="MinIO secret key")
    minio_bucket: str = Field(default="rag-documents", description="MinIO bucket name")
    minio_secure: bool = Field(default=False, description="Use HTTPS for MinIO")
    minio_external_endpoint: str = Field(default="", description="MinIO endpoint reachable by browser (e.g. localhost:9000). If empty, uses minio_endpoint.")
    
    # JWT settings (matching HealthCare config)
    jwt_secret_key: str = Field(default="", description="JWT secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_issuer: str = Field(default="https://localhost:8000", description="JWT issuer")
    jwt_audience: str = Field(default="rag-platform-api", description="JWT audience")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiry in minutes")
    refresh_token_expire_days: int = Field(default=14, description="Refresh token expiry in days")
    
    # SMTP Email settings (matching HealthCare config)
    smtp_host: str = Field(default="smtp.gmail.com", description="SMTP host")
    smtp_port: int = Field(default=587, description="SMTP port")
    smtp_enable_ssl: bool = Field(default=True, description="Enable SSL for SMTP")
    smtp_user: str = Field(default="", description="SMTP username")
    smtp_password: str = Field(default="", description="SMTP password (app password)")
    smtp_from: str = Field(default="", description="From email address")
    smtp_display_name: str = Field(default="RAG Platform", description="Display name for emails")
    
    # OTP settings (matching HealthCare config)
    otp_code_length: int = Field(default=6, description="OTP code length")
    otp_expire_minutes: int = Field(default=5, description="OTP expiry in minutes")
    otp_resend_cooldown_seconds: int = Field(default=60, description="OTP resend cooldown in seconds")
    otp_max_verify_attempts: int = Field(default=5, description="Max OTP verification attempts")
    
    # Rate limiting
    rate_limit_per_minute: int = Field(default=100, description="Rate limit per minute per user")

    # Conversation settings
    CHAT_AUTO_TITLE_AFTER_USER_MESSAGES: int = Field(
        default=2,
        ge=1,
        le=10,
        description="Generate an AI conversation title once after this many user messages",
    )
    cache_redis_url: str = Field(default="", description="Redis URL for ephemeral caches and locks")
    celery_broker_url: str = Field(default="", description="Redis URL used only as Celery broker")
    celery_result_backend_url: str = Field(default="", description="Redis URL used for Celery results")
    credential_encryption_key: str = Field(
        default="",
        description="Stable key used only to encrypt persisted provider credentials",
    )
    credential_encryption_previous_keys: str = Field(
        default="",
        description="Comma-separated retired credential keys kept only during rotation",
    )
    CHAT_RAG_ORCHESTRATION_TIMEOUT_SECONDS: float = Field(
        default=30.0,
        ge=3.0,
        le=120.0,
        description="Hard latency budget for advanced RAG pattern execution before standard retrieval fallback",
    )
    CHAT_RAG_RETRIEVAL_TIMEOUT_SECONDS: float = Field(
        default=60.0,
        ge=5.0,
        le=120.0,
        description="Total latency budget shared by the primary hybrid retrieval and its fallback attempts",
    )
    CHAT_LLM_FIRST_TOKEN_TIMEOUT_SECONDS: float = Field(
        default=90.0,
        ge=10.0,
        le=300.0,
        description="Maximum wait for the first item from a chat provider stream",
    )
    CHAT_LLM_STREAM_IDLE_TIMEOUT_SECONDS: float = Field(
        default=45.0,
        ge=5.0,
        le=120.0,
        description="Maximum silence between subsequent chat provider stream items",
    )
    CHAT_LLM_COMPLETION_TIMEOUT_SECONDS: float = Field(
        default=120.0,
        ge=10.0,
        le=300.0,
        description="Maximum duration for a non-streaming chat provider completion",
    )
    CHAT_MAX_IMAGE_BYTES: int = Field(
        default=10 * 1024 * 1024,
        ge=1024,
        le=25 * 1024 * 1024,
        description="Maximum decoded size of one base64 chat image",
    )
    AGENTIC_MAX_STEPS: int = Field(
        default=8,
        ge=3,
        le=20,
        description="Default hard step limit for a P0/P1 workflow",
    )
    AGENTIC_MAX_REPLANS: int = Field(
        default=1,
        ge=0,
        le=2,
        description="Default bounded re-plan limit for P1",
    )
    STUDY_DISPATCH_INTERVAL_SECONDS: float = Field(
        default=5.0,
        ge=1.0,
        le=300.0,
        description="Retry interval for committed Study jobs not yet published to Celery",
    )
    INGESTION_DISPATCH_INTERVAL_SECONDS: float = Field(
        default=15.0,
        ge=2.0,
        le=300.0,
        description="Interval for reconciling committed OCR/index/enrichment jobs",
    )
    INGESTION_DISPATCH_STALE_SECONDS: int = Field(
        default=900,
        ge=60,
        le=86400,
        description="Age after which an unstarted ingestion job is safely re-published",
    )
    AGENTIC_MAX_TOOL_CALLS: int = Field(
        default=4,
        ge=1,
        le=12,
        description="Default tool-call limit for one agentic run",
    )
    AGENTIC_MAX_INPUT_TOKENS: int = Field(
        default=32000,
        ge=1000,
        le=200000,
        description="Cumulative input-token budget across draft, Critic and bounded replans",
    )
    AGENTIC_MAX_OUTPUT_TOKENS: int = Field(
        default=10000,
        ge=128,
        le=16000,
        description="Cumulative output-token budget across one agentic run",
    )
    AGENTIC_TIMEOUT_SECONDS: float = Field(
        default=240.0,
        ge=30.0,
        le=600.0,
        description="End-to-end deadline for one synchronous P0-P3 run",
    )
    AGENTIC_STALE_RUN_SECONDS: int = Field(
        default=900,
        ge=120,
        le=86400,
        description="Age after which an interrupted running agent workflow is terminalized",
    )
    AGENTIC_RECONCILE_INTERVAL_SECONDS: int = Field(
        default=60,
        ge=15,
        le=3600,
        description="Interval for reconciling interrupted agent workflows",
    )
    AGENTIC_MAX_RESUME_ATTEMPTS: int = Field(default=3, ge=1, le=10)
    AGENTIC_OUTBOX_DISPATCH_INTERVAL_SECONDS: float = Field(
        default=1.0,
        ge=0.2,
        le=60.0,
        description="Polling interval for durable agent workflow event publication",
    )
    AGENTIC_OUTBOX_BATCH_SIZE: int = Field(default=100, ge=1, le=1000)
    AGENTIC_OUTBOX_MAX_ATTEMPTS: int = Field(default=8, ge=1, le=100)
    AGENTIC_OUTBOX_STREAM_MAXLEN: int = Field(default=100000, ge=1000, le=1000000)
    AGENTIC_INPUT_COST_PER_1K_USD: float = Field(
        default=0.003,
        ge=0.0,
        description="Conservative provider-neutral input-token cost used for agent budgets",
    )
    AGENTIC_OUTPUT_COST_PER_1K_USD: float = Field(
        default=0.015,
        ge=0.0,
        description="Conservative provider-neutral output-token cost used for agent budgets",
    )
    HYBRID_GRAPH_SEARCH_TIMEOUT_SECONDS: float = Field(
        default=12.0,
        ge=1.0,
        le=90.0,
        description="Text-only Graph RAG context budget before vector and BM25 evidence continue in degraded mode",
    )
    GRAPH_RAG_WORKSPACE_CACHE_SIZE: int = Field(
        default=8,
        ge=1,
        le=64,
        description="Maximum initialized workspace-scoped LightRAG pipelines cached per API process",
    )
    GRAPH_RAG_PREWARM_WORKSPACES: int = Field(
        default=2,
        ge=0,
        le=8,
        description="Recently created workspace Graph RAG pipelines initialized during API pre-warm",
    )
    GRAPH_RAG_CHUNK_MATCH_THRESHOLD: float = Field(
        default=0.25,
        ge=0.05,
        le=1.0,
        description="Minimum lexical overlap for mapping a LightRAG chunk to a canonical application chunk",
    )
    GRAPH_RAG_ENRICHMENT_MODEL: str = Field(
        default="claude-sonnet-4-6",
        description="Fast background model used for Graph RAG extraction and query keyword planning",
    )
    GRAPH_RAG_ENRICHMENT_FALLBACK_MODELS: str = Field(
        default="gemini-3.1-pro-high,gemini-3.1-flash-lite",
        description="Comma-separated lightweight fallback models used only by internal Graph enrichment",
    )
    RAG_ORCHESTRATION_MODE: str = Field(
        default="evidence_first",
        description="RAG orchestration runtime: evidence_first or legacy",
    )
    
    # Storage settings
    STORAGE_DIR: Path = Field(default=Path("./storage"), description="Storage directory")

    # Parser settings
    DEFAULT_PARSER: str = Field(default="docling", description="Default parser (docling|mineru)")
    DEFAULT_PARSE_METHOD: str = Field(default="auto", description="Default parse method (auto|ocr|txt)")
    DEFAULT_LANG: str = Field(default="auto", description="Default language (auto|vi|en|...)")
    DEFAULT_DEVICE: str = Field(default="cpu", description="Default device (cpu|cuda|mps)")
    
    # Multimodal processing settings
    ENABLE_IMAGE_PROCESSING: bool = Field(default=True, description="Enable image content processing")
    ENABLE_TABLE_PROCESSING: bool = Field(default=True, description="Enable table content processing")
    ENABLE_EQUATION_PROCESSING: bool = Field(default=True, description="Enable equation content processing")
    
    # Batch processing settings
    MAX_CONCURRENT_FILES: int = Field(default=3, description="Max concurrent files in batch processing")
    RECURSIVE_FOLDER_PROCESSING: bool = Field(default=True, description="Recursively process subfolders")
    
    # Context extraction settings
    CONTEXT_WINDOW: int = Field(default=1, description="Number of pages/chunks for context")
    CONTEXT_MODE: str = Field(default="page", description="Context mode: page or chunk")
    MAX_CONTEXT_TOKENS: int = Field(default=2000, description="Max tokens in extracted context")
    INCLUDE_HEADERS: bool = Field(default=True, description="Include headers in context")
    INCLUDE_CAPTIONS: bool = Field(default=True, description="Include captions in context")
    
    # ==========================================================================
    # HYBRID RAG FEATURE FLAGS (Always enabled by default)
    # ==========================================================================
    # Phase 1: RAGAnything parsing (Graph RAG document processing)
    ENABLE_RAGANYTHING_PARSING: bool = Field(
        default=True, 
        description="Enable RAGAnything for document parsing (Graph RAG)"
    )
    # Phase 2: Hybrid retrieval (Graph + Vector + BM25)
    ENABLE_HYBRID_RAG: bool = Field(
        default=True, 
        description="Enable Hybrid RAG retrieval (Graph + Vector + BM25)"
    )
    # Phase 3: Memory management
    ENABLE_MEMORY_MANAGEMENT: bool = Field(
        default=True, 
        description="Enable conversation memory management"
    )
    # Hybrid RAG weights (for RRF fusion)
    HYBRID_RAG_GRAPH_WEIGHT: float = Field(default=0.4, description="Weight for Graph RAG results in RRF fusion")
    HYBRID_RAG_VECTOR_WEIGHT: float = Field(default=0.4, description="Weight for Vector RAG results in RRF fusion")
    HYBRID_RAG_BM25_WEIGHT: float = Field(default=0.2, description="Weight for BM25 keyword results in RRF fusion")
    HYBRID_RAG_VISUAL_WEIGHT: float = Field(default=0.3, description="Weight for native visual retrieval in RRF fusion")
    HYBRID_RAG_TABLE_WEIGHT: float = Field(default=0.3, description="Weight for native table retrieval in RRF fusion")
    MULTIMODAL_VISUAL_MIN_SCORE: float = Field(
        default=0.18,
        ge=0.0,
        le=1.0,
        description="Minimum CLIP cosine similarity for visual evidence",
    )
    MULTIMODAL_TABLE_MIN_SCORE: float = Field(
        default=0.20,
        ge=0.0,
        le=1.0,
        description="Minimum multilingual embedding similarity for table evidence",
    )
    ENABLE_NATIVE_MULTIMODAL_RAG: bool = Field(
        default=True,
        description="Build and query native visual/table indexes in addition to text indexes",
    )
    MULTIMODAL_VISUAL_MODEL: str = Field(
        default="clip-ViT-B-32",
        description="SentenceTransformers CLIP model shared by image and text queries",
    )
    MULTIMODAL_STORAGE_DIMENSION: int = Field(
        default=768,
        ge=768,
        le=768,
        description="Fixed pgvector dimension for native multimodal embeddings",
    )
    MULTIMODAL_MAX_IMAGE_BYTES: int = Field(
        default=15 * 1024 * 1024,
        description="Maximum decoded source image size accepted by native visual indexing",
    )
    MULTIMODAL_VISION_MAX_IMAGES: int = Field(
        default=3,
        description="Maximum retrieved images attached to one Agent drafting request",
    )
    
    # ==========================================================================
    # VECTOR DATABASE CONFIGURATION
    # ==========================================================================
    # Vector storage backend selection
    VECTOR_DB_TYPE: str = Field(
        default="pgvector",
        description="Vector database type: 'pgvector' (default) or 'qdrant'"
    )
    # Qdrant settings (for VECTOR_DB_TYPE=qdrant)
    QDRANT_URL: str = Field(
        default="http://localhost:6333",
        description="Qdrant server URL (local or cloud)"
    )
    QDRANT_API_KEY: str = Field(
        default="",
        description="Qdrant API key (required for Qdrant Cloud)"
    )
    QDRANT_COLLECTION_NAME: str = Field(
        default="rag_chunks",
        description="Qdrant collection name for storing chunks"
    )
    QDRANT_PREFER_GRPC: bool = Field(
        default=False,
        description="Use gRPC instead of HTTP for Qdrant"
    )
    
    # ==========================================================================
    # NEO4J GRAPH DATABASE (for LightRAG Knowledge Graph)
    # ==========================================================================
    NEO4J_URI: str = Field(
        default="bolt://neo4j:7687",
        description="Neo4j Bolt URI for LightRAG graph storage"
    )
    NEO4J_USERNAME: str = Field(
        default="neo4j",
        description="Neo4j username"
    )
    NEO4J_PASSWORD: str = Field(
        default="neo4jpassword",
        description="Neo4j password"
    )
    
    # ==========================================================================
    # EMBEDDING MODEL CONFIGURATION
    # ==========================================================================
    # Embedding model selection
    EMBEDDING_MODEL: str = Field(
        default="paraphrase-multilingual-mpnet-base-v2",
        description="Embedding model name (sentence-transformers or custom)"
    )
    EMBEDDING_PROVIDER: str = Field(
        default="sentence-transformers",
        description="Embedding provider: 'sentence-transformers' or 'openai'"
    )
    EMBEDDING_DIMENSION: int = Field(
        default=768,
        description="Embedding vector dimension"
    )
    # High-quality embedding models (alternatives)
    # BGE models - excellent for multilingual
    BGE_MODEL: str = Field(
        default="BAAI/bge-m3",
        description="BGE embedding model (multilingual, high quality)"
    )
    # E5 models - good balance of quality and speed
    E5_MODEL: str = Field(
        default="intfloat/multilingual-e5-large",
        description="E5 embedding model (multilingual)"
    )
    # OpenAI embeddings (requires API key)
    OPENAI_EMBEDDING_MODEL: str = Field(
        default="text-embedding-3-small",
        description="OpenAI embedding model"
    )
    OPENAI_API_KEY: str = Field(
        default="",
        description="OpenAI API key for embeddings"
    )
    CHUNKING_STRATEGY: str = Field(
        default="structure_aware",
        description="Chunking strategy for indexing: structure_aware or sentence"
    )
    CHUNK_INCLUDE_TABLES: bool = Field(
        default=True,
        description="Include normalized table blocks as standalone chunks"
    )
    CHUNK_INCLUDE_EQUATIONS: bool = Field(
        default=True,
        description="Include normalized equation blocks as standalone chunks"
    )
    PDF_TEXT_LAYER_MIN_CHARS: int = Field(
        default=40,
        description="Minimum extracted chars on a sampled PDF page to treat it as text-bearing"
    )
    PDF_TEXT_LAYER_MIN_PAGE_RATIO: float = Field(
        default=0.6,
        description="Minimum ratio of sampled PDF pages with usable text to classify as digital"
    )
    PDF_ROUTING_SAMPLE_PAGES: int = Field(
        default=5,
        description="Maximum number of PDF pages sampled for text-layer routing"
    )
    PDF_MIXED_PAGE_OCR: bool = Field(
        default=True,
        description="When a PDF is mixed, run PaddleOCR on low-text pages after Docling"
    )
    PDF_MIXED_PAGE_MIN_TEXT_CHARS: int = Field(
        default=80,
        description="Minimum Docling-extracted chars on a PDF page before skipping mixed-page PaddleOCR"
    )
    STRICT_NEO4J: bool = Field(
        default=True,
        description="Require Neo4j-backed enrichment; if unavailable, enrichment fails hard"
    )
    
    # ==========================================================================
    # QUERY EXPANSION CONFIGURATION
    # ==========================================================================
    ENABLE_QUERY_EXPANSION: bool = Field(
        default=False,
        description="Enable query expansion (HyDE, rewriting)"
    )
    QUERY_EXPANSION_METHOD: str = Field(
        default="hyde",
        description="Query expansion method: 'hyde', 'rewriting', 'synonyms', 'none'"
    )
    
    # ==========================================================================
    # RERANKER CONFIGURATION
    # ==========================================================================
    ENABLE_RERANKING: bool = Field(
        default=False,
        description="Enable cross-encoder reranking after RRF fusion"
    )
    RERANKER_MODEL: str = Field(
        default="cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        description="CPU-efficient multilingual cross-encoder used after RRF fusion"
    )
    RERANKER_ALLOW_RUNTIME_DOWNLOAD: bool = Field(
        default=False,
        description="Allow downloading the reranker during a user request"
    )
    RERANKER_TOP_K: int = Field(
        default=5,
        description="Number of results to keep after reranking"
    )
    RERANKER_CANDIDATE_LIMIT: int = Field(
        default=8,
        ge=3,
        le=20,
        description="Maximum fused candidates sent to the cross-encoder",
    )
    RERANKER_TIMEOUT_SECONDS: float = Field(
        default=15.0,
        ge=1.0,
        le=60.0,
        description="Reranker latency budget before deterministic RRF fallback",
    )
    RERANKER_BATCH_SIZE: int = Field(
        default=4,
        ge=1,
        le=32,
        description="Cross-encoder inference batch size",
    )
    
    # ==========================================================================
    # AI Enhancement settings
    AI_ENHANCEMENT_ENABLED: bool = Field(default=True, description="Enable AI enhancement of OCR results")
    AI_ENHANCEMENT_TIMEOUT: int = Field(default=30, description="Timeout for AI enhancement in seconds")
    AI_ENHANCEMENT_MAX_RETRIES: int = Field(default=2, description="Max retries for AI enhancement")
    AI_USE_VISION_WHEN_AVAILABLE: bool = Field(default=True, description="Use vision models when available")
    AI_PROVIDER_PRIORITY: str = Field(default="antigravity:0,cloudcode:1,deepseek:2,gemini:3,groq:4", description="Provider priority (name:priority) - strongest first")
    
    # ==========================================================================
    # FREE TIER PROVIDERS (with generous free quotas)
    # ==========================================================================
    
    # Provider credentials are user-scoped and configured in the AI Configuration UI.
    GROQ_MODEL: str = Field(default="openai/gpt-oss-120b", description="Groq LLM model")
    GROQ_VISION_MODEL: str = Field(default="qwen/qwen3.6-27b", description="Groq vision model")
    GROQ_BASE_URL: str = Field(default="https://api.groq.com/openai/v1", description="Groq API base URL")
    
    DEEPSEEK_MODEL: str = Field(default="deepseek-chat", description="DeepSeek chat model")
    DEEPSEEK_CODER_MODEL: str = Field(default="deepseek-coder", description="DeepSeek coder model")
    DEEPSEEK_BASE_URL: str = Field(default="https://api.deepseek.com/v1", description="DeepSeek API base URL")
    
    GEMINI_MODEL: str = Field(default="gemini-3.6-flash", description="Gemini model")
    GEMINI_PRO_MODEL: str = Field(default="gemini-2.5-pro", description="Gemini Pro model")
    GEMINI_BASE_URL: str = Field(default="https://generativelanguage.googleapis.com/v1beta", description="Gemini API base URL")
    
    # Cloud Code settings (FREE Claude/Gemini via OAuth accounts)
    CLOUDCODE_MODEL: str = Field(default="gemini-3.5-flash", description="Cloud Code default model")
    CLOUDCODE_VISION_MODEL: str = Field(default="gemini-3.1-pro-high", description="Cloud Code default vision model")
    
    # ==========================================================================
    # IMAGE GENERATION PROVIDERS (FREE TIERS)
    # ==========================================================================
    
    # Together.ai - FLUX.1-schnell (STRONGEST FREE)
    # Get API key: https://api.together.xyz/
    # Free tier: 60 requests/minute
    TOGETHER_API_KEY: str = Field(default="", description="Together.ai API key(s) - comma separated")
    TOGETHER_API_KEYS: str = Field(default="", description="Additional Together.ai API keys")
    
    # Hugging Face - Stable Diffusion XL
    # Get token: https://huggingface.co/settings/tokens
    # Free tier: Rate limited
    HUGGINGFACE_API_KEY: str = Field(default="", description="Hugging Face token(s) - comma separated")
    HUGGINGFACE_API_KEYS: str = Field(default="", description="Additional Hugging Face tokens")
    
    # Stability AI - Stable Diffusion
    # Get API key: https://platform.stability.ai/
    # Free tier: 25 credits
    STABILITY_API_KEY: str = Field(default="", description="Stability AI API key(s) - comma separated")
    STABILITY_API_KEYS: str = Field(default="", description="Additional Stability AI API keys")
    
    # Prompt settings
    CUSTOM_PROMPTS_PATH: str = Field(default="./prompts", description="Path to custom prompt templates")
    DEFAULT_DOCUMENT_TYPE: str = Field(default="general", description="Default document type for prompts")
    
    # File constraints
    MAX_FILE_SIZE: int = Field(default=50 * 1024 * 1024, description="Max file size in bytes (50MB)")
    MALWARE_SCAN_MODE: str = Field(
        default="disabled",
        pattern="^(disabled|optional|required)$",
        description="ClamAV upload policy; production must use required",
    )
    CLAMAV_HOST: str = Field(default="clamav", description="ClamAV daemon host")
    CLAMAV_PORT: int = Field(default=3310, ge=1, le=65535)
    CLAMAV_TIMEOUT_SECONDS: float = Field(default=20.0, ge=1.0, le=120.0)
    ALLOWED_EXTENSIONS: List[str] = Field(
        default=[
            "pdf",
            "docx", "pptx", "xlsx",
            "jpg", "jpeg", "png", "bmp", "tif", "tiff", "webp", "gif",
            "txt", "md", "csv", "json", "rtf", "odt", "html", "xhtml",
            "mp3", "wav", "ogg", "oga", "flac", "m4a", "aac", "opus",
        ],
        description="Allowed file extensions"
    )
    
    # ==========================================================================
    # RAG PATTERNS CONFIGURATION
    # ==========================================================================
    
    # Speculative RAG Pattern
    SPECULATIVE_RAG_NUM_DRAFTS: int = Field(default=3, description="Number of parallel drafts for Speculative RAG")
    SPECULATIVE_RAG_SMALL_MODEL: str = Field(default="gpt-3.5-turbo", description="Small model for draft generation")
    SPECULATIVE_RAG_LARGE_MODEL: str = Field(default="gpt-4", description="Large model for verification")
    SPECULATIVE_RAG_TEMPERATURE: float = Field(default=0.7, description="Temperature for draft generation")
    SPECULATIVE_RAG_ENABLE_MERGING: bool = Field(default=False, description="Enable draft merging")
    
    # CORAL Pattern (Conversational RAG)
    CORAL_MAX_HISTORY_TURNS: int = Field(default=10, description="Maximum conversation history turns")
    CORAL_CONTEXT_WINDOW_SIZE: int = Field(default=4096, description="Context window size for CORAL")
    CORAL_USE_CONTEXT_ENHANCEMENT: bool = Field(default=True, description="Enable context enhancement")
    CORAL_MAX_CONTEXT_TURNS: int = Field(default=3, description="Max context turns for retrieval")
    
    # REVEAL Pattern (Visual-Language RAG)
    REVEAL_ENABLED: bool = Field(default=True, description="Enable REVEAL multimodal pattern")
    REVEAL_FUSION_STRATEGY: str = Field(default="hybrid", description="Fusion strategy: early, late, or hybrid")
    REVEAL_VISUAL_WEIGHT: float = Field(default=0.4, description="Weight for visual information (0-1)")
    REVEAL_TEXT_WEIGHT: float = Field(default=0.6, description="Weight for text information (0-1)")
    REVEAL_ATTENTION_ENABLED: bool = Field(default=True, description="Enable attention mechanism")
    REVEAL_TOP_K: int = Field(default=5, description="Number of top results to retrieve")
    
    # ==========================================================================
    # SERVICE INTEGRATION FEATURE FLAGS
    # ==========================================================================
    
    # Function Calling Service
    ENABLE_FUNCTION_CALLING: bool = Field(
        default=True,
        description="Enable function calling for metadata queries"
    )
    FUNCTION_CALLING_TIMEOUT_MS: int = Field(
        default=500,
        description="Timeout for function calling detection and execution (milliseconds)"
    )
    
    # Timeline Service
    ENABLE_TIMELINE_SERVICE: bool = Field(
        default=True,
        description="Enable timeline context enrichment around citations"
    )
    TIMELINE_DEPTH_BEFORE: int = Field(
        default=2,
        ge=0,
        le=10,
        description="Number of chunks before anchor in timeline"
    )
    TIMELINE_DEPTH_AFTER: int = Field(
        default=2,
        ge=0,
        le=10,
        description="Number of chunks after anchor in timeline"
    )
    TIMELINE_SAME_DOCUMENT: bool = Field(
        default=True,
        description="Restrict timeline to same document as anchor chunk"
    )
    
    # Image Generation Actual Models
    TOGETHER_IMAGE_MODEL: str = Field(default="black-forest-labs/FLUX.1-schnell-Free", description="Together.ai image model name")
    HUGGINGFACE_IMAGE_MODEL: str = Field(default="stabilityai/stable-diffusion-xl-base-1.0", description="Hugging Face image model name")
    STABILITY_IMAGE_MODEL: str = Field(default="stable-diffusion-v1-6", description="Stability AI image model name")
    GEMINI_IMAGE_MODEL: str = Field(default="imagen-3.0-generate-002", description="Gemini image model name")
    
settings = Settings()
