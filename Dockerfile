# Hugging Face Space, SDK docker. Construit une image qui sert FastAPI et
# l'interface statique, avec le modele d'embedding deja en cache.
FROM python:3.11-slim

# Hugging Face execute le conteneur sous un utilisateur non root, et le cache
# du modele doit lui appartenir.
RUN useradd -m -u 1000 user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    HF_HOME=/home/user/.cache/huggingface \
    PYTHONUNBUFFERED=1 \
    PORT=7860

WORKDIR /app

# torch est installe d'abord, et depuis l'index CPU seulement : environ
# 200 Mo au lieu de 2,5 Go, et la machine du Space n'a pas de GPU. Avec
# --extra-index-url pip reste libre de prendre la version CUDA de PyPI quand
# elle est plus recente ; avec --index-url il n'a que les roues CPU. Le reste
# s'installe ensuite depuis PyPI : torch y est deja satisfait, donc
# sentence-transformers ne le reinstalle pas.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir torch \
      --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

# /app est cree par root. L'index est telecharge au demarrage dans
# /app/data/processed, donc le dossier doit appartenir a l'utilisateur
# qui execute le serveur, sinon le demarrage echoue sur une permission.
RUN mkdir -p /app/data/processed && chown -R user:user /app

USER user

# Le modele est telecharge A LA CONSTRUCTION. src/api/main.py pose
# HF_HUB_OFFLINE=1, donc sans cette ligne le premier demarrage chercherait le
# modele hors ligne et echouerait (R-14).
RUN python -c "from sentence_transformers import SentenceTransformer; \
SentenceTransformer('BAAI/bge-small-en-v1.5')"

COPY --chown=user . /app

EXPOSE 7860
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "7860"]
