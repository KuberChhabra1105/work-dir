import socket  # built-in module for network communication

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # create server socket (TCP)
server.bind(("localhost", 9999))  # bind server to host and port
server.listen(1)  # start listening for client connection
print("Server is running and waiting for client...")

conn, addr = server.accept()  # accept incoming client connection
print("Client connected from:", addr)

data = conn.recv(1024).decode()  # receive message from client
print("Message received from client:", data)

conn.send("Hello Client, message received!".encode())  # send response back to client

conn.close()  # close client connection
server.close()  # close server socket