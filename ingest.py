"""Embed every PNG under CLIPART_DIR into the `cliparts` table. Script version of data_loading.ipynb.

    uv run python ingest.py -p 4            # append, skipping paths already in the DB (resumable)
    uv run python ingest.py -p 4 --reset    # drop + recreate the tables first, like the notebook
"""

import argparse
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import regex as rg
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from tqdm import tqdm

from service.helpers import flatten
from service.model import Base, Clipart, build_path

DB = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5431/postgres")
BASE = Path(os.getenv("CLIPART_DIR", "./cliparts"))


def text_of(rel: str) -> str:
    return " ".join(rg.split(r"[\\|/_\\.-]", rel)).strip()


def _init():
    """Per worker process: own models and engine (CUDA/MPS state can't be shared across processes)."""
    global img_model, text_model, engine
    import torch
    from sentence_transformers import SentenceTransformer

    dev = torch.device(
        "mps" if torch.backends.mps.is_available()
        else "cuda" if torch.cuda.is_available()
        else "cpu"
    )
    img_model = SentenceTransformer("clip-ViT-B-32").to(dev)
    text_model = SentenceTransformer("sentence-transformers/clip-ViT-B-32-multilingual-v1").to(dev)
    engine = create_engine(DB)


def _encode_insert(batch: list[tuple[str, int]]) -> int:
    imgs, rows = [], []
    for rel, parent_id in batch:
        try:
            img = flatten(Image.open(BASE / rel))  # same preprocessing as query drawings in the service
        except Exception as e:
            print(f"skip {rel}: {e}")
            continue
        imgs.append(img)
        rows.append((rel, parent_id))
    if rows:
        img_embs = img_model.encode(imgs, convert_to_tensor=True)
        txt_embs = text_model.encode([text_of(r) for r, _ in rows], convert_to_tensor=True)
        avg_embs = (img_embs + txt_embs) / 2
        with Session(engine) as s:
            s.add_all(
                Clipart(
                    path=rel,
                    name=Path(rel).stem,
                    img_embedding=i,
                    text_embedding=t,
                    avg_embedding=a,
                    parent_path_part_id=parent_id,
                )
                for (rel, parent_id), i, t, a in zip(
                    rows, img_embs.cpu().numpy(), txt_embs.cpu().numpy(), avg_embs.cpu().numpy()
                )
            )
            s.commit()
    return len(batch)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-p", "--processes", type=int, default=1, help="worker processes, each loads both models")
    ap.add_argument("-b", "--batch", type=int, default=128)
    ap.add_argument("--reset", action="store_true", help="drop and recreate all tables first")
    args = ap.parse_args()

    engine = create_engine(DB)
    if args.reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    rels = sorted(str(p.relative_to(BASE)) for p in BASE.rglob("*.png"))
    with Session(engine) as s:
        done = set(s.scalars(select(Clipart.path)))
        todo = [r for r in rels if r not in done]
        # folders are created here, single-process: path_parts has no unique constraint,
        # so parallel build_path calls would race and duplicate folders
        parent_ids = {
            d: build_path(s, d).path_part_id
            for d in sorted({str(Path(r).parent) for r in todo})
        }
    print(f"{len(rels)} PNGs, {len(done)} already ingested, {len(todo)} to go")

    n = args.batch
    batches = [[(r, parent_ids[str(Path(r).parent)]) for r in todo[i : i + n]] for i in range(0, len(todo), n)]
    with ProcessPoolExecutor(args.processes, initializer=_init) as ex, tqdm(total=len(todo), unit="img") as bar:
        for f in as_completed([ex.submit(_encode_insert, b) for b in batches]):
            bar.update(f.result())


if __name__ == "__main__":
    main()
