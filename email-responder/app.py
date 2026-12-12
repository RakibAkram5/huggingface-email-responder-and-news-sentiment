import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from transformers import pipeline

MODEL = os.getenv("MODEL_NAME", "google/flan-t5-base")
state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["gen"] = pipeline("text2text-generation", model=MODEL)
    yield
    state.clear()


app = FastAPI(title="Hugging Face Email Reply API", version="1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EmailRequest(BaseModel):
    email_text: str = Field(min_length=5, max_length=12000)
    tone: str = Field(default="professional", max_length=30)


@app.get("/health")
def health():
    return {"status": "ok", "service": "email-responder"}


@app.post("/suggest-reply")
def suggest_reply(payload: EmailRequest):
    gen = state.get("gen")
    if gen is None:
        raise HTTPException(status_code=503, detail="Model is loading")
    prompt = (
        f"Write a polite and {payload.tone} reply to the following email.\n\n"
        f"Email:\n{payload.email_text[:3000]}\n\nReply:"
    )
    try:
        out = gen(
            prompt,
            max_new_tokens=150,
            min_new_tokens=20,
            num_beams=4,
            no_repeat_ngram_size=3,
            do_sample=False,
            truncation=True,
        )
        reply = out[0]["generated_text"].strip()
        if not reply:
            raise ValueError("Empty model response")
        return {"suggested_reply": reply}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
