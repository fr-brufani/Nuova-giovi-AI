# Setup Gmail SMTP per Notifiche PM

## Panoramica

Configurazione per usare **`fr.brufani@gmail.com`** (account Gmail del progetto Giovi AI) per inviare email di notifica ai property manager.

**Email mittente**: `fr.brufani@gmail.com`

---

## ⚡ Setup Rapido (3 Passi)

### Passo 1: Crea App Password Gmail

1. Vai su: https://myaccount.google.com/apppasswords
2. Assicurati che **2FA (autenticazione a due fattori)** sia attivo
3. Seleziona:
   - App: **Mail**
   - Device: **Other (Custom name)**
   - Nome: **Giovi AI PM Notifications**
4. Copia la password generata (16 caratteri, tipo: `abcd efgh ijkl mnop`)
   - **IMPORTANTE**: Rimuovi gli spazi! La password è: `abcdefghijklmnop`

### Passo 2: Crea Secrets in Google Cloud

Esegui questi comandi nel terminale (**sostituisci `TUA_APP_PASSWORD` con la password reale senza spazi**):

```bash
# Configura host SMTP Gmail
echo -n "smtp.gmail.com" | gcloud secrets create smtp-host --data-file=- --project=giovi-ai

# Porta SMTP Gmail (587 per TLS)
echo -n "587" | gcloud secrets create smtp-port --data-file=- --project=giovi-ai

# User email (il tuo account Gmail)
echo -n "fr.brufani@gmail.com" | gcloud secrets create smtp-user --data-file=- --project=giovi-ai

# App Password (sostituisci con la tua password reale, senza spazi!)
echo -n "TUA_APP_PASSWORD" | gcloud secrets create smtp-password --data-file=- --project=giovi-ai

# Email mittente
echo -n "fr.brufani@gmail.com" | gcloud secrets create smtp-from-email --data-file=- --project=giovi-ai
```

**Nota**: Se i secrets esistono già, usa `versions add` invece di `create`:
```bash
echo -n "smtp.gmail.com" | gcloud secrets versions add smtp-host --data-file=- --project=giovi-ai
```

### Passo 3: Deploy

Il file `deploy.sh` è già stato aggiornato per includere i secrets SMTP. Quando fai il deploy, verranno caricati automaticamente.

---

## ✅ Verifica

Dopo il deploy, quando l'AI non può rispondere a una domanda del cliente:
- Viene inviata un'email da **`fr.brufani@gmail.com`** al property manager
- Il PM riceve una notifica con il messaggio del cliente e il motivo

---

## 🔧 Troubleshooting

**Errore "Authentication failed"**:
- Verifica che la App Password sia corretta (senza spazi)
- Assicurati che 2FA sia attivo sull'account Gmail
- Controlla che la password sia copiata correttamente

**Email non arriva**:
- Controlla spam/promozioni nella casella del PM
- Verifica i log del servizio Cloud Run per errori SMTP
- Controlla che i secrets siano stati creati correttamente

**Verifica secrets**:
```bash
# Lista tutti i secrets SMTP
gcloud secrets list --project=giovi-ai | grep smtp

# Verifica un secret (mostra solo se esiste, non il valore)
gcloud secrets describe smtp-host --project=giovi-ai
```

---

## 📝 Note Importanti

1. **Limite Gmail**: ~500 email/giorno per account gratuito
2. **Sicurezza**: La App Password è sicura e può essere revocata in qualsiasi momento
3. **Deploy**: Dopo aver creato i secrets, fai un nuovo deploy per applicare le modifiche

