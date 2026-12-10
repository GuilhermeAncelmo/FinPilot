FROM postgres:17-alpine
RUN apk add --no-cache python3
COPY backup.py /opt/backup.py
ENTRYPOINT ["python3", "/opt/backup.py"]
