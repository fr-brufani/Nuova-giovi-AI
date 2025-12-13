# 📋 Guida per l'uso di Cursor Agents da Slack

## ✅ COSA PUOI MODIFICARE

**SOLO il Frontend** - Puoi lavorare liberamente su:
- `giovi-ai/giovi/frontend/giovi-ai-working-app/src/pages/` - Pagine
- `giovi-ai/giovi/frontend/giovi-ai-working-app/src/components/` - Componenti
- `giovi-ai/giovi/frontend/giovi-ai-working-app/src/hooks/` - Hooks
- `giovi-ai/giovi/frontend/giovi-ai-working-app/src/` - Qualsiasi file frontend

## ❌ COSA NON PUOI MODIFICARE

**Tutto il resto richiede approvazione:**
- Backend (`giovi-ai/email-agent-service/`)
- Configurazioni (`.env`, `settings.py`, `deploy.sh`)
- Script di deploy
- Integrazioni API
- Database/Repositories
- Qualsiasi file fuori dalla cartella frontend

## 🔧 COME USARE CURSOR AGENTS

### 1. Comando Base
Nel canale Slack dedicato, scrivi:
```
@Cursor [descrizione del task]
```

### 2. Esempi di Comandi Validi (Frontend)
```
@Cursor Aggiungi un campo "note" al form di creazione alloggio
@Cursor Migliora lo stile del componente calendario
@Cursor Aggiungi validazione per il campo telefono nel form clienti
@Cursor Crea una nuova pagina per le statistiche
@Cursor Modifica il layout della sidebar
```

### 3. Esempi di Comandi NON Validi (Richiedono Approvazione)
```
❌ @Cursor Modifica il parser Booking.com
❌ @Cursor Cambia la configurazione OAuth
❌ @Cursor Aggiungi un nuovo endpoint API
```

## 📝 PROCESSO DI LAVORO

1. **Scrivi il comando** su Slack: `@Cursor [task]`
2. **Cursor Agent crea** automaticamente:
   - Un nuovo branch (es. `cursor/add-validation-form`)
   - Le modifiche richieste
   - Una Pull Request su GitHub
3. **Verifica la PR** su GitHub:
   - Controlla che le modifiche siano corrette
   - Verifica che non ci siano modifiche a file non frontend
4. **Se tutto ok**: La PR può essere approvata e fatta merge
5. **Se ci sono problemi**: Commenta sulla PR o chiedi modifiche

## ⚠️ IMPORTANTE

- **Specifica sempre** cosa vuoi modificare
- **Indica il file/pagina** se possibile: "Modifica il file Alloggi.tsx per..."
- **Non chiedere** modifiche a file di configurazione o backend
- **Verifica sempre** le PR prima di approvare
- Le PR che modificano file non frontend **richiedono approvazione obbligatoria**

## 🎯 BEST PRACTICES

- Usa descrizioni chiare e specifiche
- Se vuoi modificare più file, elencali esplicitamente
- Testa sempre le modifiche prima di approvare
- Chiedi chiarimenti se non sei sicuro

## 📞 SUPPORTO

Se hai dubbi o problemi, contatta @fr-brufani su Slack.





