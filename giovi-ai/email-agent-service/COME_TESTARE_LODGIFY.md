# 🧪 Come Testare Integrazione Lodgify - Guida Completa

## ✅ Stato Implementazione

Tutto è stato completato e deployato:
- ✅ Backend completo (repository, client, mapper, webhook, endpoint)
- ✅ Frontend completo (componente, servizio API, integrazione)
- ✅ Test automatici backend
- ✅ Disabilitazione Gmail quando Lodgify attivo

---

## 🚀 Come Testare

### **FASE 1: Avvio Servizi**

#### 1.1 Avvia Backend

```bash
cd giovi-ai/email-agent-service

# Attiva virtual environment
source .venv/bin/activate  # Linux/Mac
# oppure
.venv\Scripts\activate  # Windows

# Avvia servizio
python main.py
```

Il backend sarà disponibile su: `http://localhost:8000`

#### 1.2 Avvia Frontend

```bash
cd giovi-ai/giovi/frontend/giovi-ai-working-app

# Installa dipendenze se necessario
npm install

# Avvia sviluppo
npm run dev
```

Il frontend sarà disponibile su: `http://localhost:3000` (o altra porta)

---

### **FASE 2: Test Backend Automatici**

Prima di testare manualmente, verifica che i test automatici passino:

```bash
cd giovi-ai/email-agent-service

# Esegui tutti i test Lodgify
pytest tests/unit/test_lodgify_*.py tests/integration/test_lodgify_*.py -v

# Oppure usa lo script
./run_lodgify_tests.sh
```

**✅ Se tutti i test passano, il backend è OK!**

---

### **FASE 3: Test UX/Frontend (TUO FOCUS)**

#### 3.1 Test Configurazione Integrazione

1. **Accedi all'app frontend**
   - Vai su `http://localhost:3000`
   - Login con il tuo account
   - Vai alla pagina **Impostazioni**

2. **Verifica presenza card Lodgify**
   - Dovresti vedere la card "Integrazione Lodgify" dopo la card Gmail
   - La card mostra stato "Non configurato"

3. **Test configurazione**
   - Inserisci una API key Lodgify (puoi usare una key di test)
   - Clicca "Testa Connessione"
   - **Verifica feedback**: dovrebbe dire "Connessione riuscita" o errore
   - Clicca "Configura Integrazione"
   - **Verifica**: 
     - Toast di successo appare
     - Card si aggiorna mostrando "Attivo"
     - Campo API key si pulisce

#### 3.2 Test Toggle Abilitazione

1. **Attiva Lodgify**
   - Switch "Abilita Lodgify" → ON
   - **Verifica**:
     - Warning giallo/blu appare: "Gmail Parsing Disabilitato"
     - Switch si aggiorna in real-time (se hai due tab aperte)

2. **Verifica Gmail disabilitato**
   - Card Gmail dovrebbe mostrare warning o stato disabilitato
   - **Prova a fare backfill Gmail**: dovrebbe dare errore

3. **Disattiva Lodgify**
   - Switch "Abilita Lodgify" → OFF
   - **Verifica**:
     - Warning scompare
     - Gmail torna disponibile

#### 3.3 Test Real-time Updates

1. **Apri due tab Impostazioni**
   - Tab 1: Frontend
   - Tab 2: Frontend (stesso URL)

2. **Cambia stato in una tab**
   - Attiva/disattiva Lodgify in Tab 1
   - **Verifica**: Tab 2 si aggiorna automaticamente (Firestore listener)

---

### **FASE 4: Test Webhook (Richiede URL Pubblico)**

#### 4.1 Setup ngrok (per test locale)

```bash
# Installa ngrok: https://ngrok.com/download
ngrok http 8000
```

Ottieni URL pubblico tipo: `https://abc123.ngrok.io`

#### 4.2 Configura Webhook in Lodgify

1. **Accedi a Lodgify Dashboard**
   - Vai su: https://app.lodgify.com
   - Impostazioni → API → Webhooks

2. **Aggiungi Webhook**
   - URL: `https://abc123.ngrok.io/integrations/lodgify/webhook`
   - Eventi: 
     - `booking_change`
     - `guest_message_received`
   - Salva

#### 4.3 Test Webhook Booking

1. **Crea test booking in Lodgify**
   - Crea una prenotazione di test
   - **Verifica**: webhook arriva al backend (vedi log terminale)

2. **Verifica Firestore**
   - Vai a Firebase Console
   - Collection `reservations`
   - **Verifica**: prenotazione creata con `importedFrom="lodgify"`

#### 4.4 Test Webhook Messaggio

1. **Invia messaggio guest in Lodgify**
   - Vai alla prenotazione di test
   - Invia messaggio come guest
   - **Verifica**: webhook arriva, messaggio salvato in Firestore

---

### **FASE 5: Test Disabilitazione Gmail**

#### 5.1 Test Backfill Bloccato

1. **Attiva Lodgify** per un host
2. **Prova backfill Gmail** (dall'interfaccia o via API):
   ```bash
   curl -X POST "http://localhost:8000/integrations/gmail/EMAIL/backfill?host_id=HOST_ID"
   ```
3. **Verifica**: errore 400 con messaggio "Gmail backfill disabilitato: Lodgify è attivo"

#### 5.2 Test Gmail Watch Bloccato

1. **Con Lodgify attivo**, prova a configurare Gmail Watch
2. **Verifica**: errore 400 "Gmail Watch non disponibile: Lodgify è attivo"

---

## 📋 Checklist Test Completa

### Backend (Test Automatici)
- [ ] Tutti i test unitari passano
- [ ] Test integrazione passano
- [ ] Nessun errore di lint

### Frontend/UX (Test Manuali)
- [ ] Card Lodgify visibile in Impostazioni
- [ ] Test connessione funziona
- [ ] Configurazione salva correttamente
- [ ] Toggle abilitazione funziona
- [ ] Warning mostrato quando Lodgify attivo
- [ ] Gmail disabilitato quando Lodgify attivo
- [ ] Real-time updates funzionano (due tab)

### Webhook (Test End-to-End)
- [ ] Webhook booking_change arriva
- [ ] Prenotazione salvata in Firestore
- [ ] Webhook guest_message_received arriva
- [ ] Messaggio salvato in Firestore
- [ ] Signature verification funziona

### Integrazione Gmail
- [ ] Backfill bloccato quando Lodgify attivo
- [ ] Gmail Watch bloccato quando Lodgify attivo
- [ ] Notifiche Gmail ignorate quando Lodgify attivo

---

## 🐛 Debug

### Problemi Comuni

#### 1. Card Lodgify non appare
- Verifica che il componente sia importato in `Impostazioni.tsx`
- Controlla console browser per errori

#### 2. Test connessione fallisce
- Verifica che backend sia avviato
- Controlla URL servizio (variabile `EMAIL_AGENT_SERVICE_URL`)
- Verifica API key Lodgify valida

#### 3. Webhook non arrivano
- Verifica ngrok è attivo e URL è pubblico
- Controlla log backend per errori
- Verifica signature webhook (potrebbe fallire in test)

#### 4. Gmail non si disabilita
- Verifica flag `lodgifyEnabled` in Firestore
- Controlla log backend per check Lodgify

---

## 📊 Verifica Firestore

Dopo i test, verifica in Firebase Console:

1. **Collection `lodgifyIntegrations/{hostId}`**
   - `lodgifyEnabled`: true/false
   - `encryptedApiKey`: presente e cifrato
   - `webhookIds`: oggetto con ID webhook
   - `status`: "active" o "inactive"

2. **Collection `reservations`**
   - Prenotazioni con `importedFrom="lodgify"`
   - Property mappate correttamente

3. **Collection `properties`**
   - Property create da Lodgify con `importedFrom="lodgify"`

---

## ✅ Quando Hai Finito

Se tutti i test passano:
1. ✅ Backend funziona correttamente
2. ✅ Frontend funziona correttamente
3. ✅ Integrazione completa funziona
4. ✅ Pronto per produzione!

---

## 🚀 Deploy Produzione

Quando tutto funziona, puoi deployare:
1. Backend su Cloud Run (già configurato)
2. Frontend su Firebase Hosting
3. Configurare webhook URL pubblico Lodgify

**Buon testing! 🎉**





