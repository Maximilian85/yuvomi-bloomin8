FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core fonts-noto-color-emoji tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pillow==13.0.0 \
    && mkdir -p /data
COPY *.py words.json /app/
# Import and render a real page in the final image. Catch missing files and fonts at build time.
RUN python -c "import server, daily_dashboard as d; d.ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109); assert d.render(server.datetime.now(server.TZ),settings={'showGame':True,'showLearning':True,'kidsRoutine':True}).startswith(bytes.fromhex('ffd8'))"
EXPOSE 8088
CMD ["python", "/app/server.py"]
