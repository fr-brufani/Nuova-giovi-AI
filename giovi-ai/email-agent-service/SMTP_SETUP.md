# Configurazione SMTP per Notifiche Property Manager

## Panoramica

Le email di notifica ai property manager vengono inviate quando l'AI non può rispondere a una domanda del cliente.

**Indirizzo email mittente**: Configurato tramite `SMTP_FROM_EMAIL` (default: `noreply@giovi.ai`)

## Opzioni Disponibili

### Opzione 1: Gmail (Per Test/Sviluppo)

**Pro:**
- Gratuito
- Facile da configurare
- Già familiare

**Contro:**
- Limiti giornalieri (500 email/giorno per account gratuito)
- Richiede "App Password" (2FA attivato)

**Setup:**

1. Crea un account Gmail o usa uno esistente (es. `noreply@giovi.ai`)
2. Attiva "App Password":
   - Vai a: https://myaccount.google.com/apppasswords
   - Genera una nuova App Password per "Mail"
   - Salva la password (16 caratteri, tipo: `abcd efgh ijkl mnop`)

3. Crea secrets in Google Secret Manager:

```bash
# Configura le credenziali SMTP come secrets
echo -n "smtp.gmail.com" | gcloud secrets create smtp-host --data-file=- --project=giovi-ai
echo -n "587" | gcloud secrets create smtp-port --data-file=- --project=giovi-ai
echo -n "noreply@giovi.ai" | gcloud secrets create smtp-user --data-file=- --project=giovi-ai
echo -n "tua-app-password-gmail" | gcloud secrets create smtp-password --data-file=- --project=giovi-ai
echo -n "noreply@giovi.ai" | gcloud secrets create smtp-from-email --data-file=- --project=giovi-ai
```

4. Aggiorna `deploy.sh` per includere i secrets:

```bash
--set-secrets "SMTP_HOST=smtp-host:latest" \
--set-secrets "SMTP_PORT=smtp-port:latest" \
--set-secrets "SMTP_USER=smtp-user:latest" \
--set-secrets "SMTP_PASSWORD=smtp-password:latest" \
--set-secrets "SMTP_FROM_EMAIL=smtp-from-email:latest"
```

---

### Opzione 2: SendGrid (Consigliato per Produzione)

**Pro:**
- Professionale e affidabile
- 100 email/giorno gratis, poi a pagamento
- Ottimo per email transazionali
- Analytics e tracking

**Contro:**
- Richiede verifica del dominio per `noreply@giovi.ai`
- Configurazione leggermente più complessa

**Setup:**

1. Crea account SendGrid: https://sendgrid.com
2. Genera API Key SMTP:
   - Settings → API Keys → Create API Key
   - Salva la chiave (tipo: `SG.xxxxxxxxxxxxx...`)

3. Verifica il dominio `giovi.ai` in SendGrid (per usare `noreply@giovi.ai`)

4. Crea secrets in Google Secret Manager:

```bash
echo -n "smtp.sendgrid.net" | gcloud secrets create smtp-host --data-file=- --project=giovi-ai
echo -n "587" | gcloud secrets create smtp-port --data-file=- --project=giovi-ai
echo -n "apikey" | gcloud secrets create smtp-user --data-file=- --project=giovi-ai  # Sempre "apikey" per SendGrid
echo -n "SG.tua-api-key-sendgrid" | gcloud secrets create smtp-password --data-file=- --project=giovi-ai
echo -n "noreply@giovi.ai" | gcloud secrets create smtp-from-email --data-file=- --project=giovi-ai
```

5. Aggiorna `deploy.sh` (stesso comando dell'Opzione 1)

---

### Opzione 3: AWS SES (Per Utenti AWS)

**Pro:**
- Molto economico
- Scalabile
- Integrazione con altri servizi AWS

**Contro:**
- Richiede account AWS
- Configurazione più complessa

**Setup:**

1. Configura AWS SES
2. Verifica dominio/email
3. Genera credenziali SMTP

Configurazione simile alle altre opzioni, cambiano solo host/porta/credenziali.

---

## Configurazione Cloud Run

Dopo aver creato i secrets, aggiorna `deploy.sh`:

```bash
--set-secrets "SMTP_HOST=smtp-host:latest" \
--set-secrets "SMTP_PORT=smtp-port:latest" \
--set-secrets "SMTP_USER=smtp-user:latest" \
--set-secrets "SMTP_PASSWORD=smtp-password:latest" \
--set-secrets "SMTP_FROM_EMAIL=smtp-from-email:latest"
```

## Verifica Configurazione

Per testare se le credenziali SMTP funzionano, puoi aggiungere un endpoint di test temporaneo o verificare i log quando viene inviata una notifica PM.

## Domanda Chiave

**Quale opzione preferisci?**
- **Gmail**: Veloce per iniziare, ma con limiti
- **SendGrid**: Professionale e consigliato per produzione
- **Altro**: Se hai già un servizio SMTP esistente

## Note Importanti

1. **Verifica dominio**: Per usare `noreply@giovi.ai`, devi verificare il dominio `giovi.ai` con il provider SMTP scelto
2. **Limiti**: Controlla i limiti del provider (es. Gmail: 500/giorno)
3. **Sicurezza**: Usa sempre Google Secret Manager, mai hardcodare credenziali





