import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

class HandyBridgeHandler(BaseHTTPRequestHandler):
    engine = None
    window = None

    def log_message(self, format, *args):
        # Silenciar logs ruidosos de acceso HTTP
        pass

    def do_POST(self):
        if self.path == "/v1/chat/completions":
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_length).decode("utf-8")
                data = json.loads(body) if body else {}

                messages = data.get("messages", [])
                user_text = ""
                for msg in messages:
                    if msg.get("role") == "user":
                        user_text = msg.get("content", "")

                if user_text and self.window:
                    # Enviar la orden a procesar por el asistente
                    threading.Thread(
                        target=self.window._process_command_pipeline,
                        args=(user_text,),
                        daemon=True
                    ).start()

                # Respuesta OpenAI estándar para que Handy no escriba nada en el teclado
                response_data = {
                    "id": "chatcmpl-handy-automation",
                    "object": "chat.completion",
                    "created": 1234567890,
                    "model": "fedora-assistant",
                    "choices": [{
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": ""
                        },
                        "finish_reason": "stop"
                    }]
                }

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(response_data).encode("utf-8"))

            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

def start_handy_bridge_server(engine, window, port=5000):
    """Inicia el servidor puente HTTP en segundo plano para compatibilidad opcional con Handy"""
    class BoundHandler(HandyBridgeHandler):
        pass

    BoundHandler.engine = engine
    BoundHandler.window = window

    try:
        httpd = HTTPServer(("0.0.0.0", port), BoundHandler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        print(f"📡 Servidor puente HTTP activo en http://localhost:{port}/v1/chat/completions")
        return httpd
    except Exception as e:
        print(f"Aviso: No se pudo enlazar el puerto {port} para el puente HTTP: {e}")
        return None
