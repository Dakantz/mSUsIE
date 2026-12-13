import base64
import re
from io import BytesIO

from fastapi import APIRouter, Body
from fastapi.responses import Response
from PIL import Image
from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from ..helpers import flatten
from ..deps import engine, img_model, text_model
from ..model import Clipart, ClipartData

router = APIRouter()


@router.post("/query-image")
def query_img(
    image: str | None = Body(
        None, example="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA..."
    ),
    query: str | None = Body(None, example="A cat sitting on a mat"),
    weight: float = Body(0.5, example=0.5),
    limit: int = Body(20, example=20),
    offset: int = Body(0, example=0),
    paths: list[str] = Body([], example=["Tiere", "Tiere/Hunde"]),
):
    if query is None and image is None:
        return Response(
            content="Either query or image must be provided", status_code=400
        )
    if query is None:
        query = ""
    query_embedding = text_model.encode([query]).squeeze()
    if image:
        image_data = base64.b64decode(re.sub("^data:image/.+;base64,", "", image))
        img = flatten(Image.open(BytesIO(image_data)))
        img_embedding = img_model.encode([img]).squeeze()
        embedding = query_embedding * (1.0 - weight) + img_embedding * weight
    else:
        embedding = query_embedding
    with Session(engine) as session:
        stmt = select(Clipart)
        if paths:
            stmt = stmt.where(
                or_(*(Clipart.path.startswith(p + "/", autoescape=True) for p in paths))
            )
        cliparts = session.scalars(
            stmt.order_by(Clipart.img_embedding.cosine_distance(embedding))
            .offset(offset)
            .limit(limit)
        )
        return [
            ClipartData(
                path=f"/cliparts/{clipart.path}",
                name=clipart.name,
                clipart_id=clipart.clipart_id,
            )
            for clipart in cliparts
        ]


@router.get("/paths")
def paths() -> list[dict]:
    """First- and second-level folders of the corpus: [{name, children: [name, ...]}]."""
    with Session(engine) as session:
        rows = session.execute(
            text(
                "SELECT DISTINCT split_part(path, '/', 1),"
                " CASE WHEN path LIKE '%/%/%' THEN split_part(path, '/', 2) END"
                " FROM cliparts WHERE path LIKE '%/%' ORDER BY 1, 2"
            )
        ).all()
    tree: dict[str, list[str]] = {}
    for top, sub in rows:
        tree.setdefault(top, [])
        if sub:
            tree[top].append(sub)
    return [{"name": k, "children": v} for k, v in tree.items()]
