# Test Automatici Lodgify - Guida

## ✅ Test Creati

Ho creato test automatici completi per il backend Lodgify. Puoi eseguirli senza fare test manuali - loro verificano tutto automaticamente!

## 📋 Test Disponibili

### Test Unitari

1. **`test_lodgify_client.py`** - Test LodgifyClient
   - ✅ Inizializzazione mock/production mode
   - ✅ Test connessione API
   - ✅ Recupero booking details
   - ✅ Sottoscrizione webhook
   - ✅ Invio messaggi

2. **`test_lodgify_integrations_repository.py`** - Test Repository
   - ✅ Salvataggio integrazione
   - ✅ Recupero integrazione
   - ✅ Verifica flag lodgifyEnabled
   - ✅ Aggiornamento webhook IDs
   - ✅ Toggle abilitazione

3. **`test_lodgify_mapper.py`** - Test Mapper
   - ✅ Mapping booking_change → ParsedEmail
   - ✅ Mapping guest_message_received → ParsedEmail
   - ✅ Estrazione source channel (Airbnb/Booking.com)
   - ✅ Gestione source direct

4. **`test_lodgify_routes.py`** - Test API Endpoints
   - ✅ POST `/integrations/lodgify/test` - Test connessione
   - ✅ POST `/integrations/lodgify/configure` - Configurazione
   - ✅ GET `/integrations/lodgify/status` - Stato integrazione
   - ✅ PUT `/integrations/lodgify/toggle` - Toggle abilitazione
   - ✅ POST `/integrations/lodgify/webhook` - Webhook handler

### Test Integrazione

5. **`test_lodgify_gmail_disabled.py`** - Test Disabilitazione Gmail
   - ✅ Backfill Gmail bloccato quando Lodgify attivo
   - ✅ Gmail Watch setup bloccato quando Lodgify attivo

## 🚀 Come Eseguire i Test

### Opzione 1: Tutti i test insieme

```bash
cd giovi-ai/email-agent-service

# Attiva virtual environment se necessario
source .venv/bin/activate  # Linux/Mac
# oppure
.venv\Scripts\activate  # Windows

# Esegui tutti i test Lodgify
pytest tests/unit/test_lodgify_*.py tests/integration/test_lodgify_*.py -v
```

### Opzione 2: Test singoli

```bash
# Test client
pytest tests/unit/test_lodgify_client.py -v

# Test repository
pytest tests/unit/test_lodgify_integrations_repository.py -v

# Test mapper
pytest tests/unit/test_lodgify_mapper.py -v

# Test routes
pytest tests/unit/test_lodgify_routes.py -v

# Test disabilitazione Gmail
pytest tests/integration/test_lodgify_gmail_disabled.py -v
```

### Opzione 3: Script automatico

```bash
# Rendi eseguibile
chmod +x run_lodgify_tests.sh

# Esegui
./run_lodgify_tests.sh
```

## 📊 Cosa Verificano i Test

### ✅ Funzionalità Core
- Client API funziona in mock e production mode
- Repository salva/recupera integrazioni correttamente
- Mapper converte webhook Lodgify a ParsedEmail
- Endpoint API rispondono correttamente

### ✅ Sicurezza
- Webhook signature verification
- Cifratura API key
- Verifica flag lodgifyEnabled

### ✅ Integrazione
- Disabilitazione Gmail quando Lodgify attivo
- Blocco backfill Gmail
- Blocco Gmail Watch setup

### ✅ Edge Cases
- API key non fornita
- Integrazione non esistente
- Webhook senza signature
- Host ID non trovato

## 🎯 Tu Devi Solo Testare UX

Con questi test automatici, **non devi più testare il backend manualmente**. 

I test verificano:
- ✅ Tutti gli endpoint funzionano
- ✅ La logica di business è corretta
- ✅ Gmail viene disabilitato quando Lodgify è attivo
- ✅ Webhook vengono processati correttamente

**Tu puoi concentrarti solo sui test UX/Frontend:**
- Come si presenta la card Lodgify nell'interfaccia
- Flusso di configurazione da utente
- Feedback visivo quando si attiva/disattiva
- Warning quando Gmail è disabilitato

## 🔍 Debug

Se un test fallisce, vedrai output dettagliato:

```bash
pytest tests/unit/test_lodgify_routes.py -v --tb=short
```

L'opzione `--tb=short` mostra solo l'errore, `--tb=long` mostra tutto il traceback.

## 📝 Note

- I test usano **mock** per Firestore e Lodgify API (non fanno chiamate reali)
- Non servono credenziali reali per eseguire i test
- I test sono isolati e veloci
- Possono essere eseguiti in CI/CD automaticamente





