FROM python:3.12-slim
WORKDIR /site
COPY site/ ./
USER 65534:65534
EXPOSE 8000
CMD ["python","-m","http.server","8000"]
