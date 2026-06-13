

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-d40c90b35af946a3b49cf16978b02e85-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODEzNjU2OTQsInAiOnsicm9hIjp7Im5zIjpbIjAxOWVjMWFiLTU0MDEtNzYxNi1hN2I2LTk5OGQyZjg0N2EyYiJdfSwicnciOnsibnMiOlsiMDE5ZWMxYWItNTQwMS03NjE2LWE3YjYtOTk4ZDJmODQ3YTJiIl19fSwicmlkIjoiNTVhOTU5ZDAtMTc4ZC00MTc0LWE0YmYtZWJjNWJhNWFjMDg5In0.peSJQgQHhRpsaupv5NN-jfgtczP_1XYy_JbEVjXbnS4bYkLP4qNvqXcjI-bmMimCuHR5ZNTstg48SmCuTsjpAA",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

