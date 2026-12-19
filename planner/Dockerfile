FROM public.ecr.aws/lambda/python:3.12
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY contracts contracts
COPY planner planner
COPY backend backend
COPY data data
COPY simulator simulator
COPY ingest ingest
COPY engine.py .
CMD ["planner.handler.handler"]
