#!/usr/bin/env python3
"""
Protocolo Forja - Publicador automático de carrossel no Instagram
Usa a API oficial do Instagram (Meta Graph API - Content Publishing).

Fluxo:
1. Olha a pasta queue/pending/ e pega a mais antiga (ordem alfabética/data)
2. Lê manifest.json dessa pasta (ordem das imagens + legenda)
3. Cria um container de mídia pra cada imagem (item do carrossel)
4. Cria o container do carrossel juntando os itens
5. Publica o carrossel
6. Move a pasta publicada pra queue/published/

Requer variáveis de ambiente:
- IG_USER_ID: ID da conta Business/Creator do Instagram
- IG_ACCESS_TOKEN: token de acesso de longa duração (long-lived token)
- GITHUB_REPOSITORY: preenchido automaticamente pelo GitHub Actions (owner/repo)
- GITHUB_REF_NAME: branch atual (geralmente "main"), preenchido automaticamente
"""

import os
import sys
import json
import time
import shutil
import requests
from pathlib import Path

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

IG_USER_ID = os.environ.get("IG_USER_ID")
ACCESS_TOKEN = os.environ.get("IG_ACCESS_TOKEN")

QUEUE_PENDING = Path("queue/pending")
QUEUE_PUBLISHED = Path("queue/published")

# Como o Graph API exige uma URL pública pra cada imagem, usamos o link
# "raw" do próprio repositório no GitHub (funciona se o repo for público,
# ou privado + GitHub Pages/CDN — ver README).
def build_raw_url(image_path: Path) -> str:
    repo = os.environ.get("GITHUB_REPOSITORY")  # ex: "usuario/protocolo-forja-poster"
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    if not repo:
        raise RuntimeError(
            "GITHUB_REPOSITORY não definido. Rode isso dentro do GitHub Actions, "
            "ou defina RAW_BASE_URL manualmente para testes locais."
        )
    return f"https://raw.githubusercontent.com/{repo}/{branch}/{image_path.as_posix()}"


def get_next_post_folder() -> Path | None:
    if not QUEUE_PENDING.exists():
        return None
    folders = sorted([f for f in QUEUE_PENDING.iterdir() if f.is_dir()])
    return folders[0] if folders else None


def create_carousel_item(image_url: str) -> str:
    """Cria um container de imagem como item de carrossel. Retorna o creation_id."""
    resp = requests.post(
        f"{GRAPH_BASE}/{IG_USER_ID}/media",
        data={
            "image_url": image_url,
            "is_carousel_item": "true",
            "access_token": ACCESS_TOKEN,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def create_carousel_container(children_ids: list[str], caption: str) -> str:
    """Cria o container do carrossel juntando os itens. Retorna o creation_id."""
    resp = requests.post(
        f"{GRAPH_BASE}/{IG_USER_ID}/media",
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(children_ids),
            "caption": caption,
            "access_token": ACCESS_TOKEN,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def publish_container(creation_id: str) -> dict:
    resp = requests.post(
        f"{GRAPH_BASE}/{IG_USER_ID}/media_publish",
        data={
            "creation_id": creation_id,
            "access_token": ACCESS_TOKEN,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def wait_until_ready(creation_id: str, max_wait_seconds: int = 60):
    """Espera o container de imagem terminar de processar antes de seguir."""
    waited = 0
    while waited < max_wait_seconds:
        resp = requests.get(
            f"{GRAPH_BASE}/{creation_id}",
            params={"fields": "status_code", "access_token": ACCESS_TOKEN},
            timeout=30,
        )
        resp.raise_for_status()
        status = resp.json().get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise RuntimeError(f"Container {creation_id} falhou no processamento")
        time.sleep(3)
        waited += 3
    raise TimeoutError(f"Container {creation_id} não ficou pronto a tempo")


def main():
    if not IG_USER_ID or not ACCESS_TOKEN:
        print("ERRO: defina IG_USER_ID e IG_ACCESS_TOKEN nas variáveis de ambiente.")
        sys.exit(1)

    post_folder = get_next_post_folder()
    if not post_folder:
        print("Nenhum post pendente na fila (queue/pending/). Nada a fazer.")
        return

    manifest_path = post_folder / "manifest.json"
    if not manifest_path.exists():
        print(f"ERRO: {post_folder} não tem manifest.json. Pulando.")
        sys.exit(1)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    caption = manifest["caption"]
    image_files = manifest["images"]  # lista de nomes de arquivo, na ordem certa

    print(f"Publicando post: {post_folder.name}")
    print(f"Imagens: {image_files}")

    children_ids = []
    for filename in image_files:
        image_path = post_folder / filename
        if not image_path.exists():
            print(f"ERRO: imagem {image_path} não encontrada.")
            sys.exit(1)
        url = build_raw_url(image_path)
        print(f"  Criando container pra {filename} -> {url}")
        creation_id = create_carousel_item(url)
        wait_until_ready(creation_id)
        children_ids.append(creation_id)

    print("Criando container do carrossel...")
    carousel_id = create_carousel_container(children_ids, caption)
    wait_until_ready(carousel_id)

    print("Publicando...")
    result = publish_container(carousel_id)
    print(f"Publicado com sucesso! ID do post: {result.get('id')}")

    # Move a pasta pra published/, com timestamp pra não colidir nomes
    QUEUE_PUBLISHED.mkdir(parents=True, exist_ok=True)
    destino = QUEUE_PUBLISHED / post_folder.name
    shutil.move(str(post_folder), str(destino))
    print(f"Pasta movida para {destino}")


if __name__ == "__main__":
    main()
