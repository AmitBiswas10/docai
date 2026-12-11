from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./docai.db"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 10

    # Set on AWS only. Empty means: local disk, Redis and no API key.
    api_key: str = ""
    s3_bucket: str = ""
    sqs_queue_url: str = ""
    aws_region: str = "ap-south-1"

    ollama_url: str = "http://localhost:11434"
    llm_model: str = "hf.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    collection: str = "chunks"
    chunk_size: int = 800  # characters
    chunk_overlap: int = 150
    top_k: int = 4


settings = Settings()
