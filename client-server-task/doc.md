# Client-Server Architecture — Learning Doc

## What is it?
Client-Server is a model where two sides talk to each other:
- Client: sends a request (the one who asks)
- Server: receives the request and sends back a response (the one who answers)

Example: Browser (client) opens a website, the website's server sends back the page.

## Where it is used
- Every website (browser = client, hosting = server)
- Mobile apps (app = client, backend API = server)
- This internship's FastAPI project (Postman/frontend = client, FastAPI = server)

## Setup Used
- Created a folder: client-server-task
- Created a virtual environment (venv) to keep dependencies isolated
- Installed: fastapi, uvicorn, requests

## Implementation 1 — Basic Socket (low-level)
- Used Python's built-in socket module
- server.py: opens a port and waits for a client to connect
- client.py: connects to that port and sends a message
- Server replies back, connection closes

## Implementation 2 — FastAPI (real-world style)
- fastapi_server.py: defines routes like "/" and "/greet/{name}"
- fastapi_client.py: uses requests library to call those routes
- Server returns JSON response
- Also tested using FastAPI's auto docs page (/docs)

## How it works (Flow)
1. Server starts and waits for requests
2. Client sends a request to a specific address/route
3. Server processes the request
4. Server sends back a response
5. Client receives and uses the response

## Learnings
- Client always initiates, server always responds
- Socket version shows the raw, low-level communication
- FastAPI version shows how real projects structure this (routes, JSON, HTTP methods)
- This same client-server pattern is the base for the next part: MCP