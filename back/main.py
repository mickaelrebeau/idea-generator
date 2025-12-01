from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Any, Dict
import uvicorn
import json
import re
import httpx


app = FastAPI(title="Idea Generator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GiftIdea(BaseModel):
    title: str
    description: str
    price_hint: Optional[str] = None
    category: Optional[str] = None


class GiftRequest(BaseModel):
    api_key: str = Field(..., description="Clé API du provider choisi")
    provider: Literal["openai", "mistral", "gemini", "claude"] = Field(
        ..., description="Fournisseur LLM à utiliser"
    )

    age: int = Field(..., ge=0, le=120)
    gender: Optional[str] = Field(
        default=None,
        description="Genre de la personne (facultatif, seulement si utile/pertinent)",
    )
    interests: List[str] = Field(
        default_factory=list, description="Centres d'intérêt principaux"
    )
    personality: Optional[str] = Field(
        default=None, description="Traits de personnalité marquants"
    )
    relation: Optional[str] = Field(
        default=None,
        description="Lien avec la personne (ami, partenaire, collègue, famille, ...)",
    )
    budget_min: Optional[float] = Field(
        default=None, description="Budget minimum approximatif"
    )
    budget_max: Optional[float] = Field(
        default=None, description="Budget maximum approximatif"
    )
    occasion: Optional[str] = Field(
        default=None, description="Occasion (anniversaire, Noël, remerciement, ...)"
    )
    extra_info: Optional[str] = Field(
        default=None,
        description="Contexte supplémentaire utile (contraintes, passions très précises, etc.)",
    )
    n_ideas: int = Field(
        default=10,
        ge=1,
        le=30,
        description="Nombre d'idées de cadeaux souhaitées",
    )


def build_prompt(payload: GiftRequest) -> str:
    interests_str = ", ".join(payload.interests) if payload.interests else "non précisés"

    budget_part = ""
    if payload.budget_min is not None or payload.budget_max is not None:
        if payload.budget_min is not None and payload.budget_max is not None:
            budget_part = f"Budget approximatif entre {payload.budget_min} et {payload.budget_max} euros."
        elif payload.budget_min is not None:
            budget_part = f"Budget minimum approximatif : {payload.budget_min} euros."
        elif payload.budget_max is not None:
            budget_part = f"Budget maximum approximatif : {payload.budget_max} euros."

    description_parts = [
        f"Âge : {payload.age} ans.",
        f"Centres d'intérêt : {interests_str}.",
    ]
    if payload.gender:
        description_parts.append(f"Genre : {payload.gender}.")
    if payload.personality:
        description_parts.append(f"Personnalité : {payload.personality}.")
    if payload.relation:
        description_parts.append(f"Lien avec la personne : {payload.relation}.")
    if payload.occasion:
        description_parts.append(f"Occasion : {payload.occasion}.")
    if budget_part:
        description_parts.append(budget_part)
    if payload.extra_info:
        description_parts.append(f"Infos complémentaires : {payload.extra_info}.")

    person_block = " ".join(description_parts)

    prompt = f"""
Tu es un expert en idées de cadeaux.
On cherche des idées de cadeaux pour une personne décrite ci-dessous.

Profil de la personne :
{person_block}

Ta tâche :
- Propose exactement {payload.n_ideas} idées de cadeaux pertinentes pour cette personne.
- Varie les types de cadeaux (objets, expériences, activités, etc.) tant que c'est approprié.
- Reste réaliste par rapport au budget si fourni.
- Essaie d'éviter les idées trop génériques.

Répond STRICTEMENT au format JSON suivant, sans texte avant ou après :
{{
  "ideas": [
    {{
      "title": "Titre très court du cadeau",
      "description": "Description concrète d'une ou deux phrases expliquant pourquoi ce cadeau est pertinent pour cette personne.",
      "price_hint": "Fourchette de prix approximative ou indication (par ex. '25-40€', 'peu coûteux', 'haut de gamme')",
      "category": "Catégorie (par ex. 'expérience', 'technologie', 'livre', 'mode', 'DIY', etc.)"
    }}
  ]
}}

Ne mets AUCUN commentaire en dehors de ce JSON.
"""
    return prompt.strip()


def extract_json_from_text(text: str) -> Dict[str, Any]:
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    candidate = match.group(0) if match else text

    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Impossible de parser la réponse du modèle en JSON.",
        )

    if "ideas" not in data or not isinstance(data["ideas"], list):
        raise HTTPException(
            status_code=500,
            detail="Le JSON renvoyé par le modèle ne contient pas de liste 'ideas'.",
        )

    return data


async def call_openai(payload: GiftRequest) -> List[GiftIdea]:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {payload.api_key}",
        "Content-Type": "application/json",
    }
    prompt = build_prompt(payload)

    body = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "Tu es un assistant qui renvoie du JSON strict."},
            {"role": "user", "content": prompt},
        ],
    }

    async with httpx.AsyncClient(timeout=40.0) as client:
        resp = await client.post(url, headers=headers, json=body)

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Erreur OpenAI: {resp.text}",
        )

    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    json_data = extract_json_from_text(content)
    return [GiftIdea(**idea) for idea in json_data["ideas"]]


async def call_mistral(payload: GiftRequest) -> List[GiftIdea]:
    url = "https://api.mistral.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {payload.api_key}",
        "Content-Type": "application/json",
    }
    prompt = build_prompt(payload)

    body = {
        "model": "mistral-small-latest",
        "messages": [
            {"role": "system", "content": "Tu es un assistant qui renvoie du JSON strict."},
            {"role": "user", "content": prompt},
        ],
    }

    async with httpx.AsyncClient(timeout=40.0) as client:
        resp = await client.post(url, headers=headers, json=body)

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Erreur Mistral: {resp.text}",
        )

    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    json_data = extract_json_from_text(content)
    return [GiftIdea(**idea) for idea in json_data["ideas"]]


async def call_gemini(payload: GiftRequest) -> List[GiftIdea]:
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.5-flash:generateContent"
        f"?key={payload.api_key}"
    )
    prompt = build_prompt(payload)
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}],
            }
        ]
    }

    async with httpx.AsyncClient(timeout=40.0) as client:
        resp = await client.post(url, json=body)

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Erreur Gemini: {resp.text}",
        )

    data = resp.json()
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Réponse inattendue de Gemini: {data}",
        ) from exc

    json_data = extract_json_from_text(text)
    return [GiftIdea(**idea) for idea in json_data["ideas"]]


async def call_claude(payload: GiftRequest) -> List[GiftIdea]:
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": payload.api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    prompt = build_prompt(payload)
    body = {
        "model": "claude-3-haiku-20240307",
        "max_tokens": 1024,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
    }

    async with httpx.AsyncClient(timeout=40.0) as client:
        resp = await client.post(url, headers=headers, json=body)

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Erreur Claude: {resp.text}",
        )

    data = resp.json()
    try:
        text = "".join(part["text"] for part in data["content"] if part["type"] == "text")
    except (KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Réponse inattendue de Claude: {data}",
        ) from exc

    json_data = extract_json_from_text(text)
    return [GiftIdea(**idea) for idea in json_data["ideas"]]


async def dispatch_llm(payload: GiftRequest) -> List[GiftIdea]:
    if payload.provider == "openai":
        return await call_openai(payload)
    if payload.provider == "mistral":
        return await call_mistral(payload)
    if payload.provider == "gemini":
        return await call_gemini(payload)
    if payload.provider == "claude":
        return await call_claude(payload)

    raise HTTPException(status_code=400, detail="Provider non supporté.")


@app.get("/")
def read_root():
    return {"msg": "Idea Generator API", "status": "ok"}


@app.post("/gift-ideas")
async def generate_gift_ideas(payload: GiftRequest) -> Dict[str, List[GiftIdea]]:
    ideas = await dispatch_llm(payload)
    return {"ideas": ideas}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

