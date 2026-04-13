# mini-rag

This is a minimal implementation of the RAG model for question answering. USINg generation not exact match as bert QA 

## Requirements
- Python 3.14.3 or later




### (Optional) Setup you command line interface for better readability
export PS1="\[\033[01;32m\]\u@\h:\w\n\[\033[00m\]\$ "

### installation
$ pip install -r requirements.txt

### Setup the environment variables
$ cp .env.example .env

#### Set your environment variables in the .env file. Like OPENAI_API_KEY value.


## Run the FastAPI server
$ uvicorn main:app --reload --host 0.0.0.0 --port 5000

