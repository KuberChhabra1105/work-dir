import requests  # library to send HTTP requests to server

response = requests.get("http://127.0.0.1:8000/")  # send GET request to root route
print(response.json())  # print server's response

response2 = requests.get("http://127.0.0.1:8000/greet/KUBER")  # send GET request with name
print(response2.json())  # print greeting response