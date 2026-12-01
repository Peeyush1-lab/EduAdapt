import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["GRANITE_API_KEY"] = ""  # forces the offline generator

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from database import Base, engine  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def register_and_login(client, name, email, role, password="password123"):
    client.post("/api/auth/register", json={"full_name": name, "email": email, "password": password, "role": role})
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    body = r.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


SAMPLE_TEXT = [
    "Photosynthesis is the process by which green plants convert sunlight into chemical energy stored in glucose.",
    "Chlorophyll inside the chloroplasts absorbs light energy, mainly from the blue and red wavelengths of the spectrum.",
    "During the light-dependent reactions, water molecules are split and oxygen is released into the atmosphere.",
    "The Calvin cycle uses carbon dioxide and the energy carriers ATP and NADPH to build sugar molecules in the stroma.",
    "Cellular respiration is the opposite process, releasing stored energy from glucose inside the mitochondria of cells.",
    "Mitochondria are called the powerhouses of the cell because they produce most of the cellular adenosine triphosphate.",
    "Glycolysis occurs in the cytoplasm and breaks down glucose into pyruvate, producing a small amount of energy.",
    "Fermentation allows organisms to regenerate molecules needed for glycolysis when oxygen is not available to them.",
    "Enzymes are biological catalysts that lower the activation energy required for chemical reactions inside living cells.",
    "Temperature and acidity strongly influence enzyme activity, and extreme conditions can permanently denature proteins.",
] * 3


@pytest.fixture()
def docx_bytes():
    import io
    import docx

    d = docx.Document()
    for line in SAMPLE_TEXT:
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
