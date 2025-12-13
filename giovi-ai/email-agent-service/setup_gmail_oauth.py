#!/usr/bin/env python3
"""
Script semplice per autorizzare fr.brufani@gmail.com via OAuth Gmail.

Uso:
    python setup_gmail_oauth.py
"""

import json
import sys
import webbrowser
from urllib.parse import urlparse, parse_qs
import http.server
import socketserver
from threading import Timer

import requests

# Configurazione
SERVICE_URL = "https://email-agent-service-228376111127.europe-west1.run.app"
EMAIL = "fr.brufani@gmail.com"
HOST_ID = "system"
PORT = 8767  # Porta per il server locale che riceve il callback


def start_oauth():
    """Avvia il flusso OAuth."""
    print(f"🔐 Avvio autorizzazione OAuth per {EMAIL}...")
    
    # URL redirect locale (Google lo userà per il callback)
    redirect_uri = f"http://localhost:{PORT}/callback"
    
    # Chiama l'endpoint per iniziare OAuth
    url = f"{SERVICE_URL}/integrations/gmail/start"
    payload = {
        "hostId": HOST_ID,
        "email": EMAIL,
        "redirectUri": redirect_uri
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        authorization_url = data.get("authorizationUrl")
        state = data.get("state")
        
        if not authorization_url:
            print("❌ Errore: authorizationUrl non trovato nella risposta")
            print(f"Risposta: {data}")
            return False
        
        print(f"\n✅ URL di autorizzazione ricevuto!")
        print(f"\n⚠️  IMPORTANTE: Assicurati di essere loggato come {EMAIL} su Google")
        print(f"\nApertura browser...\n")
        
        # Modifica l'URL per forzare la selezione dell'account specifico
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
        parsed = urlparse(authorization_url)
        params = parse_qs(parsed.query, keep_blank_values=True)
        
        # Rimuovi tutti i prompt esistenti e aggiungi select_account + consent
        if 'prompt' in params:
            del params['prompt']
        params['prompt'] = ['select_account consent']  # Chiedi sia selezione account che consenso
        
        # Aggiungi login_hint per forzare Google a suggerire questo account specifico
        params['login_hint'] = [EMAIL]
        
        # Ricostruisci URL
        new_query = urlencode(params, doseq=True)
        authorization_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))
        
        # Apri il browser
        webbrowser.open(authorization_url)
        
        print(f"🌐 Browser aperto. Se non si apre, copia e incolla questo URL:")
        print(f"\n{authorization_url}\n")
        
        # Avvia server locale per ricevere callback
        return start_callback_server(state, data.get("expiresAt"))
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Errore chiamata API: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Risposta: {e.response.text}")
        return False


class CallbackHandler(http.server.SimpleHTTPRequestHandler):
    """Handler per ricevere il callback OAuth."""
    
    def do_GET(self):
        """Gestisce la richiesta GET dal callback OAuth."""
        if self.path.startswith("/callback"):
            # Estrai parametri dalla query string
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            
            code = params.get("code", [None])[0]
            error = params.get("error", [None])[0]
            state = params.get("state", [None])[0]
            
            if error:
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(f"""
                    <html>
                    <body>
                        <h1>❌ Errore OAuth</h1>
                        <p>{error}</p>
                        <p>Chiudi questa finestra e riprova.</p>
                    </body>
                    </html>
                """.encode())
                self.server.shutdown_flag = True
                return
            
            if code and state:
                # Chiama il callback endpoint
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                
                success = handle_callback(code, state)
                
                if success:
                    self.wfile.write("""
                        <html>
                        <body>
                            <h1>✅ Autorizzazione completata!</h1>
                            <p>Ora puoi chiudere questa finestra.</p>
                            <p>L'integrazione Gmail per fr.brufani@gmail.com è stata configurata.</p>
                        </body>
                        </html>
                    """.encode())
                else:
                    self.wfile.write("""
                        <html>
                        <body>
                            <h1>❌ Errore durante l'autorizzazione</h1>
                            <p>Controlla il terminale per i dettagli.</p>
                        </body>
                        </html>
                    """.encode())
                
                # Chiudi il server dopo 2 secondi
                Timer(2.0, lambda: setattr(self.server, 'shutdown_flag', True)).start()
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing code or state")
                self.server.shutdown_flag = True
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        """Disabilita i log del server HTTP."""
        pass


def start_callback_server(state, expires_at):
    """Avvia un server HTTP locale per ricevere il callback OAuth."""
    print("⏳ In attesa del callback OAuth...")
    print("(Non chiudere questo terminale finché non vedi '✅ Autorizzazione completata!')\n")
    
    class Server(socketserver.TCPServer):
        allow_reuse_address = True
        shutdown_flag = False
    
    try:
        with Server(("", PORT), CallbackHandler) as httpd:
            httpd.timeout = 300  # 5 minuti timeout
            while not httpd.shutdown_flag:
                httpd.handle_request()
        
        return True
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"❌ Errore: La porta {PORT} è già in uso.")
            print("Chiudi altri programmi che usano quella porta e riprova.")
        else:
            print(f"❌ Errore server: {e}")
        return False


def handle_callback(code, state):
    """Gestisce il callback OAuth chiamando l'endpoint del servizio."""
    print(f"\n📥 Callback ricevuto, completando autorizzazione...")
    
    redirect_uri = f"http://localhost:{PORT}/callback"
    
    url = f"{SERVICE_URL}/integrations/gmail/callback"
    payload = {
        "state": state,
        "code": code,
        "email": EMAIL,
        "redirectUri": redirect_uri,
        "hostId": HOST_ID
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        print(f"\n✅ Autorizzazione completata con successo!")
        print(f"📧 Email: {data.get('email')}")
        print(f"👤 Host ID: {data.get('hostId')}")
        print(f"📊 Status: {data.get('status')}")
        print(f"\n🎉 Ora fr.brufani@gmail.com può essere usato per inviare email ai PM!")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Errore durante il callback: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Risposta: {e.response.text}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Setup OAuth Gmail per Giovi AI")
    print("=" * 60)
    print(f"\n📧 Email: {EMAIL}")
    print(f"🌐 Servizio: {SERVICE_URL}")
    print(f"\n⚠️  IMPORTANTE: Quando si apre il browser, assicurati di:")
    print(f"   1. Scegliere l'account {EMAIL}")
    print(f"   2. Autorizzare l'accesso a Gmail")
    print(f"\n{'=' * 60}\n")
    
    try:
        success = start_oauth()
        if success:
            sys.exit(0)
        else:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Operazione annullata dall'utente.")
        sys.exit(1)

