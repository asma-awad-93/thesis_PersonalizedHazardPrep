import os
from dotenv import load_dotenv

load_dotenv()
REQUIRED_PARAMS = os.getenv("REQUIRED_PARAMS", "PID,SESSION_ID,STUDY_ID")
STUDY_ID = os.getenv("STUDY_ID", "MYSTUDY")
COMPLETION_CODE = os.getenv("COMPLETION_CODE", "ABCDEF-GHIYE")
PHOTON_BASE_URL = os.getenv("PHOTON_BASE_URL", "http://localhost.de:2322")
DATABASE_PATH = os.getenv("DATABASE_PATH", "survey.db")
LLM_INFERENCE = os.getenv("LLM_INFERENCE", "ukp").lower()  # or openai
GEOCODER = os.getenv("GEOCODER", "photon").lower()  # or geoapify
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL")
if not LLM_MODEL:
    raise RuntimeError("Please specify the model to use in .env")
if LLM_INFERENCE == "openai" and not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY is missing. Put it in .env")
GEOAPIFY_API_KEY = os.getenv("GEOAPIFY_API_KEY")
if GEOCODER == "geoapify" and not GEOAPIFY_API_KEY:
    raise RuntimeError("GEOAPIFY_API_KEY is missing. Put it in .env")
ONE_LEVEL = os.getenv("ONE_LEVEL", "False").lower() in ("true", "1", "t")
