FROM public.ecr.aws/lambda/python:3.12
WORKDIR /var/task
COPY requirements.txt ./
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt -r backend/requirements.txt
COPY backend/ backend/
COPY contracts/ contracts/
COPY planner/ planner/
COPY operations/ operations/
ENTRYPOINT ["python","-m","uvicorn"]
CMD ["operations.gateway:app","--host","0.0.0.0","--port","8080","--no-access-log"]
