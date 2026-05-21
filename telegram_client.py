import socket
import threading

class TelegramClient:
    def __init__(self):
        self.socket = None
        self.receive_thread = None
        self.is_connected = False
        self.on_message_received = None  # Callback function for GUI

    def connect(self, ip, port):
        """Establishes a connection to the server and starts a background thread."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((ip, port))
            self.is_connected = True
            
            # Start background thread to listen for server broadcasts
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            self.is_connected = False
            return False

    def _receive_loop(self):
        """Continuously listens for incoming data from the server."""
        while self.is_connected:
            try:
                data = self.socket.recv(1024).decode()
                if not data:
                    break
                if self.on_message_received:
                    self.on_message_received(data)
            except Exception:
                break
        self.disconnect()

    def send_message(self, message):
        """Sends a string message to the server."""
        if self.is_connected and self.socket:
            try:
                self.socket.send(message.encode())
                return True
            except Exception:
                return False
        return False

    def disconnect(self):
        """Safely tears down the socket connection."""
        self.is_connected = False
        if self.socket:
            try:
                self.socket.close()
            except Exception:
                pass
            self.socket = None