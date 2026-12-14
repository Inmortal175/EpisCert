# La imagen debe ser linux/amd64 (Cloudflare Containers).
FROM --platform=linux/amd64 python:3.12-slim
WORKDIR /app
COPY server.py .
EXPOSE 8080
CMD ["python", "server.py"]
