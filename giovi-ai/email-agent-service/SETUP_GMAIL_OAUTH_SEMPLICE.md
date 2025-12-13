# Setup Gmail OAuth per fr.brufani@gmail.com - Istruzioni Semplici

## ✅ Cosa fare (3 passi)

### Passo 1: Installa dipendenze (se necessario)
```bash
cd /Users/francesco/Desktop/vecchio_giovi_ai/giovi-ai/email-agent-service
pip install requests
```

### Passo 2: Esegui lo script
```bash
python setup_gmail_oauth.py
```

### Passo 3: Nel browser che si apre
1. **Scegli l'account** `fr.brufani@gmail.com` (lo script forza la selezione dell'account)
2. **Autorizza** l'accesso a Gmail
3. **Attendi** il messaggio "✅ Autorizzazione completata!"

## 🎉 Fatto!

Dopo questi 3 passi, `fr.brufani@gmail.com` sarà autorizzato e potrà inviare email ai PM.

## 🔧 Se qualcosa va storto

**Errore "porta già in uso"**:
- Chiudi altri programmi che usano la porta 8080
- Oppure cambia `PORT = 8080` in `setup_gmail_oauth.py` a un'altra porta (es. 8081)

**Errore "non riesco a scegliere l'account"**:
- Prima di eseguire lo script, esci da tutti gli account Google nel browser
- Oppure usa una finestra in incognito

**Errore "connection refused"**:
- Verifica che il servizio sia online: https://email-agent-service-228376111127.europe-west1.run.app/health/live





