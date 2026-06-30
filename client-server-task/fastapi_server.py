from fastapi import FastAPI  # framework to build server easily

app = FastAPI()  # create server app instance

@app.get("/")  # root route, runs on GET request
def home():
    return {"message": "Server is running"}  # response sent as JSON

@app.get("/greet/{name}")  # route with dynamic parameter
def greet(name: str):
    return {"message": f"Hello {name}, request received by server"}  # returns greeting