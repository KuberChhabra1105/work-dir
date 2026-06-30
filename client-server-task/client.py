import socket  # built-in module for network communication

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # create client socket (TCP)
client.connect(("localhost", 9999))  # connect to server using host and port

client.send("Hello Server, this is client".encode())  # send message to server

response = client.recv(1024).decode()  # receive response from server
print("Response from server:", response)

client.close()  # close client connection