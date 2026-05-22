import socket
import threading
import sys

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

HOST = get_local_ip()
clients = []

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, 0))
server.listen()

assigned_port = server.getsockname()[1] 
print(f"==================================================")
print(f" Telegram Server Online")
print(f" Local IP Address: {HOST}")
print(f" Server Port:     {assigned_port}")
print(f"==================================================")
print(" TEACHER ADMIN COMMANDS AVAILABLE:")
print("   lock   - Disables dictionary configuration for all students")
print("   unlock - Enables dictionary configuration for all students")
print(f"==================================================\n")

def broadcast(message, sender=None):
    """Sends a message or command string to all connected clients."""
    if isinstance(message, str):
        message = message.encode()
        
    dead_clients = []
    for client in clients:
        if client != sender:
            try:
                client.send(message)
            except:
                dead_clients.append(client)

    for dc in dead_clients:
        if dc in clients:
            clients.remove(dc)

def handle_client(client, address):
    print(f"[SYSTEM] Student connected from {address}")
    while True:
        try:
            data = client.recv(1024)
            if not data:
                break
            
            # Broadcast raw Morse keys to other students
            broadcast(data, sender=client)
        except:
            break

    print(f"[SYSTEM] Student disconnected from {address}")
    if client in clients:
        clients.remove(client)
    client.close()

def admin_terminal_loop():
    """Listens for the teacher's commands in the server terminal."""
    while True:
        try:
            cmd = input().strip().lower()
            if cmd == "lock presets":
                print("[ADMIN] Sending LOCK_PRESETS command to all clients...")
                broadcast("[CMD] LOCK_PRESETS\n")
            elif cmd == "unlock presets":
                print("[ADMIN] Sending UNLOCK_PRESETS command to all clients...")
                broadcast("[CMD] UNLOCK_PRESETS\n")
            elif cmd == "lock dicts":
                print("[ADMIN] Sending LOCK_DICTS command to all clients...")
                broadcast("[CMD] LOCK_DICTS\n")
            elif cmd == "unlock dicts":
                print("[ADMIN] Sending UNLOCK_DICTS command to all clients...")
                broadcast("[CMD] UNLOCK_DICTS\n")
            elif cmd:
                print(f"[ADMIN] Unknown command '{cmd}'. Use 'lock dicts', 'lock presets' or 'unlock dicts', 'unlock presets'.")
        except (KeyboardInterrupt, SystemExit):
            break

# Start the teacher control loop thread
admin_thread = threading.Thread(target=admin_terminal_loop, daemon=True)
admin_thread.start()

# Main loop handling standard socket admissions
while True:
    try:
        client_sock, client_addr = server.accept()
        clients.append(client_sock)
        threading.Thread(target=handle_client, args=(client_sock, client_addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        break