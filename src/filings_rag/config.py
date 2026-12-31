"""Settings from the environment or .env, and the list of companies."""

from importlib.resources import files
from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    edgar_identity: str = ""
    data_dir: Path = Path("data")
    database_url: str = "postgresql://filings:filings@127.0.0.1:5432/filings"
    embed_model: str = "nomic-embed-text"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def sections_dir(self) -> Path:
        return self.data_dir / "sections"


class Company(BaseModel):
    ticker: str
    industry: str


class Corpus(BaseModel):
    filings_per_company: int
    companies: list[Company]


def load_corpus() -> Corpus:
    text = files("filings_rag").joinpath("companies.yaml").read_text(encoding="utf-8")
    return Corpus.model_validate(yaml.safe_load(text))
