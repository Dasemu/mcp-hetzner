FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir . 'mcp<2'
CMD ["python", "multi_project.py"]
