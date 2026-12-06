# Image du service VéloCité (étape 6)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install -r requirements.txt

# Le projet, puis toute la chaîne (md5 -> prepare -> train -> evaluate -> porte de qualité).
# Si le modèle est sous les seuils, la construction de l'image échoue.
COPY . .
RUN bash run.sh

# Utilisateur sans privilèges : le service n'a pas besoin d'être root
RUN useradd --create-home --uid 10001 velocite
USER velocite

EXPOSE 8000

# Docker interroge /health : état healthy ou unhealthy (curl n'est pas dans l'image slim)
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
